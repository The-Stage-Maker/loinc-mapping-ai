"""Actual Streamlit execution on synthetic fixtures; sockets forbidden."""
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr('socket.socket.connect',lambda *a,**k:(_ for _ in ()).throw(AssertionError('No network')))
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false');monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')

def button(app,key):return next(x for x in app.button if x.key==key)
def select(app,key):return next(x for x in app.selectbox if x.key==key)
def field(app,key):return next(x for x in app.text_input if x.key==key)

def loaded(name):
    app=AppTest.from_file(str(Path('app_v2_1.py').resolve())).run(timeout=20)
    assert not app.exception
    select(app,'v21_case').select(name).run();button(app,'v21_load').click().run()
    button(app,'v21_analyze').click().run();assert not app.exception
    return app

@pytest.mark.parametrize('name',['normal','missing','contradictory'])
def test_actual_v21_app_normal_missing_conflicting(name):
    app=loaded(name)
    assert select(app,'semantic_version').value=='V2.1' and select(app,'v21_mode').value=='Mock Mode'
    for box in list(app.checkbox):
        if box.key and '_confirm_' in box.key:box.check()
    app.run();search=next(x for x in app.button if x.key and x.key.endswith('_search') and x.key.startswith('v21_'));search.click().run(timeout=20)
    assert not app.exception
    result=app.session_state['v21_results_result'][1]
    assert result['comparison'].component.value=='Zinc'
    if name=='normal':assert result['scoring'].shortlist
    else:assert not result['scoring'].shortlist and any('Clarify' in x.value for x in app.info)
    if name=='contradictory':assert result['comparison'].property.value is None
    assert result['assigned_code'] is None


def test_source_and_profile_edits_invalidate_and_failure_manual_fallback():
    app=loaded('normal')
    for box in list(app.checkbox):
        if box.key and '_confirm_' in box.key:box.check()
    app.run();next(x for x in app.button if x.key and x.key.startswith('v21_') and x.key.endswith('_search')).click().run(timeout=20)
    assert not app.exception
    field(app,'v21_input_specimen').set_value('urine').run()
    assert 'v21_results_result' not in app.session_state
    button(app,'v21_analyze').click().run()
    assert any('manual' in x.value.casefold() for x in app.error)
    assert any('Manual search fallback' in x.label for x in app.tabs)


def test_live_locked_no_ledger_write():
    app=loaded('normal');select(app,'v21_mode').select('OpenAI Live Mode').run()
    assert button(app,'v21_analyze').disabled
    assert not app.exception


def searched_normal():
    app=loaded('normal')
    for box in list(app.checkbox):
        if box.key and '_confirm_' in box.key:box.check()
    app.run();next(x for x in app.button if x.key and x.key.startswith('v21_') and x.key.endswith('_search')).click().run(timeout=20)
    assert not app.exception
    return app


def suffix(app,kind,end):return next(x for x in getattr(app,kind) if x.key and x.key.endswith(end))


def test_v21_candidate_review_human_accept_and_source_edit_stale():
    app=searched_normal()
    app.button(key='catalog_review_result').click().run(timeout=20)
    assert not app.exception
    report=app.session_state['v21_results_result'][1]['scoring'];code=report.shortlist[0].candidate.loinc_num
    # Deliberate AUTOMATED TEST reviewer actions, not owner or clinical approval.
    suffix(app,'selectbox','_outcome').select('ACCEPT_EXISTING_CANDIDATE').run()
    suffix(app,'selectbox','_candidate').select(code)
    suffix(app,'text_area','_rationale').input('AUTOMATED TEST confirmation of synthetic source evidence, not clinical approval.')
    suffix(app,'checkbox','_confirmed').check();suffix(app,'button','_record').click().run(timeout=20)
    assert not app.exception
    record=app.session_state['human_decision_history'].records[-1]
    assert record.request.candidate_code==code and app.session_state['human_decision_history'].contexts[record.scope].profile_provenance.prompt_version.endswith('v2.1')
    assert record.state=='current' and not record.submission_ready
    next(x for x in app.text_area if x.key=='v21_input_description').set_value('Changed synthetic description').run(timeout=20)
    assert app.session_state['human_decision_history'].records[-1].state=='stale'
    assert not app.get('download_button')


def test_profile_edit_clears_confirmation_comparison_and_download():
    import json
    app=searched_normal();editor=next(x for x in app.text_area if x.key and x.key.startswith('v21_edit_'))
    value=json.loads(editor.value);value['profiles'][0]['readings'][0]['meaning']['value']='Different synthetic analyte'
    editor.set_value(json.dumps(value)).run();assert not app.exception
    assert not any(x.key and x.key.endswith('_record') for x in app.button)
    app.button(key='v21_apply').click().run(timeout=20)
    assert not app.exception
    assert all(not x.value for x in app.checkbox if x.key and '_confirm_' in x.key)
    assert not app.get('download_button')


def test_missing_information_cannot_enable_new_term_workbook():
    app=loaded('missing')
    for box in list(app.checkbox):
        if box.key and '_confirm_' in box.key:box.check()
    app.run();next(x for x in app.button if x.key and x.key.startswith('v21_') and x.key.endswith('_search')).click().run(timeout=20)
    suffix(app,'selectbox','_outcome').select('CONSIDER_NEW_TERM').run()
    suffix(app,'text_area','_rationale').input('AUTOMATED TEST provisional consideration; missing specimen must still block drafting.')
    suffix(app,'button','_record').click().run(timeout=20)
    assert not app.exception
    record=app.session_state['human_decision_history'].records[-1]
    assert record.provisional and not record.submission_ready
    assert not any(x.label=='Generate verified DRAFT' for x in app.button)
    assert not app.get('download_button')
