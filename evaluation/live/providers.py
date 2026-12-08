"""Evaluation-only A and production-D guarded transport reuse; inert constructors."""
import json
from pathlib import Path
import openai
from evaluation.live.authorization import validate_grant,ScopedLedger
from evaluation.live.baseline import BaselineResponse,baseline_payload,task_fingerprint
from evaluation.live.capture import Capture,CaptureFactory
from src.extraction import fingerprint,extract_semantics
from src.evidence_validation import validate_evidence
from src.llm.openai_provider import OpenAIProvider,OpenAIProviderError,request_payload
from src.llm.openai_schema import validate_wire_shape,OpenAIExtractionResponse
from src.llm.usage import BudgetError
from evaluation.dataset import sha256

def verify_binding(root,grant):
    preparation=root/'evaluation/live/preparation.json';selection=root/'evaluation/live/selection.json'
    if sha256(preparation)!=grant.preparation_sha256 or sha256(selection)!=grant.selection_sha256:
        raise BudgetError('Preparation/selection binding changed')
    data=json.loads(preparation.read_text())
    selected=json.loads(selection.read_text())['selected']
    pairs=[(x['case_id'],x['track'],x['raw_sha256']) for x in selected]
    expected=[(case,track,raw,task) for case,track,raw in pairs for task in ('A','D')]
    if [(s.case_id,s.track,s.input_sha256,s.task) for s in grant.slots]!=expected:
        raise BudgetError('Grant differs from exact selected pairs/order')
    if fingerprint(data['slots'])!=fingerprint([s.model_dump() for s in grant.slots]):
        raise BudgetError('Task/case/attempt scope differs from predeclared preparation')
    for rel,h in data['code_hashes'].items():
        p=(root/rel).resolve()
        if not p.is_relative_to(root.resolve()) or sha256(p)!=h:raise BudgetError('Prepared code/prompt changed')

class GuardedTask:
    def __init__(self,settings,root,grant,slot,*,consent=False,client_factory=None):
        self.settings=settings;self.root=Path(root);self.grant=grant;self.slot=slot
        self.consent=consent;self.factory=client_factory or openai.OpenAI;self.capture=None

    def execute(self,case):
        # Scope checked before credential access, client construction or ledger write.
        approved=validate_grant(self.grant,self.settings,consent=self.consent)
        verify_binding(self.root,self.grant)
        if self.slot not in self.grant.slots or not case.synthetic or (case.case_id,self.slot.track)!=(self.slot.case_id,case.input.mapping_type) or fingerprint(case.input)!=self.slot.input_sha256:
            raise BudgetError('Case/track/raw input outside exact selected scope')
        assay=case.input
        if self.slot.task=='A':payload,bound,version=baseline_payload(assay,approved);schema=BaselineResponse
        else:payload,bound,version=request_payload(assay,approved);schema=OpenAIExtractionResponse
        key=task_fingerprint(payload,schema,approved,version)
        if key!=self.slot.request_key:raise BudgetError('Prompt/schema/model fingerprint changed')
        self.capture=Capture(self.root,key)
        provider=OpenAIProvider(approved,self.root,consent=True,
            client_factory=CaptureFactory(self.factory,self.capture))
        provider.ledger=ScopedLedger(approved.ledger_path,self.grant,self.slot)
        if self.slot.task=='D':
            reply=provider.extract_semantics(assay) # Unchanged production extraction validation.
            if json.loads(reply.metadata_json)['returned_model']!=approved.model:
                raise OpenAIProviderError('invalid')
            return reply
        def validate(value,diagnostic,secret):
            if secret in json.dumps(value):raise OpenAIProviderError('invalid')
            validate_wire_shape(value,BaselineResponse.model_json_schema())
            diagnostic['stage']='domain_validation'
            parsed=BaselineResponse.model_validate(value)
            if parsed.mapping_type!=assay.mapping_type or diagnostic['returned_model']!=approved.model:
                raise OpenAIProviderError('invalid')
            diagnostic['stage']='evidence_validation'
            issues=validate_evidence(assay,parsed.profile)
            diagnostic['evidence_findings']=[{'mapping_type':assay.mapping_type,'axis':i.axis,'rule_id':i.rule_id,'severity':i.severity} for i in issues]
            diagnostic['stage']='evidence_validation' if issues else 'complete'
            return parsed
        return provider._execute_structured(payload,bound,version,BaselineResponse,validate)
