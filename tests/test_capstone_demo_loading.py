"""Client-update regression, not a claim of actual browser verification."""
from pathlib import Path
import socket
import pytest
from streamlit.testing.v1 import AppTest
from src.capstone.demo import data,TEXT

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('External requests prohibited')
    monkeypatch.setattr(socket.socket,'connect',deny)
    monkeypatch.setattr(socket,'getaddrinfo',deny)


def test_exact_load_then_analyze_with_browser_widget_round_trip():
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    before=a._tree.get_widget_states()
    a.button[0].click().run(timeout=20)
    assert not a.exception and not a.error
    name=a.text_input(key='cap:name');directory=a.text_area(key='cap:directory')
    assert name.value==data()['name'] and directory.value==TEXT
    # These wire instructions, not backend defaults, populate mounted browser fields.
    assert name.proto.set_value and name.proto.value==data()['name']
    assert directory.proto.set_value and directory.proto.value==TEXT
    states=a._tree.get_widget_states()
    fields={x.proto.id:x for x in list(a.text_input)+list(a.text_area)}
    for state in states.widgets:
        original=next((old for old in before.widgets if old.id==state.id),None)
        widget=fields.get(state.id)
        if widget is not None and original is not None:
            if widget.proto.set_value:state.string_value=widget.proto.value
            else:state.CopyFrom(original) # mirrors unchanged browser text, exposes old failure
        if state.id==a.button(key='cap_analyze').proto.id:state.trigger_value=True
        if state.id==a.button[0].proto.id:state.trigger_value=False
    a._run(states,timeout=25)
    assert not a.exception and not a.error
    assert a.radio(key='cap_stage').value=='Mapping Results'
    analysis=a.session_state['cap_analysis'];report=analysis.tracks[0][0]
    best=report.shortlist[0]
    assert best.candidate.loinc_num=='2345-7' and best.candidate.status=='ACTIVE'
    assert best.weighted_score==92 and best.compared_axes==5
    assert any('Source: “' in x.value for x in a.caption)
    alternatives=[x for x in report.shortlist[1:] if x.candidate.loinc_num!='2345-7']
    assert all(x.eligible_for_shortlist for x in alternatives) # never pad with weak terms
    assert any(x.label=='Closest terms requiring clarification or unsuitable terms' for x in a.expander)
    assert next(x for x in a.selectbox if x.label=='Decision').value=='Accept selected code'
    assert next(x for x in a.selectbox if x.label=='Selected mapping').value=='2345-7'
    assert a.button(key='cap_decide').disabled and 'cap_decision' not in a.session_state
    assert not any(x.label.startswith('Checked ') for x in a.checkbox)


def test_loading_over_edited_live_inputs_visibly_resets_exact_demo():
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    a.text_input(key='cap:name').input('Different synthetic input').run()
    a.text_area(key='cap:directory').input('Unsupported synthetic text').run()
    a.text_input(key='cap:method').input('Unrelated method').run()
    a.radio(key='cap:mode').set_value('Live').run()
    a.button[0].click().run()
    assert a.radio(key='cap:mode').value=='Demo'
    assert a.text_input(key='cap:method').value=='' and a.text_input(key='cap:method').proto.set_value
    assert a.text_input(key='cap:name').proto.value==data()['name']
    a.button(key='cap_analyze').click().run(timeout=25)
    assert not a.exception and not a.error and a.session_state['cap_analysis'].tracks[0][0].shortlist
