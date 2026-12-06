"""Actual Streamlit actions with isolated synthetic guards and source fixtures."""
import pytest
from streamlit.testing.v1 import AppTest
from test_search import search_settings
from test_mapto_readiness import mapping
from test_submission import request_fixture
from src.submission import SubmissionError


def ui(request_fixture,monkeypatch):
    # Build current controller-side guard inputs in Python, never from model output.
    import src.submission_ui as mod
    monkeypatch.setattr(mod,'_synthetic_request',request_fixture,raising=False)
    return AppTest.from_string('''
import streamlit as st
import src.submission_ui as ui
ui.render_submission(ui._synthetic_request)
''').run()


def test_explicit_generate_verified_download_duplicate_and_stale(request_fixture,monkeypatch):
    a=ui(request_fixture,monkeypatch);assert not a.exception
    assert not a.get('download_button') and not a.session_state['verified_draft_session'].materials
    button=next(x for x in a.button if x.label=='Generate verified DRAFT');button.click().run()
    assert not a.exception and len(a.get('download_button'))==2
    store=a.session_state['verified_draft_session'];first=next(iter(store.materials.values()))
    a.run();assert next(iter(a.session_state['verified_draft_session'].materials.values())).filename==first.filename
    next(x for x in a.button if x.label=='Generate verified DRAFT').click().run()
    assert next(iter(a.session_state['verified_draft_session'].materials.values())).filename==first.filename
    request_fixture.readiness.records.clear();a.run()
    assert not a.exception and not a.get('download_button') and not a.session_state['verified_draft_session'].materials


def test_ui_verification_failure_withholds_download(request_fixture,monkeypatch):
    def fail(*a,**kw):raise ValueError('PRIVATE synthetic failure')
    monkeypatch.setattr('src.submission.verify_probe',fail)
    a=ui(request_fixture,monkeypatch)
    next(x for x in a.button if x.label=='Generate verified DRAFT').click().run()
    assert not a.exception and a.error and not a.get('download_button')
    assert all('PRIVATE' not in x.value for x in a.error)
