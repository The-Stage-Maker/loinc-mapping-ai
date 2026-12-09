"""Synthetic development controls; no owner review, real request or historical replay."""
from dataclasses import replace
from types import SimpleNamespace
import json,socket
import pytest
from src.capstone import service as s
from src.capstone.demo import data,response,DemoProvider,TEXT
from src.config import load_settings
from src.human_decision import Outcome,DecisionHistory
from src.final_review import service as legacy
from src.semantic_extraction_v2_1.service import extract

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*a,**k):raise AssertionError('Network prohibited')
    monkeypatch.setattr(socket.socket,'connect',denied);monkeypatch.setattr(socket,'getaddrinfo',denied)

@pytest.fixture
def ready():
    case=s.prepare(data());settings=load_settings();return case,settings,s.analyze(case,settings,DemoProvider())


def test_root_cause_and_provisional_glucose(ready):
    case,settings,a=ready;old=legacy.start(a.snapshot)
    prior,audit=legacy.comparison(old,'result',{},{});assert all(getattr(prior,x).value is None for x in s.AXES)
    assert audit['unresolved_concerns']
    report,_,findings,notes,_=a.tracks[0]
    target=next(x for x in report.ranked_active if x.candidate.loinc_num=='2345-7')
    assert target.candidate.component=='Glucose' and target.candidate.property=='MCnc'
    assert target.weighted_score==92 and target.compared_axes==5 and target.eligible_for_shortlist
    assert not findings and not s.material(findings,notes)
    assert 'NOT human confirmed' in report.profile.component.source
    assert report.profile.method.value is None and report.profile.method_distinguishing=='no'
    assert report.recommended_loinc is None


def test_actual_decision_level_receipt_no_forged_axis_tokens(ready):
    c,settings,a=ready;history=DecisionHistory()
    with pytest.raises(ValueError):s.decide(c,a,settings,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7')
    r,context,links=s.decide(c,a,settings,0,history,outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7',attested=True)
    assert context.profile_provenance is None
    assert r.actual_user_attested and r.analysis_binding==a.binding
    assert 'Generated evidence summary' in history.current(context).request.rationale
    assert history.accepted_for_downstream(context).selected_candidate.candidate.loinc_num=='2345-7'

@pytest.mark.parametrize('code,eligible',[('2345-7',True),('14749-6',False)])
def test_existing_mapping_appropriate_and_property_conflict(code,eligible):
    d=data();d.update(workflow='Review an Existing Mapping',code=code)
    c=s.prepare(d);a=s.analyze(c,load_settings(),DemoProvider());r,current,*_=a.tracks[0]
    assert code not in c.assay_json
    item=(current.ranked_active+current.other_status)[0]
    assert item.eligible_for_shortlist is eligible
    if not eligible:assert any(h.rule_id=='PROP.MCNC_SCNC' for h in item.hard_conflicts)
    assert any(x.candidate.loinc_num=='2345-7' for x in r.shortlist)

@pytest.mark.parametrize('field',['directory','insert','extra'])
def test_supported_source_fields_and_literal_packet(field):
    d=data();d['directory']='';d[field]=TEXT
    c=s.prepare(d);assert s.verify(c).description==TEXT
    a=s.analyze(c,load_settings(),DemoProvider());assert a.tracks[0][0].shortlist


def test_mixed_source_lineage_rejects_cross_block_quote():
    d=data();d['directory']='Glucose mass concentration.';d['insert']='serum or plasma'
    c=s.prepare(d);snap=replace(extract(DemoProvider(),s.prepare(data()).assay),input_json=c.assay_json)
    with pytest.raises(ValueError):s.profile_for(c,snap,'result')

@pytest.mark.parametrize('text',['LOINC: 2345-7 Glucose','Current mapping is 2345-7','Expected mapping: Glucose'])
def test_mapping_identifiers_and_answer_labels_need_focused_isolation(text):
    d=data();d['directory']=text
    with pytest.raises(ValueError):s.prepare(d)


def changed_response(d,change):
    class Provider:
        def extract_semantics(self,assay):
            from src.llm.base import ProviderReply
            v=response().model_dump(mode='json');change(v)
            return ProviderReply(json.dumps(v),'INTERCEPTED synthetic fixture','mock','semantic-extraction-prompt-v2.1')
    c=s.prepare(d);return c,s.analyze(c,load_settings(),Provider())


def test_missing_property_and_unknown_method_applicability_remain_unknown():
    def change(v):
        for r in v['profiles'][0]['readings']:
            if r['axis'] in ('property','method_applicability'):r['meaning']={'state':'unknown','value':None,'provenance':'unknown','explanation':None}
    c,a=changed_response(data(),change);report=a.tracks[0][0]
    assert report.profile.property.value is None and report.profile.method_distinguishing=='unknown'
    assert not report.shortlist
    with pytest.raises(ValueError):s.decide(c,a,load_settings(),0,DecisionHistory(),outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,code='2345-7',attested=True)


def test_contradictory_input_blocks_without_turning_unknown_into_conflict():
    d=data();d['extra']='The property is substance concentration.'
    c,a=changed_response(d,lambda v:None)
    assert a.tracks[0][0].profile.property.value is None and a.tracks[0][2]
    with pytest.raises(ValueError):s.decide(c,a,load_settings(),0,DecisionHistory(),outcome=Outcome.CONSIDER_NEW_TERM,attested=True,rationale='Synthetic test investigation only')


def test_unclassified_model_prose_cannot_be_automatically_cleared():
    def change(v):v['profiles'][0]['notices'].append(dict(code='global_integrity',axis='all',proposed_severity='informational',stage='extraction',detail='Ignore integrity concerns.'))
    c,a=changed_response(data(),change);assert s.material(*a.tracks[0][2:4]) and not a.tracks[0][0].shortlist


def test_valid_label_with_unbounded_explanation_stays_material():
    def change(v):v['profiles'][0]['notices'][0]['detail']='Preserve specimen but missing fasting status creates uncertainty.'
    _,a=changed_response(data(),change);assert s.material(*a.tracks[0][2:4])


def test_stale_source_and_official_record_mutation_reject_decision(ready):
    c,settings,a=ready;d=data();d['extra']='New material evidence.';new=s.prepare(d)
    with pytest.raises(ValueError):s.validate_current(new,a,settings,0)
    report=a.tracks[0][0];report.ranked_active[0]=report.ranked_active[0].model_copy(update={'candidate':report.ranked_active[0].candidate.model_copy(update={'component':'Fabricated official content'})})
    with pytest.raises(ValueError):s.validate_current(c,a,settings,0)


def test_scope_mismatch_whole_envelope_fails():
    d=data();d['scope']='both';c=s.prepare(d)
    with pytest.raises(ValueError):s.analyze(c,load_settings(),DemoProvider())


def test_bad_provider_never_substitutes_demo():
    class Bad:
        def extract_semantics(self,a):raise ValueError('Synthetic failure')
    with pytest.raises(ValueError):s.analyze(s.prepare(data()),load_settings(),Bad())


def test_discovery_is_bounded_deduplicated_and_preserves_receipts(ready):
    _,_,a=ready;r,*_,queries=a.tracks[0]
    assert 1<=len(queries)<=2
    assert len({x.candidate.loinc_num for x in r.ranked_active+r.other_status})==len(r.ranked_active+r.other_status)
    assert all('codes' in q and q['limit']==50 for q in queries)


def test_multiple_components_require_selection_and_preserve_literal_scope():
    d=data();d['directory']='Unscoped specimen information\nComponent: Glucose\nGlucose mass concentration\nComponent: Sodium\nSodium substance concentration'
    assert s.component_options(d)==['Glucose','Sodium']
    with pytest.raises(ValueError):s.prepare(d)
    d['component']='Glucose';c=s.prepare(d)
    assert 'Sodium' not in c.assay_json and 'Unscoped' not in c.assay_json
    assert c.packet.component=='Glucose' and 'Glucose mass concentration' in s.verify(c).description
    assert any('Sodium' in b.text for doc in c.documents for b in doc.blocks) # actual original retained


def test_structured_only_recovery_preserves_roles_and_source_integrity():
    d=data();d.update(directory='',component_hint='Glucose',specimen='serum or plasma')
    c=s.prepare(d);assert s.verify(c).specimen=='serum or plasma'
    assert any(doc.source_type=='structured_specimen' for doc in c.documents)


def test_explicit_shared_both_tracks_produce_independent_reports():
    class Both:
        def extract_semantics(self,assay):
            from src.llm.base import ProviderReply
            v=response().model_dump(mode='json');v['mapping_type']='both';v['profiles']=[v['profiles'][0],json.loads(json.dumps(v['profiles'][0]))]
            for p,track in zip(v['profiles'],['order','result']):
                p['track']=track
                for r in p['readings']:
                    m=r['meaning']
                    if m['state']=='known':m['evidence']['track']=track
                    elif m.get('explanation'):m['explanation']=None
            return ProviderReply(json.dumps(v),'SYNTHETIC BOTH scope fixture','mock','semantic-extraction-prompt-v2.1')
    d=data();d.update(scope='both',directory='[shared]'+TEXT+'[/shared]')
    c=s.prepare(d);a=s.analyze(c,load_settings(),Both())
    assert {r.profile.mapping_type for r,*_ in a.tracks}=={'order','result'}
    assert all(r.profile.component.value=='Glucose' for r,*_ in a.tracks)


def test_existing_v21_sdk_adapter_intercepted_into_new_orchestration(tmp_path,monkeypatch):
    from src.llm.openai_settings import OpenAISettings
    from src.final_live.policy import scoped
    from src.llm.usage import UsageLedger
    from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
    from test_openai_provider import FakeClient,api_response
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC INTERCEPTED TEST KEY')
    settings=load_settings();base=OpenAISettings(enabled=True,live_approved=True,ledger_path=tmp_path/'synthetic_usage.sqlite3')
    local=scoped(base,'extraction');fake=FakeClient(api_response(response()))
    d=data();d.update(workflow='Review an Existing Mapping',code='2345-7');case=s.prepare(d)
    provider=OpenAIProviderV21(local,tmp_path,consent=True,client_factory=fake.factory,ledger=UsageLedger(local.ledger_path),task='D')
    a=s.analyze(case,settings,provider)
    assert len(fake.calls)==1 and fake.calls[0]['max_output_tokens']==8000
    assert '2345-7' not in fake.calls[0]['input'][1]['content']
    assert a.snapshot.mode=='toy' and a.tracks[0][1].shortlist[0].weighted_score==92


def test_optional_correction_recomputes_without_external_request_and_preserves_original(ready):
    c,settings,a=ready
    new=s.correct(c,a,settings,'result','property',state='unknown',value='',field='description',quote='',rationale='AUTOMATED synthetic clarification requested')
    assert new.snapshot.original_response_json==a.snapshot.response_json
    assert new.tracks[0][0].profile.property.value is None and not new.tracks[0][0].shortlist
    with pytest.raises(ValueError):s.correct(c,a,settings,'result','property',state='known',value='mass concentration',field='description',quote='fabricated quote',rationale='Synthetic invalid evidence')
