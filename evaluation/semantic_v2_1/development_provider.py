"""Production-capable V2 transport, gated by a separately validated exact request permit."""
import json
from dataclasses import replace
import openai
from src.extraction import fingerprint
from src.llm.openai_provider import OpenAIProvider,OpenAIProviderError
from src.llm.openai_schema import validate_wire_shape
from evaluation.live.capture import Capture,CaptureFactory
from src.semantic_extraction_v2_1.service import payload,decode,VERSION
from src.semantic_extraction_v2_1.validation import validate_profile

COMPONENT='semantic-extraction-v2.1'


def request_key(wire,schema,settings,task):
    return fingerprint([wire['input'],schema.model_json_schema(),settings.model,
        settings.max_output_tokens,wire['reasoning'],VERSION+'-'+task])


class DevelopmentProvider:
    """Inert construction; no default permission, ledger or implicit V2 selection."""
    def __init__(self,settings,root,*,component,task,case_id,permit,ledger,
                 client_factory=None,mode='live'):
        if component!=COMPONENT or task not in ('A-v2.1','D-v2.1'):
            raise ValueError('Explicit Semantic Extraction V2.1 A/D task required')
        if mode not in ('live','toy') or client_factory is not None and mode!='toy':
            raise ValueError('Injected transport must be labeled toy')
        self.settings=settings;self.root=root;self.task=task;self.case_id=case_id
        self.permit=permit;self.ledger=ledger;self.factory=client_factory or openai.OpenAI
        self.mode=mode;self.capture=None

    def extract_semantics(self,assay):
        letter=self.task[0]
        wire,bound,schema=payload(assay,self.settings,task=letter)
        key=request_key(wire,schema,self.settings,letter)
        # Permit performs exact task/case/track/input/version/pin/gate checks before
        # key access, client creation or reservation. No reference content in wire.
        self.permit.authorize(assay,self.settings,component=COMPONENT,task=self.task,
            case_id=self.case_id,key=key,bound=bound)
        self.capture=Capture(self.root,key)
        shared=OpenAIProvider(self.settings,self.root,consent=True,
            client_factory=CaptureFactory(self.factory,self.capture))
        shared.ledger=self.ledger
        def validate(value,diagnostic,secret):
            if secret in json.dumps(value):raise ValueError('Credential output')
            diagnostic['stage']='schema_validation'
            validate_wire_shape(value,schema.model_json_schema())
            diagnostic['stage']='domain_validation'
            result=decode(value,assay,task=letter)
            if diagnostic['returned_model']!=self.settings.model:
                raise OpenAIProviderError('model')
            diagnostic['stage']='evidence_validation'
            findings=[(p.track,f) for p in result.profiles for f in validate_profile(assay,p)]
            diagnostic['evidence_findings']=[{'mapping_type':t,'axis':f.axis,'rule_id':f.rule,'severity':'blocked'} for t,f in findings]
            diagnostic['stage']='evidence_validation' if findings else 'complete'
            return result
        reply=shared._execute_structured(wire,bound,VERSION+'-'+letter,schema,validate)
        return replace(reply,mode=self.mode,provider_name='Semantic Extraction V2.1 OpenAI Responses API' if self.mode=='live'
            else 'INTERCEPTED Semantic Extraction V2.1; not measured live output')
