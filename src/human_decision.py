"""Offline human dispositions and a session-local audit trail, independent of AI providers."""
from datetime import datetime, timezone
from enum import StrEnum
import json
from uuid import uuid4
from typing import Literal

from pydantic import Field, model_validator
from src.consistency import manual_consistency_issues
from src.extraction import fingerprint
from src.models import Track
from src.scoring import score_pool
from src.scoring_models import Contract, ScoringReport, ScoredCandidate
from src.search import SearchResult


class Outcome(StrEnum):
    PENDING_REVIEW = 'PENDING_REVIEW'
    ACCEPT_EXISTING_CANDIDATE = 'ACCEPT_EXISTING_CANDIDATE'
    REQUEST_CLARIFICATION = 'REQUEST_CLARIFICATION'
    INVESTIGATE_FURTHER = 'INVESTIGATE_FURTHER'
    CONSIDER_NEW_TERM = 'CONSIDER_NEW_TERM'


class ReviewSource(Contract):
    kind: Literal['manual', 'mock_assisted', 'live_ai_assisted', 'deterministic'] = 'manual'
    provider: str | None = None
    prompt_version: str | None = None
    contract_version: str | None = None
    findings_fingerprint: str | None = None


class DecisionInput(Contract):
    outcome: Outcome
    rationale: str = Field(default='', max_length=4000)
    candidate_code: str | None = None
    clarification_needs: list[str] = Field(default_factory=list, max_length=30)
    human_confirmed: bool = False

    @model_validator(mode='after')
    def meaningful(self):
        if self.outcome != Outcome.PENDING_REVIEW:
            words = self.rationale.split()
            if len(words) < 3 or sum(c.isalnum() for c in self.rationale) < 12:
                raise ValueError('Explain the decision with at least three words and twelve letters/digits.')
        if self.outcome == Outcome.ACCEPT_EXISTING_CANDIDATE:
            if not self.human_confirmed or not self.candidate_code:
                raise ValueError('Acceptance requires a selected candidate and explicit human confirmation.')
        elif self.candidate_code is not None or self.human_confirmed:
            raise ValueError('Candidate selection/acceptance confirmation apply only to acceptance.')
        if self.outcome == Outcome.REQUEST_CLARIFICATION and not any(x.strip() for x in self.clarification_needs):
            raise ValueError('Record the information needing clarification.')
        return self


class ProfileProvenance(Contract):
    kind: Literal['manual','reviewed_mock_extraction','reviewed_live_extraction'] = 'manual'
    provider: str = ''
    prompt_version: str = ''
    input_fingerprint: str = ''
    extraction_fingerprint: str = ''
    confirmation_references: dict[str,str] = Field(default_factory=dict)

    @model_validator(mode='after')
    def extraction_bindings(self):
        import re
        if set(self.confirmation_references)-{'component','property','time_aspect','system','scale','method','method_applicability'}:
            raise ValueError('Unexpected confirmation axis.')
        if self.kind!='manual' and (not self.provider or not self.prompt_version or
            not all(re.fullmatch(r'[a-f0-9]{64}',v) for v in [self.input_fingerprint,self.extraction_fingerprint,*self.confirmation_references.values()])):
            raise ValueError('Reviewed extraction provenance requires bound source fingerprints.')
        return self


class DecisionContext(Contract):
    scope: str
    track: Track
    context_fingerprint: str
    report_json: str
    source: ReviewSource
    related_evidence_fingerprint: str = ''
    related_evidence_json: str = ''
    profile_provenance: ProfileProvenance | None = None


class HumanDecision(Contract):
    decision_id: str
    reviewed_at_utc: str
    scope: str
    track: Track
    context_fingerprint: str
    loinc_version: str
    request: DecisionInput
    selected_candidate: ScoredCandidate | None = None
    source: ReviewSource
    unresolved_information: list[str]
    # Detached full evidence and policy snapshot for educational audit, never a raw prompt.
    report_json: str
    related_evidence_json: str = ''
    state: Literal['current', 'superseded', 'stale'] = 'current'
    state_changed_at_utc: str
    prior_decision_id: str | None = None
    superseded_by: str | None = None
    provisional: bool = True
    submission_ready: Literal[False] = False

    @model_validator(mode='after')
    def consistent_decision(self):
        accepting=self.request.outcome == Outcome.ACCEPT_EXISTING_CANDIDATE
        if accepting != (self.selected_candidate is not None) or self.provisional == accepting:
            raise ValueError('Only explicit acceptance may carry an accepted candidate.')
        if accepting and (self.selected_candidate.candidate.loinc_num != self.request.candidate_code
                          or self.selected_candidate.candidate.status != 'ACTIVE'
                          or self.selected_candidate.hard_conflicts
                          or not self.selected_candidate.eligible_for_shortlist):
            raise ValueError('Accepted candidate must agree with eligible review evidence.')
        return self


def checked_report(report: ScoringReport) -> ScoringReport:
    """Recompute eligibility and numbers rather than trust a mutable UI shortlist flag."""
    report = ScoringReport.model_validate_json(report.model_dump_json())
    items = sorted(report.ranked_active + report.other_status, key=lambda x: x.retrieval_rank)
    if [x.retrieval_rank for x in items] != list(range(1, len(items)+1)):
        raise ValueError('Invalid retrieval ranks.')
    if manual_consistency_issues(report.profile):
        raise ValueError('Contradictory evidence requires clarification.')
    pool = SearchResult(report.retrieval_query, report.retrieval_query, report.profile.mapping_type,
                        report.retrieval_strategy, report.loinc_version, 200, 200,
                        active=[x.candidate for x in items if x.candidate.status == 'ACTIVE'],
                        inactive=[x.candidate for x in items if x.candidate.status != 'ACTIVE'],
                        limited=report.retrieval_limited)
    fresh = score_pool(report.profile, pool, report.config)
    if fresh != report:
        raise ValueError('Review context disagrees with current deterministic scoring policy.')
    return fresh


def context_for(report: ScoringReport, *, origin='manual_assertion', source: ReviewSource | None = None,
                evidence_binding='', related_evidence_fingerprint='',related_evidence_json='',profile_provenance: ProfileProvenance | None=None) -> DecisionContext:
    fresh = checked_report(report)
    source = source or ReviewSource()
    scope = origin + ':' + fresh.profile.mapping_type
    digest = fingerprint([fresh.model_dump(mode='json'), origin, source.model_dump(), evidence_binding])
    if related_evidence_json and fingerprint(json.loads(related_evidence_json))!=related_evidence_fingerprint:
        raise ValueError('Related evidence snapshot differs from its fingerprint.')
    if profile_provenance:digest=fingerprint([digest,profile_provenance.model_dump()])
    if related_evidence_fingerprint:digest=fingerprint([digest,related_evidence_fingerprint])
    return DecisionContext(scope=scope, track=fresh.profile.mapping_type, context_fingerprint=digest,
                           report_json=fresh.model_dump_json(), source=source, related_evidence_fingerprint=related_evidence_fingerprint,related_evidence_json=related_evidence_json,profile_provenance=profile_provenance)


def validated_source(report, result, *, origin, revision_token) -> ReviewSource:
    """Only validated, currently displayed advisory output can label a decision AI-assisted."""
    from src.candidate_review import build_review_context, CandidateReviewResponse, validate_review
    snapshot = build_review_context(report, profile_origin=origin, revision_token=revision_token)
    if hasattr(result, 'selection_json'):
        from src.claim_catalog import build_catalog, CatalogSelection, expand_selection
        catalog = build_catalog(snapshot)
        selection = CatalogSelection.model_validate_json(result.selection_json)
        expand_selection(catalog, selection)
        # Option IDs encode revision; resolve to facts so an identical rerun stays identical.
        data = selection.model_dump(mode='json')
        data.pop('context_id')
        def stable(value):
            if isinstance(value, dict):return {k:stable(v) for k,v in value.items()}
            if isinstance(value, list):return [stable(v) for v in value]
            if isinstance(value, str) and value in catalog.options:
                option=catalog.options[value]
                return {k:v for k,v in option.items() if k != 'legacy'}
            return value
        data = stable(data)
        version = 'claim_catalog_v2';prompt = 'candidate_review_v2'
    else:
        response = CandidateReviewResponse.model_validate_json(result.response_json)
        validate_review(snapshot.context, response)
        data = response.model_dump(mode='json');data.pop('context_id')
        # Reference suffixes retain candidate/axis facts; omit only ephemeral digest.
        def stable(value):
            if isinstance(value, dict):return {k:stable(v) for k,v in value.items()}
            if isinstance(value, list):return [stable(v) for v in value]
            if isinstance(value, str) and value in snapshot.context.references:return snapshot.context.references[value].model_dump(mode='json')
            return value
        data=stable(data);version='evidence_references_v1';prompt=result.prompt_version
    kind = 'live_ai_assisted' if result.mode == 'live' else 'mock_assisted' if result.mode == 'mock' else 'deterministic'
    return ReviewSource(kind=kind, provider=result.provider_name, prompt_version=prompt,
                        contract_version=version, findings_fingerprint=fingerprint(data))


class DecisionHistory:
    """Lives in a single Streamlit session. No files, identity claims or API access."""
    def __init__(self):
        self.records: list[HumanDecision] = []
        self.contexts: dict[str, DecisionContext] = {}
        self.seen: set[str] = set()

    def begin_render(self):
        self.seen.clear()

    def _stale(self, scope):
        now = datetime.now(timezone.utc).isoformat()
        self.records = [r.model_copy(update={'state':'stale','state_changed_at_utc':now})
                        if r.scope == scope and r.state == 'current' else r for r in self.records]
        self.contexts.pop(scope, None)

    def observe(self, context: DecisionContext):
        old = self.contexts.get(context.scope)
        if old is not None and old != context:self._stale(context.scope)
        self.contexts[context.scope] = context
        self.seen.add(context.scope)

    def end_render(self):
        # Includes reset, invalid evidence, unavailable DB and removed tracks/workflows.
        for scope in list(self.contexts):
            if scope not in self.seen:self._stale(scope)

    def current(self, context: DecisionContext) -> HumanDecision | None:
        if self.contexts.get(context.scope) != context:return None
        return next((r for r in reversed(self.records) if r.scope == context.scope
                     and r.state == 'current' and r.context_fingerprint == context.context_fingerprint), None)

    def record(self, context: DecisionContext, request: DecisionInput) -> HumanDecision:
        request = DecisionInput.model_validate_json(request.model_dump_json())
        report = checked_report(ScoringReport.model_validate_json(context.report_json))
        if context.track != report.profile.mapping_type or context != self.contexts.get(context.scope):
            raise ValueError('Context is stale; review current evidence again.')
        selected = None
        if request.outcome == Outcome.ACCEPT_EXISTING_CANDIDATE:
            selected = next((x for x in report.shortlist if x.candidate.loinc_num == request.candidate_code), None)
            if selected is None or selected.candidate.status != 'ACTIVE' or selected.hard_conflicts or not selected.eligible_for_shortlist:
                raise ValueError('Only a currently eligible ACTIVE shortlist candidate can be accepted.')
        old = self.current(context)
        if old and old.request == request:return old
        previous = next((r for r in reversed(self.records) if r.scope == context.scope), None)
        now = datetime.now(timezone.utc).isoformat();identifier=str(uuid4())
        if old:
            self.records=[r.model_copy(update={'state':'superseded','superseded_by':identifier,'state_changed_at_utc':now})
                          if r.decision_id == old.decision_id else r for r in self.records]
        decision=HumanDecision(decision_id=identifier, reviewed_at_utc=now, state_changed_at_utc=now,
            scope=context.scope, track=context.track, context_fingerprint=context.context_fingerprint,
            loinc_version=report.loinc_version, request=request, selected_candidate=selected,
            source=context.source, unresolved_information=report.missing_information + request.clarification_needs,
            report_json=context.report_json,related_evidence_json=context.related_evidence_json, prior_decision_id=previous.decision_id if previous else None,
            provisional=request.outcome != Outcome.ACCEPT_EXISTING_CANDIDATE)
        self.records.append(decision)
        return decision

    def accepted_for_downstream(self, context: DecisionContext) -> HumanDecision:
        current=self.current(context)
        if not current or current.provisional or not current.request.human_confirmed:
            raise ValueError('No current explicit human acceptance for this context.')
        report=checked_report(ScoringReport.model_validate_json(context.report_json))
        if not any(x == current.selected_candidate and x.candidate.loinc_num == current.request.candidate_code for x in report.shortlist):
            raise ValueError('Accepted candidate no longer agrees with eligible evidence.')
        return current


class NewTermReadiness(Contract):
    """Context-only compatibility result; full gate inputs are required for assessment."""
    track: Track
    context_fingerprint: str
    assessed: Literal[False] = False
    submission_ready: Literal[False] = False
    pending_checks: tuple[str, ...] = ('Official MapTo relationship review',
        'Independent target re-evaluation against confirmed profile',
        'Bounded-search limitations and missing information review',
        'Explicit new-term readiness and submission review')


def new_term_readiness(context: DecisionContext, *, history=None,review=None,facts=None,template=None,confirmation=None):
    """Legacy context-only calls remain unassessed; complete calls use the Phase 3B gate."""
    if history is None and facts is None and confirmation is None:
        return NewTermReadiness(track=context.track,context_fingerprint=context.context_fingerprint)
    if history is None or facts is None or confirmation is None:
        raise ValueError('Readiness requires the current decision history, facts and human confirmation.')
    from src.draft_readiness import assess_readiness
    return assess_readiness(context,history,review,facts,template,confirmation)
