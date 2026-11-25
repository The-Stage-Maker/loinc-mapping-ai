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
    local_name: Text
    mapping_type: Literal['order', 'result', 'both']
    description: Text
    component_hint: Text | None = None
    specimen: Text | None = None
    units: Text | None = None
    result_format: Text | None = None
    collection_timing: Text | None = None
    method: Text | None = None
    instrument: Text | None = None
    reagent_kit: Text | None = None
    typical_answers: list[Text] = Field(default_factory=list)
    supporting_notes: Text | None = None


class EvidenceItem(ProjectModel):
    field_name: Axis
    extracted_value: Text | None = None
    source_field: Text | None = None
    supporting_text: Text | None = None
    inference_type: Literal['explicit', 'inferred', 'unknown']

    @model_validator(mode='after')
    def validate_evidence(self) -> Self:
        if self.inference_type == 'unknown':
            if self.extracted_value is not None:
                raise ValueError('Unknown evidence must not assert a value.')
        elif not all([self.extracted_value, self.source_field, self.supporting_text]):
            raise ValueError('Known evidence requires value, source field, and supporting text.')
        return self


class AssaySemanticProfile(ProjectModel):
    mapping_type: Track
    component: Text | None = None
    property: Text | None = None
    time_aspect: Text | None = None
    system: Text | None = None
    scale: Text | None = None
    method: Text | None = None
    evidence: list[EvidenceItem] = Field(default_factory=list)
    missing_information: list[Text] = Field(default_factory=list)
    ambiguities: list[Text] = Field(default_factory=list)
    extraction_warnings: list[Text] = Field(default_factory=list)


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
    """Internal names; the future importer must retain official source columns.

    Shape validation is not proof of official membership. Phase 1 must resolve
    every candidate against the imported, versioned official dataset.
    """
    loinc_num: Text
    long_common_name: Text
    display_name: Text | None = None
    component: Text
    property: Text
    time_aspect: Text
    system: Text
    scale: Text
    method: Text | None = None
    status: Text
    order_obs: Text | None = None
    class_name: Text | None = None
    short_name: Text | None = None
    related_names: Text | None = None
    example_units: Text | None = None
    version_first_released: Text | None = None
    version_last_changed: Text | None = None
    external_copyright_notice: Text | None = None
    loinc_version: Text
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
