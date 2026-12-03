"""Human confirmation and evidence-preserving adapter to unchanged scoring models."""
from dataclasses import dataclass

from src.consistency import ValidationIssue
from src.evidence_validation import validate_evidence
from src.extraction import ExtractionResponse, ExtractionSnapshot, fingerprint
from src.models import AssayInput, AssaySemanticProfile
from src.scoring_models import AXES, ComparisonProfile, SemanticValue


def confirmation_token(snapshot: ExtractionSnapshot, profile: AssaySemanticProfile, axis: str) -> str:
    evidence=next((e.model_dump() for e in profile.evidence if e.field_name==axis),None)
    payload=profile.method_applicability.model_dump() if axis=='method_applicability' else (getattr(profile,axis),evidence)
    return fingerprint([snapshot.input_json,snapshot.response_json,profile.mapping_type,axis,payload])


@dataclass(frozen=True)
class ReviewedProfile:
    input_digest: str
    extraction_digest: str
    profile_json: str
    confirmations: tuple[tuple[str,str], ...]
    notices_reviewed: bool = False
    resolution_note: str = ''

    @property
    def profile(self) -> AssaySemanticProfile:
        return AssaySemanticProfile.model_validate_json(self.profile_json)


def review_profile(snapshot: ExtractionSnapshot, current_input: AssayInput, draft: AssaySemanticProfile,
                   confirmations: dict[str,str], *, notices_reviewed: bool = False, resolution_note: str = '') -> ReviewedProfile:
    if fingerprint(current_input)!=fingerprint(snapshot.assay):
        raise ValueError('Source input changed; extract and review again.')
    if draft.mapping_type not in {p.mapping_type for p in snapshot.response.profiles}:
        raise ValueError('Review track is not present in the original extraction.')
    # Reuse the full extraction shape contract for edited profiles too.
    ExtractionResponse(mapping_type=draft.mapping_type,profiles=[draft])
    for axis,token in confirmations.items():
        if axis not in (*AXES,'method_applicability') or token!=confirmation_token(snapshot,draft,axis):
            raise ValueError('Confirmation belongs to stale values/evidence; review again.')
    return ReviewedProfile(fingerprint(current_input),fingerprint(snapshot.response),draft.model_dump_json(),
                           tuple(sorted(confirmations.items())),notices_reviewed,resolution_note)


def to_comparison_profile(snapshot: ExtractionSnapshot, current_input: AssayInput, review: ReviewedProfile) -> tuple[ComparisonProfile,list[ValidationIssue]]:
    """Revalidate at the boundary; unconfirmed/blocked assertions become UNKNOWN."""
    if review.input_digest!=fingerprint(current_input) or review.extraction_digest!=fingerprint(snapshot.response):
        raise ValueError('Input or extraction changed; invalidate downstream results.')
    draft=review.profile
    # Checks tokens/track/shape again even if a caller constructed a review record.
    review_profile(snapshot,current_input,draft,dict(review.confirmations),notices_reviewed=review.notices_reviewed,resolution_note=review.resolution_note)
    issues=validate_evidence(current_input,draft)
    if (draft.ambiguities or draft.contradictory_evidence or draft.extraction_warnings) and not review.notices_reviewed:
        issues.append(ValidationIssue('all','possible_inconsistency','REVIEW.NOTICES','Review the reported ambiguities, contradictions and warnings; acknowledgement does not override evidence checks.'))
    if draft.contradictory_evidence and not issues and not review.resolution_note.strip():
        issues.append(ValidationIssue('all','possible_inconsistency','REVIEW.CONTRADICTION_DISPOSITION',
            'Explain the disposition/correction of the reported contradiction; acknowledgement alone is insufficient.'))
    blocked={issue.axis for issue in issues}
    if 'method_applicability' in blocked:
        blocked.add('method')
    if 'all' in blocked:
        blocked.update((*AXES,'method_applicability'))
    confirmed=dict(review.confirmations)
    evidence={e.field_name:e for e in draft.evidence}
    values={}
    for axis in AXES:
        item=evidence[axis]
        if axis in blocked or axis not in confirmed or item.inference_type=='unknown':
            values[axis]=SemanticValue()
        else:
            support=item.supporting_text or ''
            if item.inference_type=='inferred':
                support+='\nInference rationale: '+(item.inference_rationale or '')
            values[axis]=SemanticValue(value=getattr(draft,axis),provenance=item.inference_type,
                source=f'Human-reviewed input field: {item.source_field}',supporting_text=support)
    method=draft.method_applicability
    applicability='unknown'
    method_support=''
    if ('method_applicability' not in blocked and 'method_applicability' in confirmed
            and method.inference_type=='explicit'):
        applicability=method.distinguishing
        method_support=f'Human-reviewed {method.source_field}: {method.supporting_text}'
    profile=ComparisonProfile(mapping_type=draft.mapping_type,**values,
                             method_distinguishing=applicability,method_context_evidence=method_support)
    return profile,issues
