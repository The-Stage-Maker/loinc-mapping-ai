"""Strict A task. No database, retrieval or reference access."""
import json
from pathlib import Path
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,model_validator
from src.models import AssayInput,AssaySemanticProfile
from src.extraction import ExtractionResponse,fingerprint

PROMPT=Path(__file__).parent/'prompts/baseline_a_v1.txt'
VERSION='evaluation_baseline_a_v1'
MODEL='gpt-5.4-mini-2026-03-17'

class Proposal(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)
    code: str = Field(min_length=1,max_length=32) # No membership enum: invalid IDs remain auditable.

class BaselineResponse(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)
    mapping_type: Literal['order','result']
    profile: AssaySemanticProfile
    proposals: list[Proposal] = Field(max_length=5)
    abstain: bool
    clarification_questions: list[str] = Field(max_length=8)
    uncertainties: list[str] = Field(max_length=8)
    requires_human_review: Literal[True]

    @classmethod
    def model_json_schema(cls,**kwargs):
        schema=super().model_json_schema(**kwargs)
        def strict(node):
            if isinstance(node,dict):
                node.pop('default',None)
                if node.get('type')=='object':
                    node['additionalProperties']=False;node['required']=list(node.get('properties',{}))
                for value in node.values():strict(value)
            elif isinstance(node,list):
                for value in node:strict(value)
        strict(schema);return schema

    @model_validator(mode='after')
    def domain(self):
        if self.profile.mapping_type!=self.mapping_type:raise ValueError('Track mismatch')
        ExtractionResponse(mapping_type=self.mapping_type,profiles=[self.profile])
        if self.abstain and self.proposals:raise ValueError('Abstention cannot propose codes')
        return self

def baseline_payload(assay: AssayInput,settings):
    if assay.mapping_type not in ('order','result'):raise ValueError('Bounded pilot requires one track')
    payload=dict(model=settings.model,input=[{'role':'system','content':PROMPT.read_text()},
        {'role':'user','content':assay.model_dump_json()}],text_format=BaselineResponse,
        store=False,background=False,tools=[],tool_choice='none',truncation='disabled',
        max_output_tokens=settings.max_output_tokens,reasoning={'effort':'low'},service_tier='default')
    visible={'input':payload['input'],'text':{'format':{'type':'json_schema','name':BaselineResponse.__name__,
        'strict':True,'schema':BaselineResponse.model_json_schema()}}}
    bound=len(json.dumps(visible,ensure_ascii=False,separators=(',',':')).encode())+1024
    return payload,bound,VERSION

def task_fingerprint(payload,schema_type,settings,version):
    # Same canonical shared-transport fingerprint; no authorization-ID salt.
    return fingerprint([payload['input'],schema_type.model_json_schema(),settings.model,
                        settings.max_output_tokens,payload['reasoning'],version])
