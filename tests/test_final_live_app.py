"""Actual final UI with temporary synthetic grants/ledger and intercepted clients only."""
from dataclasses import replace
from pathlib import Path
import json,socket
import pytest
from streamlit.testing.v1 import AppTest
from src.config import load_settings
from src.final_live import ui,service as live
from src.final_live.providers import extraction_plan,review_plan
from src.claim_catalog import _all_selection
from src.semantic_extraction_v2_1.providers import development_cases
from src.semantic_extraction_v2_1.contracts import Response
from evaluation.live.authorization import readonly_rows
from test_final_live import setup,approve
from test_openai_provider import FakeClient,api_response
from test_workspace_app import attest,confirm,investigate,stage,search

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('No external requests')
    monkeypatch.setattr(socket.socket,'connect',no);monkeypatch.setattr(socket,'getaddrinfo',no)
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-final-ui-test-key')


def manual_response():
    data=next(c['response'].model_dump(mode='json') for c in development_cases() if c['id']=='normal')
    for r in data['profiles'][0]['readings']:
        m=r['meaning']
        if m['state']=='known':
            m['evidence']['source_field']='description'
            m['evidence']['text']='Method is not clinically distinguishing.' if r['axis']=='method_applicability' else m['value']
    return Response.model_validate(data)


def app_with_fake(setup,monkeypatch,existing=True):
    runtime,_=setup;fake=FakeClient(api_response(manual_response()));runtime=replace(runtime,client_factory=fake.factory)
    settings=load_settings().model_copy(update={'project_root':runtime.root,'openai':runtime.base_settings})
    monkeypatch.setattr('src.config.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr('src.mapto_ui.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr(ui,'runtime_for',lambda _:runtime)
    a=AppTest.from_file(str(Path('app_live_ready.py').resolve())).run(timeout=20)
    assert a.radio(key='final_ai_mode').value=='Demo' and not fake.calls
    if existing:
        a.radio(key='ui:input:workflow').set_value('Existing Mapping Review').run()
        a.text_input(key='ui:input:code').input('5763-8').run()
    a.text_input(key='ui:input:name').input('Synthetic Zinc final manual UI case')
    a.text_area(key='ui:input:directory').input('Zinc mass concentration, point in time, quantitative. Method is not clinically distinguishing.')
    a.text_area(key='ui:input:insert').input('Specimen is serum or plasma.')
    a.text_area(key='ui:input:extra').input('Synthetic development evidence; no patient data.').run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.exception and not a.error
    a.radio(key='final_ai_mode').set_value('Live').run(timeout=20)
    return a,runtime,fake,settings


def approved_extract(a,runtime,fake):
    b=a.session_state['ws_bundle'];plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    next(c for c in a.checkbox if c.label.startswith('I consent to send this test information')).check().run()
    assert not a.button(key='ws_analyze').disabled
    a.button(key='ws_analyze').click().run(timeout=20)
    assert not a.exception and not a.error and len(fake.calls)==1
    assert a.session_state['ws_review'].current.mode=='live'
    assert not a.session_state['ws_confirm'].get('result',{})
    return a


def test_default_disabled_states_and_exact_plain_language_copy():
    a=AppTest.from_file(str(Path('app_live_ready.py').resolve())).run(timeout=20)
    assert a.radio(key='final_ai_mode').value=='Demo'
    assert a.text_input(key='ui:input:url').label=='Test Page Link'
    assert a.text_input(key='ui:input:url').placeholder=='Paste the link to the test page here'
    assert a.button(key='ws_import_locked').label=='Import Test Information' and a.button(key='ws_import_locked').disabled
    assert any('Search for your test, open its detail page, and copy the link below.'==c.value for c in a.caption)
    assert any('Online import is currently unavailable. Please use Manual Entry below.'==x.value for x in a.info)
    assert any(x.label=='Try a Sample Test (Demo)' for x in a.expander)
    assert a.text_area(key='ui:input:insert').label=='Reagent Package Insert (Optional)'


def test_manual_sources_live_boundary_no_grant_or_consent_means_no_client(setup,monkeypatch):
    a,runtime,fake,_=app_with_fake(setup,monkeypatch)
    assert a.button(key='ws_analyze').disabled and not fake.options
    next(c for c in a.checkbox if c.label.startswith('I consent to send this test information')).check().run()
    assert a.button(key='ws_analyze').disabled and not fake.calls
    stage(a,0);stage(a,1);assert not fake.calls
    assert len(readonly_rows(runtime.base_settings.ledger_path))==29


def test_actual_live_extraction_review_retention_and_stale_state(setup,monkeypatch):
    a,runtime,fake,settings=app_with_fake(setup,monkeypatch);approved_extract(a,runtime,fake)
    b=a.session_state['ws_bundle'];assert '5763-8' not in fake.calls[0]['input'][1]['content']
    assert len(b.receipt.source_documents)==3
    a=investigate(confirm(a));stage(a,2)
    next(x for x in a.text_input if x.label=='Search Keywords').input('Zinc')
    a.button(key='ws_find').click().run(timeout=20)
    saved=a.session_state['ws_results']['result'][1]
    assert saved['existing'].comparison.shortlist[0].weighted_score==92
    stage(a,3);assert a.button(key='final_live_catalog').disabled
    r=a.session_state['ws_review'];parent=a.session_state['final_live_parent'];snapshot=live.catalog_context(b,r,saved)
    plan,_=review_plan(b,r,snapshot,runtime.base_settings,parent.request_key);approve(runtime,plan,parent=parent.request_key)
    fake.response=api_response(_all_selection(snapshot))
    next(c for c in a.checkbox if c.label.startswith('I consent to send the reviewed characteristics')).check().run()
    assert not a.button(key='final_live_catalog').disabled
    a.button(key='final_live_catalog').click().run(timeout=20)
    assert not a.exception and len(fake.calls)==2
    assert not a.session_state['human_decision_history'].records
    # Rerun/navigation do not send again; accepted advisory still displayed after grant is spent.
    a.run();stage(a,1);stage(a,3)
    assert len(fake.calls)==2 and any('INTERCEPTED OpenAI Candidate Review V2' in x.value for x in a.caption)
    next(x for x in a.radio if x.label=='Decision subject').set_value('current').run()
    next(x for x in a.selectbox if x.label=='Your decision').select('Retain current mapping').run()
    next(x for x in a.selectbox if x.label=='Candidate to accept').select('5763-8')
    next(x for x in a.checkbox if x.label.startswith('I accept this code')).check()
    next(x for x in a.text_area if x.label=='Decision rationale').input('AUTOMATED TEST source-supported retention only, not owner or clinical approval.')
    a.button(key='ws_record_decision').click().run(timeout=20)
    assert not a.exception and a.session_state['human_decision_history'].records[-1].state=='current'
    stage(a,0);a.text_area(key='ui:input:extra').input('Changed synthetic input').run();stage(a,3)
    assert a.session_state['human_decision_history'].records[-1].state=='stale' and not a.get('download_button')
    assert len(fake.calls)==2 and len(readonly_rows(runtime.base_settings.ledger_path))==31


def test_failed_live_output_manual_recovery_no_demo_substitution(setup,monkeypatch):
    a,runtime,fake,_=app_with_fake(setup,monkeypatch)
    b=a.session_state['ws_bundle'];plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    fake.response.output[0].content[0].text='{}'
    next(c for c in a.checkbox if c.label.startswith('I consent to send this test information')).check().run()
    a.button(key='ws_analyze').click().run(timeout=20)
    assert a.error and a.session_state['ws_review'] is None and len(fake.calls)==1
    a.run();assert a.button(key='ws_analyze').disabled
    a.button(key='ws_manual').click().run(timeout=20)
    assert a.session_state['ws_review'].manual and len(fake.calls)==1
    assert all(m.meaning.state=='unknown' for m in a.session_state['ws_review'].current.response.profiles[0].readings)


def test_source_change_revokes_unspent_exact_live_permission(setup,monkeypatch):
    a,runtime,fake,_=app_with_fake(setup,monkeypatch)
    b=a.session_state['ws_bundle'];plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    stage(a,0);a.text_area(key='ui:input:extra').input('Different synthetic evidence').run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    next(c for c in a.checkbox if c.label.startswith('I consent to send this test information')).check().run()
    assert a.button(key='ws_analyze').disabled and not fake.calls
