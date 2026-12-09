"""Actual Streamlit tests: synthetic development data and simulated human decisions only."""
import socket
from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
from src.capstone import ui,service as svc
from src.capstone.demo import data,response
from src.llm.base import ProviderReply

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)


def start(existing=None):
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    a.button[0].click().run(timeout=20)
    if existing:
        a.radio(key='cap:workflow').set_value('Review an Existing Mapping').run()
        a.text_input(key='cap:code').input(existing).run()
    return a


def run(a):
    a.button(key='cap_analyze').click().run(timeout=25)
    assert not a.exception and not a.error
    assert a.radio(key='cap_stage').value=='Mapping Results'
    return a


def test_unanalyzed_state_locked_live_no_unknown_profile():
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    assert a.radio(key='cap:mode').value=='Demo'
    a.radio(key='cap_stage').set_value('Mapping Results').run()
    assert any('Not yet analyzed' in x.value for x in a.info)
    assert not a.checkbox and 'cap_analysis' not in a.session_state
    a.radio(key='cap_stage').set_value('Test Information').run()
    a.radio(key='cap:mode').set_value('Live').run()
    assert a.button(key='cap_analyze').disabled


def test_one_action_meaningful_results_and_deliberate_human_decision():
    a=run(start())
    assert any('2345-7' in x.value for x in a.markdown)
    assert not any(x.label.startswith('Checked ') for x in a.checkbox)
    assert not any(x.label=='Full-explanation review and rationale' for x in a.text_area)
    assert a.session_state['cap_analysis'].tracks[0][0].profile.component.value=='Glucose'
    assert 'cap_decision' not in a.session_state
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert not a.exception and not a.error
    assert a.session_state['cap_decision'][0].selected_code=='2345-7'
    assert not a.session_state['cap_decision'][1].profile_provenance
    a.radio(key='cap_stage').set_value('Test Information').run()
    assert a.button(key='cap_analyze').disabled
    a.text_area(key='cap:extra').input('Changed material source.').run()
    assert 'cap_decision' not in a.session_state and 'cap_analysis' not in a.session_state
    assert not a.button(key='cap_analyze').disabled
    a.radio(key='cap_stage').set_value('Mapping Results').run()
    assert not a.get('download_button')

@pytest.mark.parametrize('code,retention',[('2345-7',True),('14749-6',False)])
def test_existing_retention_or_conflict_with_supported_alternative(code,retention):
    a=run(start(code));current=a.session_state['cap_analysis'].tracks[0][1]
    assert current.ranked_active[0].eligible_for_shortlist is retention
    options=next(x for x in a.selectbox if x.label=='Selected mapping').options
    assert ('Retain current mapping — '+code in options) is retention
    assert sum(code in x.value for x in a.markdown)==1
    assert not a.exception


def test_provider_failure_no_retry_or_canned_fallback(monkeypatch):
    calls=[]
    class Bad:
        def extract_semantics(self,assay):calls.append(assay);raise ValueError('Synthetic failure')
    monkeypatch.setattr(ui,'provider_for',lambda *a:Bad())
    a=start();a.button(key='cap_analyze').click().run(timeout=20)
    assert len(calls)==1 and 'cap_analysis' not in a.session_state
    assert any('will not retry automatically' in x.value for x in a.error)
    a.run();assert len(calls)==1


def test_missing_material_info_has_focused_request_no_promoted_candidate(monkeypatch):
    class Missing:
        def extract_semantics(self,assay):
            import json
            v=response().model_dump(mode='json')
            for r in v['profiles'][0]['readings']:
                if r['axis']=='property':r['meaning']={'state':'unknown','value':None,'provenance':'unknown','explanation':None}
            return ProviderReply(json.dumps(v),'INTERCEPTED synthetic missing-property fixture','mock','semantic-extraction-prompt-v2.1')
    monkeypatch.setattr(ui,'provider_for',lambda *a:Missing())
    a=run(start());assert not a.session_state['cap_analysis'].tracks[0][0].shortlist
    assert any('Clarify Property' in x.value for x in a.info)
    assert 'Accept selected code' not in next(x for x in a.selectbox if x.label=='Decision').options


def test_name_only_discovery_no_semantic_or_decision_claim():
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    a.text_input(key='cap:name').input('glucose').run()
    a.button(key='cap_name_search').click().run(timeout=20)
    assert not a.exception and 'cap_analysis' not in a.session_state
    assert any('Test-name search finds possible terms' in x.value for x in a.info)

from test_submission import request_fixture
from test_mapto_readiness import mapping,SOURCE
from test_search import search_settings


def test_no_suitable_code_protected_draft_download_and_stale_invalidation(request_fixture,monkeypatch):
    from src.scoring import score_pool,load_scoring_config
    from src.search import search_candidates
    settings=request_fixture.settings
    monkeypatch.setattr(ui,'load_settings',lambda:settings)
    def isolated(settings,profile,name):
        pool=search_candidates(settings,SOURCE,profile.mapping_type,mode='code')
        return score_pool(profile,pool,load_scoring_config(settings.scoring_config_path)),[{'query':SOURCE,'strategy':'SYNTHETIC isolated new-term workflow fixture','limit':1,'codes':[SOURCE]}]
    monkeypatch.setattr(svc,'discover',isolated)
    a=run(start());assert not a.session_state['cap_analysis'].tracks[0][0].shortlist
    next(x for x in a.selectbox if x.label=='Decision').set_value('Consider a new LOINC term').run()
    next(x for x in a.text_area if x.label=='Reason and next information needed').input('AUTOMATED SYNTHETIC TEST reviewed bounded investigation; not owner or clinical approval.').run()
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    assert not a.exception and not a.error
    assert next(x for x in a.text_input if x.label.startswith('Units for draft')).value=='mg/dL'
    next(x for x in a.text_area if x.label=='Why is a new-term investigation justified?').input('AUTOMATED synthetic investigation finds only incompatible direct targets; protected draft appropriate.').run()
    next(x for x in a.checkbox if x.label.startswith('I reviewed the search')).check().run()
    assert not a.button(key='cap_generate').disabled
    a.button(key='cap_generate').click().run(timeout=25)
    assert not a.exception and not a.error
    assert a.get('download_button')
    session=a.session_state['cap_drafts'];assert session.materials
    a.radio(key='cap_stage').set_value('Test Information').run()
    a.text_area(key='cap:directory').input('Changed synthetic evidence').run()
    assert not session.materials
    a.radio(key='cap_stage').set_value('Mapping Results').run();assert not a.get('download_button')


def test_unapplied_correction_withdraws_decision_then_local_recompute():
    a=run(start());a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=20)
    assert 'cap_decision' in a.session_state
    next(x for x in a.text_input if x.label=='Corrected meaning').input('Glucose').run()
    assert not a.exception and 'cap_decision' not in a.session_state
    assert any('An interpretation correction has not been applied' in x.value for x in a.warning)
    next(x for x in a.text_area if x.label=='Literal quotation supporting correction').input('Glucose').run()
    next(x for x in a.text_input if x.label=='Reason for correction').input('AUTOMATED synthetic source-backed correction').run()
    a.button(key='cap_correct').click().run(timeout=25)
    assert not a.exception and not a.error
    assert not a.session_state.get('cap_pending')
    assert a.session_state['cap_analysis'].snapshot.original_response_json


def test_changed_decision_withdraws_attestation_and_prior_record():
    a=run(start());a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=20)
    next(x for x in a.selectbox if x.label=='Decision').set_value('Continue investigation').run()
    assert not a.checkbox[0].value and 'cap_decision' not in a.session_state
    assert a.button(key='cap_decide').disabled


def test_explicit_component_selection_is_only_requested_when_needed():
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    assert not any(x.label=='Select one resultable component' for x in a.selectbox)
    a.text_input(key='cap:name').input('Synthetic multi-component example').run()
    a.text_area(key='cap:directory').input('Component: Glucose\nGlucose mass concentration\nComponent: Sodium\nSodium substance concentration').run()
    choice=next(x for x in a.selectbox if x.label=='Select one resultable component')
    assert choice.options==['','Glucose','Sodium']

from test_final_live import setup


def test_normal_live_ui_with_temporary_exact_grant_and_intercepted_sdk(setup,monkeypatch):
    from test_capstone_live import prepared,grant
    from src.capstone import live
    from src.config import load_settings
    from evaluation.live.authorization import readonly_rows
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC CAPSTONE UI INTERCEPT KEY')
    runtime,case,p,local,fake=prepared(setup);grant(runtime,p)
    settings=load_settings().model_copy(update={'project_root':runtime.root,'openai':runtime.base})
    monkeypatch.setattr(ui,'load_settings',lambda:settings)
    monkeypatch.setattr(live,'Runtime',lambda *a,**k:runtime)
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run(timeout=20)
    a.text_input(key='cap:name').input(data()['name']).run()
    a.text_area(key='cap:directory').input(data()['directory']).run()
    a.radio(key='cap:mode').set_value('Live').run()
    assert a.button(key='cap_analyze').disabled
    a.checkbox(key='cap_transfer_consent').check().run()
    assert not a.button(key='cap_analyze').disabled
    a.button(key='cap_analyze').click().run(timeout=25)
    assert not a.exception and not a.error and len(fake.calls)==1
    assert a.session_state['cap_analysis'].tracks[0][0].shortlist[0].candidate.loinc_num=='2345-7'
    assert 'cap_decision' not in a.session_state
    a.run();assert len(fake.calls)==1
    a.radio(key='cap_stage').set_value('Test Information').run()
    assert a.button(key='cap_analyze').disabled
    assert any('already been used' in x.value for x in a.info)
    assert len(readonly_rows(runtime.base.ledger_path))==31
