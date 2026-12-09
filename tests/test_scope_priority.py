"""Versioned scope ranking tests; synthetic perturbations never overwrite official data."""
from dataclasses import replace
from pathlib import Path
import json,socket
import pytest
from streamlit.testing.v1 import AppTest
from src.capstone_scope import service as svc,ranking,ui
from src.capstone.demo import data,DemoProvider
from src.config import load_settings
from src.search import search_candidates,SearchResult
from src.scoring import score_pool,load_scoring_config
from src.human_decision import DecisionHistory,DecisionInput,Outcome
from test_terminology_scope import BothProvider,both_case as historical_both_case

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)

@pytest.fixture
def control():
    settings=load_settings();case=svc.prepare(data());analysis=svc.analyze(case,settings,DemoProvider())
    return settings,case,analysis


def synthetic_pool(control,uses,track='result',*,properties=None):
    settings,_,a=control;profile=a.tracks[0][0].profile.model_copy(update={'mapping_type':track})
    official=search_candidates(settings,'2345-7',track,mode='code').candidates[0]
    # Deliberately synthetic IDs / metadata for controlled equal-semantic comparisons.
    terms=[official.model_copy(update={'loinc_num':f'9000000{i+1:02d}-0','order_obs':use,'property':properties[i] if properties else official.property}) for i,use in enumerate(uses)]
    return score_pool(profile,SearchResult('SYNTHETIC scope tie','SYNTHETIC scope tie',track,'SYNTHETIC','2.83',50,10,active=terms),a.tracks[0][0].config)

@pytest.mark.parametrize('track,uses,expected',[('order',['Observation','Order','Both','Subset','','Future'],[1,2,0,3,4,5]),('result',['Order','Observation','Both','Subset','','Future'],[1,2,0,3,4,5])])
def test_equal_semantic_suitability_prefers_aligned_use_without_excluding(control,track,uses,expected):
    report=synthetic_pool(control,uses,track);before=report.model_dump_json()
    ranked=ranking.suitable(report,limit=200)
    assert [x.candidate.loinc_num for x in ranked]==[report.ranked_active[i].candidate.loinc_num for i in expected]
    assert report.model_dump_json()==before
    assert [x.candidate.order_obs for x in ranked][2:]==[uses[i] for i in expected[2:]]
    assert len(ranked)==len(uses) and all(x.weighted_score==92 for x in ranked)


def test_alignment_cannot_promote_confirmed_conflict(control):
    r=synthetic_pool(control,['Order','Observation'],properties=['MCnc','SCnc'])
    candidates=ranking.suitable(r,limit=200)
    assert len(candidates)==1 and candidates[0].candidate.order_obs=='Order'
    assert r.ranked_active[-1].hard_conflicts


def test_alignment_never_overrides_semantic_points_and_missing_core(control):
    from src.scoring_models import SemanticValue
    settings,_,a=control
    profile=a.tracks[0][0].profile.model_copy(update={'system':SemanticValue(value='Ser',provenance='explicit',source='SYNTHETIC source',supporting_text='Serum')})
    official=search_candidates(settings,'2345-7','result',mode='code').candidates[0]
    terms=[official.model_copy(update={'loinc_num':'900000001-0','system':'Ser/Plas','order_obs':'Observation'}),
           official.model_copy(update={'loinc_num':'900000002-0','system':'Ser','order_obs':'Order'})]
    pool=SearchResult('SYNTHETIC serum contrast','SYNTHETIC serum contrast','result','SYNTHETIC','2.83',50,10,active=terms)
    r=score_pool(profile,pool,a.tracks[0][0].config)
    ranked=ranking.suitable(r)
    assert len(ranked)==2 and ranked[0].weighted_score>ranked[1].weighted_score
    assert [x.candidate.order_obs for x in ranked]==['Order','Observation']
    assert not ranking.suitable(score_pool(profile.model_copy(update={'property':SemanticValue()}),pool,r.config))


def test_real_order_observation_and_both_records_are_preserved():
    settings=load_settings()
    records=[search_candidates(settings,code,'result',mode='code').candidates[0] for code in ['103633-4','10-9','2345-7']]
    assert [c.order_obs for c in records]==['Order','Observation','Both']
    profile=svc.analyze(svc.prepare(data()),settings,DemoProvider()).tracks[0][0].profile
    r=score_pool(profile,SearchResult('Official contrast','Official contrast','result','SYNTHETIC selection of official records','2.83',50,10,active=records),load_scoring_config(settings.scoring_config_path))
    ranked=ranking.suitable(r,limit=200)
    assert [x.candidate.loinc_num for x in ranked]==['2345-7']
    assert len(r.ranked_active)==3


def new_both_data():
    old=historical_both_case()
    return dict(name=old.assay.local_name,workflow='Review an Existing Mapping',scope='both',directory=old.assay.description,code_order='2345-7',code_result='2951-2')


def test_both_requires_explicit_per_track_codes_and_keeps_them_out_of_extraction():
    d=new_both_data();d.pop('code_result');d['code']='2345-7'
    with pytest.raises(ValueError):svc.prepare(d)
    case=svc.prepare(new_both_data())
    assert case.code_for('order')=='2345-7' and case.code_for('result')=='2951-2'
    assert case.current_code=='' and '2345-7' not in case.assay_json and '2951-2' not in case.assay_json


def test_both_current_comparisons_and_acceptances_are_independent():
    settings=load_settings();case=svc.prepare(new_both_data());analysis=svc.analyze(case,settings,BothProvider())
    assert analysis.tracks[0][1].shortlist[0].candidate.loinc_num=='2345-7'
    assert analysis.tracks[1][1].shortlist[0].candidate.loinc_num=='2951-2'
    history=DecisionHistory()
    _,order,_=svc.decide(case,analysis,settings,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7',attested=True)
    _,result,_=svc.decide(case,analysis,settings,1,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2951-2',attested=True)
    assert history.current(order) and history.current(result) and len(history.records)==2
    with pytest.raises(ValueError):svc.decide(case,analysis,settings,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2951-2',attested=True)


def test_legacy_report_not_reordered_and_exact_verification_preserves_guards(control):
    settings,case,a=control;history=DecisionHistory();original=a.tracks[0][0].model_dump_json()
    receipt,context,_=svc.decide(case,a,settings,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7',attested=True)
    assert a.tracks[0][0].model_dump_json()==original
    assert receipt.ranking_policy==ranking.VERSION and context.track=='result'
    assert 'EXACT_SELECTED_FROM_SCOPE_RANKED_BOUNDED_POOL' in context.report_json
    assert history.accepted_for_downstream(context).selected_candidate.eligible_for_shortlist
    with pytest.raises(ValueError):svc.decide(case,a,settings,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='93791-2',attested=True)


def app():return AppTest.from_file(str(Path('app_capstone_scope.py').resolve())).run(timeout=20)


def test_demo_single_action_results_professional_explanations_and_decision():
    a=app();a.button[0].click().run();assert a.text_input(key='cap:name').proto.set_value
    a.button(key='cap_analyze').click().run(timeout=25)
    assert not a.exception and not a.error
    assert any('Equally supported candidates' in x.value for x in a.caption)
    assert next(x for x in a.selectbox if x.label=='Selected mapping').value=='2345-7'
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert not a.exception and not a.error and a.session_state['cap_decisions']['result'][0].selected_code=='2345-7'


def test_both_ui_keeps_summaries_and_changes_only_selected_decision(monkeypatch):
    monkeypatch.setattr(ui,'provider_for',lambda *a:BothProvider())
    a=app();d=new_both_data()
    a.text_input(key='cap:name').input(d['name']).run()
    a.text_area(key='cap:directory').input(d['directory']).run()
    a.radio(key='cap:scope').set_value('both').run()
    a.radio(key='cap:workflow').set_value('Review an Existing Mapping').run()
    assert 'cap:code' not in [x.key for x in a.text_input]
    a.text_input(key='cap:code_order').input(d['code_order']);a.text_input(key='cap:code_result').input(d['code_result']).run()
    a.button(key='cap_analyze').click().run(timeout=25);assert not a.exception and not a.error
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    a.radio(key='cap_result_track').set_value('result').run()
    assert next(x for x in a.selectbox if x.label=='Selected mapping').value=='2951-2'
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert not a.exception and not a.error and len(a.session_state['cap_decisions'])==2
    a.radio(key='cap_result_track').set_value('order').run()
    assert any('2345-7' in t.value.to_json() and '2951-2' in t.value.to_json() for t in a.table)
    next(x for x in a.selectbox if x.label=='Decision').set_value('Continue investigation').run()
    assert set(a.session_state['cap_decisions'])=={'result'}
    assert not a.checkbox[0].value
    a.radio(key='cap_result_track').set_value('result').run()
    assert a.session_state['cap_decisions']['result'][0].selected_code=='2951-2'
    a.radio(key='cap_stage').set_value('Test Information').run()
    a.radio(key='cap:scope').set_value('result').run()
    assert not a.session_state.get('cap_decisions') and not a.get('download_button')

from test_search import search_settings,_write
from test_mapto_readiness import mapping,SOURCE
from test_submission import request_fixture


def test_scope_tie_before_display_cutoff_and_guarded_selection(mapping,monkeypatch):
    import csv
    from src.loinc_db import build_database
    # Only rebuild the clearly synthetic TEMP database, never the official database.
    with (mapping.source_dir/'Loinc.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    for i,row in enumerate(rows):row.update(STATUS='ACTIVE',PROPERTY='MCnc',ORDER_OBS='Observation' if i==5 else 'Order')
    _write(mapping.source_dir/'Loinc.csv',rows);_write(mapping.source_dir/'MapTo.csv',[]);build_database(mapping)
    terms=[search_candidates(mapping,r['LOINC_NUM'],'result',mode='code').candidates[0] for r in rows[:6]]
    def fixed(settings,profile,name):
        return score_pool(profile,SearchResult('SYNTHETIC cutoff','SYNTHETIC cutoff','result','SYNTHETIC','9.99',50,10,active=terms),load_scoring_config(settings.scoring_config_path)),[]
    monkeypatch.setattr(svc,'discover',fixed)
    case=svc.prepare(data());analysis=svc.analyze(case,mapping,DemoProvider());raw=analysis.tracks[0][0]
    selected=terms[5].loinc_num
    assert selected not in [x.candidate.loinc_num for x in raw.shortlist]
    assert ranking.suitable(raw)[0].candidate.loinc_num==selected
    assert len(ranking.suitable(raw,limit=200))==6
    history=DecisionHistory();receipt,context,_=svc.decide(case,analysis,mapping,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code=selected,attested=True)
    assert history.accepted_for_downstream(context).selected_candidate.candidate.loinc_num==selected
    assert selected==receipt.proposal_codes[0] and len(receipt.proposal_codes)==6
    assert len(raw.shortlist)==5 and selected not in [x.candidate.loinc_num for x in raw.shortlist]
    monkeypatch.setattr(ui,'load_settings',lambda:mapping)
    a=app();a.button[0].click().run();a.button(key='cap_analyze').click().run(timeout=25)
    choice=next(x for x in a.selectbox if x.label=='Selected mapping')
    assert choice.value==selected and len(choice.options)==6
    assert any(x.label=='Other suitable candidates in this search' for x in a.expander)
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert not a.exception and not a.error and a.session_state['cap_decisions']['result'][0].selected_code==selected


def test_new_term_uses_full_investigation_and_existing_protected_writer(request_fixture,monkeypatch):
    from src.draft_readiness import ReadinessHistory,DraftFacts
    from src.submission import DraftRequest,DraftSession
    req=request_fixture
    def fixed(settings,profile,name):
        return score_pool(profile,search_candidates(settings,SOURCE,profile.mapping_type,mode='code'),load_scoring_config(settings.scoring_config_path)),[]
    monkeypatch.setattr(svc,'discover',fixed)
    case=svc.prepare(data());a=svc.analyze(case,req.settings,DemoProvider());history=DecisionHistory()
    receipt,context,links=svc.decide(case,a,req.settings,0,history,outcome=Outcome.CONSIDER_NEW_TERM,attested=True,rationale='AUTOMATED synthetic investigation supports draft review only.')
    assert context.report_json==a.tracks[0][0].model_dump_json()
    assert links.relationships and links.target_report.ranked_active[0].hard_conflicts
    facts=DraftFacts(local_name=case.assay.local_name,description=case.assay.description,units='mg/dL')
    ready=ReadinessHistory();ready.approve(context,history,links,facts,req.template,req.confirmation)
    fresh=DraftRequest(req.settings,context,history,ready,links,facts,req.template,req.confirmation)
    session=DraftSession();item=session.generate(fresh)
    assert session.available(fresh)==item and not json.loads(item.companion)['submission_ready']
    history.record(context,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='AUTOMATED synthetic change withdraws draft authority.'))
    with pytest.raises(ValueError):session.available(fresh)


@pytest.mark.parametrize('code,phrase',[('', 'Best-supported candidate'),('2345-7','supports retaining'),('14749-6','confirmed differences')])
def test_new_condition_preserves_professional_candidate_language(code,phrase):
    from test_professional_presentation import assert_clean
    a=app();a.button[0].click().run()
    if code:
        a.radio(key='cap:workflow').set_value('Review an Existing Mapping').run()
        a.text_input(key='cap:code').input(code).run()
    a.button(key='cap_analyze').click().run(timeout=25)
    text=assert_clean(a)
    assert phrase in text and '2345-7' in text and 'clinical confidence' in text
    assert 'scope-suitable-tiebreak-v1' not in text
