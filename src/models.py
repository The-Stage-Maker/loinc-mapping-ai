"""Validated contracts; these models do not perform mapping or call an LLM."""
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Axis = Literal['component', 'property', 'time_aspect', 'system', 'scale', 'method']
Track = Literal['order', 'result']
Outcome = Literal['DEFENSIBLE_CANDIDATE', 'REVIEW_REQUIRED',
                  'INSUFFICIENT_INFORMATION', 'NO_DEFENSIBLE_MATCH']


class ProjectModel(BaseModel):
    model_config = ConfigDict(extra='forbid', validate_assignment=True)


class AssayInput(ProjectModel):
    local_name: str
    mapping_type: Literal['order', 'result', 'both']
    description: str
    component_hint: str | None = None
    specimen: str | None = None
    units: str | None = None
    result_format: str | None = None
    collection_timing: str | None = None
    method: str | None = None
    instrument: str | None = None
    reagent_kit: str | None = None
    typical_answers: list[str] = Field(default_factory=list)
    supporting_notes: str | None = None

    @model_validator(mode='after')
    def required_input(self) -> Self:
        if not self.local_name.strip() or not self.description.strip():
            raise ValueError('Test name and description must not be blank.')
        return self


class EvidenceItem(ProjectModel):
    field_name: Axis
    extracted_value: str | None = None
    source_field: str | None = None
    supporting_text: str | None = None
    inference_type: Literal['explicit', 'inferred', 'unknown']

    inference_rationale: str | None = None

    @model_validator(mode='after')
    def validate_evidence(self) -> Self:
        if self.inference_type == 'unknown':
            if self.extracted_value is not None:
                raise ValueError('Unknown evidence must not assert a value.')
        elif not all([self.extracted_value, self.source_field, self.supporting_text]):
            raise ValueError('Known evidence requires value, source field, and supporting text.')
        return self


class MethodApplicability(ProjectModel):
    distinguishing: Literal['yes', 'no', 'unknown'] = 'unknown'
    inference_type: Literal['explicit', 'inferred', 'unknown'] = 'unknown'
    source_field: str | None = None
    supporting_text: str | None = None
    inference_rationale: str | None = None


class AssaySemanticProfile(ProjectModel):
    mapping_type: Track
    component: str | None = None
    property: str | None = None
    time_aspect: str | None = None
    system: str | None = None
    scale: str | None = None
    method: str | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    missing_information: list[Text] = Field(default_factory=list)
    ambiguities: list[Text] = Field(default_factory=list)
    extraction_warnings: list[Text] = Field(default_factory=list)

    contradictory_evidence: list[str] = Field(default_factory=list)
    clarification_questions: list[str] = Field(default_factory=list)
    method_applicability: MethodApplicability = Field(default_factory=MethodApplicability)


class SemanticProfiles(ProjectModel):
    """One profile per requested track, never a merged order/result profile."""
    mapping_type: Literal['order', 'result', 'both']
    profiles: list[AssaySemanticProfile] = Field(min_length=1, max_length=2)

    @model_validator(mode='after')
    def validate_tracks(self) -> Self:
        actual = [profile.mapping_type for profile in self.profiles]
        expected = {'order', 'result'} if self.mapping_type == 'both' else {self.mapping_type}
        if set(actual) != expected or len(actual) != len(expected):
            raise ValueError('Provide exactly one profile for each requested mapping track.')
        return self


class AxisComparison(ProjectModel):
    axis_name: Axis
    local_value: Text | None = None
    candidate_value: Text | None = None
    result: Literal['match', 'compatible', 'conflict', 'unknown']
    explanation: Text


class Candidate(ProjectModel):
    """Internal names; the importer retains official source columns.

    Shape validation is not proof of official membership. Retrieval must resolve
    every candidate against the imported, versioned official dataset.
    """
    loinc_num: str
    long_common_name: str
    display_name: str | None = None
    component: str
    property: str
    time_aspect: str
    system: str
    scale: str
    method: str | None = None
    status: str
    order_obs: str | None = None
    class_name: str | None = None
    short_name: str | None = None
    related_names: str | None = None
    example_units: str | None = None
    version_first_released: str | None = None
    version_last_changed: str | None = None
    external_copyright_notice: str | None = None
    loinc_version: str
    lexical_score: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    semantic_score: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    axis_results: list[AxisComparison] = Field(default_factory=list)
    rejection_reasons: list[Text] = Field(default_factory=list)


class CandidateReview(ProjectModel):
    outcome: Outcome
    recommended_loinc: Text | None = None
    reviewer_summary: Text
    candidates: list[Candidate] = Field(default_factory=list)
    unresolved_questions: list[Text] = Field(default_factory=list)
    requires_human_review: Literal[True] = True
    submission_may_be_needed: bool = False

    @model_validator(mode='after')
    def validate_recommendation(self) -> Self:
        if self.recommended_loinc is not None:
            if self.outcome != 'DEFENSIBLE_CANDIDATE':
                raise ValueError('Only a defensible-candidate outcome can recommend a code.')
            selected = next((c for c in self.candidates
                             if c.loinc_num == self.recommended_loinc), None)
            if selected is None:
                raise ValueError('Recommended code must be in the candidate list.')
            if selected.rejection_reasons or any(
                axis.result == 'conflict' for axis in selected.axis_results
            ):
                raise ValueError('A conflicting or rejected candidate cannot be recommended.')
        elif self.outcome == 'DEFENSIBLE_CANDIDATE':
            raise ValueError('A defensible candidate requires a recommendation.')
        return self
