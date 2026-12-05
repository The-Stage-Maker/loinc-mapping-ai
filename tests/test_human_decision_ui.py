"""Automated Streamlit rendering and human actions with synthetic terminology only."""
from streamlit.testing.v1 import AppTest

def app():
    script='''
import streamlit as st
import sys
sys.path.insert(0,'tests')
from test_candidate_review import report,profile
from src.human_decision_ui import history,render_human_review
store=history();store.begin_render()
if st.checkbox('Show comparison',value=True,key='show'):
    render_human_review(report(),origin='manual_assertion')
store.end_render()
'''
    return AppTest.from_string(script).run()


def element(app,kind,suffix):
    return next(x for x in getattr(app,kind) if (x.key or '').endswith(suffix))


def test_initial_ui_does_not_assign_and_accept_requires_actions():
    a=app();assert not a.exception and not a.session_state['human_decision_history'].records
    assert element(a,'selectbox','_candidate').value is None
    element(a,'selectbox','_outcome').select('ACCEPT_EXISTING_CANDIDATE').run()
    element(a,'button','_record').click().run()
    assert a.error and not a.session_state['human_decision_history'].records
    element(a,'selectbox','_candidate').select('SYNTHETIC-A')
    element(a,'text_area','_rationale').input('Synthetic supported evidence matches the five core axes.')
    element(a,'checkbox','_confirmed').check()
    element(a,'button','_record').click().run()
    assert not a.exception and len(a.session_state['human_decision_history'].records)==1
    assert a.session_state['human_decision_history'].records[0].request.human_confirmed
    a.run();element(a,'button','_record').click().run()
    assert len(a.session_state['human_decision_history'].records)==1
    a.checkbox(key='show').uncheck().run()
    assert a.session_state['human_decision_history'].records[0].state=='stale'


def test_clarification_and_provisional_new_term_ui():
    a=app()
    element(a,'selectbox','_outcome').select('REQUEST_CLARIFICATION')
    element(a,'text_area','_rationale').input('Clarify the synthetic laboratory protocol.')
    element(a,'text_area','_needs').input('Confirm applicability of the assay method.')
    element(a,'button','_record').click().run()
    assert not a.exception and a.session_state['human_decision_history'].records[0].provisional
    element(a,'selectbox','_outcome').select('CONSIDER_NEW_TERM').run()
    assert any('Provisional consideration' in x.value for x in a.info)
    element(a,'button','_record').click().run()
    records=a.session_state['human_decision_history'].records
    assert len(records)==2 and records[0].state=='superseded' and not records[-1].submission_ready


def test_failed_provider_can_be_reviewed_manually_without_mock_fallback(monkeypatch):
    import src.catalog_review_ui as ui
    class Failing:
        def select_claims(self,snapshot):raise ValueError('Synthetic provider failure')
    monkeypatch.setattr(ui,'catalog_provider',lambda:Failing())
    script='''
import streamlit as st
import sys
sys.path.insert(0,'tests')
from test_candidate_review import report
from src.scoring_ui import render_scoring_report
from src.human_decision_ui import history
store=history();store.begin_render()
render_scoring_report(report())
store.end_render()
'''
    a=AppTest.from_string(script).run()
    a.button(key='catalog_review_result').click().run()
    assert not a.exception and any('provider failed' in x.value for x in a.info)
    element(a,'selectbox','_outcome').select('ACCEPT_EXISTING_CANDIDATE')
    element(a,'selectbox','_candidate').select('SYNTHETIC-A')
    element(a,'text_area','_rationale').input('Reviewed deterministic synthetic evidence without AI advice.')
    element(a,'checkbox','_confirmed').check();element(a,'button','_record').click().run()
    assert not a.exception
    assert a.session_state['human_decision_history'].records[-1].source.kind=='manual'
