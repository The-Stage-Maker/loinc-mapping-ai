"""Presentation regressions only; synthetic test decisions are not owner approval."""
import socket
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from test_workflow_resolution import fresh
from test_professional_presentation import assert_clean,professional_text
from src.workflow_information import presentation as design

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('Network not authorized')
    monkeypatch.setattr(socket.socket,'connect',deny)
    monkeypatch.setattr(socket,'getaddrinfo',deny)

def app(index=None,entry='app_capstone_information.py'):
    a=AppTest.from_file(str(Path(entry).resolve()))
    if index is not None:
        c,b=fresh(index)
        for k,v in {'cap_case':c,'cap_analysis':b,'cap_stage':'Mapping Results'}.items():a.session_state[k]=v
    return a.run(timeout=30)

def test_exact_demo_single_entry_and_deliberate_decision():
    a=app()
    assert not any('Discover by test name' in x.label for x in a.button)
    next(x for x in a.button if x.label=='Load synthetic glucose example').click().run()
    assert a.text_input(key='cap:name').value and a.text_area(key='cap:directory').value
    a.button(key='cap_analyze').click().run(timeout=30)
    assert '2345-7' in assert_clean(a)
    assert not any(x.label=='Selected mapping' for x in a.selectbox)
    assert a.button(key='cap_decide').disabled
    next(x for x in a.checkbox if x.key.startswith('cap_attested_')).check().run()
    a.button(key='cap_decide').click().run(timeout=30)
    assert a.session_state['cap_decision'][0].selected_code=='2345-7' # AUTOMATED TEST only
    a.radio(key='cap_stage').set_value('Test Information').run()
    a.text_area(key='cap:extra').input('Changed evidence').run()
    assert 'cap_analysis' not in a.session_state and 'cap_decision' not in a.session_state

@pytest.mark.parametrize('index',[0,1,2,3,4,5])
def test_fresh_safety_and_progressive_disclosure(index):
    a=app(index);text=assert_clean(a)
    choices=next(x for x in a.selectbox if x.label=='Decision').options
    if index in (0,1,4):assert any(x in choices for x in ('Accept recommendation','Retain current mapping'))
    else:assert not any(x in choices for x in ('Accept recommendation','Retain current mapping','Consider a new LOINC term')) if index==5 else 'Accept recommendation' not in choices
    if index==1:assert 'Retain current mapping' in choices and '3094-0' in text
    if index==3:assert 'conflicting' in text or 'contradictory' in text
    assert not a.get('download_button')
    assert 'Quote the original test information' not in text
    assert any(e.label=='Correct an interpretation (optional)' for e in a.expander)

@pytest.mark.parametrize('mode',['Demo','Live'])
def test_name_only_single_entry_never_calls_provider(monkeypatch,mode):
    from src.workflow_information import ui
    def deny(*a,**k):raise AssertionError('Name-only search cannot invoke extraction')
    monkeypatch.setattr(ui,'provider_for',deny)
    a=app();a.text_input(key='cap:name').input('Chloride').run()
    a.session_state['cap_data']['mode']=mode
    a.button(key='cap_analyze').click().run(timeout=30)
    assert not a.exception
    assert 'Name-only search does not establish suitability' in professional_text(a)
    assert 'cap_analysis' not in a.session_state
    assert not any(b.key=='cap_decide' for b in a.button)


def test_full_comments_preserved_once_and_quotes_grouped():
    c,b=fresh(1);a=app(1)
    detail=b.snapshot.response.profiles[0].notices[0].detail
    assert professional_text(a,supporting=True).count(detail)==1
    rows=design.evidence_rows(b,'result',[],[])
    assert len({(x['Original evidence'],x['Source']) for x in rows})==len(rows)


def test_measurement_definitions():
    # Primary reading burden excludes collapsed supporting sections and diagnostics.
    old=app(1,'app_capstone_resolution.py');new=app(1)
    assert len(professional_text(new).split())<len(professional_text(old).split())


def chloride_observation_fixture():
    """Reconstruction from recorded UI observations, NOT the raw attempt83 response."""
    import json
    from src.workflow_resolution import service as s,comparison
    from src.semantic_extraction_v2_1.contracts import Response
    from src.semantic_extraction_v2_1.review import Snapshot
    from src.config import load_settings
    pre=json.loads(Path('docs/phase8b_preflight.json').read_text())
    observed=json.loads(Path('docs/phase8b2_live_workflow_verification.json').read_text())
    c=s.prepare(pre['ui_fields']);readings=[]
    for fact in observed['observed_semantic_facts_and_independent_audit']:
        readings.append({'axis':fact['axis'],'meaning':{'state':'known','value':fact['displayed_value'],'provenance':'explicit','evidence':{'track':'result','source_field':fact['named_source'],'text':fact['supporting_quote'],'item_index':None},'rationale':None}})
    readings.append({'axis':'method','meaning':{'state':'unknown','value':None,'provenance':'unknown','explanation':None}})
    notices=[dict(code=code,axis=axis,proposed_severity='advisory',stage='extraction',detail=text) for code,axis,text in zip(['specimen_scope','method_not_supplied'],['system','method'],observed['notices']['full_text'])]
    # Notice codes below are fixture annotations, not a claim about unexported raw83 fields.
    from test_workflow_resolution import fresh
    _,sample=fresh(1)
    notices[1]['code']=sample.snapshot.response.profiles[0].notices[0].code
    notices[0]['code']='preserve_specimen_scope'
    response=Response.model_validate({'component_version':'semantic-extraction-v2.1','mapping_type':'result','profiles':[{'track':'result','readings':readings,'notices':notices}]})
    snap=Snapshot(c.assay_json,response.model_dump_json(),'UI-observation reconstruction; NOT raw attempt83','mock','semantic-extraction-prompt-v2.1-D')
    return c,s.prepare_reviews(c,load_settings(),comparison.compare_snapshot(c,load_settings(),snap))


def test_saved_chloride_observations_presented_without_claiming_raw_response_replay():
    c,b=chloride_observation_fixture()
    a=AppTest.from_file(str(Path('app_capstone_information.py').resolve()))
    for k,v in {'cap_case':c,'cap_analysis':b,'cap_stage':'Mapping Results'}.items():a.session_state[k]=v
    a.run(timeout=30);text=assert_clean(a)
    assert '2075-0' in text and '92/100' in text and '5/6' in text
    assert a.button(key='cap_decide').disabled
    import json
    obs=json.loads(Path('docs/phase8b2_live_workflow_verification.json').read_text())
    notes=next(e for e in a.expander if e.label=='Evidence and review notes')
    for notice in obs['notices']['full_text']:assert sum(x.value.count(notice) for x in notes.text)==1


def test_both_tracks_keep_independent_codes_and_decisions():
    from test_scope_priority import new_both_data
    from test_terminology_scope import BothProvider
    from src.workflow_resolution import service as s
    from src.config import load_settings
    c=s.prepare(new_both_data());b=s.analyze(c,load_settings(),BothProvider())
    a=AppTest.from_file(str(Path('app_capstone_information.py').resolve()))
    for k,v in {'cap_case':c,'cap_analysis':b,'cap_stage':'Mapping Results'}.items():a.session_state[k]=v
    a.run(timeout=30);assert_clean(a)
    for track,code in [('order','2345-7'),('result','2951-2')]:
        if track=='result':a.radio(key='cap_result_track').set_value('result').run(timeout=30)
        assert next(x for x in a.selectbox if x.label=='Decision').value=='Retain current mapping'
        next(x for x in a.checkbox if x.key.startswith('cap_attested_')).check().run()
        a.button(key='cap_decide').click().run(timeout=30)
        assert not a.exception and a.session_state['cap_decisions'][track][0].selected_code==code
    assert len(a.session_state['cap_decisions'])==2 # AUTOMATED TEST, not owner decisions.


def test_existing_conflicting_code_not_silently_replaced():
    a=app();next(x for x in a.button if x.label=='Load synthetic glucose example').click().run()
    a.radio(key='cap:workflow').set_value('Review an Existing Mapping').run()
    a.text_input(key='cap:code').input('14749-6').run()
    a.button(key='cap_analyze').click().run(timeout=30)
    text=assert_clean(a)
    assert '14749-6' in text and '2345-7' in text and 'confirmed differences' in text.lower()
    assert a.button(key='cap_decide').disabled and 'cap_decision' not in a.session_state


def test_new_term_path_preserves_readiness_and_has_no_automatic_download():
    a=app(2)
    action=next(x for x in a.selectbox if x.label=='Decision')
    if 'Consider a new LOINC term' in action.options:
        action.select('Consider a new LOINC term').run()
        assert any(x.label=='Reason and next information needed' for x in a.text_area)
        next(x for x in a.checkbox if x.key.startswith('cap_attested_')).check().run()
        a.button(key='cap_decide').click().run(timeout=30)
        assert not a.get('download_button') and not a.exception
    else:assert not a.get('download_button')


def test_unsupported_demo_input_is_actionable_without_substitution():
    a=app();a.text_input(key='cap:name').input('Synthetic unsupported test').run()
    a.text_area(key='cap:directory').input('Synthetic unsupported laboratory evidence.').run()
    a.button(key='cap_analyze').click().run(timeout=30)
    assert not a.exception and 'cap_analysis' not in a.session_state
    assert any('No retry or substitute result' in x.value for x in a.error)
