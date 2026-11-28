"""Compare -> hard-conflict gate -> weighted ranking; no automatic assignment."""
from pathlib import Path

from src.hard_conflicts import confirmed_conflicts
from src.models import Candidate
from src.scoring_models import (AXES, CORE_AXES, ComparisonProfile,
                                ScoredCandidate, ScoringConfig, ScoringReport)
from src.search import SearchResult
from src.semantic_comparison import RULES_VERSION, compare_axis


def load_scoring_config(path: Path) -> ScoringConfig:
    return ScoringConfig.model_validate_json(path.read_text(encoding='utf-8'))


def _is_panel(profile: ComparisonProfile, candidate: Candidate) -> bool:
    return (profile.complex_panel or (candidate.class_name or '').startswith('PANEL')
            or 'panel' in candidate.component.casefold().split()
            or 'panel' in (profile.component.value or '').casefold().split()
            or any(getattr(candidate, axis) == '-' for axis in CORE_AXES))


def score_pool(profile: ComparisonProfile, retrieved: SearchResult, config: ScoringConfig) -> ScoringReport:
    if profile.mapping_type != retrieved.mapping_type:
        raise ValueError('Semantic profile and retrieved pool must use the same mapping track.')
    if len({c.loinc_num for c in retrieved.candidates}) != len(retrieved.candidates):
        raise ValueError('Retrieved pool contains duplicate identifiers.')
    missing = [axis for axis in CORE_AXES if getattr(profile, axis).provenance == 'unknown']
    if profile.method_distinguishing == 'unknown':
        missing.append('method applicability (clinically distinguishing or not)')
    if profile.method_distinguishing == 'yes' and profile.method.provenance == 'unknown':
        missing.append('clinically distinguishing method')
    scored = []
    for rank, candidate in enumerate(retrieved.candidates, start=1):
        if candidate.loinc_version != retrieved.loinc_version:
            raise ValueError('Candidate release must match the retrieval record.')
        comparisons = [compare_axis(profile, candidate, axis) for axis in AXES]
        conflicts = confirmed_conflicts(comparisons)
        reasons = list(candidate.rejection_reasons) + [f'{c.axis}: {c.reason}' for c in conflicts]
        if candidate.status != 'ACTIVE':
            reasons.append(f'Status {candidate.status}: expert review only, excluded from active shortlist.')
        for c in comparisons:
            if c.axis in CORE_AXES and (c.state not in {'MATCH', 'COMPATIBLE'} or c.local.provenance != 'explicit'):
                reasons.append(f'{c.axis}: core meaning requires explicit clarification or expert review ({c.state}, {c.local.provenance}).')
        method = comparisons[-1]
        method_not_required = (not (candidate.method or '').strip() and profile.method_distinguishing == 'no'
                                   and profile.method.value is None and profile.method.provenance == 'unknown')
        if method.state not in {'MATCH', 'COMPATIBLE'} and not method_not_required:
            reasons.append('Method compatibility or applicability is unresolved.')
        if method.local.provenance == 'inferred':
            reasons.append('Inferred method evidence requires explicit confirmation.')
        if _is_panel(profile, candidate):
            reasons.append('Panel/component-membership evidence is unavailable; expert review is required.')
        score = sum(config.weights[c.axis] * config.multipliers[c.state] for c in comparisons)
        compared = [c for c in comparisons if c.state != 'UNKNOWN']
        scored.append(ScoredCandidate(
            candidate=candidate.model_copy(deep=True), retrieval_rank=rank,
            lexical_score=candidate.lexical_score, comparisons=comparisons,
            weighted_score=round(score, 6), score_max=sum(config.weights.values()),
            compared_axes=len(compared), explicit_axes=sum(c.local.provenance == 'explicit' for c in compared),
            inferred_axes=sum(c.local.provenance == 'inferred' for c in compared),
            hard_conflicts=conflicts, eligible_for_shortlist=not reasons,
            review_reasons=list(dict.fromkeys(reasons)),
        ))
    def ordering(item: ScoredCandidate):
        return (-item.weighted_score, -item.compared_axes, item.retrieval_rank, item.candidate.loinc_num)
    active = sorted((s for s in scored if s.candidate.status == 'ACTIVE'), key=ordering)
    other = sorted((s for s in scored if s.candidate.status != 'ACTIVE'), key=ordering)
    eligible = [item for item in active if item.eligible_for_shortlist]
    limitations = ['Scores are experimental weighted points, not probabilities or clinical confidence.',
                   'A shortlist is for qualified human review; no code is recommended or assigned.',
                   'The current pool is bounded: scoring cannot recover a term retrieval omitted.']
    if retrieved.limited:
        limitations.append('Retrieval was capped; additional matching terms may have been omitted.')
    if not retrieved.candidates:
        limitations.append('No candidates were found by the current search; no terminology absence is inferred.')
    elif not eligible:
        limitations.append('No defensible match was found within the current pool and evidence; clarify or seek expert review.')
    if any('Panel/' in reason for s in scored for reason in s.review_reasons) or profile.complex_panel:
        limitations.append('Panel membership cannot be validated with the currently imported files.')
    return ScoringReport(profile=profile, config=config, rules_version=RULES_VERSION,
                         retrieval_query=retrieved.original_query, retrieval_strategy=retrieved.strategy,
                         loinc_version=retrieved.loinc_version, retrieval_limited=retrieved.limited,
                         ranked_active=active, other_status=other,
                         shortlist=eligible[:config.shortlist_limit],
                         rejected=[s for s in active + other if not s.eligible_for_shortlist],
                         missing_information=missing, limitations=limitations)
