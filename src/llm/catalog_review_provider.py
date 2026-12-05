"""Versioned catalog providers; shared guarded SDK transport, no automatic requests."""
import json
from src.claim_catalog import (PROMPT_PATH,PROMPT_VERSION,CatalogSelection,selection_schema,
    expand_selection,_all_selection)
from src.extraction import fingerprint
from src.llm.base import ProviderReply
from src.llm.openai_candidate_review import OpenAICandidateReviewProvider
from src.llm.openai_provider import OpenAIProviderError
from src.llm.openai_schema import validate_wire_shape
from src.llm.openai_settings import review_settings


class MockCatalogReviewProvider:
    identity='mock_claim_catalog_v2'
    def select_claims(self,snapshot):
        # Explicit deterministic demonstration; real model chooses its own subset/order.
        selection=_all_selection(snapshot)
        return ProviderReply(selection.model_dump_json(),'Mock claim selection (simulated, all supported options)','mock',PROMPT_VERSION)


def catalog_payload(snapshot,settings):
    settings=review_settings(settings)
    model,schema=selection_schema(snapshot)
    messages=[{'role':'system','content':PROMPT_PATH.read_text()},{'role':'user','content':snapshot.wire_json}]
    payload=dict(model=settings.model,input=messages,text_format=model,store=False,background=False,tools=[],
        tool_choice='none',truncation='disabled',max_output_tokens=settings.max_output_tokens,
        reasoning={'effort':'low'},service_tier='default')
    visible={'input':messages,'text':{'format':{'type':'json_schema','name':model.__name__,'strict':True,'schema':schema}}}
    estimate=len(json.dumps(visible,ensure_ascii=False,separators=(',',':')).encode())+1024
    return payload,estimate,model,schema


def catalog_fingerprint(snapshot,settings):
    settings=review_settings(settings)
    payload,_,_,schema=catalog_payload(snapshot,settings)
    canonical=snapshot.wire;canonical.pop('context_id')  # UI-only revisions cannot recover paid slots
    return fingerprint(['candidate_review',PROMPT_VERSION,canonical,payload['input'][0],schema,
        settings.model,settings.max_output_tokens,payload['reasoning']])


class OpenAICatalogReviewProvider(OpenAICandidateReviewProvider):
    identity='openai_claim_catalog_v2'
    def __init__(self,settings,root,**kwargs):
        if kwargs.get('diagnostic_authorization_id') is not None:
            raise ValueError('v2 is a new versioned experiment, not an authorized v1 repeat.')
        super().__init__(settings,root,**kwargs)

    def select_claims(self,snapshot):
        if not snapshot.legacy.eligible:raise ValueError('Empty shortlist requires no model request.')
        payload,estimate,model,schema=catalog_payload(snapshot,self.settings)
        def validate_content(value,diagnostic,key):
            validate_wire_shape(value,schema)
            diagnostic['stage']='domain_validation'
            parsed=model.model_validate(value)
            selection=CatalogSelection.model_validate_json(parsed.model_dump_json())
            if diagnostic['returned_model']!=self.settings.model:raise OpenAIProviderError('invalid')
            diagnostic['stage']='evidence_validation'
            expand_selection(snapshot,selection)
            diagnostic['stage']='complete'
            return selection
        return self._execute_structured(payload,estimate,PROMPT_VERSION,model,validate_content,
            request_fingerprint=catalog_fingerprint(snapshot,self.settings))
