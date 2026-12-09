"""Measured UI control actions on the same synthetic case; not timing/productivity evidence."""
from dataclasses import replace
from pathlib import Path
from collections import Counter
import json,os,socket
from streamlit.testing.v1 import AppTest
from test_final_live import setup,approve
from test_openai_provider import FakeClient,api_response
from src.capstone.demo import data,response
from src.final_live import ui as old_ui
from src.final_live.providers import extraction_plan
from src.config import load_settings


def test_same_case_mandatory_interactions(setup,monkeypatch,tmp_path):
    def deny(*a,**k):raise AssertionError('Network prohibited')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC INTERCEPTED UI TEST KEY')
    runtime,_=setup;fake=FakeClient(api_response(response()));runtime=replace(runtime,client_factory=fake.factory)
    settings=load_settings().model_copy(update={'project_root':runtime.root,'openai':runtime.base_settings})
    monkeypatch.setattr('src.config.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr('src.mapto_ui.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr(old_ui,'runtime_for',lambda _:runtime)
    a=AppTest.from_file(str(Path('app_live_ready.py').resolve())).run(timeout=20)
    a.radio(key='final_ai_mode').set_value('Live').run() # operator mode setup excluded
    prior=[]
    def record(kind,label):prior.append({'kind':kind,'label':label})
    a.radio(key='ui:input:workflow').set_value('Existing Mapping Review').run();record('selection','objective')
    for key,text in [('code','2345-7'),('name',data()['name'])]:a.text_input(key='ui:input:'+key).input(text).run();record('text_entry',key)
    a.text_area(key='ui:input:directory').input(data()['directory']).run();record('text_entry','directory')
    for key in ['independent','scope_checked']:a.checkbox(key='ui:input:'+key).check().run();record('confirmation',key)
    a.text_input(key='ui:input:source_rationale').input('AUTOMATED TEST source review only; no clinical or owner approval.').run();record('text_entry','source rationale')
    a.button(key='ws_prepare').click().run();record('action','confirm sources')
    plan,_=extraction_plan(a.session_state['ws_bundle'],runtime.base_settings);approve(runtime,plan)
    next(x for x in a.checkbox if x.label.startswith('I consent to send this test information')).check().run();record('confirmation','external transfer consent')
    a.button(key='ws_analyze').click().run(timeout=25);record('action','analyze')
    for x in list(a.checkbox):
        if x.label.startswith('Checked ') and not x.disabled:x.check();record('confirmation',x.label)
    a.run()
    for key in [x.key for x in a.button if x.key and x.key.startswith('ws_concern_')]:
        idx=key.split('_')[-1]
        controls=[x for x in a.selectbox if x.key and 'concern'+idx in x.key]
        next(x for x in controls if x.label=='Use existing verified evidence').select(0);record('investigation_control','citation')
        next(x for x in controls if x.label=='Your finding').select('Source evidence supports the interpretation');record('investigation_control','finding')
        next(x for x in a.text_area if x.key and 'concern'+idx+'why' in x.key).input('AUTOMATED TEST full explanation checked against source, no unresolved material concern.');record('text_entry','investigation rationale')
        next(x for x in a.checkbox if x.key and 'concern'+idx+'attest' in x.key).check();record('confirmation','investigation attestation')
        a.button(key=key).click().run();record('investigation_control','record investigation')
    a.radio(key='ws_stage').set_value('3 · Compare').run();record('navigation','Compare')
    assert not a.exception, [x.message for x in a.exception]
    assert a.session_state['ws_review'] is not None, [x.value for x in a.error]
    next(x for x in a.text_input if x.label=='Search Keywords').input('glucose').run();record('text_entry','search keywords')
    a.button(key='ws_find').click().run(timeout=25);record('action','find')
    assert a.session_state['ws_results']['result'][1]['existing'].comparison.shortlist[0].candidate.loinc_num=='2345-7'
    a.radio(key='ws_stage').set_value('4 · Decision').run();record('navigation','Decision')
    next(x for x in a.radio if x.label=='Decision subject').set_value('current').run();record('selection','current mapping')
    next(x for x in a.selectbox if x.label=='Your decision').select('Retain current mapping').run();record('selection','outcome')
    next(x for x in a.selectbox if x.label=='Candidate to accept').select('2345-7');record('selection','selected code')
    next(x for x in a.checkbox if x.label.startswith('I accept this code')).check();record('confirmation','final acceptance')
    next(x for x in a.text_area if x.label=='Decision rationale').input('AUTOMATED TEST supported mapping retained; not owner or clinical approval.');record('text_entry','decision rationale')
    a.button(key='ws_record_decision').click().run(timeout=25);record('action','record decision')
    assert not a.exception and not a.error and len(fake.calls)==1
    assert a.session_state['human_decision_history'].records[-1].request.candidate_code=='2345-7'
    b=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20);new=[]
    b.radio(key='cap:workflow').set_value('Review an Existing Mapping').run();new.append({'kind':'selection','label':'objective'})
    for key,text in [('name',data()['name']),('code','2345-7')]:b.text_input(key='cap:'+key).input(text).run();new.append({'kind':'text_entry','label':key})
    b.text_area(key='cap:directory').input(data()['directory']).run();new.append({'kind':'text_entry','label':'directory'})
    b.button(key='cap_analyze').click().run(timeout=25);new.append({'kind':'action','label':'analyze and find'})
    b.checkbox[0].check().run();new.append({'kind':'confirmation','label':'decision-level review'})
    b.button(key='cap_decide').click().run(timeout=25);new.append({'kind':'action','label':'record decision'})
    assert not b.exception and not b.error and b.session_state['cap_decision'][0].selected_code=='2345-7'
    result={'purpose':'Synthetic actual AppTest interaction accounting; not measured owner usability/productivity','case':'Same synthetic Glucose source, Existing Mapping Review,2345-7,Result','counting_unit':'one filled text field, changed selector, checkbox action, navigation or button activation; evidence reading/time not quantified','excluded':'operator permission preparation/mode setup, default Result scope, optional exception controls, browser actions and internal operations','historical':{'actions':prior,'counts':dict(Counter(x['kind'] for x in prior)),'total':len(prior),'investigation_forms':2},'capstone_Demo':{'actions':new,'counts':dict(Counter(x['kind'] for x in new)),'total':len(new),'investigation_forms':0},'external_consent':'Historical intercepted Live path includes1; capstone Demo needs0. A future Live path requires separate consent; not measured here.','repeated_source_entry':0,'times_or_productivity_gains':'NOT_MEASURED'}
    assert len(new)==7 and len(prior)==36
    output=Path(os.environ.get('CAPSTONE_COUNTS_PATH',str(tmp_path/'counts.json')));output.write_text(json.dumps(result,indent=2)+'\n')
