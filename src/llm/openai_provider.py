"""Responses API extraction only. Construction is inert; all network work is deliberate."""
import json
from time import perf_counter

import openai
from pydantic import ValidationError

from src.evidence_validation import validate_evidence
from src.grounding_diagnostics import GroundingError, sanitize_grounding
from src.llm.diagnostics import metadata, safe_errors, persist, redact_secret

from src.extraction import ExtractionResponse, fingerprint
from src.extraction_prompt import extraction_request
from src.llm.base import ProviderReply
from src.llm.openai_schema import OpenAIExtractionResponse, WireSchemaError, validate_wire_shape
from src.llm.openai_settings import OpenAISettings, read_api_key
from src.llm.usage import UsageLedger
from src.models import AssayInput

MESSAGES = {
    'refusal': 'The model refused this request. No profile accepted; use manual fallback.',
    'incomplete': 'Response incomplete or output limit reached. No profile accepted; no automatic retry.',
    'invalid': 'Response failed the extraction contract. No profile accepted; use manual fallback.',
    'authentication': 'Authentication failed. Check the locally configured API key and project access.',
    'credits': 'API quota or credits unavailable. Review billing privately; no automatic retry.',
    'rate_limit': 'API rate limit reached. No automatic retry; use manual fallback.',
    'network': 'API connection failed. Usage may be unknown; no automatic retry.',
    'timeout': 'API request timed out. Usage may be unknown; no automatic retry.',
    'model': 'Requested model unavailable or inaccessible. Check model access; no model switching.',
    'request': 'API request rejected or failed. No profile accepted; inspect configuration privately.',
    'configuration': 'Live extraction is not authorized/configured or transfer consent is missing. No request sent.',
}


class OpenAIProviderError(ValueError):
    def __init__(self, code, diagnostics=None):
        self.code = code
        self.diagnostics = diagnostics
        super().__init__(MESSAGES.get(code, MESSAGES['request']))


def request_payload(assay: AssayInput, settings: OpenAISettings):
    prepared = extraction_request(assay)
    payload = dict(model=settings.model, input=prepared['messages'], text_format=OpenAIExtractionResponse,
                   store=False, background=False, tools=[], tool_choice='none',
                   truncation='disabled', max_output_tokens=settings.max_output_tokens,
                   reasoning={'effort':'low'}, service_tier='default')
    # UTF-8 byte-per-token bound for visible text/schema, plus framing allowance.
    # Not an exact tokenizer or a guarantee about hidden service-side serialization.
    visible = {'input':payload['input'], 'text':{'format':{'type':'json_schema',
               'name':'OpenAIExtractionResponse','strict':True,
               'schema':OpenAIExtractionResponse.model_json_schema()}}}
    estimate = len(json.dumps(visible, ensure_ascii=False, separators=(',',':')).encode('utf-8')) + 1024
    return payload, estimate, prepared['prompt_version']


def classify_error(exc):
    api_code=getattr(exc,'code',None)
    api_code=api_code if isinstance(api_code,str) else None
    if isinstance(exc, OpenAIProviderError): return exc.code
    if isinstance(exc, openai.AuthenticationError): return 'authentication'
    if isinstance(exc, openai.APITimeoutError): return 'timeout'
    if isinstance(exc, openai.APIConnectionError): return 'network'
    if api_code in {'insufficient_quota','billing_hard_limit_reached'}: return 'credits'
    if isinstance(exc, openai.NotFoundError) or api_code in {'model_not_found','unsupported_model'}: return 'model'
    if isinstance(exc, openai.RateLimitError):
        return 'credits' if api_code in {'insufficient_quota','billing_hard_limit_reached'} else 'rate_limit'
    if isinstance(exc, (ValueError, TypeError, AttributeError)): return 'invalid'
    return 'request'


class OpenAIProvider:
    def __init__(self, settings: OpenAISettings, root, *, consent=False, client_factory=None, diagnostic_authorization_id=None):
        self.settings = settings
        self.root = root
        self.consent = consent
        self.client_factory = client_factory or openai.OpenAI
        self.ledger = UsageLedger(settings.ledger_path)
        self.diagnostic_authorization_id = diagnostic_authorization_id

    def extract_semantics(self, assay_input: AssayInput) -> ProviderReply:
        payload, estimate, prompt_version = request_payload(assay_input, self.settings)
        def validate_content(value, diagnostic, key):
            validate_wire_shape(value)
            diagnostic['stage']='domain_validation'
            parsed=OpenAIExtractionResponse.model_validate(value)
            domain=ExtractionResponse.model_validate_json(parsed.model_dump_json())
            if domain.mapping_type!=assay_input.mapping_type:raise OpenAIProviderError('invalid')
            returned=diagnostic['returned_model']
            if returned is None or key in returned:raise OpenAIProviderError('invalid')
            diagnostic['stage']='evidence_validation'
            evidence_issues=[(profile.mapping_type,issue) for profile in domain.profiles for issue in validate_evidence(assay_input,profile)]
            diagnostic['evidence_findings']=[{'mapping_type':track,'axis':i.axis,'rule_id':i.rule_id,'severity':i.severity} for track,i in evidence_issues]
            diagnostic['stage']='evidence_validation' if evidence_issues else 'complete'
            return domain
        return self._execute_structured(payload, estimate, prompt_version, OpenAIExtractionResponse, validate_content)

    def _execute_structured(self, payload, estimate, prompt_version, schema_type, validate_content, *, request_fingerprint=None, request_binding=None):
        """Shared guarded transport/accounting; task callback validates acquired content."""
        settings = self.settings
        if not (settings.enabled and settings.live_approved and self.consent):
            raise OpenAIProviderError('configuration')
        if estimate > settings.max_input_tokens:
            raise ValueError(f'Input exceeds the conservative local token estimate ({estimate} > {settings.max_input_tokens}). Nothing was truncated or sent; shorten nonessential text deliberately or use manual fallback.')
        key = read_api_key(self.root)
        request_key = request_fingerprint or fingerprint([payload['input'], schema_type.model_json_schema(),
                                   settings.model, settings.max_output_tokens, payload['reasoning'], prompt_version])
        request_key=self.ledger.reserve(request_key,settings,estimate,prompt_version,
                                       diagnostic_authorization_id=self.diagnostic_authorization_id, request_binding=request_binding)
        diagnostic=metadata({})
        diagnostic.update(stage='transport',exception_category=None,validation_errors=[])
        start = perf_counter()
        try:
            # Same native strict schema on the wire as responses.parse; acquire
            # metadata first, then parse locally so rejected content cannot hide usage.
            wire={k:v for k,v in payload.items() if k!='text_format'}
            wire['text']={'format':{'type':'json_schema','name':schema_type.__name__,
                                   'strict':True,'schema':schema_type.model_json_schema()}}
            with self.client_factory(api_key=key, base_url='https://api.openai.com/v1',
                                     max_retries=0, timeout=settings.timeout_seconds) as client:
                raw=client.responses.with_raw_response.create(**wire)
                diagnostic.update(metadata({},raw.status_code,raw.headers.get('x-request-id')))
                diagnostic['stage']='sdk_parsing'
                body=raw.http_response.json()  # transient only; never written/logged
                diagnostic.update(metadata(body,raw.status_code,raw.headers.get('x-request-id')))
                response=raw.parse()  # SDK API envelope, not structured domain content
            if getattr(response,'status',None) != 'completed':
                raise OpenAIProviderError('incomplete')
            messages=[]
            for item in response.output:
                if item.type=='reasoning':continue
                if item.type!='message' or getattr(item,'role',None)!='assistant':raise OpenAIProviderError('invalid')
                messages.append(item)
                for part in item.content:
                    if part.type=='refusal':raise OpenAIProviderError('refusal')
                    if part.type!='output_text':raise OpenAIProviderError('invalid')
            if len(messages)!=1 or len(messages[0].content)!=1:raise OpenAIProviderError('invalid')
            diagnostic['stage']='schema_validation'
            value=json.loads(messages[0].content[0].text)
            domain=validate_content(value,diagnostic,key)
            returned=diagnostic['returned_model']
            if returned is None or key in returned:raise OpenAIProviderError('invalid')
        except Exception as exc:
            code=classify_error(exc)
            if diagnostic['stage']=='transport':
                http=getattr(exc,'response',None)
                diagnostic.update(metadata({},getattr(exc,'status_code',None),
                    http.headers.get('x-request-id') if http is not None else None))
            diagnostic['exception_category']='pydantic_validation' if isinstance(exc,ValidationError) else 'json_decode' if isinstance(exc,json.JSONDecodeError) else 'wire_schema' if isinstance(exc,WireSchemaError) else code
            diagnostic['validation_errors']=safe_errors(exc, schema_type)
            if isinstance(exc,GroundingError):
                diagnostic['grounding_failure']=sanitize_grounding(exc.finding)
            if isinstance(exc,WireSchemaError):
                diagnostic['validation_errors']=[{'location':exc.location,'type':exc.error_type}]
            elif isinstance(exc,json.JSONDecodeError):
                diagnostic['validation_errors']=[{'location':[],'type':'json_invalid'}]
            # Defensive last-mile redaction: metadata must never contain the key.
            diagnostic=redact_secret(diagnostic,key)
            self.ledger.finish(request_key,status='failed',returned_model=diagnostic['returned_model'],
                               usage=diagnostic['usage'],latency=perf_counter()-start,error_code=code)
            persist(settings.ledger_path,request_key,diagnostic)
            raise OpenAIProviderError(code,diagnostic) from None
        latency=perf_counter()-start
        diagnostic=redact_secret(diagnostic,key)
        self.ledger.finish(request_key,status='success',returned_model=returned,usage=diagnostic['usage'],latency=latency)
        persist(settings.ledger_path,request_key,diagnostic)
        return ProviderReply(domain.model_dump_json(),'OpenAI Responses API','live',prompt_version,
                             json.dumps({'requested_model':settings.model,'returned_model':returned,
                                         'usage':diagnostic['usage'],'latency_seconds':latency,
                                         'request_key':request_key,'diagnostics':diagnostic}))
