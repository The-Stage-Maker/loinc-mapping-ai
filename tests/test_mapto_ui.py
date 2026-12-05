"""Automated offline UI actions with isolated SYNTHETIC relationships and template metadata."""
from streamlit.testing.v1 import AppTest
from test_search import search_settings
from test_mapto_readiness import mapping,source_report,blocked_review,template,A


def ui_app(mapping,monkeypatch):
    monkeypatch.setenv('LOINC_VERSION','9.99');monkeypatch.setenv('LOINC_SOURCE_DIR',str(mapping.source_dir));monkeypatch.setenv('LOINC_DB_PATH',str(mapping.db_path))
    monkeypatch.setattr('src.mapto_ui.inspect_template',lambda _:template())
    script='''
import streamlit as st
import sys
sys.path.insert(0,'tests')
from test_search import search_settings
from test_mapto_readiness import source_report
from src.config import load_settings
from src.human_decision_ui import history,render_human_review
from src.mapto_ui import readiness_history
store=history();store.begin_render()
render_human_review(source_report(load_settings()))
store.end_render();readiness_history().synchronize(store)
'''
    return AppTest.from_string(script).run()


def pick(a,kind,prefix,suffix):
    return next(x for x in getattr(a,kind) if (x.key or '').startswith(prefix) and x.key.endswith(suffix))


def test_multiple_target_ui_requires_deliberate_acceptance(mapping,monkeypatch):
    a=ui_app(mapping,monkeypatch);assert not a.exception
    assert any('direct relationships' in x.value for x in a.caption)
    assert not a.session_state['human_decision_history'].records
    p='human_manual_assertion_mapto:result_'
    pick(a,'selectbox',p,'_outcome').select('ACCEPT_EXISTING_CANDIDATE')
    pick(a,'selectbox',p,'_candidate').select(A)
    pick(a,'text_area',p,'_rationale').input('Automated synthetic reviewer inspected independently matched axes.')
    pick(a,'checkbox',p,'_confirmed').check();pick(a,'button',p,'_record').click().run()
    assert not a.exception
    records=a.session_state['human_decision_history'].records
    assert len(records)==1 and records[0].scope=='manual_assertion_mapto:result'
    assert not records[0].provisional and not records[0].submission_ready
    assert any('EXISTING_ELIGIBLE_CANDIDATE' in x.value for x in a.info)


def test_ui_protected_draft_approval_and_stale_units(mapping,monkeypatch):
    blocked_review(mapping,monkeypatch)
    a=ui_app(mapping,monkeypatch);assert not a.exception
    p='human_manual_assertion:result_';d='draft_manual_assertion:result_'
    assert pick(a,'button',d,'_approve').disabled
    pick(a,'selectbox',p,'_outcome').select('CONSIDER_NEW_TERM')
    pick(a,'text_area',p,'_rationale').input('Automated synthetic investigation warrants provisional draft consideration.')
    pick(a,'button',p,'_record').click().run()
    pick(a,'text_input',d,'_name').input('Synthetic glucose draft')
    pick(a,'text_area',d,'_description').input('Synthetic assay with reviewed core semantic meaning.')
    pick(a,'text_input',d,'_units').input('mg/dL')
    for suffix in ['_investigation','_mapto','_appropriate']:pick(a,'checkbox',d,suffix).check()
    pick(a,'text_area',d,'_rationale').input('Automated synthetic confirmation supports preparation after this bounded investigation.')
    a.run();assert not a.exception and not pick(a,'button',d,'_approve').disabled
    pick(a,'button',d,'_approve').click().run();assert not a.exception
    records=a.session_state['draft_readiness_history'].records
    assert len(records)==1 and records[0].state=='current'
    a.run();assert len(a.session_state['draft_readiness_history'].records)==1
    pick(a,'text_input',d,'_units').input('mmol/L').run()
    assert not a.exception and pick(a,'button',d,'_approve').disabled
    assert a.session_state['draft_readiness_history'].records[0].state=='stale'
