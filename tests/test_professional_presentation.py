"""Presentation contract: safety facts remain visible, software details stay diagnostic."""
from pathlib import Path
from dataclasses import replace
import json,socket
import pytest
from streamlit.testing.v1 import AppTest
from src.capstone import presentation as p,service as svc,ui
from src.capstone.demo import data,response,DemoProvider
from src.config import load_settings
from src.llm.base import ProviderReply
from test_capstone_app import start,run

FORBIDDEN=('whole-field','alias table','RULE.INTERNAL','ESSENTIAL_INFORMATION_MISSING','MAPTO_REVIEW_REQUIRED','fingerprint','payload','schema','capstone-workflow-v1','INTERCEPTED','eligible_for_shortlist','PROP.MCNC_SCNC','semantic-extraction-prompt')

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*a,**k):raise AssertionError('No external request authorized')
    monkeypatch.setattr(socket.socket,'connect',denied);monkeypatch.setattr(socket,'getaddrinfo',denied)


def professional_text(a,*,supporting=False):
    text=[]
    def visit(node):
        if getattr(node,'type','')=='expander':
            label=getattr(node,'label','')
            if label.startswith('Advanced Diagnostics'):return
            text.append(label)
            if not supporting:return
        children=getattr(node,'children',None)
        if children is not None:
            for child in children.values():visit(child)
        else:
            assert getattr(node,'type','')!='json','JSON outside Advanced Diagnostics'
            for attr in ['label','value']:
                try:value=getattr(node,attr,None)
                except (AttributeError,KeyError):continue
                if hasattr(value,'to_dict'):value=json.dumps(value.to_dict(),default=str)
                if isinstance(value,str):text.append(value)
    visit(a.main);return '\n'.join(text)


def assert_clean(a):
    assert not a.exception
    text=professional_text(a)
    assert not any(term.casefold() in text.casefold() for term in FORBIDDEN),text
    return text

@pytest.fixture
def item():
    case=svc.prepare(data());analysis=svc.analyze(case,load_settings(),DemoProvider())
    return analysis.tracks[0][0].shortlist[0]

@pytest.mark.parametrize('state',['MATCH','COMPATIBLE','UNKNOWN','CONFLICT'])
def test_each_comparison_state_is_preserved_without_internal_explanations(item,state):
    c=next(c for c in item.comparisons if c.axis=='property').model_copy(update={'state':state,'explanation':'Complete values resolve through the documented whole-field alias table. RULE.INTERNAL'})
    result=p.explanation(c,confirmed=state=='CONFLICT')
    assert not any(x in result for x in FORBIDDEN)
    assert p.rows(item.model_copy(update={'comparisons':[c]}))[0]['Comparison']==p.STATES[state]
    if state=='MATCH':assert 'Both' in result and 'mass concentration' in result.casefold()
    if state=='COMPATIBLE':assert 'not identical' in result
    if state=='UNKNOWN':assert 'not a confirmed incompatibility' in result
    if state=='CONFLICT':assert 'prevents accepting' in result


def test_supported_summary_compact_table_and_optional_evidence():
    a=run(start());text=assert_clean(a)
    assert '2345-7' in text and 'Best-supported candidate' in text
    assert 'Not established' in text and 'not clinically distinguishing' in text
    assert 'clinical confidence' in text and not a.session_state.get('cap_decision')
    assert any(x.label=='Evidence and comparison details' for x in a.expander)
    assert 'Source: “' in professional_text(a,supporting=True)
    assert a.json # diagnostics retained rather than discarded

@pytest.mark.parametrize('code,phrase',[('2345-7','supports retaining'),('14749-6','confirmed differences')])
def test_existing_retention_disagreement_and_supported_alternatives(code,phrase):
    a=run(start(code));text=assert_clean(a)
    assert phrase in text
    if code=='14749-6':assert 'Property disagrees' in text and '2345-7' in text and 'Supported alternatives' in text
    assert sum(code in x.value for x in a.markdown)==1


def synthetic_provider(change):
    class Provider:
        def extract_semantics(self,assay):
            value=response().model_dump(mode='json');change(value)
            return ProviderReply(json.dumps(value),'INTERCEPTED provider metadata','mock','semantic-extraction-prompt-v2.1')
    return Provider()


def test_unknown_characteristic_is_actionable_and_not_a_conflict(monkeypatch):
    def missing(v):
        for r in v['profiles'][0]['readings']:
            if r['axis']=='property':r['meaning']={'state':'unknown','value':None,'provenance':'unknown','explanation':None}
    monkeypatch.setattr(ui,'provider_for',lambda *args:synthetic_provider(missing))
    a=run(start());text=assert_clean(a)
    assert 'Clarify Property' in text and 'not a confirmed mismatch' in text
    assert 'Accept selected code' not in next(x for x in a.selectbox if x.label=='Decision').options


def test_contradictions_stay_visible_with_actual_values_and_no_final_acceptance(monkeypatch):
    monkeypatch.setattr(ui,'provider_for',lambda *args:synthetic_provider(lambda v:None))
    a=start();a.text_area(key='cap:extra').input('The property is substance concentration.').run()
    a=run(a);text=assert_clean(a)
    assert 'contradictory' in text and 'mass concentration' in text.casefold() and 'substance concentration' in text.casefold()
    assert 'cap_decide' not in [x.key for x in a.button]
    assert 'Evidence for the conflicting descriptions' in text


def test_analysis_failure_and_source_validation_are_safe_actionable(monkeypatch):
    class Bad:
        def extract_semantics(self,assay):raise ValueError('RULE.INTERNAL schema payload secret diagnostics')
    monkeypatch.setattr(ui,'provider_for',lambda *args:Bad())
    a=start();a.button(key='cap_analyze').click().run();text=assert_clean(a)
    assert 'Analysis could not be completed' in text and 'will not retry automatically' in text
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run()
    a.button(key='cap_analyze').click().run();text=assert_clean(a)
    assert 'Enter a test name' in text

@pytest.mark.parametrize('prefix',['ESSENTIAL_INFORMATION_MISSING','EXISTING_ELIGIBLE_CANDIDATE','INVESTIGATION_REQUIRED','MAPTO_REVIEW_REQUIRED','HUMAN_REVIEW_REQUIRED','TEMPLATE_REVIEW_REQUIRED','UNRECOGNIZED_INTERNAL'])
def test_readiness_issues_translated_without_dropping_blocked_state(prefix):
    message=p.readiness_message(prefix+': RULE.INTERNAL')
    assert not any(x in message for x in FORBIDDEN)
    assert any(word in message.lower() for word in ['before','review','resolve','supply','blocked','record'])


def test_internal_rejection_text_is_never_primary_explanation(item):
    altered=item.model_copy(update={'eligible_for_shortlist':False,'review_reasons':['whole-field alias table RULE.INTERNAL schema']})
    assert all(not any(t in message for t in FORBIDDEN) for message in p.limitations(altered))


def test_configuration_failure_does_not_show_internal_exception(monkeypatch):
    def fail():raise ValueError('RULE.INTERNAL payload /private/config')
    monkeypatch.setattr(ui,'load_settings',fail)
    a=AppTest.from_file(str(Path('app_capstone.py').resolve())).run();text=assert_clean(a)
    assert 'settings could not be loaded' in text and '/private/config' not in text

from test_submission import request_fixture
from test_mapto_readiness import mapping,SOURCE
from test_search import search_settings


def test_new_term_workspace_explains_readiness_and_preserves_draft_guards(request_fixture,monkeypatch):
    from src.scoring import score_pool,load_scoring_config
    from src.search import search_candidates
    settings=request_fixture.settings;monkeypatch.setattr(ui,'load_settings',lambda:settings)
    def discover(settings,profile,name):
        return score_pool(profile,search_candidates(settings,SOURCE,profile.mapping_type,mode='code'),load_scoring_config(settings.scoring_config_path)),[]
    monkeypatch.setattr(svc,'discover',discover)
    a=run(start());assert_clean(a)
    next(x for x in a.selectbox if x.label=='Decision').set_value('Consider a new LOINC term').run()
    next(x for x in a.text_area if x.label=='Reason and next information needed').input('AUTOMATED synthetic investigation only, not owner approval.').run()
    a.checkbox[0].check().run();a.button(key='cap_decide').click().run(timeout=25)
    text=assert_clean(a)
    assert 'confirm that draft preparation is appropriate' in text and 'Native Microsoft Excel' in text
    assert a.button(key='cap_generate').disabled
    assert not a.get('download_button')
    assert 'review' in text.lower() and 'draft' in text.lower()


def test_explanations_are_fact_driven_for_other_components(item):
    c=next(c for c in item.comparisons if c.axis=='component')
    c=c.model_copy(update={'candidate_value':'Zinc','local':c.local.model_copy(update={'value':'Zinc'})})
    text=p.explanation(c)
    assert 'Zinc' in text and 'Glucose' not in text


def test_non_active_status_remains_visible_and_cannot_be_presented_as_retention(item):
    nonactive=item.model_copy(update={'candidate':item.candidate.model_copy(update={'status':'DEPRECATED'}),'eligible_for_shortlist':False})
    assert 'DEPRECATED' in p.assessment(nonactive)
    assert any('cannot be accepted' in x for x in p.limitations(nonactive))


def test_missing_draft_units_and_property_consistency_remain_actionable():
    text=p.readiness_message('ESSENTIAL_INFORMATION_MISSING: property, units or explicit supported non-applicability (template K), resolve draft units/profile evidence inconsistency')
    assert 'Property' in text and 'reported units' in text and 'agreement' in text
    assert 'profile' not in text and 'template K' not in text
