"""Synthetic, intercepted final integration; no real authority, network or owner action."""
import json,socket
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from test_final_live import setup
from test_capstone_live import prepared as old_prepared
from test_openai_provider import api_response
from test_scope_priority import new_both_data
from test_terminology_scope import BothProvider
from src.capstone_rag import service as svc,live,catalog,presentation,ui
from src.capstone.demo import data,DemoProvider,response
from src.config import load_settings
from src.claim_catalog import _all_selection,CatalogSelection,CandidateSelection,expand_selection
from src.extraction import fingerprint
from src.human_decision import DecisionHistory,Outcome
from evaluation.live.authorization import readonly_rows

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No external request authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC INTERCEPTED KEY')

@pytest.fixture
def prepared(setup):
    old,_,_,_,fake=old_prepared(setup)
    rt=live.Runtime(old.root,old.base,fake.factory)
    d=data();d.update(workflow='Review an Existing Mapping',code='2345-7')
    case=svc.prepare(d);p,s=live.plan(case,rt.base)
    return rt,case,p,s,fake


def approve(rt,p,task='extraction'):
    # TEST-ONLY TEMP permission, never actual owner or clinical approval.
    path=rt.permission_path(task);path.parent.mkdir(parents=True,exist_ok=True)
    rows=readonly_rows(rt.base.ledger_path)
    permission=live.Permission(version=svc.VERSION,task=task,status='OWNER_APPROVED_ONE_REQUEST',plan_binding=fingerprint(p),baseline_30_sha256=fingerprint(rows[:30]),owner_record='SYNTHETIC AUTOMATED TEST ONLY; no actual owner authorization',expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),allowance=1,parent_request_key=p.get('parent_request_key'),parent_response_binding=p.get('parent_response_binding'))
    path.write_text(permission.model_dump_json());return path


def extracted(prepared):
    rt,c,p,s,fake=prepared;approve(rt,p)
    a=svc.analyze(c,load_settings(),rt.provider(c,consent=True))
    assert len(fake.calls)==1 and a.reviews[0].status=='pending'
    return rt,c,a,fake


def test_extraction_prepares_honest_ranked_catalog_and_separate_review(prepared):
    rt,c,a,fake=extracted(prepared);state=a.reviews[0];context=state.context
    assert context.version==catalog.VERSION and context.catalog.legacy.profile_origin==catalog.ORIGIN
    assert context.catalog.wire['profile_origin']==catalog.ORIGIN
    assert context.ranked_codes==('2345-7',) and 'NOT human confirmed' in context.catalog.legacy.profile.component.source
    original=a.tracks[0][0].model_dump_json()
    p,s=live.review_plan(c,a,load_settings(),0,rt.base);assert s.max_requests==32 and p['reservation_usd']==.06975
    approve(rt,p,'review');fake.response=api_response(_all_selection(context.catalog))
    b=svc.continue_review(c,a,load_settings(),rt,consent=True)
    assert b.reviews[0].status=='complete' and len(fake.calls)==2 and len(readonly_rows(rt.base.ledger_path))==32
    assert b.tracks[0][0].model_dump_json()==original and presentation.findings(b.reviews[0],'2345-7')
    assert not DecisionHistory().records
    again=svc.continue_review(c,b,load_settings(),rt,consent=True);assert again==b and len(fake.calls)==2
    # Even an old session copy cannot repeat paid calls across reruns/restarts.
    assert svc.continue_review(c,a,load_settings(),rt,consent=True).reviews[0].status=='pending' and len(fake.calls)==2
    with pytest.raises(ValueError):rt.provider(c,consent=True)


def test_automatic_second_stage_only_with_exact_synthetic_authority(prepared):
    rt,c,p,s,fake=prepared;approve(rt,p)
    class AuthorizedTestRuntime(live.Runtime):
        def review_provider(self,case,a,settings,index,*,consent=False):
            rp,_=live.review_plan(case,a,settings,index,self.base)
            approve(self,rp,'review');fake.response=api_response(_all_selection(a.reviews[index].context.catalog))
            return super().review_provider(case,a,settings,index,consent=consent)
    auto=AuthorizedTestRuntime(rt.root,rt.base,rt.factory)
    a=svc.analyze(c,load_settings(),auto.provider(c,consent=True))
    assert len(fake.calls)==2 and a.reviews[0].status=='complete'
    assert all(x['store'] is False and x['tools']==[] and x['reasoning']=={'effort':'low'} for x in fake.calls)
    assert all(x['max_retries']==0 for x in fake.options)

@pytest.mark.parametrize('reason',['gates','consent','missing','expired','wrong_task','wrong_parent','stale','unsuitable'])
def test_invalid_context_or_authority_cannot_request_review(prepared,reason):
    rt,c,a,fake=extracted(prepared);p,s=live.review_plan(c,a,load_settings(),0,rt.base)
    if reason!='missing':path=approve(rt,p,'review')
    if reason=='gates':rt=replace(rt,base=rt.base.model_copy(update={'enabled':False}))
    if reason in ('expired','wrong_task','wrong_parent'):
        v=json.loads(path.read_text());v.update({'expires_at':'2020-01-01T00:00:00+00:00'} if reason=='expired' else {'task':'extraction'} if reason=='wrong_task' else {'parent_request_key':'0'*64});path.write_text(json.dumps(v))
    if reason=='stale':c=svc.prepare({**data(),'extra':'Additional independent evidence.'})
    if reason=='unsuitable':a=svc.correct(c,a,load_settings(),'result','property',state='unknown',value='',field='description',quote='',rationale='AUTOMATED synthetic uncertainty.')
    with pytest.raises(ValueError):rt.review_provider(c,a,load_settings(),0,consent=reason!='consent')
    assert len(fake.calls)==1 and len(readonly_rows(rt.base.ledger_path))==31

@pytest.mark.parametrize('failure',['transport','code','claim','stale_context','promote_excluded'])
def test_review_failure_preserves_deterministic_comparison(prepared,failure):
    rt,c,a,fake=extracted(prepared);p,_=live.review_plan(c,a,load_settings(),0,rt.base);approve(rt,p,'review')
    selection=_all_selection(a.reviews[0].context.catalog)
    if failure=='transport':fake.error=RuntimeError('SYNTHETIC intercepted failure')
    elif failure=='code':selection=selection.model_copy(update={'candidate_reviews':[CandidateSelection(candidate_code='99999999-9',claim_ids=selection.candidate_reviews[0].claim_ids)]})
    elif failure=='claim':selection=selection.model_copy(update={'candidate_reviews':[selection.candidate_reviews[0].model_copy(update={'claim_ids':['invented-claim']})]})
    elif failure=='stale_context':selection=selection.model_copy(update={'context_id':'stale'})
    else:selection=selection.model_copy(update={'candidate_reviews':[CandidateSelection(candidate_code='14749-6',claim_ids=selection.excluded_discussions[0].claim_ids)]})
    fake.response=api_response(selection);raw=a.tracks[0][0].model_dump_json()
    b=svc.continue_review(c,a,load_settings(),rt,consent=True)
    assert b.reviews[0].status=='failed' and b.reviews[0].result is None and b.tracks[0][0].model_dump_json()==raw
    assert not presentation.findings(b.reviews[0],'2345-7')
    svc.validate_current(c,b,load_settings(),0)
    assert svc.continue_review(c,b,load_settings(),rt,consent=True)==b and len(fake.calls)==2
    assert len(readonly_rows(rt.base.ledger_path))==32


def test_both_contexts_independent_and_never_share_claims():
    c=svc.prepare(new_both_data());a=svc.analyze(c,load_settings(),BothProvider())
    left,right=a.reviews
    assert left.track=='order' and right.track=='result' and left.context.binding!=right.context.binding
    assert left.context.ranked_codes==('2345-7',) and right.context.ranked_codes==('2951-2',)
    with pytest.raises(ValueError):expand_selection(right.context.catalog,_all_selection(left.context.catalog))
    h=DecisionHistory()
    _,oc,_=svc.decide(c,a,load_settings(),0,h,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7',attested=True)
    _,rc,_=svc.decide(c,a,load_settings(),1,h,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2951-2',attested=True)
    assert h.current(oc) and h.current(rc)


def app():return AppTest.from_file(str(Path('app_capstone_rag.py').resolve())).run(timeout=20)


def test_demo_and_professional_findings_no_automatic_decision():
    from test_professional_presentation import assert_clean
    a=app();a.button[0].click().run();a.button(key='cap_analyze').click().run(timeout=25)
    text=assert_clean(a)
    assert '2345-7' in text and 'Simulated Demo findings' in text and 'Both' in text
    assert 'provisional-catalog-context-v1' not in text and 'catalog' not in text.lower()
    assert a.session_state['cap_analysis'].reviews[0].status=='demo'
    assert a.button(key='cap_decide').disabled and not a.session_state.get('cap_decisions')
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert a.session_state['cap_decisions']['result'][0].version==svc.VERSION


def test_live_app_staged_action_and_reruns_without_duplicate_calls(prepared,monkeypatch):
    rt,c,p,s,fake=prepared;approve(rt,p)
    settings=load_settings().model_copy(update={'project_root':rt.root,'openai':rt.base})
    monkeypatch.setattr(ui,'load_settings',lambda:settings);monkeypatch.setattr(ui,'runtime_for',lambda _:rt)
    a=app();a.button[0].click().run();a.radio(key='cap:workflow').set_value('Review an Existing Mapping').run()
    a.text_input(key='cap:code').input('2345-7').run();a.radio(key='cap:mode').set_value('Live').run()
    a.checkbox(key='cap_transfer_consent').check().run();a.button(key='cap_analyze').click().run(timeout=25)
    assert not a.exception and len(fake.calls)==1 and a.button(key='cap_resume_analysis').disabled
    for _ in range(2):a.run();assert len(fake.calls)==1
    actual=a.session_state['cap_analysis'];case=a.session_state['cap_case']
    rp,_=live.review_plan(case,actual,settings,0,rt.base);approve(rt,rp,'review')
    fake.response=api_response(_all_selection(actual.reviews[0].context.catalog))
    a.run();a.checkbox(key='cap_transfer_consent').check().run();assert not a.button(key='cap_resume_analysis').disabled
    a.button(key='cap_resume_analysis').click().run(timeout=25)
    assert not a.exception and not a.error and len(fake.calls)==2
    assert a.session_state['cap_analysis'].reviews[0].status=='complete'
    assert any('Findings highlighted by AI review' in x.value for x in a.caption)
    for _ in range(2):a.run();assert len(fake.calls)==2
    assert a.button(key='cap_decide').disabled and not a.session_state.get('cap_decisions')

@pytest.mark.parametrize('change',['pending','failed','unknown_usage'])
def test_review_rejects_unsettled_or_failed_parent(prepared,change):
    import sqlite3
    rt,c,a,fake=extracted(prepared);p,_=live.review_plan(c,a,load_settings(),0,rt.base);approve(rt,p,'review')
    with sqlite3.connect(rt.base.ledger_path) as db:
        if change=='unknown_usage':db.execute('UPDATE requests SET estimated_cost_usd=NULL WHERE request_key=?',(a.parent.request_key,))
        else:db.execute('UPDATE requests SET status=? WHERE request_key=?',(change,a.parent.request_key))
    with pytest.raises(ValueError):rt.review_provider(c,a,load_settings(),0,consent=True)
    assert len(fake.calls)==1


def test_context_tampering_blocks_review_and_paid_identity_stable(prepared):
    rt,c,a,fake=extracted(prepared)
    state=a.reviews[0];changed=replace(state,context=replace(state.context,ranked_codes=('14749-6',)))
    with pytest.raises(ValueError):rt.review_provider(c,replace(a,reviews=(changed,)),load_settings(),0,consent=True)
    fresh=svc.prepare({**data(),'workflow':'Review an Existing Mapping','code':'2345-7'})
    second=svc.analyze(fresh,load_settings(),DemoProvider())
    assert fresh.binding!=c.binding and second.reviews[0].context.catalog.wire_json==state.context.catalog.wire_json
    assert '2345-7' not in fake.calls[0]['input'][1]['content']
    assert 'Glucose [Mass/volume] in Serum or Plasma' not in fake.calls[0]['input'][1]['content']
    assert len(fake.calls)==1


def test_both_review_permission_spends_only_its_selected_track(prepared):
    from src.semantic_extraction_v2_1.contracts import Response
    rt,_,_,_,fake=prepared
    c=svc.prepare(new_both_data());p,_=live.plan(c,rt.base);approve(rt,p)
    fake.response=api_response(Response.model_validate_json(BothProvider().extract_semantics(c.assay).content))
    a=svc.analyze(c,load_settings(),rt.provider(c,consent=True))
    rp,_=live.review_plan(c,a,load_settings(),1,rt.base);approve(rt,rp,'review')
    fake.response=api_response(_all_selection(a.reviews[1].context.catalog))
    b=svc.continue_review(c,a,load_settings(),rt,consent=True)
    assert [x.status for x in b.reviews]==['pending','complete'] and len(fake.calls)==2
    assert [x.context.track for x in b.reviews]==['order','result']
    assert svc.continue_review(c,b,load_settings(),rt,consent=True)==b and len(fake.calls)==2

from test_search import search_settings
from test_mapto_readiness import mapping,SOURCE
from test_submission import request_fixture


def test_new_term_safeguards_reuse_full_report_and_protected_download(request_fixture,monkeypatch):
    from src.draft_readiness import ReadinessHistory,DraftFacts
    from src.submission import DraftRequest,DraftSession
    from src.capstone_scope import service as scope
    from src.human_decision import DecisionInput
    req=request_fixture
    def fixed(settings,profile,name):
        return svc.score_pool(profile,svc.search_candidates(settings,SOURCE,profile.mapping_type,mode='code'),svc.load_scoring_config(settings.scoring_config_path)),[]
    monkeypatch.setattr(scope,'discover',fixed)
    c=svc.prepare(data());a=svc.analyze(c,req.settings,DemoProvider())
    assert a.reviews[0].context is None and a.reviews[0].status=='unsuitable'
    h=DecisionHistory();receipt,context,links=svc.decide(c,a,req.settings,0,h,outcome=Outcome.CONSIDER_NEW_TERM,attested=True,rationale='AUTOMATED synthetic investigation supports draft review only.')
    assert context.report_json==a.tracks[0][0].model_dump_json() and links.relationships
    facts=DraftFacts(local_name=c.assay.local_name,description=c.assay.description,units='mg/dL')
    ready=ReadinessHistory();ready.approve(context,h,links,facts,req.template,req.confirmation)
    request=DraftRequest(req.settings,context,h,ready,links,facts,req.template,req.confirmation)
    drafts=DraftSession();item=drafts.generate(request)
    assert drafts.available(request)==item and not json.loads(item.companion)['submission_ready']
    h.record(context,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='AUTOMATED synthetic change withdraws current draft approval.'))
    with pytest.raises(ValueError):drafts.available(request)


def test_live_review_failure_is_visible_without_losing_results(prepared,monkeypatch):
    rt,c,p,s,fake=prepared;approve(rt,p)
    settings=load_settings().model_copy(update={'project_root':rt.root,'openai':rt.base})
    monkeypatch.setattr(ui,'load_settings',lambda:settings);monkeypatch.setattr(ui,'runtime_for',lambda _:rt)
    a=app();a.button[0].click().run();a.radio(key='cap:workflow').set_value('Review an Existing Mapping').run()
    a.text_input(key='cap:code').input('2345-7').run();a.radio(key='cap:mode').set_value('Live').run()
    a.checkbox(key='cap_transfer_consent').check().run();a.button(key='cap_analyze').click().run(timeout=25)
    actual=a.session_state['cap_analysis'];case=a.session_state['cap_case']
    rp,_=live.review_plan(case,actual,settings,0,rt.base);approve(rt,rp,'review')
    fake.error=RuntimeError('SYNTHETIC review failure')
    a.run();a.checkbox(key='cap_transfer_consent').check().run();a.button(key='cap_resume_analysis').click().run(timeout=25)
    assert not a.exception and not a.error and len(fake.calls)==2
    assert any('AI candidate review could not' in x.value for x in a.info)
    assert next(x for x in a.selectbox if x.label=='Selected mapping').value=='2345-7'
    assert a.button(key='cap_decide').disabled and not a.session_state.get('cap_decisions')
    a.run();assert len(fake.calls)==2
