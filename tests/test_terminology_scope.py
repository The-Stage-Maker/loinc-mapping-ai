"""Official local-record checks and clearly synthetic development scope tests; no frozen data."""
from dataclasses import replace
from pathlib import Path
import json,socket,sqlite3
import pytest
from streamlit.testing.v1 import AppTest
from src.config import load_settings
from src.capstone import service as svc,presentation as view,ui
from src.capstone.demo import data,response,TEXT,DemoProvider
from src.search import search_candidates,SearchResult
from src.scoring import score_pool
from src.scoring_models import SemanticValue,AXES
from src.human_decision import DecisionHistory,Outcome
from src.llm.base import ProviderReply
from test_capstone_app import start,run

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*a,**k):raise AssertionError('No external network authorized')
    monkeypatch.setattr(socket.socket,'connect',denied);monkeypatch.setattr(socket,'getaddrinfo',denied)

@pytest.fixture
def control():
    settings=load_settings();case=svc.prepare(data());a=svc.analyze(case,settings,DemoProvider())
    return settings,case,a

@pytest.mark.parametrize('axis,raw,label',[('time_aspect','Stdy^mean','Mean over a study period (Stdy^mean)'),('time_aspect','Pt','Point in time (Pt)'),('property','MCnc','Mass concentration (MCnc)'),('property','SCnc','Substance concentration (SCnc)'),('system','Ser/Plas','Serum or plasma (Ser/Plas)'),('scale','Qn','Quantitative (Qn)')])
def test_exact_display_expansions_preserve_raw_values(axis,raw,label):assert view.value(axis,raw,official=True)==label


def test_study_mean_expansion_has_official_local_evidence():
    with sqlite3.connect(load_settings().db_path.as_uri()+'?mode=ro',uri=True) as db:
        assert db.execute('select TIME_ASPCT,LONG_COMMON_NAME from loinc where LOINC_NUM=?',('18505-8',)).fetchone()==('Stdy^mean','R-R interval (Mean value during study) by EKG')

@pytest.mark.parametrize('axis,raw',[('time_aspect','Stdy^mean^other'),('system','Ser/Plas^pooled'),('component','Glucose^fasting'),('method','Unknown.Notation'),('scale','SemiQn')])
def test_unreviewed_modifiers_and_abbreviations_are_never_guessed(axis,raw):assert view.value(axis,raw,official=True)==raw


def test_reported_time_relationship_is_unknown_not_missing(control):
    settings,_,a=control;report=a.tracks[0][0]
    item=score_pool(report.profile,search_candidates(settings,'93791-2','result',mode='code'),report.config).ranked_active[0]
    assert item.candidate.long_common_name=='Glucose [Mass/volume] mean in Serum or Plasma'
    time=next(c for c in item.comparisons if c.axis=='time_aspect')
    assert time.state=='UNKNOWN' and time.local.value=='point in time' and time.candidate_value=='Stdy^mean'
    text=view.explanation(time)
    assert 'Single-point measurement' in text and 'Mean over a study period' in text
    assert 'both values being available' in text and 'No additional test information' in text
    assert not item.eligible_for_shortlist and not any(h.axis=='time_aspect' for h in item.hard_conflicts)
    assert all('Supply the missing information' not in x for x in view.limitations(item,report.profile))

@pytest.mark.parametrize('axis',AXES)
def test_missing_input_vs_unresolved_relationship_across_all_axes(control,axis):
    c=control[2].tracks[0][0].ranked_active[0].comparisons[0].model_copy(update={'axis':axis,'state':'UNKNOWN','candidate_value':'Official synthetic value','local':SemanticValue(value='Supplied synthetic value',provenance='explicit',source='synthetic test',supporting_text='Supplied synthetic value')})
    assert 'No additional test information' in view.explanation(c)
    empty=c.model_copy(update={'local':SemanticValue()})
    assert 'not established from the supplied information' in view.explanation(empty)
    assert 'both values being available' not in view.explanation(empty)

@pytest.mark.parametrize('code,raw',[('103633-4','Order'),('10-9','Observation'),('2345-7','Both'),('100197-3','Subset'),('102108-8','')])
def test_real_order_observation_both_subset_and_missing_records(code,raw):
    candidate=search_candidates(load_settings(),code,'result',mode='code').candidates[0]
    assert candidate.order_obs==raw
    for track in ['order','result']:
        text=view.scope_assessment(track,candidate.order_obs)
        if raw=='Both' or (track=='order' and raw=='Order') or (track=='result' and raw=='Observation'):assert 'Consistent' in text
        elif raw in ('Order','Observation'):assert 'differs' in text and 'alone does not exclude' in text
        else:assert 'not established' in text
    if raw:assert raw in candidate.model_dump_json()


def test_unfamiliar_intended_use_is_preserved_without_interpretation():
    assert 'SYNTHETIC_FUTURE_USE' in view.intended_use('SYNTHETIC_FUTURE_USE')
    assert 'not established' in view.scope_assessment('result','SYNTHETIC_FUTURE_USE')


def test_actual_retrieval_has_identical_order_and_result_pools():
    settings=load_settings()
    for query in ['Glucose','Chlamydia trachomatis','Amdinocillin']:
        order=search_candidates(settings,query,'order');result=search_candidates(settings,query,'result')
        assert [c.model_dump() for c in order.candidates]==[c.model_dump() for c in result.candidates]
        assert order.mapping_type=='order' and result.mapping_type=='result'


def test_intended_use_does_not_change_ranking_score_or_eligibility(control):
    settings,_,a=control;r=a.tracks[0][0];candidate=search_candidates(settings,'2345-7','result',mode='code').candidates[0]
    outcomes=[]
    for track in ['order','result']:
        for raw in ['Order','Observation','Both','Subset','','SYNTHETIC_FUTURE_USE']:
            # Synthetic metadata perturbation only; never stored or represented as official data.
            altered=candidate.model_copy(update={'order_obs':raw})
            pool=SearchResult('Synthetic metadata invariance','Synthetic metadata invariance',track,'SYNTHETIC',settings.loinc_version,50,10,active=[altered])
            item=score_pool(r.profile.model_copy(update={'mapping_type':track}),pool,r.config).ranked_active[0]
            outcomes.append((item.weighted_score,item.compared_axes,item.eligible_for_shortlist,item.review_reasons))
    assert all(o==outcomes[0] for o in outcomes)

class BothProvider:
    """Distinct synthetic track evidence, not an official mapping reference dataset."""
    def extract_semantics(self,assay):
        v=response().model_dump(mode='json');v['mapping_type']='both';v['profiles']=[v['profiles'][0],json.loads(json.dumps(v['profiles'][0]))]
        for p,track in zip(v['profiles'],['order','result']):
            p['track']=track
            for r in p['readings']:
                m=r['meaning']
                if m['state']=='known':
                    m['evidence']['track']=track
                    if track=='result':
                        m['evidence']['text']=m['evidence']['text'].replace('Glucose','Sodium').replace('mass concentration','substance concentration')
                        if r['axis']=='component':m['value']='Sodium'
                        if r['axis']=='property':m['value']='substance concentration'
                else:m['explanation']=None
        return ProviderReply(json.dumps(v),'SYNTHETIC distinct track fixture','mock','semantic-extraction-prompt-v2.1')


def both_case():
    d=data();d.update(name='Synthetic independent track test',scope='both',workflow='Review an Existing Mapping',code='2345-7',directory='[order]'+TEXT+'[/order]\n[result]'+TEXT.replace('Glucose','Sodium').replace('mass concentration','substance concentration').replace('mg/dL','mmol/L')+'[/result]')
    return svc.prepare(d)


def test_both_tracks_search_comparison_existing_code_and_decisions_are_independent():
    settings=load_settings();case=both_case();a=svc.analyze(case,settings,BothProvider());order,result=a.tracks
    assert (order[0].profile.mapping_type,result[0].profile.mapping_type)==('order','result')
    assert (order[0].profile.component.value,result[0].profile.component.value)==('Glucose','Sodium')
    assert order[4][0]['query']!=result[4][0]['query']
    assert order[1].shortlist[0].candidate.loinc_num=='2345-7' and not result[1].shortlist
    assert result[0].shortlist[0].candidate.loinc_num=='2951-2'
    assert '2345-7' not in a.snapshot.input_json
    h=DecisionHistory()
    _,oc,_=svc.decide(case,a,settings,0,h,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7',attested=True)
    _,rc,_=svc.decide(case,a,settings,1,h,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2951-2',attested=True)
    assert oc.track=='order' and rc.track=='result' and h.current(oc) and h.current(rc)
    assert len(h.records)==2


def test_scope_labels_and_existing_mapping_metadata_are_visible():
    a=run(start('2345-7'))
    captions='\n'.join(x.value for x in a.caption)
    assert 'Requested mapping: Component Code (Result)' in captions and 'Official intended use: Order and Result' in captions
    assert 'Consistent with the requested result-mapping scope' in captions
    assert all('ORDER_OBS' not in x.value for x in a.caption)
    a.radio(key='cap_stage').set_value('Test Information').run()
    assert a.radio(key='cap:scope').options==['Order Code','Component Code (Result)','Both — Order and Component']
    a.radio(key='cap:scope').set_value('order').run()
    assert 'cap_analysis' not in a.session_state


def test_both_ui_results_and_stale_decisions_after_scope_change(monkeypatch):
    monkeypatch.setattr(ui,'provider_for',lambda *a:BothProvider())
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    c=both_case();d=data();d.update(name=c.assay.local_name,scope='both',directory=c.assay.description)
    for key,value in [('name',d['name'])]:a.text_input(key='cap:'+key).input(value).run()
    a.text_area(key='cap:directory').input(d['directory']).run()
    a.radio(key='cap:scope').set_value('both').run()
    a=run(a);assert 'Order Code' in a.radio(key='cap_result_track').options
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert a.session_state['cap_decision'][1].track=='order'
    a.radio(key='cap_result_track').set_value('result').run()
    assert not a.exception and any('Sodium' in x.value for x in a.markdown)
    assert not any('Human decision' in x.value for x in a.success)
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert a.session_state['cap_decision'][1].track=='result'
    h=a.session_state['cap_history'];assert len(h.records)==2
    a.radio(key='cap_stage').set_value('Test Information').run()
    a.radio(key='cap:scope').set_value('result').run()
    assert 'cap_decision' not in a.session_state and all(r.state=='stale' for r in h.records)


def test_both_draft_units_use_only_the_intended_track():
    case=both_case()
    assert view.draft_units(case.assay,'order')=='mg/dL'
    assert view.draft_units(case.assay,'result')=='mmol/L'
    a=case.assay.model_copy(update={'description':'[result]Units are mg/dL. Units are mmol/L.[/result]'})
    assert view.draft_units(a,'result')=='' and view.draft_units(a,'order')==''

from test_submission import request_fixture
from test_mapto_readiness import mapping,SOURCE
from test_search import search_settings


def test_both_new_term_packet_retains_result_scope_and_result_values(request_fixture,monkeypatch):
    from src.draft_readiness import DraftFacts,InvestigationConfirmation,ReadinessHistory,assess_readiness
    from src.submission import DraftRequest,DraftSession
    settings=request_fixture.settings;case=both_case()
    def isolated(settings,profile,name):
        return score_pool(profile,search_candidates(settings,SOURCE,profile.mapping_type,mode='code'),request_fixture.mapto.target_report.config),[]
    monkeypatch.setattr(svc,'discover',isolated)
    a=svc.analyze(case,settings,BothProvider());h=DecisionHistory()
    # Explicitly labeled simulated human investigation; not owner/clinical approval.
    receipt,context,links=svc.decide(case,a,settings,1,h,outcome=Outcome.CONSIDER_NEW_TERM,attested=True,rationale='AUTOMATED SYNTHETIC TEST bounded investigation only; not owner approval.')
    facts=DraftFacts(local_name=case.assay.local_name,description=case.assay.description,units=view.draft_units(case.assay,'result'))
    confirmation=InvestigationConfirmation(investigation_reviewed=True,mapto_reviewed=True,draft_appropriate=True,rationale='AUTOMATED SYNTHETIC TEST existing terms and direct targets differ; draft investigation warranted.')
    ready=ReadinessHistory();assert assess_readiness(context,h,links,facts,request_fixture.template,confirmation).draft_preparation_allowed
    ready.approve(context,h,links,facts,request_fixture.template,confirmation)
    packet=ready.for_draft(context,h,links,facts,request_fixture.template,confirmation,settings=settings)
    assert packet.track=='result'
    fields={f.template_column:f.value for f in packet.fields}
    assert fields['V']=='Sodium' and fields['W']=='substance concentration' and fields['K']=='mmol/L'
    draft=DraftSession().generate(DraftRequest(settings,context,h,ready,links,facts,request_fixture.template,confirmation))
    assert json.loads(draft.companion)['track']=='result'


def test_scope_label_refresh_explicitly_preserves_selected_raw_value_for_browser():
    a=start();assert a.radio(key='cap:scope').value=='result'
    # Emulate a session predating these display labels, preserving actual source data.
    a.session_state['cap_scope_label_revision']='prior labels'
    a.run()
    selector=a.radio(key='cap:scope')
    assert selector.value=='result' and a.session_state['cap_data']['scope']=='result'
    assert selector.proto.set_value and selector.proto.raw_value=='Component Code (Result)'
    assert selector.options==['Order Code','Component Code (Result)','Both — Order and Component']
