"""Grounded candidate review using the shared guarded Responses transport.

Construction and preflight are offline. Submission requires both gates, consent,
local size checks, and an atomic reservation in the SAME extraction/review ledger.
"""
import json

from src.extraction import fingerprint
from src.candidate_review import CandidateReviewResponse, ReviewContext, review_request, validate_review
from src.llm.openai_provider import OpenAIProvider, OpenAIProviderError
from src.llm.openai_schema import validate_wire_shape
from src.llm.openai_settings import review_settings


class OpenAICandidateReviewResponse(CandidateReviewResponse):
    @classmethod
    def model_json_schema(cls, **kwargs):
        schema=super().model_json_schema(**kwargs)
        def strict(node):
            if isinstance(node,dict):
                node.pop('default',None)
                if node.get('type')=='object':
                    node['additionalProperties']=False
                    node['required']=list(node.get('properties',{}))
                for value in node.values():strict(value)
            elif isinstance(node,list):
                for value in node:strict(value)
        strict(schema)
        return schema


def review_payload(context: ReviewContext, settings):
    """Actual prompt, full bounded context, strict schema; no lossy truncation."""
    settings=review_settings(settings)
    prepared=review_request(context)
    payload=dict(model=settings.model,input=prepared['messages'],text_format=OpenAICandidateReviewResponse,
        store=False,background=False,tools=[],tool_choice='none',truncation='disabled',
        max_output_tokens=settings.max_output_tokens,reasoning={'effort':'low'},service_tier='default')
    visible={'input':payload['input'],'text':{'format':{'type':'json_schema',
        'name':OpenAICandidateReviewResponse.__name__,'strict':True,
        'schema':OpenAICandidateReviewResponse.model_json_schema()}}}
    bound=len(json.dumps(visible,ensure_ascii=False,separators=(',',':')).encode())+1024
    return payload,bound,prepared['prompt_version']


class OpenAICandidateReviewProvider(OpenAIProvider):
    """Only claim/difference/question selection is generated; rendering is controlled."""
    identity='openai_candidate_review_v1'
    mode='live'

    def __init__(self, settings, root, **kwargs):
        super().__init__(review_settings(settings),root,**kwargs)

    def review_candidates(self, context: ReviewContext):
        # Empty-shortlist handling must never enter transport or reserve a slot.
        if not context.eligible:raise ValueError('Empty shortlist requires deterministic handling, not a provider.')
        context=ReviewContext.model_validate_json(context.model_dump_json())
        payload,estimate,version=review_payload(context,self.settings)
        def validate_content(value, diagnostic, key):
            validate_wire_shape(value,OpenAICandidateReviewResponse.model_json_schema())
            diagnostic['stage']='domain_validation'
            parsed=OpenAICandidateReviewResponse.model_validate(value)
            domain=CandidateReviewResponse.model_validate_json(parsed.model_dump_json())
            if diagnostic['returned_model']!=self.settings.model:raise OpenAIProviderError('invalid')
            diagnostic['stage']='evidence_validation'
            validate_review(context,domain)
            diagnostic['stage']='complete'
            return domain
        request_key=review_fingerprint(context,self.settings)
        return self._execute_structured(payload,estimate,version,OpenAICandidateReviewResponse,validate_content,
                                        request_fingerprint=request_key,request_binding=review_binding(context,self.settings))


def review_fingerprint(context, settings):
    payload,_,version=review_payload(context,settings)
    # UI revision IDs invalidate displays, but must NOT create new paid slots
    # for semantically identical evidence after a rerun/restart/fresh search.
    canonical=context.model_dump(mode='json')
    canonical.pop('context_id')
    canonical['references']=list(canonical['references'].values())
    canonical['unresolved']=list(canonical['unresolved'].values())
    return fingerprint(['candidate_review',canonical,payload['input'][0],
        OpenAICandidateReviewResponse.model_json_schema(),settings.model,
        settings.review_max_output_tokens,payload['reasoning'],version])


def review_binding(context, settings):
    """Hashes only, no content persisted. Adds no fields to the API request."""
    payload,_,version=review_payload(context,settings)
    wire={k:v for k,v in payload.items() if k!='text_format'}
    wire['text']={'format':{'type':'json_schema','name':OpenAICandidateReviewResponse.__name__,
        'strict':True,'schema':OpenAICandidateReviewResponse.model_json_schema()}}
    return {'task':'candidate_review','model':settings.model,'prompt_version':version,
        'prompt_sha256':fingerprint(payload['input'][0]['content']),
        'schema_sha256':fingerprint(OpenAICandidateReviewResponse.model_json_schema()),
        'context_sha256':fingerprint(context.model_dump(mode='json')),'payload_sha256':fingerprint(wire)}
