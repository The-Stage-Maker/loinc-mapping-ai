"""Synthetic-only human workflow examples; no clinical approval or network requests."""
import pytest
from pydantic import ValidationError
from test_candidate_review import report,profile,candidate
from src.human_decision import (Outcome,DecisionInput,DecisionHistory,context_for,validated_source,checked_report)


def acceptance(**changes):
    return DecisionInput(**({'outcome':Outcome.ACCEPT_EXISTING_CANDIDATE,'candidate_code':'SYNTHETIC-A',
        'rationale':'Synthetic protocol evidence agrees across the supported axes.', 'human_confirmed':True}|changes))


def active(r=None,**kwargs):
    s=DecisionHistory();c=context_for(r or report(),**kwargs);s.observe(c);return s,c


def test_manual_acceptance_is_deliberate_not_numerical_assignment():
    s,c=active();assert s.current(c) is None and not s.records
    d=s.record(c,acceptance());assert not d.provisional and not d.submission_ready
    assert d.source.kind=='manual' and d.selected_candidate.weighted_score==92
    assert d.selected_candidate.compared_axes==5 and s.accepted_for_downstream(c)==d
    assert d.reviewed_at_utc.endswith('+00:00') and d.request.human_confirmed
    assert 'identity' not in type(d).model_fields


@pytest.mark.parametrize('changes',[{'human_confirmed':False},{'candidate_code':None},
    {'rationale':''},{'rationale':'ok'},{'rationale':'... ... ...'}])
def test_acceptance_requirements(changes):
    with pytest.raises(ValueError):acceptance(**changes)


@pytest.mark.parametrize('code',['NOT-IN-POOL','SYNTHETIC-X'])
def test_unlisted_or_hard_conflict_rejected(code):
    s,c=active()
    with pytest.raises(ValueError):s.record(c,acceptance(candidate_code=code))
    assert not s.records


@pytest.mark.parametrize('status',['DISCOURAGED','DEPRECATED','TRIAL'])
def test_nonactive_rejected_even_high_points(status):
    r=report(items=[candidate(status=status)]);s,c=active(r)
    with pytest.raises(ValueError):s.record(c,acceptance())


def test_tampered_eligibility_and_scores_rejected_independently():
    r=report();x=r.rejected[0].model_copy(update={'eligible_for_shortlist':True,'hard_conflicts':[],'review_reasons':[]})
    for altered in [r.model_copy(update={'shortlist':[x]}),r.model_copy(update={'shortlist':[r.shortlist[0].model_copy(update={'weighted_score':100})]})]:
        with pytest.raises(ValueError):context_for(altered)


@pytest.mark.parametrize('outcome',[Outcome.PENDING_REVIEW,Outcome.REQUEST_CLARIFICATION,Outcome.INVESTIGATE_FURTHER,Outcome.CONSIDER_NEW_TERM])
def test_empty_pool_dispositions_never_enable_submission(outcome):
    s,c=active(report(items=[]))
    request=DecisionInput(outcome=outcome,rationale='Investigate the synthetic collection protocol.',clarification_needs=['Confirm collection timing.'])
    d=s.record(c,request);assert d.provisional and not d.submission_ready and d.selected_candidate is None
    with pytest.raises(ValueError):s.accepted_for_downstream(c)


def test_clarification_requires_specific_need():
    with pytest.raises(ValueError):DecisionInput(outcome=Outcome.REQUEST_CLARIFICATION,rationale='Clarify the synthetic assay.')


def test_duplicate_and_revision_history():
    s,c=active();first=s.record(c,acceptance());assert s.record(c,acceptance())==first and len(s.records)==1
    second=s.record(c,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='Obtain additional synthetic protocol evidence.'))
    assert second.prior_decision_id==first.decision_id and s.records[0].state=='superseded'
    assert s.records[0].superseded_by==second.decision_id and s.current(c)==second


def test_ordinary_rerun_and_session_restart():
    s,c=active();d=s.record(c,acceptance());s.begin_render();s.observe(context_for(report()));s.end_render()
    assert s.current(c)==d and len(s.records)==1
    assert not DecisionHistory().records  # intentionally no disk persistence


@pytest.mark.parametrize('change',['profile','evidence','query','pool','config','release','origin','binding','review'])
def test_material_context_changes_stale_old_decisions(change):
    from src.human_decision import ReviewSource
    s,c=active();d=s.record(c,acceptance());r=report();kwargs={}
    if change=='profile':r=report(profile(system='Ser'))
    elif change=='evidence':r=report(profile().model_copy(update={'method_context_evidence':'Changed synthetic protocol evidence'}))
    elif change=='query':r=r.model_copy(update={'retrieval_query':'changed synthetic query'})
    elif change=='pool':r=report(items=[candidate()])
    elif change=='config':
        from src.scoring import score_pool
        from src.search import SearchResult
        conf=r.config.model_copy(update={'version':'synthetic-v2'})
        r=score_pool(r.profile,SearchResult('synthetic query','synthetic query','result','SYNTHETIC','9.99',50,10,active=[candidate(),candidate('SYNTHETIC-X',property='SCnc')]),conf)
    elif change=='release':r=report(items=[candidate(loinc_version='9.99')]).model_copy(update={'loinc_version':'CHANGED'})
    elif change=='origin':kwargs['origin']='extraction_review'
    elif change=='binding':kwargs['evidence_binding']='changed-input-confirmation'
    elif change=='review':kwargs['source']=ReviewSource(kind='mock_assisted',provider='synthetic Mock')
    s.begin_render()
    if change=='release':
        with pytest.raises(ValueError):context_for(r)
    else:s.observe(context_for(r,**kwargs))
    s.end_render();assert s.records[0].state=='stale' and s.current(c) is None
    with pytest.raises(ValueError):s.accepted_for_downstream(c)
    with pytest.raises(ValueError):s.record(c,acceptance())


def test_order_result_independence_and_removed_track():
    s,c=active();result=s.record(c,acceptance());order=context_for(report(profile('order')));s.observe(order)
    order_d=s.record(order,acceptance());s.begin_render();s.observe(c);s.end_render()
    assert s.current(c)==result and s.current(order) is None
    assert next(r for r in s.records if r.decision_id==order_d.decision_id).state=='stale'


def test_return_to_old_context_does_not_resurrect_acceptance():
    s,c=active();first=s.record(c,acceptance());s.begin_render();s.end_render();s.observe(c)
    assert s.current(c) is None
    second=s.record(c,acceptance());assert second.decision_id!=first.decision_id and second.prior_decision_id==first.decision_id


def test_mock_source_is_validated_and_stable_across_revision_changes():
    from src.candidate_review import build_review_context
    from src.claim_catalog import build_catalog,run_catalog_review
    from src.llm.catalog_review_provider import MockCatalogReviewProvider
    sources=[]
    for revision in ['one','two']:
        r=report();snapshot=build_catalog(build_review_context(r,revision_token=revision))
        result=run_catalog_review(snapshot,MockCatalogReviewProvider())
        sources.append(validated_source(r,result,origin='manual_assertion',revision_token=revision))
    assert sources[0]==sources[1] and sources[0].kind=='mock_assisted'
    s,c=active(source=sources[0]);assert s.record(c,acceptance()).source==sources[0]


def test_failed_advisory_does_not_prevent_manual_acceptance():
    # Failed review controllers return None, never substitute Mock.
    s,c=active(source=None);assert s.record(c,acceptance()).source.kind=='manual'


def test_phase3b_readiness_is_unavailable_not_inferred_from_empty_pool():
    from src.human_decision import new_term_readiness
    s,c=active(report(items=[]));s.record(c,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='Investigate the bounded synthetic candidate pool.'))
    readiness=new_term_readiness(c)
    assert not readiness.assessed and not readiness.submission_ready and len(readiness.pending_checks)==4


def test_downstream_rechecks_detached_candidate_integrity():
    s,c=active();d=s.record(c,acceptance());d.selected_candidate.candidate.status='DISCOURAGED'
    with pytest.raises(ValueError):s.accepted_for_downstream(c)


def test_legacy_and_simulated_live_provenance_and_wrong_track_rejection():
    from dataclasses import replace
    from src.candidate_review import build_review_context,run_review
    from src.llm.mock_candidate_review import MockCandidateReviewProvider
    r=report();result=run_review(build_review_context(r),MockCandidateReviewProvider())
    mock=validated_source(r,result,origin='manual_assertion',revision_token='')
    assert mock.kind=='mock_assisted' and mock.contract_version=='evidence_references_v1'
    # Automated simulated metadata only; no actual API or owner/clinical approval.
    live=validated_source(r,replace(result,mode='live'),origin='manual_assertion',revision_token='')
    assert live.kind=='live_ai_assisted'
    with pytest.raises(ValueError):validated_source(report(profile('order')),result,origin='manual_assertion',revision_token='')
