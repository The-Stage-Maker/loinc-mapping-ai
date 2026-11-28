"""Auditable comparison contracts separate from retrieval and future LLM output."""
from math import isfinite
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.models import Axis, Candidate, Track

AXES: tuple[Axis, ...] = ('component', 'property', 'time_aspect', 'system', 'scale', 'method')
CORE_AXES = AXES[:-1]
State = Literal['MATCH', 'COMPATIBLE', 'CONFLICT', 'UNKNOWN']
Provenance = Literal['explicit', 'inferred', 'unknown']


class Contract(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)


class SemanticValue(Contract):
    value: str | None = None
    provenance: Provenance = 'unknown'
    source: str = ''
    supporting_text: str = ''

    @model_validator(mode='after')
    def consistent_evidence(self) -> Self:
        if self.provenance == 'unknown':
            if self.value is not None:
                raise ValueError('Unknown evidence must have a null value.')
        elif not self.value or not self.value.strip() or not self.source.strip() or not self.supporting_text.strip():
            raise ValueError('Explicit/inferred values require a value, source, and supporting text.')
        return self


class ComparisonProfile(Contract):
    mapping_type: Track
    component: SemanticValue = Field(default_factory=SemanticValue)
    property: SemanticValue = Field(default_factory=SemanticValue)
    time_aspect: SemanticValue = Field(default_factory=SemanticValue)
    system: SemanticValue = Field(default_factory=SemanticValue)
    scale: SemanticValue = Field(default_factory=SemanticValue)
    method: SemanticValue = Field(default_factory=SemanticValue)
    # yes/no are explicit reviewer attestations with supporting evidence.
    method_distinguishing: Literal['yes', 'no', 'unknown'] = 'unknown'
    method_context_evidence: str = ''
    complex_panel: bool = False

    @model_validator(mode='after')
    def require_method_context(self) -> Self:
        if self.method_distinguishing != 'unknown' and not self.method_context_evidence.strip():
            raise ValueError('A method applicability decision requires explicit supporting evidence.')
        return self


class ScoringConfig(Contract):
    version: str
    weights: dict[Axis, float]
    multipliers: dict[State, float]
    shortlist_limit: int = Field(default=5, ge=3, le=5)

    @model_validator(mode='after')
    def valid_formula(self) -> Self:
        if set(self.weights) != set(AXES) or not all(isfinite(v) and v >= 0 for v in self.weights.values()) or not isfinite(sum(self.weights.values())) or sum(self.weights.values()) <= 0:
            raise ValueError('Provide all six finite nonnegative weights with a positive total.')
        if set(self.multipliers) != {'MATCH', 'COMPATIBLE', 'CONFLICT', 'UNKNOWN'} or not all(isfinite(v) and 0 <= v <= 1 for v in self.multipliers.values()):
            raise ValueError('Provide finite multipliers in [0, 1] for all four states.')
        if self.multipliers['MATCH'] != 1 or self.multipliers['CONFLICT'] != 0 or self.multipliers['UNKNOWN'] != 0:
            raise ValueError('MATCH must be 1; CONFLICT and UNKNOWN must remain 0.')
        return self


class SemanticAxisComparison(Contract):
    axis: Axis
    local: SemanticValue
    candidate_value: str | None
    state: State
    explanation: str
    rule_id: str
    rule_sources: list[str]
    rule_basis: str
    candidate_source: str
    context_evidence: str = ''


class HardConflict(Contract):
    axis: Axis
    rule_id: str
    reason: str


class ScoredCandidate(Contract):
    candidate: Candidate
    retrieval_rank: int
    lexical_score: float | None
    comparisons: list[SemanticAxisComparison]
    weighted_score: float
    score_max: float
    compared_axes: int
    explicit_axes: int
    inferred_axes: int
    hard_conflicts: list[HardConflict]
    eligible_for_shortlist: bool
    review_reasons: list[str]


class ScoringReport(Contract):
    profile: ComparisonProfile
    config: ScoringConfig
    rules_version: str
    retrieval_query: str
    retrieval_strategy: str
    loinc_version: str
    retrieval_limited: bool
    ranked_active: list[ScoredCandidate]
    other_status: list[ScoredCandidate]
    shortlist: list[ScoredCandidate]
    rejected: list[ScoredCandidate]
    missing_information: list[str]
    limitations: list[str]
    requires_human_review: Literal[True] = True
    recommended_loinc: None = None
