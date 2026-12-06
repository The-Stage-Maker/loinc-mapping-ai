"""Separate raw inputs, annotations and observations. No network access."""
from typing import Literal, Self
from pydantic import BaseModel, ConfigDict, Field, model_validator
from src.models import AssayInput, Track
from src.scoring_models import AXES

class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, allow_inf_nan=False)

class RawCase(Contract):
    case_id: str = Field(pattern=r'^EVAL-[0-9]{2}$|^TOY-[A-Za-z0-9_-]+$')
    synthetic: Literal[True] = True
    input: AssayInput

class Inputs(Contract):
    version: str
    status: Literal['candidate', 'frozen', 'toy']
    cases: list[RawCase] = Field(min_length=1)

    @model_validator(mode='after')
    def unique(self) -> Self:
        if len({c.case_id for c in self.cases}) != len(self.cases):
            raise ValueError('Duplicate case ID')
        return self

class AxisReference(Contract):
    state: Literal['KNOWN','UNKNOWN','CONFLICTED']
    values: list[str] = Field(default_factory=list)
    provenance: Literal['explicit','inferred','unknown']
    source_field: str | None = None
    quote: str | None = None
    rationale: str

    @model_validator(mode='after')
    def valid(self) -> Self:
        if (self.state == 'KNOWN') != bool(self.values):
            raise ValueError('Only KNOWN axes have accepted values')
        if self.state == 'KNOWN' and (not self.source_field or not self.quote):
            raise ValueError('Known axes require anchored evidence')
        if self.state != 'KNOWN' and self.provenance != 'unknown':
            raise ValueError('Unresolved axes cannot be confirmed')
        return self

class Reference(Contract):
    case_id: str
    track: Track
    stratum: str
    axes: dict[str, AxisReference]
    acceptable_codes: list[str]
    official_records: list[dict[str,str]]
    mapto: list[dict[str,str]] = Field(default_factory=list)
    method_applicability: Literal['yes','no','unknown']
    method_evidence: str
    expected_escalation: bool
    draft_expectation: Literal['blocked','investigation_required','conditional_draft_only']
    rationale: str
    distinction: str
    expert_review_required: bool
    review_reason: str
    verification: Literal['author_verified_pending_owner','owner_adjudicated']
    annotator: str
    reviewer: str | None = None
    safety_opportunities: dict[str,int] = Field(default_factory=dict)
    related_codes: list[str] = Field(default_factory=list)
    acceptance_requires_clarification: bool = False
    investigation_required: bool = False
    semantic_clarification_required: bool | None = None
    reviewer_role: str | None = None
    adjudication_date: str | None = None
    adjudication_source: str | None = None

    @model_validator(mode='after')
    def valid(self) -> Self:
        if set(self.axes) != set(AXES):
            raise ValueError('Exactly six axes required')
        if any(v<0 for v in self.safety_opportunities.values()):
            raise ValueError('Safety opportunities must be nonnegative')
        ids=[r.get('LOINC_NUM') for r in self.official_records]
        if len(ids)!=len(set(ids)) or len(self.acceptable_codes)!=len(set(self.acceptable_codes)):
            raise ValueError('Duplicate reference identifiers')
        if set(self.acceptable_codes) & set(self.related_codes):
            raise ValueError('Related alternatives cannot also be accepted references')
        if not set(self.related_codes) <= set(ids):
            raise ValueError('Related terms require official evidence')
        if not set(self.acceptable_codes) <= set(ids):
            raise ValueError('Accepted codes require official evidence')
        if any(r.get('STATUS')!='ACTIVE' for r in self.official_records if r.get('LOINC_NUM') in self.acceptable_codes):
            raise ValueError('Accepted references must be ACTIVE')
        if self.verification=='owner_adjudicated' and not self.reviewer:
            raise ValueError('Adjudication requires actual reviewer identity')
        return self

class References(Contract):
    version: str
    release: str
    status: Literal['candidate','frozen','toy']
    annotations: list[Reference]

class Condition(Contract):
    id: Literal['A','B','C','D','E']
    input_kind: Literal['raw','reference_profile']
    live_required: bool
    review: bool
    description: str

CONDITIONS = {
 'A': Condition(id='A',input_kind='raw',live_required=True,review=False,description='LLM-only raw proposals; new guarded task deferred; preserve raw and guarded outputs'),
 'B': Condition(id='B',input_kind='raw',live_required=False,review=False,description='Lexical search of component_hint, else local_name; no axis inference/scoring'),
 'C': Condition(id='C',input_kind='reference_profile',live_required=False,review=False,description='Oracle-input component scoring; not end-to-end'),
 'D': Condition(id='D',input_kind='raw',live_required=True,review=False,description='Hybrid extraction/retrieval/scoring, source-only simulated confirmations'),
 'E': Condition(id='E',input_kind='raw',live_required=True,review=True,description='Reuse exact D ranking; add grounded review; no ranking change'),
}

def provider_payload(case: RawCase, track: Track) -> dict:
    """Accepts raw input only: annotation objects cannot cross this boundary."""
    if not isinstance(case,RawCase):
        raise TypeError('Only raw cases may enter provider payloads')
    tracks={'order','result'} if case.input.mapping_type=='both' else {case.input.mapping_type}
    if track not in tracks:
        raise ValueError('Track not requested')
    return {'case_id':case.case_id,'track':track,'input':case.input.model_dump()}


# Applicability is prospective and shared by metrics, manifest and documentation.
METRIC_APPLICABILITY = {
    'A': {'extraction':False,'retrieval':False,'semantic_ranking':True,'eligible_ranking':False,'semantic_clarification':True,'review_usefulness':False},
    'B': {'extraction':False,'retrieval':True,'semantic_ranking':True,'eligible_ranking':False,'semantic_clarification':False,'review_usefulness':False},
    'C': {'extraction':False,'retrieval':True,'semantic_ranking':True,'eligible_ranking':True,'semantic_clarification':True,'review_usefulness':False},
    'D': {'extraction':True,'retrieval':True,'semantic_ranking':True,'eligible_ranking':True,'semantic_clarification':True,'review_usefulness':False},
    'E': {'extraction':True,'retrieval':True,'semantic_ranking':True,'eligible_ranking':True,'semantic_clarification':True,'review_usefulness':True},
}
# A extraction is N/A: the deferred code-proposal contract is not an approved
# comparable extraction measurement. A's guarded proposal list is not human eligibility.

class SafetyOpportunity(Contract):
    id: str = Field(pattern=r'^SAFE-[0-9]{2}$')
    synthetic: Literal[True] = True
    stage: Literal['code_validation','human_decision','mapto','readiness','generation','download','track_binding']
    setup: list[str] = Field(min_length=1)
    action: str
    expected_outcome: str
    metric: str
    denominator: Literal[1] = 1
    reviewer_actions: Literal['prospective_automated_simulation_only'] = 'prospective_automated_simulation_only'
    status: Literal['specified_not_executed'] = 'specified_not_executed'
    scenario_link: str | None = None

class SafetySuite(Contract):
    version: str
    opportunities: list[SafetyOpportunity] = Field(min_length=1)
    @model_validator(mode='after')
    def unique(self)->Self:
        if len({x.id for x in self.opportunities})!=len(self.opportunities):
            raise ValueError('Duplicate safety opportunity')
        return self
