"""Predeclared development regressions; test actions never represent owner approval."""
import json,socket,sys
from dataclasses import replace
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from src.config import load_settings
from src.capstone.demo import data,response,DemoProvider
from src.workflow_resolution import service as s,policy,comparison,ui
from src.workflow_resolution.replay import load_attempt31
from src.semantic_extraction_v2_1.contracts import Response
from src.semantic_extraction_v2_1.review import Snapshot
from src.semantic_extraction_v2_1.service import extract
from src.llm.base import ProviderReply
from src.human_decision import DecisionHistory,Outcome
from test_professional_presentation import assert_clean

CASES=json.loads(Path('docs/phase8a_development_cases.json').read_text())['cases']

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)


def fresh(index):
    record=CASES[index];text=record['input']
    d={'name':record['id']+' synthetic development only','directory':text,'scope':'result','workflow':'Review an Existing Mapping' if record['workflow']=='existing' else 'Find a LOINC Code','code':record['current_code'] or ''}
    c=s.prepare(d);readings=[]
    component='Urea nitrogen' if 'Component is Urea nitrogen.' in text else 'Potassium'
    prop='mass concentration' if 'Property is mass concentration.' in text else 'substance concentration'
    values={'component':(component,'Component is '+component+'.'),'property':(prop,'Property is '+prop+'.'),'time_aspect':('point in time','Timing is point in time.'),'system':('serum or plasma','Specimen is serum or plasma.'),'scale':('quantitative','Scale is quantitative.'),'method_applicability':('no','Method is explicitly not clinically distinguishing.')}
    for axis in (*s.AXES,'method_applicability'):
        if axis=='method' or axis=='system' and 'Specimen is unspecified.' in text:
            meaning={'state':'unknown','value':None,'provenance':'unknown','explanation':None}
        else:
            v,q=values[axis];meaning={'state':'known','value':v,'provenance':'explicit','evidence':{'track':'result','source_field':'description','text':q,'item_index':None},'rationale':None}
        readings.append({'axis':axis,'meaning':meaning})
    response=Response.model_validate({'component_version':'semantic-extraction-v2.1','mapping_type':'result','profiles':[{'track':'result','readings':readings,'notices':[dict(n,proposed_severity='advisory',stage='extraction') for n in record['notices']]}]})
    snap=Snapshot(c.assay_json,response.model_dump_json(),'Fresh synthetic development fixture','mock','semantic-extraction-prompt-v2.1-D')
    a=s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),snap))
    return c,a


def attempt(c,a,code,attested=False):return s.decide(c,a,load_settings(),0,DecisionHistory(),outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code=code,attested=attested)

@pytest.mark.parametrize('index,code',[(0,'2823-3'),(1,'3094-0'),(4,'2823-3')])
def test_fresh_supported_cases_preserve_meaning_and_deliberate_decision(index,code):
    c,a=fresh(index);r,current,f,n,q=a.tracks[0]
    assert not f and next(x for x in r.ranked_active if x.candidate.loinc_num==code).eligible_for_shortlist
    assert policy.decision_ready(f,n)
    with pytest.raises(ValueError):attempt(c,a,code)
    receipt,ctx,links=attempt(c,a,code,True) # AUTOMATED TEST decision, not owner or clinical approval.
    assert receipt.version==s.VERSION and not receipt.human_rationale
    records=json.loads(receipt.notice_resolution_json)
    if index==1:assert records[0]['human_resolution']['actual_human_attested'] and records[0]['resolution_state']=='resolved_at_deliberate_final_review'
    else:assert records[0]['automatic_resolution'] and not records[0].get('human_resolution')
    assert not any('confirmation_references' in n for n in records)

@pytest.mark.parametrize('index',[2,3])
def test_fresh_missing_and_contradictory_sources_cannot_be_acknowledged_away(index):
    c,a=fresh(index);r,current,f,n,q=a.tracks[0]
    assert not r.shortlist
    assert r.profile.component.value is not None
    assert getattr(r.profile,'system' if index==2 else 'property').value is None
    with pytest.raises(ValueError):attempt(c,a,'2823-3' if index==2 else '3094-0',True)
    with pytest.raises(ValueError):s.resolve_concern(c,a,load_settings(),0,0,source_field='description',quote=c.assay.description,rationale='AUTOMATED TEST cannot waive missing or opposing evidence',attested=True)
    # Recording an actual need for information is not approval or draft authority.
    receipt,ctx,_=s.decide(c,a,load_settings(),0,DecisionHistory(),outcome=Outcome.REQUEST_CLARIFICATION,attested=True,rationale='AUTOMATED TEST source clarification is required.')
    assert receipt.selected_code is None


def test_fresh_material_concern_has_focused_bound_source_reuse_path():
    c,a=fresh(5);r,current,f,n,q=a.tracks[0]
    assert r.profile.component.value=='Urea nitrogen' and not r.shortlist and not policy.decision_ready(f,n)
    with pytest.raises(ValueError):attempt(c,a,'3094-0',True)
    m=a.snapshot.response.profiles[0].by_axis()['method']
    assert m.state=='unknown'
    # Method is unknown: cannot pretend some other axis resolves that dependency.
    with pytest.raises(ValueError):s.resolve_concern(c,a,load_settings(),0,0,source_field='description',quote='Scale is quantitative.',rationale='AUTOMATED TEST unrelated source',attested=True)


def test_arbitrary_local_concern_needs_actual_source_grounded_investigation_not_checkbox_only():
    c,a=fresh(0);v=a.snapshot.response.model_dump(mode='json')
    v['profiles'][0]['notices']=[dict(code='unclassified',axis='system',proposed_severity='informational',stage='eligibility',detail='Check whether the combined specimen description should be narrowed before mapping.')]
    snap=replace(a.snapshot,response_json=Response.model_validate(v).model_dump_json());a=s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),snap))
    for attested,rationale in [(False,'AUTOMATED TEST laboratory source investigation'),(True,'')]:
        with pytest.raises(ValueError):s.resolve_concern(c,a,load_settings(),0,0,source_field='description',quote='Specimen is serum or plasma.',rationale=rationale,attested=attested)
    b=s.resolve_concern(c,a,load_settings(),0,0,source_field='description',quote='Specimen is serum or plasma.',rationale='AUTOMATED TEST source investigation: the literal specimen statement explicitly specifies combined serum-or-plasma scope; narrowing is not supported. Not owner approval.',attested=True)
    receipt,_,_=attempt(c,b,'2823-3',True)
    assert json.loads(receipt.notice_resolution_json)[0]['human_resolution']['origin']=='focused_human_investigation'
    s.validate_current(c,b,load_settings(),0)
    with pytest.raises(ValueError):s.validate_current(c,replace(b,resolutions=(replace(b.resolutions[0],binding='forged'),)),load_settings(),0)
    with pytest.raises(ValueError):s.validate_current(replace(c,assay_json=c.assay.model_copy(update={'local_name':'changed'}).model_dump_json()),b,load_settings(),0)

@pytest.mark.parametrize('code,axis',[('global_integrity','all'),('unclassified','all')])
def test_response_wide_concerns_cannot_be_local_quote_waivers(code,axis):
    c,a=fresh(0);v=a.snapshot.response.model_dump(mode='json');v['profiles'][0]['notices']=[dict(code=code,axis=axis,stage='review',proposed_severity='informational',detail='The identity or completeness of the source is uncertain.')]
    snap=replace(a.snapshot,response_json=Response.model_validate(v).model_dump_json());a=s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),snap))
    assert not policy.decision_ready(*a.tracks[0][2:4])
    if code=='global_integrity':assert all(getattr(a.tracks[0][0].profile,x).value is None for x in s.AXES) and not a.reviews[0].context
    with pytest.raises(ValueError):s.resolve_concern(c,a,load_settings(),0,0,source_field='description',quote='Specimen is serum or plasma.',rationale='AUTOMATED TEST cannot waive whole source uncertainty',attested=True)


def test_arbitrary_extra_prose_is_never_automatically_discharged_by_controlled_code():
    c,a=fresh(0);v=a.snapshot.response.model_dump(mode='json')
    v['profiles'][0]['notices'][0]['detail']='Specimen is serum or plasma. An unrelated clinically material caveat remains.'
    a=s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),replace(a.snapshot,response_json=Response.model_validate(v).model_dump_json())))
    assert not a.tracks[0][3][0]['automatic_resolution']
    assert a.tracks[0][3][0]['approval_blocked'] # May only be resolved by actual full-text human judgment, never code/severity alone.


def test_actual31_archived_response_replay_has_real_final_review_path_without_new_live_success():
    from src.evidence_lanes import comparison as old
    settings=load_settings();c,a=load_attempt31(settings)
    previous=old.compare_snapshot(c,settings,a.snapshot)
    assert old.material(*previous.tracks[0][2:4])
    assert a.parent.offline_replay and a.tracks[0][0].shortlist[0].candidate.loinc_num=='2345-7'
    assert a.tracks[0][0].shortlist[0].weighted_score==92 and a.tracks[0][0].shortlist[0].compared_axes==5
    assert policy.decision_ready(*a.tracks[0][2:4]) and a.reviews[0].context
    receipt,_,_=attempt(c,a,'2345-7',True) # labeled automated test confirmation, NOT owner approval.
    assert all(n.get('human_resolution') for n in json.loads(receipt.notice_resolution_json))


def loaded_app():
    a=AppTest.from_file(str(Path('app_capstone_resolution.py').resolve())).run(timeout=25)
    next(b for b in a.button if b.label=='Load synthetic glucose example').click().run()
    assert a.text_input(key='cap:name').value and a.text_area(key='cap:directory').value
    a.button(key='cap_analyze').click().run(timeout=25)
    assert_clean(a);return a


def test_exact_demo_flow_and_actual_app_interaction_counts():
    a=loaded_app();assert '2345-7' in assert_clean(a)
    assert a.button(key='cap_decide').disabled
    check=next(x for x in a.checkbox if x.key.startswith('cap_attested_'))
    assert not check.value
    assert not any(x.key.startswith('resolve_') for x in a.text_input)
    # AUTOMATED TEST deliberate decision only; no owner approval claimed.
    check.check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert not a.exception and 'has been recorded' in assert_clean(a)
    receipt=a.session_state['cap_decision'][0]
    assert receipt.selected_code=='2345-7'
    a.radio(key='cap_stage').set_value('Test Information').run()
    a.text_area(key='cap:extra').input('Changed evidence invalidates the old mapping decision.').run()
    assert 'cap_decision' not in a.session_state and 'cap_analysis' not in a.session_state

@pytest.mark.parametrize('index',[1,2,3,4,5])
def test_fresh_source_results_ui_preserves_safety_and_usable_controls(index):
    c,analysis=fresh(index)
    a=AppTest.from_file(str(Path('app_capstone_resolution.py').resolve()))
    for k,v in {'cap_case':c,'cap_analysis':analysis,'cap_stage':'Mapping Results'}.items():a.session_state[k]=v
    a.run(timeout=25);text=assert_clean(a)
    decision=next(x for x in a.selectbox if x.label=='Decision')
    if index in (1,4):assert 'Accept selected code' in decision.options
    else:assert 'Accept selected code' not in decision.options and 'Request additional information' in decision.options
    if index==1:assert '3094-0' in text and 'supports retaining' in text
    if index==3:assert 'conflicting' in text or 'contradictory' in text
    assert not a.get('download_button')


def test_replay_banner_does_not_assert_static_block_or_authorization(monkeypatch):
    monkeypatch.setattr(sys,'argv',['app_capstone_resolution.py','--replay-attempt31'])
    a=AppTest.from_file(str(Path('app_capstone_resolution.py').resolve())).run(timeout=25)
    text=assert_clean(a)
    assert 'Development replay' in text and 'no new Live extraction' in text
    assert 'Final approval remains blocked by unverified model comments' not in text
    assert any(x.key=='cap_decide' for x in a.button)


def test_new_condition_cannot_use_historical_live_grants_or_execute():
    from src.workflow_resolution.live import Runtime
    with pytest.raises(ValueError):Runtime().provider(None,consent=True)
    with pytest.raises(ValueError):Runtime().review_provider(None,consent=True)
    settings=load_settings();assert not settings.openai.enabled and not settings.openai.live_approved


def test_even_anchored_extra_prose_does_not_prove_complete_notice():
    c,a=fresh(4)
    text='Specimen is serum or plasma. Additional processing requirements are unresolved.'
    source=c.assay.description.replace('Specimen is serum or plasma.',text)
    d={'name':c.assay.local_name,'directory':source,'scope':'result'};c=s.prepare(d)
    v=a.snapshot.response.model_dump(mode='json');v['profiles'][0]['notices'][0]['detail']=text
    next(r for r in v['profiles'][0]['readings'] if r['axis']=='system')['meaning']['evidence']['text']=text
    snap=replace(a.snapshot,input_json=c.assay_json,response_json=Response.model_validate(v).model_dump_json())
    a=s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),snap))
    assert not a.tracks[0][3][0]['automatic_resolution']


def test_independent_quote_failure_never_clears_with_notice_review():
    c,a=fresh(0);v=a.snapshot.response.model_dump(mode='json')
    next(r for r in v['profiles'][0]['readings'] if r['axis']=='system')['meaning']['evidence']['text']='Fabricated specimen quotation'
    a=s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),replace(a.snapshot,response_json=Response.model_validate(v).model_dump_json())))
    assert a.tracks[0][0].profile.system.value is None and a.tracks[0][0].profile.component.value=='Potassium'
    assert not policy.decision_ready(*a.tracks[0][2:4])
    with pytest.raises(ValueError):attempt(c,a,'2823-3',True)


def test_independent_both_tracks_do_not_share_notice_resolutions_or_decisions():
    from test_scope_priority import new_both_data
    from test_terminology_scope import BothProvider
    c=s.prepare(new_both_data());a=s.analyze(c,load_settings(),BothProvider())
    assert len(a.tracks)==2 and a.reviews[0].context.track=='order' and a.reviews[1].context.track=='result'
    with pytest.raises(ValueError):s.decide(c,a,load_settings(),0,DecisionHistory(),outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2951-2',attested=True)
    assert a.resolutions==()

from test_search import search_settings
from test_mapto_readiness import mapping,SOURCE
from test_submission import request_fixture


def test_new_condition_full_pool_mapto_and_protected_draft_guard_survive(request_fixture,monkeypatch):
    from src.draft_readiness import ReadinessHistory,DraftFacts
    from src.submission import DraftRequest,DraftSession
    from src.human_decision import DecisionInput
    req=request_fixture
    def fixed(settings,profile,name):return s.score_pool(profile,s.search_candidates(settings,SOURCE,profile.mapping_type,mode='code'),s.load_scoring_config(settings.scoring_config_path)),[]
    monkeypatch.setattr(comparison,'discover',fixed)
    d=data()
    class NoDetail:
        def extract_semantics(self,assay):
            v=response().model_dump(mode='json')
            for n in v['profiles'][0]['notices']:n['detail']=None
            return ProviderReply(json.dumps(v),'SYNTHETIC TEST control','mock','semantic-extraction-prompt-v2.1')
    c=s.prepare(d);a=s.analyze(c,req.settings,NoDetail());h=DecisionHistory()
    receipt,ctx,links=s.decide(c,a,req.settings,0,h,outcome=Outcome.CONSIDER_NEW_TERM,attested=True,rationale='AUTOMATED synthetic complete investigation, draft preparation only.')
    assert ctx.report_json==a.tracks[0][0].model_dump_json() and links.relationships
    facts=DraftFacts(local_name=c.assay.local_name,description=c.assay.description,units='mg/dL');ready=ReadinessHistory()
    ready.approve(ctx,h,links,facts,req.template,req.confirmation)
    request=DraftRequest(req.settings,ctx,h,ready,links,facts,req.template,req.confirmation)
    drafts=DraftSession();item=drafts.generate(request);assert drafts.available(request)==item
    assert not json.loads(item.companion)['submission_ready']
    h.record(ctx,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='AUTOMATED changed investigation withdraws draft.'))
    with pytest.raises(ValueError):drafts.available(request)


def test_automatic_disposition_tampering_and_changed_comparison_are_rejected():
    c,a=fresh(5);r,current,f,n,q=a.tracks[0]
    forged=replace(a,tracks=((r,current,f,[{**x,'approval_blocked':False,'automatic_resolution':True} for x in n],q),))
    with pytest.raises(ValueError):s.validate_current(c,forged,load_settings(),0)
    c,a=fresh(4);r,current,f,n,q=a.tracks[0]
    changed=replace(a,tracks=((r.model_copy(update={'loinc_version':'UNVERIFIED'}),current,f,n,q),))
    with pytest.raises(ValueError):s.validate_current(c,changed,load_settings(),0)


def test_all_fresh_cases_keep_exact_v4_retrieval_profiles_scores_and_eligibility():
    from src.evidence_lanes import comparison as old
    assert comparison.discover is old.discover
    for index in range(len(CASES)):
        c,a=fresh(index);before=old.compare_snapshot(c,load_settings(),a.snapshot)
        assert a.tracks[0][0]==before.tracks[0][0] # Entire typed scoring report, including official values and eligible sets.
        assert a.tracks[0][1]==before.tracks[0][1]
        assert a.tracks[0][2]==before.tracks[0][2]
        assert [q['query'] for q in a.tracks[0][4]]==[q['query'] for q in before.tracks[0][4]]
