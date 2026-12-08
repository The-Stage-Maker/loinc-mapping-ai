"""Published mapping is a review subject, never a reference label or axis source."""
from dataclasses import dataclass

from src.config import Settings
from src.models import Candidate, Track
from src.scoring_models import ComparisonProfile, ScoringReport
from src.scoring import score_pool, load_scoring_config
from src.search import search_candidates
from .contracts import PublishedMapping, SourceDocument, SourceError
from .adapter import digest


@dataclass(frozen=True)
class ExistingReview:
    published: PublishedMapping
    official: Candidate | None
    findings: tuple[str, ...]
    comparison: ScoringReport
    evidence_binding: str
    retained_mapping_is_valid_outcome: bool = True
    requires_human_review: bool = True
    assigned_code: None = None
    replacement_code: None = None


def investigate(settings: Settings, document: SourceDocument, mapping_index: int, *,
                component: str | None, track: Track,
                reviewed_profile: ComparisonProfile, independent_evidence_binding: str) -> ExistingReview:
    """Exact local lookup and existing policies only; does not discover alternatives.

    reviewed_profile must come from the existing evidence/human-review pipeline;
    this API cannot establish that a caller's assertion is independently true.
    Alternatives use a separate text query based on independent reviewed evidence.
    Findings can coexist (e.g. non-ACTIVE plus semantic conflict).
    """
    if (type(mapping_index) is not int or not 0 <= mapping_index < len(document.mappings)
            or track not in ('order', 'result') or reviewed_profile.mapping_type != track
            or not independent_evidence_binding.strip()):
        raise SourceError('Current independent reviewed evidence and one track are required.')
    published = document.mappings[mapping_index]
    if published.component != component:
        raise SourceError('Existing mapping must belong to the selected component.')
    # An unassociated code on a multi-component page cannot be attached by guess.
    if published.component is None and any(b.component for b in document.blocks):
        raise SourceError('Published mapping component association is unresolved.')
    pool = search_candidates(settings, published.code, track, mode='code')
    report = score_pool(reviewed_profile, pool, load_scoring_config(settings.scoring_config_path))
    records = report.ranked_active + report.other_status
    findings = []
    if not records:
        official = None
        findings.append('NOT_IN_LOCAL_RELEASE')
    else:
        scored = records[0]
        official = scored.candidate
        if official.status != 'ACTIVE':
            findings.append('NON_ACTIVE')
        if scored.hard_conflicts:
            findings.append('CONFIRMED_SEMANTIC_CONFLICT')
        elif scored.eligible_for_shortlist:
            findings.append('AGREEMENT_FOR_HUMAN_REVIEW')
        else:
            findings.append('INSUFFICIENT_EVIDENCE_OR_UNRESOLVED_COMPATIBILITY')
    binding = digest([document.content_sha256, published.__dict__, track,
                      reviewed_profile.model_dump(mode='json'), independent_evidence_binding])
    return ExistingReview(published, official, tuple(findings), report, binding)
