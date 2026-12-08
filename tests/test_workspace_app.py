"""Actual four-stage AppTests. Every human action is an AUTOMATED TEST only."""
from pathlib import Path
import socket
import pytest
from streamlit.testing.v1 import AppTest

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('Offline')
    monkeypatch.setattr(socket.socket,'connect',no);monkeypatch.setattr(socket,'getaddrinfo',no)
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false');monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')


def start(name='normal',existing=None):
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    if existing:
        a.radio(key='ui:input:workflow').set_value('Existing Mapping Review').run()
        a.text_input(key='ui:input:code').input(existing).run()
    a.selectbox(key='ws_demo_choice').select(name).run()
    a.button(key='ws_load_demo').click().run()
    attest(a)
    a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.exception
    a.button(key='ws_analyze').click().run(timeout=20)
    assert not a.exception
    return a


def attest(a):
    a.checkbox(key='ui:input:independent').check();a.checkbox(key='ui:input:scope_checked').check()
    a.text_input(key='ui:input:source_rationale').input('AUTOMATED TEST independent evidence and scope review, not owner approval.')
    return a


def confirm(a):
    for x in list(a.checkbox):
        if x.label.startswith('Checked ') and not x.disabled:x.check()
    a.run();assert not a.exception;return a


def investigate(a):
    keys=[x.key for x in a.button if x.key and x.key.startswith('ws_concern_')]
    for key in keys:
        index=key.split('_')[-1]
        selects=[x for x in a.selectbox if x.key and ('concern'+index) in x.key]
        citation=next(x for x in selects if x.label=='Use existing verified evidence');citation.select(0)
        next(x for x in selects if x.label=='Your finding').select('Source evidence supports the interpretation')
        next(x for x in a.text_area if x.key and 'concern'+index+'why' in x.key).input('AUTOMATED TEST full explanation and source investigation, no other material concern; not clinical approval.')
        next(x for x in a.checkbox if x.key and 'concern'+index+'attest' in x.key).check()
        a.button(key=key).click().run(timeout=20);assert not a.exception
    return a


def stage(a,index):a.radio(key='ws_stage').set_value(['1 · Input','2 · Review','3 · Compare','4 · Decision'][index]).run(timeout=20);assert not a.exception;return a

def search(a):stage(a,2);a.button(key='ws_find').click().run(timeout=20);assert not a.exception;return a

@pytest.mark.parametrize('name',['normal','missing','contradictory'])
def test_compact_stage_discovery_and_concerns(name):
    a=confirm(start(name));search(a)
    saved=a.session_state['ws_results']['result'][1]
    assert saved['result']['audit']['approval_blocked']
    if name=='normal':assert saved['result']['report'].shortlist[0].weighted_score==92
    stage(a,3);assert 'ws_record_decision' not in [x.key for x in a.button]
    stage(a,1);investigate(a);search(a)
    saved=a.session_state['ws_results']['result'][1]
    if name=='normal':assert saved['result']['report'].shortlist[0].candidate.loinc_num=='5763-8'
    else:assert not saved['result']['report'].shortlist
    if name=='contradictory':assert saved['result']['report'].profile.property.value is None
    assert not any('JSON' in x.label for x in a.text_area)
    assert any('normalized:' in x.value and 'pool capped:' in x.value for x in a.caption)
    # Primary page contains comparison only, not seven editors/input/decision forms.
    assert not any(x.label in ('Test Name','Decision rationale','Literal source quotation') for x in list(a.text_input)+list(a.text_area))


def test_existing_retention_decision_and_navigation_then_source_edit_stale():
    a=search(investigate(confirm(start(existing='5763-8'))))
    saved=a.session_state['ws_results']['result'][1]
    assert saved['existing'].official.loinc_num=='5763-8'
    assert 'AGREEMENT_FOR_HUMAN_REVIEW' in saved['existing'].findings
    stage(a,3)
    next(x for x in a.radio if x.label=='Decision subject').set_value('current').run()
    next(x for x in a.selectbox if x.label=='Your decision').select('Retain current mapping').run()
    next(x for x in a.selectbox if x.label=='Candidate to accept').select('5763-8')
    next(x for x in a.checkbox if x.label.startswith('I accept this code')).check()
    next(x for x in a.text_area if x.label=='Decision rationale').input('AUTOMATED TEST independently reviewed evidence supports retaining this synthetic mapping; not owner or clinical approval.')
    a.button(key='ws_record_decision').click().run(timeout=20)
    assert not a.exception and a.session_state['human_decision_history'].records[-1].state=='current'
    stage(a,1);assert a.session_state['human_decision_history'].records[-1].state=='current'
    stage(a,0);assert a.text_input(key='ui:input:name').value=='Synthetic Zinc normal'
    a.text_area(key='ui:input:directory').input('Changed authoritative synthetic evidence').run()
    assert a.session_state['human_decision_history'].records[-1].state=='stale'
    assert not a.session_state['ws_bundle'] and not a.get('download_button')
    assert not a.checkbox(key='ui:input:independent').value

@pytest.mark.parametrize('source',['directory','insert','extra'])
def test_manual_source_inputs_without_directory_requirement(source):
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    a.text_input(key='ui:input:name').input('Synthetic glucose')
    a.text_area(key='ui:input:'+source).input('Glucose mass concentration in serum or plasma, quantitative, point in time.').run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.exception and a.button(key='ws_analyze').disabled
    a.button(key='ws_manual').click().run(timeout=20)
    assert a.session_state['ws_review'].manual
    assert source in [f for f,d in a.session_state['ws_bundle'].field_sources]


def test_synthetic_multicomponent_preview_isolated_and_network_disabled():
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    assert a.button(key='ws_import_locked').disabled
    a.radio(key='ui:input:workflow').set_value('Existing Mapping Review').run()
    a.text_input(key='ui:input:name').input('Synthetic glucose component')
    a.selectbox(key='ws_fixture_choice').select('components')
    a.button(key='ws_preview').click().run(timeout=20)
    a.selectbox(key='ui:selection:component').select('Glucose').run()
    page=a.session_state['ws_page']
    ids=[b.id for b in page.blocks if b.component=='Glucose' and b.selectable]
    a.multiselect(key='ui:selection:blocks').select(ids[0]).run()
    a.selectbox(key='ui:selection:mapping').select(next(i for i,m in enumerate(page.mappings) if m.component=='Glucose')).run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.exception
    b=a.session_state['ws_bundle'];assert b.receipt.component=='Glucose'
    assert '2345-7' not in b.assay_json and '2951-2' not in b.assay_json
    assert b.current_document.mappings[b.current_index].code=='2345-7'


def test_navigation_and_pending_edit_cannot_bypass_prerequisites():
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    stage(a,3);assert not any(x.key=='ws_record_decision' for x in a.button)
    a=search(investigate(confirm(start())))
    stage(a,1)
    next(x for x in a.text_input if x.label=='Reviewed value').input('Unsupported different component').run()
    assert not a.session_state['ws_results']
    stage(a,3);assert not any(x.key=='ws_record_decision' for x in a.button)

@pytest.mark.parametrize('name,code,expected',[
    ('normal','14749-6','CONFIRMED_SEMANTIC_CONFLICT'),
    ('missing','5763-8','INSUFFICIENT_EVIDENCE_OR_UNRESOLVED_COMPATIBILITY'),
])
def test_existing_conflict_and_insufficient_evidence(name,code,expected):
    a=search(confirm(start(name,existing=code)))
    item=a.session_state['ws_results']['result'][1]['existing']
    assert expected in item.findings and not item.comparison.shortlist
    if expected=='CONFIRMED_SEMANTIC_CONFLICT':
        assert any(h.rule_id=='PROP.MCNC_SCNC' for c in item.comparison.ranked_active for h in c.hard_conflicts)
    stage(a,3);assert not a.get('download_button')


def test_supported_combined_sources_and_both_tracks():
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    a.text_input(key='ui:input:name').input('Synthetic paired workflow')
    a.selectbox(key='ui:input:scope').select('both')
    a.text_area(key='ui:input:directory').input('Synthetic order with an individually resultable glucose test.')
    a.text_area(key='ui:input:insert').input('Serum or plasma; method details unavailable.')
    a.text_area(key='ui:input:extra').input('Quantitative glucose mass concentration.').run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    a.button(key='ws_manual').click().run(timeout=20)
    assert not a.exception
    assert {p.track for p in a.session_state['ws_review'].current.response.profiles}=={'order','result'}
    assert len(a.session_state['ws_bundle'].receipt.source_documents)==3
    next(x for x in a.radio if x.label=='Review track').set_value('result').run()
    assert not a.exception


def test_actual_field_edit_literal_sources_and_no_automatic_confirmation():
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    a.text_input(key='ui:input:name').input('Synthetic glucose')
    a.text_area(key='ui:input:insert').input('Glucose mass concentration in serum or plasma.').run()
    attest(a);a.button(key='ws_prepare').click().run();a.button(key='ws_manual').click().run()
    next(x for x in a.selectbox if x.label=='Reviewed evidence state').select('known')
    next(x for x in a.text_input if x.label=='Reviewed value').input('Glucose')
    next(x for x in a.text_area if x.label=='Literal source quotation').input('Glucose mass concentration in serum or plasma.')
    a.button(key='ws_apply').click().run(timeout=20)
    assert not a.exception
    assert a.session_state['ws_review'].current.response.profiles[0].by_axis()['component'].value=='Glucose'
    assert not any(a.session_state['ws_confirm'].values())
    assert not next(x for x in a.checkbox if x.label=='Checked Component').value


def test_explicit_mock_failure_and_same_source_manual_concerns(monkeypatch):
    a=start();before=a.session_state['ws_review']
    def failure(*args):raise ValueError('Synthetic provider failure')
    monkeypatch.setattr('src.workspace.service.MockProvider.extract_semantics',failure)
    a.button(key='ws_analyze').click().run(timeout=20)
    assert a.error and a.session_state['ws_review'] is None
    a.button(key='ws_manual').click().run(timeout=20)
    assert not a.exception and a.session_state['ws_review'].manual
    assert a.session_state['ws_review'].current.response.profiles[0].notices==before.current.response.profiles[0].notices


def test_grounded_catalog_review_remains_mock_and_explicit():
    a=search(investigate(confirm(start())))
    stage(a,3)
    assert a.selectbox(key='catalog_mode_result').value=='Mock Mode'
    a.button(key='catalog_review_result').click().run(timeout=20)
    assert not a.exception
    assert a.session_state['catalog_state_result']['display'] is not None
    assert not a.session_state['human_decision_history'].records

from test_search import search_settings
from test_mapto_readiness import mapping,SOURCE
from test_submission import request_fixture


def test_actual_workspace_mapto_draft_and_stale_download(request_fixture,monkeypatch):
    # Isolated SYNTHETIC terminology/workbook, no official artifact is written.
    settings=request_fixture.settings
    monkeypatch.setattr('src.config.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr('src.mapto_ui.load_settings',lambda *a,**k:settings)
    a=investigate(confirm(start()));stage(a,2)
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


def test_existing_nonactive_status_and_no_automatic_mapto_assignment(request_fixture,monkeypatch):
    settings=request_fixture.settings
    monkeypatch.setattr('src.config.load_settings',lambda *a,**k:settings)
    monkeypatch.setattr('src.mapto_ui.load_settings',lambda *a,**k:settings)
    a=search(investigate(confirm(start(existing=SOURCE))))
    item=a.session_state['ws_results']['result'][1]['existing']
    assert 'NON_ACTIVE' in item.findings and item.replacement_code is None and not item.comparison.shortlist
    assert not a.session_state['human_decision_history'].records


def test_new_subject_withdraws_previous_retention(request_fixture,monkeypatch):
    # Real official lookup test uses no writable source/database; explicit test acceptance.
    a=search(investigate(confirm(start(existing='5763-8'))));stage(a,3)
    next(x for x in a.radio if x.label=='Decision subject').set_value('current').run()
    next(x for x in a.selectbox if x.label=='Your decision').select('Retain current mapping').run()
    next(x for x in a.selectbox if x.label=='Candidate to accept').select('5763-8')
    next(x for x in a.checkbox if x.label.startswith('I accept this code')).check()
    next(x for x in a.text_area if x.label=='Decision rationale').input('AUTOMATED TEST retention after independent source review, no clinical approval.')
    a.button(key='ws_record_decision').click().run()
    assert a.session_state['human_decision_history'].records[-1].state=='current'
    next(x for x in a.radio if x.label=='Decision subject').set_value('alternatives').run()
    assert a.session_state['human_decision_history'].records[-1].state=='stale'


def test_receipts_preserved_and_scope_change_requires_fresh_source_review():
    a=start();b=a.session_state['ws_bundle'];assert a.session_state['ws_receipts'][b.binding]==b
    stage(a,0);a.selectbox(key='ui:input:scope').select('both').run()
    assert a.session_state['ws_bundle'] is None
    assert a.session_state['ws_receipts'][b.binding]==b
    assert not a.checkbox(key='ui:input:scope_checked').value


def test_concern_draft_edit_withdraws_its_receipt_and_approval():
    a=investigate(confirm(start()))
    assert 0 in a.session_state['ws_actions']['result']
    next(x for x in a.text_area if x.key and 'concern0why' in x.key).input('Changed investigation draft, not a recorded confirmation').run()
    assert 0 not in a.session_state['ws_actions']['result']
    search(a);assert a.session_state['ws_results']['result'][1]['result']['audit']['approval_blocked']
    stage(a,3);assert not any(x.key=='ws_record_decision' for x in a.button)


def test_structured_only_support_does_not_require_directory_or_insert():
    a=AppTest.from_file(str(Path('app_workspace.py').resolve())).run(timeout=20)
    a.text_input(key='ui:input:name').input('Synthetic glucose')
    a.text_input(key='ui:input:component_hint').input('Glucose').run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.error and a.session_state['ws_bundle'].assay.component_hint=='Glucose'
    a.button(key='ws_manual').click().run(timeout=20)
    assert not a.exception and not a.error


def test_source_reconciliation_uses_authoritative_gate_and_new_case_is_explicit():
    a=start('contradictory');old=a.session_state['ws_review']
    stage(a,0)
    a.text_area(key='ui:input:extra').input('').run()
    a.text_input(key='ui:input:revision_quote').input('Zinc mass concentration')
    a.text_area(key='ui:input:revision_why').input('AUTOMATED TEST authoritative correction removes the opposing substance-concentration assertion.').run()
    attest(a);a.button(key='ws_prepare').click().run(timeout=20)
    assert not a.exception and not a.error
    r=a.session_state['ws_review'];assert r.original==old.original and r.source_history and r.manual
    assert all(m.meaning.state=='unknown' for m in r.current.response.profiles[0].readings)
    stage(a,0);a.button(key='ws_new_case').click().run()
    assert a.text_input(key='ui:input:name').value=='' and a.session_state['ws_review'] is None
