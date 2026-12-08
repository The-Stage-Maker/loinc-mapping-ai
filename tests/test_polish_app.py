"""Actual bounded-polish UI tests; all human actions are AUTOMATED TEST only."""
from pathlib import Path
import socket
import pytest
from streamlit.testing.v1 import AppTest
from test_workspace_app import attest,confirm,investigate,stage,search

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('Offline')
    monkeypatch.setattr(socket,'getaddrinfo',no);monkeypatch.setattr(socket.socket,'connect',no)
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false');monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')


def start(name='normal',code='5763-8'):
    a=AppTest.from_file(str(Path('app_polished.py').resolve())).run(timeout=20)
    a.radio(key='ui:input:workflow').set_value('Existing Mapping Review').run()
    a.text_input(key='ui:input:code').input(code).run()
    a.selectbox(key='ws_demo_choice').select(name).run();a.button(key='ws_load_demo').click().run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.error and not a.exception
    a.button(key='ws_analyze').click().run(timeout=20);assert not a.exception
    assert any('Provider: Mock demo' in x.value for x in a.caption)
    return a


def test_input_prominent_import_manual_and_no_premature_attestations():
    a=AppTest.from_file(str(Path('app_polished.py').resolve())).run(timeout=20)
    assert any(x.value=='Import from Test Directory' for x in a.subheader)
    assert any(x.value=='Manual Entry' for x in a.subheader)
    assert a.button(key='ws_import_locked').disabled
    assert not any(x.key=='ui:input:independent' for x in a.checkbox)
    assert not any(x.key=='ws_prepare' for x in a.button)
    assert 'Online directory or synthetic preview' not in [x.label for x in a.expander]
    a.text_input(key='ui:input:name').input('Synthetic glucose')
    a.text_area(key='ui:input:insert').input('Glucose mass concentration, serum or plasma.').run()
    attest(a);a.button(key='ws_prepare').click().run()
    assert not a.exception and a.button(key='ws_analyze').disabled
    a.button(key='ws_manual').click().run();assert a.session_state['ws_review'].manual
    assert any('Provider: Manual review' in x.value for x in a.caption)


def test_normal_current_summary_no_false_alternatives_and_pending_blocks():
    a=search(confirm(start()));saved=a.session_state['ws_results']['result'][1]
    assert saved['result']['report'].shortlist[0].weighted_score==92
    assert any('No other fully supported alternative' in x.value for x in a.markdown)
    assert any('Essential compatibility unresolved' in x.label for x in a.expander)
    assert not any('Supported semantic candidates'==x.value for x in a.subheader)
    assert any('Strongly supported discovery' in x.value for x in a.markdown)
    assert any('Synthetic Zinc normal' in x.value for x in a.text)
    assert any('Current LOINC: 5763-8' in x.value for x in a.caption)
    assert saved['existing'].comparison.shortlist[0].compared_axes==5
    # The source report and lexical pool are not changed by display filtering.
    assert any(c.loinc_num=='5763-8' for c in saved['result']['pool'].candidates)
    stage(a,3);assert not any(x.key=='ws_record_decision' for x in a.button)


def test_row_checkboxes_full_evidence_and_no_duplicated_original_values():
    a=start()
    assert not any('Unknown / conflict' in str(x.value) for x in list(a.text)+list(a.caption)+list(a.markdown))
    assert any(x.value=='Unknown' for x in a.text)
    assert any(x.value=='Not clinically distinguishing' for x in a.text)
    assert not any(x.value.startswith('Originally:') for x in a.caption)
    assert len([x for x in a.expander if x.label.startswith('Full evidence —')])==7
    for checkbox in [x for x in a.checkbox if x.label.startswith('Checked ')]:
        assert not checkbox.value
        # Inspect actual native row containers, not only checkbox labels.
        label=checkbox.label.replace('Checked ','')
        assert any(checkbox.key in [c.key for c in row.checkbox] and label in [m.value for m in row.markdown]
                   for row in a.get('flex_container'))
    assert any('Zinc mass concentration, point in time, quantitative.' in x.value for x in a.text)
    confirm(a);assert len(a.session_state['ws_confirm']['result'])==6


def test_unknown_and_conflicted_remain_distinct_and_never_auto_confirmed():
    a=start('contradictory')
    assert any(x.value=='Conflicted' for x in a.text)
    assert any(x.value=='Unknown' for x in a.text)
    assert not any('Unknown / conflict' in str(x.value) for x in a.text)
    assert not a.session_state['ws_confirm']['result']
    search(confirm(a));assert not a.session_state['ws_results']['result'][1]['result']['report'].shortlist


def test_context_survives_navigation_and_source_change_clears_it():
    a=search(investigate(confirm(start())))
    stage(a,3);assert any('Existing Mapping Review' in x.value for x in a.caption)
    assert any('Current LOINC: 5763-8' in x.value for x in a.caption)
    stage(a,1);assert any('Current case: Synthetic Zinc normal'==x.value for x in a.text)
    stage(a,0);a.text_input(key='ui:input:code').input('14749-6').run()
    stage(a,2)
    assert not any('Current LOINC: 5763-8' in x.value for x in a.caption)
    assert a.session_state['ws_bundle'] is None


def test_component_change_clears_previous_selection_and_receipt():
    a=AppTest.from_file(str(Path('app_polished.py').resolve())).run(timeout=20)
    a.selectbox(key='ws_fixture_choice').select('components');a.button(key='ws_preview').click().run()
    a.selectbox(key='ui:selection:component').select('Glucose').run()
    page=a.session_state['ws_page'];first=next(b.id for b in page.blocks if b.component=='Glucose' and b.selectable)
    a.multiselect(key='ui:selection:blocks').select(first).run()
    a.selectbox(key='ui:selection:component').select('Sodium').run()
    assert not a.exception and not a.multiselect(key='ui:selection:blocks').value
    assert a.session_state.get('ws_bundle') is None


def test_retention_uses_same_human_guard_and_unapplied_correction_withdraws():
    a=search(investigate(confirm(start())));stage(a,3)
    next(x for x in a.radio if x.label=='Decision subject').set_value('current').run()
    next(x for x in a.selectbox if x.label=='Your decision').select('Retain current mapping').run()
    next(x for x in a.selectbox if x.label=='Candidate to accept').select('5763-8')
    next(x for x in a.checkbox if x.label.startswith('I accept this code')).check()
    next(x for x in a.text_area if x.label=='Decision rationale').input('AUTOMATED TEST retention based on checked source evidence; not owner or clinical approval.')
    a.button(key='ws_record_decision').click().run(timeout=20)
    assert not a.exception and a.session_state['human_decision_history'].records[-1].state=='current'
    assert any('Current human decision recorded' in x.value for x in a.caption)
    stage(a,1)
    next(x for x in a.text_input if x.label=='Reviewed value').input('Unapplied changed component').run()
    assert a.session_state['human_decision_history'].records[-1].state=='stale'
    stage(a,3);assert not a.get('download_button') and not any(x.key=='ws_record_decision' for x in a.button)


def test_manual_name_search_without_source_or_analysis():
    a=AppTest.from_file(str(Path('app_polished.py').resolve())).run(timeout=20)
    a.text_input(key='ws_manual_query').input('Zinc')
    a.button(key='ws_manual_search').click().run(timeout=20)
    assert not a.exception and a.session_state['ws_manual_pool'].candidates
    assert any('normalized:' in x.value for x in a.caption)


from test_search import search_settings
from test_mapto_readiness import mapping,SOURCE
from test_submission import request_fixture

def test_polished_mapto_draft_and_stale_download(request_fixture,monkeypatch):
    # Isolated SYNTHETIC terminology/workbook, no official artifact is written.
    settings=request_fixture.settings
    monkeypatch.setattr('src.config.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr('src.mapto_ui.load_settings',lambda *a,**k:settings)
    a=investigate(confirm(start(code=SOURCE)));stage(a,2)
    next(x for x in a.selectbox if x.label=='Lookup type').select('code')
    next(x for x in a.text_input if x.label=='Search Keywords').input(SOURCE)
    a.button(key='ws_find').click().run(timeout=20)
    saved=a.session_state['ws_results']['result'][1]
    assert saved['result']['report'].other_status
    stage(a,3)
    next(x for x in a.selectbox if x.label=='Your decision').select('Consider a new term provisionally').run()
    next(x for x in a.text_area if x.label=='Decision rationale').input('AUTOMATED TEST bounded investigation only, not owner or clinical approval.')
    a.button(key='ws_record_decision').click().run(timeout=20)
    for suffix in ('_investigation','_mapto','_appropriate'):
        next(x for x in a.checkbox if x.key and x.key.startswith('draft_workspace_') and x.key.endswith(suffix)).check()
    next(x for x in a.text_area if x.key and x.key.startswith('draft_workspace_') and x.key.endswith('_rationale')).input('AUTOMATED TEST reviewed source evidence, replacements and protected draft suitability only.')
    a.run();next(x for x in a.button if x.key and x.key.startswith('draft_workspace_') and x.key.endswith('_approve')).click().run(timeout=20)
    next(x for x in a.button if x.label=='Generate verified DRAFT').click().run(timeout=20)
    assert not a.exception and len(a.get('download_button'))==2
    stage(a,0);a.text_area(key='ui:input:directory').input('Changed synthetic laboratory evidence').run(timeout=20)
    assert not a.get('download_button') and not a.session_state['verified_draft_session'].materials
