"""V2.1 strict boundary; versioned SDK provider is separately gated."""
import json
from pathlib import Path
from pydantic import ValidationError,Field,model_validator
from src.extraction import fingerprint
from src.llm.openai_provider import OpenAIProvider
from src.llm.openai_schema import validate_wire_shape
from src.llm.diagnostics import safe_errors
def complete_bound(payload,schema):
    wire={k:v for k,v in payload.items() if k!='text_format'}
    wire['text']={'format':{'type':'json_schema','name':schema.__name__,'strict':True,'schema':schema.model_json_schema()}}
    return len(json.dumps(wire,ensure_ascii=False,separators=(',',':')).encode())+1024

from .contracts import Response,Contract
from .review import Snapshot
from .validation import validate_profile

PROMPT=Path(__file__).resolve().parents[2]/'prompts/semantic_extraction_v2_1.txt'
# __file__ .../src/semantic_extraction_v2/service.py -> root via parents[2].
VERSION='semantic-extraction-prompt-v2.1'


class Baseline(Response):
    proposals: list[str] = Field(max_length=5)
    abstain: bool

    @model_validator(mode='after')
    def proposal_contract(self):
        if self.mapping_type=='both':raise ValueError('A-v2 requires one requested track')
        if self.abstain and self.proposals:raise ValueError('Abstention cannot propose codes')
        if any(not p.strip() or len(p)>32 for p in self.proposals):raise ValueError('Bounded proposal strings required')
        return self


def payload(assay,settings,*,task='D'):
    if task not in ('A','D'):raise ValueError('Only extraction A/D tasks')
    prompt=PROMPT.read_text()
    schema=Response
    if task=='A':
        prompt+='\n'+(PROMPT.parents[1]/'evaluation/semantic_v2_1/baseline_a_v2_1.txt').read_text()
        schema=Baseline
        if assay.mapping_type=='both':raise ValueError('A-v2 requires requested track input')
    wire=dict(model=settings.model,input=[{'role':'system','content':prompt},
        {'role':'user','content':assay.model_dump_json()}],text_format=schema,
        store=False,background=False,tools=[],tool_choice='none',truncation='disabled',
        max_output_tokens=settings.max_output_tokens,reasoning={'effort':'low'},service_tier='default')
    return wire,complete_bound(wire,schema),schema


def decode(value,assay,*,task='D'):
    schema=Baseline if task=='A' else Response
    validate_wire_shape(value,schema.model_json_schema())
    response=schema.model_validate(value)  # Whole invalid envelope rejected.
    if response.mapping_type!=assay.mapping_type:raise ValueError('Request/response tracks differ')
    return response


def diagnostics(value,assay,*,task='D'):
    """Bounded independent wire/domain diagnostics; no invalid projection returned."""
    schema=Baseline if task=='A' else Response
    errors=[]
    try:
        validate_wire_shape(value,schema.model_json_schema())
    except ValueError as e:
        errors.append({'location':getattr(e,'location',[]),
                       'type':getattr(e,'error_type','wire_error'),'stage':'wire'})
    try:
        response=schema.model_validate(value)
    except ValidationError as e:
        return {'domain_accepted':False,'errors':(errors+safe_errors(e,schema))[:40],
                'evidence':'not_reached'}
    if response.mapping_type!=assay.mapping_type:
        errors.append({'type':'request_track_mismatch','stage':'domain'})
    if errors:
        return {'domain_accepted':False,'errors':errors,'evidence':'not_reached'}
    return {'domain_accepted':True,'errors':[],
            'evidence':{p.track:[vars(i) for i in validate_profile(assay,p)] for p in response.profiles}}


def extract(provider,assay,*,task='D',original_input=None):
    """Opt-in production integration; accepts only the exact V2 contract, no salvage."""
    reply=provider.extract_semantics(assay)
    response=decode(json.loads(reply.content),assay,task=task)
    value={k:v for k,v in response.model_dump(mode='json').items() if k not in ('proposals','abstain')}
    snapshot=Snapshot(assay.model_dump_json(),Response.model_validate(value).model_dump_json(),
                    reply.provider_name,reply.mode,reply.prompt_version,
                    original_input.model_dump_json() if original_input else None,
                    Response.model_validate(value).model_dump_json())
    snapshot.source_assay
    return snapshot


class InterceptedProvider:
    """Offline SDK/shared-transport compatibility only. A real client is prohibited."""
    def __init__(self,settings,root,*,client_factory,ledger,task='D'):
        if client_factory is None:raise ValueError('Offline intercepted client required')
        self.settings=settings;self.root=root;self.factory=client_factory;self.ledger=ledger;self.task=task

    def extract_semantics(self,assay):
        wire,bound,schema=payload(assay,self.settings,task=self.task)
        provider=OpenAIProvider(self.settings,self.root,consent=True,client_factory=self.factory)
        provider.ledger=self.ledger
        def validate(value,diagnostic,key):
            if key in json.dumps(value):raise ValueError('Credential-like response')
            diagnostic['stage']='domain_validation'
            result=decode(value,assay,task=self.task)
            diagnostic['stage']='evidence_validation'
            issues=[(p.track,i) for p in result.profiles for i in validate_profile(assay,p)]
            diagnostic['evidence_findings']=[{'mapping_type':t,'axis':i.axis,'rule_id':i.rule,'severity':'blocked'} for t,i in issues]
            diagnostic['stage']='evidence_validation' if issues else 'complete'
            if diagnostic['returned_model']!=self.settings.model:raise ValueError('Wrong snapshot')
            return result
        reply=provider._execute_structured(wire,bound,VERSION+'-'+self.task,schema,validate)
        from dataclasses import replace
        return replace(reply,mode='toy',provider_name='INTERCEPTED SDK; not live model')
