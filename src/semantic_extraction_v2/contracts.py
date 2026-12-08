"""Known support, unknown explanation and conflicting assertions are different types."""
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

Axis = Literal['component','property','time_aspect','system','scale','method','method_applicability']
Track = Literal['order','result']
Source = Literal['local_name','description','component_hint','specimen','units','result_format',
                 'collection_timing','method','instrument','reagent_kit','typical_answers','supporting_notes']
AXES = ('component','property','time_aspect','system','scale','method','method_applicability')


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True, allow_inf_nan=False)


class Quote(Contract):
    track: Track
    source_field: Source
    text: str = Field(min_length=1)
    item_index: int | None = Field(default=None,ge=0)


class Absence(Contract):
    kind: Literal['absence']
    track: Track
    source_field: Source
    # A structured null/empty observation has no text-quotation slot.


class Uncertainty(Contract):
    kind: Literal['uncertainty']
    evidence: Quote


class Known(Contract):
    state: Literal['known']
    value: str = Field(min_length=1)
    provenance: Literal['explicit','inferred']
    evidence: Quote
    rationale: str | None = None

    @model_validator(mode='after')
    def valid(self):
        if not self.value.strip() or self.value.casefold().strip() in ('unknown','unspecified','n/a','?','xxx','-'):
            raise ValueError('Known value must identify a meaning, not a placeholder')
        if self.provenance=='inferred' and not (self.rationale or '').strip():
            raise ValueError('Inferred value requires rationale')
        return self


class Unknown(Contract):
    state: Literal['unknown']
    value: Literal[None] = None
    provenance: Literal['unknown'] = 'unknown'
    explanation: Absence | Uncertainty | None = None


class Conflicted(Contract):
    state: Literal['conflicted']
    value: Literal[None] = None
    provenance: Literal['unknown'] = 'unknown'
    assertions: list[Known] = Field(min_length=2,max_length=4)

    @model_validator(mode='after')
    def distinct(self):
        if len({a.value.casefold().strip() for a in self.assertions})<2:
            raise ValueError('Conflict must retain distinct assertions')
        return self


class Reading(Contract):
    axis: Axis
    meaning: Known | Unknown | Conflicted


NoticeCode = Literal['preserve_specimen_scope','method_identity_unspecified','do_not_infer_method',
                     'unresolved_value','eligibility_uncertainty','material_contradiction',
                     'unclassified','global_integrity']


class Notice(Contract):
    code: NoticeCode
    axis: Axis | Literal['all']
    proposed_severity: Literal['informational','advisory','blocking']
    stage: Literal['extraction','review','eligibility']
    detail: str | None = None


class Profile(Contract):
    track: Track
    readings: list[Reading] = Field(min_length=7,max_length=7)
    notices: list[Notice] = Field(max_length=16)

    @model_validator(mode='after')
    def coherent(self):
        if len({r.axis for r in self.readings})!=7:
            raise ValueError('Exactly one reading per six axes plus applicability required')
        for reading in self.readings:
            m=reading.meaning
            quotes=[m.evidence] if isinstance(m,Known) else [a.evidence for a in m.assertions] if isinstance(m,Conflicted) else [m.explanation.evidence] if isinstance(m,Unknown) and isinstance(m.explanation,Uncertainty) else []
            if any(q.track!=self.track for q in quotes):
                raise ValueError('Evidence track differs from profile')
            if isinstance(m,Unknown) and isinstance(m.explanation,Absence) and m.explanation.track!=self.track:
                raise ValueError('Absence track differs from profile')
            if reading.axis=='method_applicability':
                assertions=m.assertions if isinstance(m,Conflicted) else [m] if isinstance(m,Known) else []
                if any(a.value not in ('yes','no') for a in assertions):
                    raise ValueError('Known applicability must be yes/no')
        if re.search(r'(?<!\w)[0-9]{3,8}-[0-9](?!\w)',self.model_dump_json()):
            raise ValueError('Extraction profiles cannot contain code-like identifiers')
        return self

    def by_axis(self):
        return {r.axis:r.meaning for r in self.readings}


class Response(Contract):
    component_version: Literal['semantic-extraction-v2.0']
    mapping_type: Literal['order','result','both']
    profiles: list[Profile] = Field(min_length=1,max_length=2)

    @model_validator(mode='after')
    def tracks(self):
        expected={'order','result'} if self.mapping_type=='both' else {self.mapping_type}
        if {p.track for p in self.profiles}!=expected or len(self.profiles)!=len(expected):
            raise ValueError('Exactly the requested independent profiles required')
        return self

    @classmethod
    def model_json_schema(cls,**kwargs):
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
