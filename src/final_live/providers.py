"""Narrow resource bridge around existing extraction/catalog validators and shared SDK."""
from dataclasses import replace
import json
from src.extraction import fingerprint
from src.llm.openai_provider import OpenAIProvider,OpenAIProviderError
from src.llm.usage import BudgetError
from src.llm.catalog_review_provider import OpenAICatalogReviewProvider
from src.llm.openai_schema import validate_wire_shape
from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
from src.semantic_extraction_v2_1.service import payload,complete_bound,VERSION as EXTRACTION_PROMPT
from src.claim_catalog import (PROMPT_PATH,PROMPT_VERSION,CatalogSelection,selection_schema,expand_selection)
from .policy import scoped,reservation
from .execution import Plan,code_binding,ScopedLedger


def resource_binding(settings):
    return fingerprint({k:v for k,v in settings.model_dump(mode='json').items() if k not in ('enabled','live_approved')})


def extraction_plan(bundle,base):
    settings=scoped(base,'extraction');wire,bound,schema=payload(bundle.assay,settings,task='D')
    key=fingerprint([wire['input'],schema.model_json_schema(),settings.model,settings.max_output_tokens,wire['reasoning'],EXTRACTION_PROMPT+'-D'])
    plan=Plan(task='extraction',request_key=key,case_binding=bundle.binding,content_binding=fingerprint(bundle.assay),
        wire_binding=fingerprint([wire['input'],schema.model_json_schema(),wire['max_output_tokens'],wire['reasoning']]),
        prompt_version=EXTRACTION_PROMPT+'-D',input_bound=bound,max_output=8000,reservation_usd=reservation(settings),
        model=settings.model,application_binding=code_binding(),resource_binding=resource_binding(settings))
    return plan,settings


def catalog_payload_scoped(snapshot,settings):
    # Same prompt/catalog/native schema and safety flags; only scoped output bound differs.
    model,schema=selection_schema(snapshot)
    wire=dict(model=settings.model,input=[{'role':'system','content':PROMPT_PATH.read_text()},
        {'role':'user','content':snapshot.wire_json}],text_format=model,store=False,background=False,tools=[],
        tool_choice='none',truncation='disabled',max_output_tokens=8000,reasoning={'effort':'low'},service_tier='default')
    return wire,complete_bound(wire,model),model,schema


def review_plan(bundle,review,snapshot,base,parent_key):
    if not snapshot.legacy.eligible:raise ValueError('No eligible human-reviewed context')
    settings=scoped(base,'review');wire,bound,model,schema=catalog_payload_scoped(snapshot,settings)
    canonical=snapshot.wire;canonical.pop('context_id')
    key=fingerprint(['candidate_review',PROMPT_VERSION,canonical,wire['input'][0],schema,settings.model,8000,wire['reasoning']])
    plan=Plan(task='review',request_key=key,case_binding=bundle.binding,
        content_binding=fingerprint([review.binding,canonical,parent_key]),wire_binding=fingerprint([wire['input'],schema,8000,wire['reasoning']]),
        prompt_version=PROMPT_VERSION,input_bound=bound,max_output=8000,reservation_usd=reservation(settings),model=settings.model,
        application_binding=code_binding(),resource_binding=resource_binding(settings))
    return plan,settings


class FinalCatalogProvider(OpenAICatalogReviewProvider):
    """Catalog V2 semantic/claim contract is unchanged; legacy settings downcast avoided."""
    def __init__(self,runtime,plan,settings,*,consent):
        OpenAIProvider.__init__(self,settings,runtime.root,consent=consent,client_factory=runtime.client_factory)
        self.ledger=ScopedLedger(runtime,plan,settings,consent)
        self.plan=plan

    def select_claims(self,snapshot):
        if not snapshot.legacy.eligible:raise ValueError('Empty eligible context; no request')
        wire,bound,model,schema=catalog_payload_scoped(snapshot,self.settings)
        if fingerprint([wire['input'],schema,8000,wire['reasoning']])!=self.plan.wire_binding:raise BudgetError('Catalog differs from the exact approved wire context')
        def validate(value,diagnostic,key):
            if key in json.dumps(value):raise OpenAIProviderError('invalid')
            validate_wire_shape(value,schema)
            diagnostic['stage']='domain_validation'
            parsed=model.model_validate(value)
            selection=CatalogSelection.model_validate_json(parsed.model_dump_json())
            if diagnostic['returned_model']!=self.settings.model:raise OpenAIProviderError('model')
            diagnostic['stage']='evidence_validation';expand_selection(snapshot,selection)
            diagnostic['stage']='complete';return selection
        return self._execute_structured(wire,bound,PROMPT_VERSION,model,validate,request_fingerprint=self.plan.request_key)


def extraction_provider(runtime,plan,settings,*,consent):
    # Reuse the actual V2.1 callback, strict decoding and evidence validation.
    return OpenAIProviderV21(settings,runtime.root,consent=consent,client_factory=runtime.client_factory,
                             ledger=ScopedLedger(runtime,plan,settings,consent),task='D')
