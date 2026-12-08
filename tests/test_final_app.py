"""Actual final Streamlit workflows; AUTOMATED TEST actions, no owner approval."""
import json
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr('socket.socket.connect',lambda *a,**k:(_ for _ in ()).throw(AssertionError('Offline')))
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false');monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')

def app(name='normal'):
    a=AppTest.from_file(str(Path('app_final.py').resolve())).run(timeout=20)
    a.selectbox(key='final_case').select(name).run();a.button(key='final_load').click().run()
    a.button(key='final_extract').click().run();assert not a.exception
    return a

def confirm(a):
    for x in list(a.checkbox):
        if x.key and x.key.endswith('_confirmed') and x.key.startswith('final_'):x.check()
    a.run();return a

def investigate(a):
    keys=[x.key for x in a.button if x.key and x.key.startswith('final_action_') and x.key.endswith('_save')]
    for key in keys:
        prefix=key[:-5]
        a.text_area(key=prefix+'_why').input('AUTOMATED TEST full-text expert investigation compared this caution with original source evidence, not clinical approval.')
        field=a.selectbox(key=prefix+'_field').value
        a.text_input(key=prefix+'_quote').input('serum or plasma' if field=='specimen' else '')
        a.selectbox(key=prefix+'_material').select('No — only the independently established caution')
        a.checkbox(key=prefix+'_attested').check()
        a.button(key=key).click().run(timeout=20)
        assert not a.exception
    return a

def search(a):
    next(x for x in a.button if x.key and x.key.startswith('final_') and x.key.endswith('_search')).click().run(timeout=20)
    assert not a.exception;return a

@pytest.mark.parametrize('name',['normal','missing','contradictory'])
def test_final_actual_workflows(name):
    a=confirm(app(name));search(a)
    assert a.session_state['final_result_result'][1]['report'].profile.component.value=='Zinc'
    assert not any(x.key and x.key.endswith('_record') for x in a.button)
    investigate(a);search(a)
    result=a.session_state['final_result_result'][1]
    if name=='normal':
        assert result['report'].shortlist[0].weighted_score==92
        a.button(key='catalog_review_result').click().run(timeout=20);assert not a.exception
        outcome=next(x for x in a.selectbox if x.key and x.key.endswith('_outcome'));outcome.select('ACCEPT_EXISTING_CANDIDATE').run()
        code=result['report'].shortlist[0].candidate.loinc_num
        next(x for x in a.selectbox if x.key and x.key.endswith('_candidate')).select(code)
        next(x for x in a.text_area if x.key and x.key.endswith('_rationale')).input('AUTOMATED TEST reviewed source evidence for educational candidate acceptance only.')
        next(x for x in a.checkbox if x.key and x.key.endswith('_confirmed') and x.key.startswith('human_')).check()
        next(x for x in a.button if x.key and x.key.endswith('_record')).click().run(timeout=20)
        assert a.session_state['human_decision_history'].records[-1].state=='current'
        a.text_area(key='final_input_description').input('Changed synthetic source description').run(timeout=20)
        assert a.session_state['human_decision_history'].records[-1].state=='stale'
    else:
        assert not result['report'].shortlist and not a.get('download_button')
    if name=='contradictory':
        assert result['report'].profile.property.value is None
        assert any('MCnc' in x.value or 'SCnc' in x.value for x in a.markdown)


def test_failure_manual_recovery_no_hidden_substitution():
    a=app();a.text_input(key='final_input_local_name').input('Edited unsupported synthetic example').run()
    a.button(key='final_extract').click().run();assert a.error and 'final_review' not in a.session_state
    a.button(key='final_manual').click().run();assert not a.exception
    assert a.session_state['final_review'].manual and all(r.meaning.state=='unknown' for r in a.session_state['final_review'].current.response.profiles[0].readings)
    # Exercise actual field correction on manual source; confirmation still separate.
    apply=next(x for x in a.button if x.key and x.key.endswith('component_apply'));prefix=apply.key[:-6]
    a.selectbox(key=prefix+'_state').select('known')
    a.text_input(key=prefix+'_value').input('Zinc')
    a.text_area(key=prefix+'_quote').input('Zinc')
    apply.click().run();assert not a.exception
    assert a.session_state['final_review'].current.response.profiles[0].by_axis()['component'].value=='Zinc'
    assert all(not x.value for x in a.checkbox if x.key and x.key.endswith('_confirmed'))


def test_live_locked_and_no_primary_json_editor():
    a=app();a.selectbox(key='final_mode').select('Live — locked').run()
    assert a.button(key='final_extract').disabled
    assert not any('JSON' in x.label for x in a.text_area)

from test_search import search_settings
from test_mapto_readiness import mapping,SOURCE
from test_submission import request_fixture


def test_actual_final_mapto_and_protected_draft_workflow(request_fixture,monkeypatch):
    # Isolated SYNTHETIC database/template; this is not official mapping evidence.
    settings=request_fixture.settings
    monkeypatch.setattr('src.config.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr('src.mapto_ui.load_settings',lambda *a,**k:settings)
    a=investigate(confirm(app()))
    next(x for x in a.selectbox if x.key and x.key.endswith('_searchmode')).select('code')
    next(x for x in a.text_input if x.key and x.key.endswith('_query') and x.key.startswith('final_')).input(SOURCE)
    search(a)
    assert any('never automatic replacement' in x.label for x in a.expander)
    assert not a.session_state['human_decision_history'].records
    # Actual AUTOMATED TEST human controls, never owner approval.
    out=next(x for x in a.selectbox if x.key and x.key.startswith('human_extraction_review:') and x.key.endswith('_outcome'))
    out.select('CONSIDER_NEW_TERM').run()
    next(x for x in a.text_area if x.key and x.key.startswith('human_extraction_review:') and x.key.endswith('_rationale')).input('AUTOMATED TEST bounded source and replacement investigation, not clinical approval.')
    next(x for x in a.button if x.key and x.key.startswith('human_extraction_review:') and x.key.endswith('_record')).click().run(timeout=20)
    for suffix in ('_investigation','_mapto','_appropriate'):
        next(x for x in a.checkbox if x.key and x.key.startswith('draft_extraction_review:') and x.key.endswith(suffix)).check()
    next(x for x in a.text_area if x.key and x.key.startswith('draft_extraction_review:') and x.key.endswith('_rationale')).input('AUTOMATED TEST confirmed bounded investigation and protected draft preparation only.')
    a.run();approval=next(x for x in a.button if x.key and x.key.startswith('draft_extraction_review:') and x.key.endswith('_approve'))
    assert not approval.disabled
    approval.click().run(timeout=20)
    next(x for x in a.button if x.label=='Generate verified DRAFT').click().run(timeout=20)
    assert not a.exception and len(a.get('download_button'))==2
    a.text_area(key='final_input_description').input('Changed synthetic source; withdraw draft availability').run(timeout=20)
    assert not a.get('download_button')


def test_manual_recovery_cannot_delete_same_source_concerns():
    a=app();old=a.session_state['final_review']
    a.button(key='final_manual').click().run()
    r=a.session_state['final_review'];assert r.original==old.original and r.manual
    assert r.current.response.profiles[0].notices==old.current.response.profiles[0].notices


def test_unsaved_field_edit_immediately_withdraws_comparison():
    a=search(investigate(confirm(app())))
    key=next(x.key for x in a.text_input if x.key and x.key.endswith('component_value'))
    a.text_input(key=key).input('Unapplied different entity').run(timeout=20)
    assert 'final_result_result' not in a.session_state
    assert not any(x.key and x.key.endswith('_record') for x in a.button)
    assert not a.get('download_button')
    assert any('Unapplied' in x.value for x in a.info)
