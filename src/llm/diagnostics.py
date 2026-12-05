"""Allowlisted metadata only. Never persist response text, inputs, headers or error messages."""
import json
import re
from pathlib import Path
from pydantic import ValidationError
from src.llm.openai_schema import OpenAIExtractionResponse
from src.grounding_diagnostics import sanitize_grounding

STAGES = {'transport', 'sdk_parsing', 'schema_validation', 'domain_validation', 'evidence_validation', 'complete'}
ERROR_TYPES = {'missing','literal_error','extra_forbidden','value_error','string_type','list_type',
               'dict_type','model_type','model_attributes_type','string_too_short','string_too_long','json_invalid','too_short','too_long','enum','int_type','bool_type',
               'schema_required','schema_type','schema_enum','schema_extra','schema_length','schema_unsupported'}


def field_names(schema_type=OpenAIExtractionResponse):
    def collect(node):
        names=set()
        if isinstance(node,dict):
            names.update(node.get('properties',{}))
            for value in node.values(): names.update(collect(value))
        elif isinstance(node,list):
            for value in node: names.update(collect(value))
        return names
    return collect(schema_type.model_json_schema())


RULE_MESSAGES = {
    'Provide exactly one profile for each requested mapping track.':'TRACKS.EXACT',
    'Provide exactly one evidence record for each axis, including unknown axes.':'EVIDENCE.SIX_AXES',
    'Axis value and evidence extracted_value must agree.':'EVIDENCE.VALUE_AGREEMENT',
    'Unknown evidence must not assert a value.':'EVIDENCE.UNKNOWN_VALUE',
    'Unknown values must not fabricate evidence.':'EVIDENCE.UNKNOWN_SUPPORT',
    'Known evidence requires value, source field, and supporting text.':'EVIDENCE.KNOWN_SUPPORT',
    'Known values require evidence.':'EVIDENCE.KNOWN_SUPPORT',
    'Inferred evidence requires a rationale.':'EVIDENCE.INFERRED_RATIONALE',
    'Unknown semantic values must be null, not placeholder text.':'EVIDENCE.NULL_UNKNOWN',
    'LOINC-like codes are not semantic axis values.':'OUTPUT.NO_CODES',
    'Code-like identifiers are not allowed in extraction responses.':'OUTPUT.NO_CODES',
    'Unknown applicability must not assert evidence.':'METHOD.UNKNOWN_SUPPORT',
    'Known applicability requires provenance and quoted evidence.':'METHOD.KNOWN_SUPPORT',
    'Inferred applicability requires a rationale.':'METHOD.INFERRED_RATIONALE',
}


def safe_errors(exc, schema_type=OpenAIExtractionResponse):
    """Never use str(exc), messages, input or ctx; even unknown field names are redacted."""
    errors=exc.errors(include_url=False,include_input=False,include_context=False) if isinstance(exc,ValidationError) else []
    allowed=field_names(schema_type)
    return [{'location':[part if (type(part) is int and 0<=part<=10000) or
                         (isinstance(part,str) and part in allowed) else '[redacted]' for part in e['loc'][:16]],
             'type':e['type'] if e['type'] in ERROR_TYPES else 'validation_error',
             'rule_id':RULE_MESSAGES.get(e.get('msg','').removeprefix('Value error, '))} for e in errors[:20]]


def metadata(body, status_code=None, request_id=None):
    body=body if isinstance(body,dict) else {}
    model=body.get('model')
    status=body.get('status')
    reason=body.get('incomplete_details')
    reason=reason.get('reason') if isinstance(reason,dict) else None
    usage=body.get('usage');usage=usage if isinstance(usage,dict) else {}
    def count(obj,key):
        n=obj.get(key) if isinstance(obj,dict) else None
        return n if type(n) is int and n>=0 else None
    tokens={'input_tokens':count(usage,'input_tokens'),'output_tokens':count(usage,'output_tokens'),
            'cached_tokens':count(usage.get('input_tokens_details'),'cached_tokens'),
            'reasoning_tokens':count(usage.get('output_tokens_details'),'reasoning_tokens')}
    if tokens['cached_tokens'] is not None and tokens['input_tokens'] is not None and tokens['cached_tokens']>tokens['input_tokens']:tokens['cached_tokens']=None
    if tokens['reasoning_tokens'] is not None and tokens['output_tokens'] is not None and tokens['reasoning_tokens']>tokens['output_tokens']:tokens['reasoning_tokens']=None
    refusal=False
    for item in body.get('output',[]) if isinstance(body.get('output'),list) else []:
        if not isinstance(item,dict):continue
        for part in item.get('content',[]) if isinstance(item.get('content'),list) else []:
            refusal=refusal or isinstance(part,dict) and part.get('type')=='refusal'
    return {'http_status':status_code if type(status_code) is int and 100<=status_code<=599 else None,
            # Reject unusual IDs instead of treating arbitrary header text as diagnostics.
            'api_request_id':request_id if isinstance(request_id,str) and re.fullmatch(r'req_[0-9a-f]{16,64}',request_id) else None,
            'returned_model':model if isinstance(model,str) and re.fullmatch(r'gpt-[A-Za-z0-9.\-]{1,100}',model) else None,
            'api_completion_status':status if isinstance(status,str) and status in {'completed','incomplete','failed','cancelled','queued','in_progress'} else None,
            'incomplete_reason':reason if isinstance(reason,str) and reason in {'max_output_tokens','content_filter'} else 'unrecognized' if reason is not None else None,
            'refusal':bool(refusal),'usage':tokens}


def persist(ledger_path: Path, request_key: str, diagnostic: dict):
    """Caller supplies controller-owned stages/errors plus allowlisted metadata only."""
    if not re.fullmatch('[0-9a-f]{64}',request_key):raise ValueError('Invalid diagnostic record identifier.')
    allowed=set(metadata({}))|{'stage','exception_category','validation_errors','evidence_findings','grounding_failure'}
    if set(diagnostic)-allowed or diagnostic.get('stage') not in STAGES:
        raise ValueError('Diagnostic fields are not allowlisted.')
    if 'grounding_failure' in diagnostic:
        diagnostic={**diagnostic,'grounding_failure':sanitize_grounding(diagnostic['grounding_failure'])}
    directory=ledger_path.with_suffix('.diagnostics')
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/(request_key+'.json')
    # Exclusive creation prevents overwriting historical diagnostics.
    with path.open('x',encoding='utf-8') as stream:
        json.dump(diagnostic,stream,indent=2)
        stream.write('\n')


def redact_secret(value, secret):
    if isinstance(value,str):return value.replace(secret,'[redacted]')
    if isinstance(value,list):return [redact_secret(item,secret) for item in value]
    if isinstance(value,dict):return {name:redact_secret(item,secret) for name,item in value.items()}
    return value
