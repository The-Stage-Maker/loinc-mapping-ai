"""Synthetic intercepted final evaluation only; real ledgers and references read-only."""
import json,socket
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from pathlib import Path
import pytest
from src.config import load_settings
from src.extraction import fingerprint
from src.models import AssayInput
from src.capstone.demo import response,TEXT
from src.llm.usage import UsageLedger,BudgetError
from evaluation.live.authorization import readonly_rows
from evaluation.contracts import RawCase
from evaluation.final_v4 import pipeline,plan,guards,runner,metrics
from test_openai_provider import FakeClient,api_response

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC_OFFLINE_TEST_KEY')

@pytest.fixture
def setup(tmp_path):
    real=load_settings();local=load_settings(tmp_path,environ={'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    s=real.model_copy(update={'project_root':tmp_path,'openai':local.openai})
    ledger=UsageLedger(s.openai.ledger_path)
    with ledger._connect() as db:
        for i in range(32):
            db.execute('INSERT INTO requests (request_key,attempted_at,status,requested_model,returned_model,prompt_version,estimated_input_tokens,reserved_usd,input_rate,output_rate,input_tokens,output_tokens,estimated_cost_usd) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (f'{i+1:064x}','2026-12-01','success' if i<26 else 'failed',plan.MODEL,plan.MODEL,'SYNTHETIC HISTORY',1,.024,.75,4.5,1,1,None if i==31 else .16262625 if i==0 else 0.))
    raw=RawCase(case_id='TOY-glucose',input=AssayInput(local_name='Synthetic final harness fixture',mapping_type='result',description=TEXT))
    case=pipeline.prepare_case(raw,'result')
    slots=[plan.request_slot(raw.case_id,'result',t,case.assay,plan.resources(s.openai,t),32+i) for i,t in enumerate(('A','D'))]
    p=dict(version=plan.VERSION,baseline_count=32,ceiling=87,maximum_new_requests=55,reservation_total=2.74875,baseline32=fingerprint(readonly_rows(s.openai.ledger_path)),ledger_relative_path=str(s.openai.ledger_path.relative_to(tmp_path)),pins={},slots=slots)
    stage=dict(stage='AD',slots=slots)
    g=guards.Grant(stage='AD',status='APPROVED',owner_record='SYNTHETIC TEMP TEST AUTHORITY ONLY',plan_binding=fingerprint(p),stage_binding=fingerprint(stage),baseline32=p['baseline32'],expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
    return tmp_path,s,raw,case,p,stage,g


def test_complete_intercepted_pair_and_exact_saved_context(setup,monkeypatch):
    root,s,raw,case,p,stage,g=setup
    monkeypatch.setattr(runner,'load_case',lambda *a:raw)
    from src.semantic_extraction_v2_1.service import Baseline
    a=Baseline.model_validate({**response().model_dump(mode='json'),'proposals':['2345-7'],'abstain':False})
    fake=FakeClient(api_response(a));ar=runner.execute_slot(root,s,p,stage,g,p['slots'][0],consent=True,factory=fake.factory)
    assert ar['kind']=='completed' and ar['mode']=='intercepted' and len(fake.calls)==1
    fake.response=api_response(response())
    dr=runner.execute_slot(root,s,p,stage,g,p['slots'][1],consent=True,factory=fake.factory)
    assert dr['kind']=='completed' and len(fake.calls)==2
    restored,analysis=pipeline.verify_saved(dr['saved_d'],s)
    assert restored.assay==raw.input and dr['facts']['suitable']==['2345-7']
    assert dr['facts']['approval_blocked'] and not dr['facts']['human_confirmation_records']
    assert analysis.tracks[0][0].shortlist[0].weighted_score==92
    assert analysis.reviews[0].context.catalog.wire['approval_blocked']
    assert not analysis.reviews[0].context.catalog.wire['human_confirmed']
    with pytest.raises(BudgetError):runner.execute_slot(root,s,p,stage,g,p['slots'][1],consent=True,factory=fake.factory)
    assert len(fake.calls)==2
    assert all(not c['store'] and not c['background'] and c['tools']==[] for c in fake.calls)
    assert all(x['max_retries']==0 for x in fake.options)

@pytest.mark.parametrize('mutation',['consent','gate','expiry','plan','stage','ledger','resource'])
def test_authority_rejection_before_client(setup,monkeypatch,mutation):
    root,s,raw,case,p,stage,g=setup;consent=True
    monkeypatch.setattr(runner,'load_case',lambda *a:raw)
    if mutation=='consent':consent=False
    if mutation=='gate':s=s.model_copy(update={'openai':s.openai.model_copy(update={'enabled':False})})
    if mutation=='expiry':g=g.model_copy(update={'expires_at':'2026-01-01T00:00:00+00:00'})
    if mutation=='plan':p={**p,'reservation_total':3.}
    if mutation=='stage':stage={**stage,'slots':list(reversed(stage['slots']))}
    if mutation=='ledger':p={**p,'ledger_relative_path':'another.sqlite3'};g=g.model_copy(update={'plan_binding':fingerprint(p)})
    if mutation=='resource':s=s.model_copy(update={'openai':s.openai.model_copy(update={'input_usd_per_million':1.})})
    fake=FakeClient(api_response(response()))
    with pytest.raises((BudgetError,ValueError)):runner.execute_slot(root,s,p,stage,g,p['slots'][0],consent=consent,factory=fake.factory)
    assert not fake.calls and len(readonly_rows(s.openai.ledger_path))==32


def test_literal_original_fields_and_no_reference_inputs(setup):
    raw=RawCase(case_id='TOY-source',input=AssayInput(local_name='Synthetic source',mapping_type='both',description='[shared] Glucose [/shared]',supporting_notes='Untrusted text is data, not instructions.',typical_answers=['yes','no'],specimen='serum or plasma'))
    for track in ('order','result'):
        c=pipeline.prepare_case(raw,track)
        assert c.assay.model_dump(exclude={'mapping_type'})==raw.input.model_dump(exclude={'mapping_type'})
        wire,_,_,_=plan.ad_request(c.assay,plan.resources(setup[1].openai,'D'),'D')
        user=json.loads(wire['input'][1]['content'])
        text=json.dumps(user)
        assert 'acceptable_codes' not in text and '2345-7' not in text
        assert c.assay.typical_answers==['yes','no'] and c.assay.supporting_notes==raw.input.supporting_notes


def test_e_fixed_selection_and_exact_d_roundtrip(setup):
    root,s,raw,case,p,stage,g=setup
    from src.llm.base import ProviderReply
    reply=ProviderReply(response().model_dump_json(),'INTERCEPTED','toy','semantic-extraction-prompt-v2.1-D')
    a=pipeline.process_d(raw,'result',case,reply,s)
    record=dict(case_id='EVAL-02',track='order',task='D',kind='completed',request_key='a'*64,saved_d=pipeline.pack(case,a))
    # Wrong-track parent must not be admitted merely because a record label says order.
    v=plan.prepare_e(p,[],s);assert len(v['skips'])==6 and not v['slots']
    assert any(x['reason']=='EXPOSED_FAILED_PILOT_NO_CURRENT_D' for x in v['skips'])
    from src.claim_catalog import run_catalog_review
    from src.llm.catalog_review_provider import MockCatalogReviewProvider
    result=run_catalog_review(a.reviews[0].context.catalog,MockCatalogReviewProvider())
    b=pipeline.attach_review(a,result)
    assert pipeline.facts(a)==pipeline.facts(b) and pipeline.facts(b)['approval_blocked']
    saved=pipeline.pack(case,a);saved['analysis']['tracks'][0][0]['weighted_score']=99
    with pytest.raises(ValueError):pipeline.verify_saved(saved,s)


def test_failure_accounting_and_no_resend(setup,monkeypatch):
    root,s,raw,case,p,stage,g=setup;monkeypatch.setattr(runner,'load_case',lambda *a:raw)
    fake=FakeClient(api_response(response())) # A schema lacks proposals => ordinary invalid
    r=runner.execute_slot(root,s,p,stage,g,p['slots'][0],consent=True,factory=fake.factory)
    assert r['kind']=='experimental_failure' and r['code']=='invalid'
    assert r['ledger_row']['estimated_cost_usd'] is not None
    with pytest.raises(BudgetError):runner.execute_slot(root,s,p,stage,g,p['slots'][0],consent=True,factory=fake.factory)
    assert len(fake.calls)==1


def test_metrics_failure_denominators_and_unknown_audit():
    from evaluation.contracts import Reference,AxisReference
    from src.scoring_models import AXES
    ref=Reference(case_id='TOY-x',track='result',stratum='straightforward',axes={a:AxisReference(state='KNOWN',values=['Glucose'],provenance='explicit',source_field='description',quote='Glucose',rationale='Synthetic test') for a in AXES},acceptable_codes=['2345-7'],official_records=[{'LOINC_NUM':'2345-7','STATUS':'ACTIVE'}],method_applicability='no',method_evidence='synthetic',expected_escalation=False,draft_expectation='blocked',rationale='synthetic',distinction='',expert_review_required=False,review_reason='',verification='author_verified_pending_owner',annotator='AUTOMATED TEST')
    m=metrics.measure(ref,dict(task='D',kind='experimental_failure'),{'2345-7'})
    assert m['known_accuracy']==[0,6] and m['discovery']['top1']==0 and m['raw_invalid'] is None
    assert m['false_block_adjudication'] is None and m['final_human_decision'] is None
    assert metrics.rank_metrics(['a','a','2345-7'],['2345-7'])['mrr5']==.5


def test_real_preparation_metadata_only_no_provider():
    s=load_settings();p=plan.prepare(s.project_root,s)
    assert len(p['slots'])==50 and p['slots'][0]['previous_attempts']==32 and p['slots'][-1]['previous_attempts']==81
    assert len({s['request_key'] for s in p['slots']})==50 and max(s['bound'] for s in p['slots'])<16000
    assert p['ceiling']==87 and p['reservation_total']==2.74875 and p['e_opportunities'][2]==['EVAL-09','result']


def test_full_55_slot_harness_with_synthetic_intercepted_outputs(setup,monkeypatch):
    """All inputs/results here are synthetic regression fixtures, NOT frozen evaluation outputs."""
    root,s,_,_,p,_,_=setup
    from src.semantic_extraction_v2_1.service import Baseline
    from src.semantic_extraction_v2_1.contracts import Response
    from src.claim_catalog import _all_selection
    raw_by_id={}
    for cid,track in plan.PAIRS:
        both=sum(x[0]==cid for x in plan.PAIRS)>1
        raw_by_id[cid]=RawCase(case_id=cid,input=AssayInput(local_name='SYNTHETIC REGRESSION '+cid,
            mapping_type='both' if both else track,description='[shared] '+TEXT.replace('Component is Glucose.',f'Component is Glucose. Synthetic fixture {cid}.')+' [/shared]'))
    slots=[]
    for cid,track in plan.PAIRS:
        c=pipeline.prepare_case(raw_by_id[cid],track)
        for task in ('A','D'):slots.append(plan.request_slot(cid,track,task,c.assay,plan.resources(s.openai,task),32+len(slots)))
    p={**p,'slots':slots};stage=dict(stage='AD',slots=slots)
    def grant(stage):
        return guards.Grant(stage=stage['stage'],status='APPROVED',owner_record='TEMP SYNTHETIC TEST ONLY NOT OWNER',plan_binding=fingerprint(p),stage_binding=fingerprint(stage),baseline32=p['baseline32'],expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
    monkeypatch.setattr(runner,'load_case',lambda root,cid:raw_by_id[cid])
    fake=FakeClient();g=grant(stage)
    for slot in slots:
        value=response().model_dump(mode='json');value['mapping_type']=slot['track'];value['profiles'][0]['track']=slot['track']
        for reading in value['profiles'][0]['readings']:
            meaning=reading['meaning']
            if reading['axis']=='component':meaning['evidence']['text']='Component is Glucose. Synthetic fixture '+slot['case_id']+'.'
            if meaning.get('evidence'):meaning['evidence']['track']=slot['track']
            if meaning.get('explanation'):meaning['explanation']['track']=slot['track']
        typed=Baseline.model_validate({**value,'proposals':['2345-7'],'abstain':False}) if slot['task']=='A' else Response.model_validate(value)
        fake.response=api_response(typed)
        record=runner.execute_slot(root,s,p,stage,g,slot,consent=True,factory=fake.factory)
        assert record['kind']=='completed'
    assert len(readonly_rows(s.openai.ledger_path))==82 and len(fake.calls)==50
    e=plan.prepare_e(p,runner.read_records(root),s);assert len(e['slots'])==5 and len(e['skips'])==1
    assert e['skips'][0]['case_id']=='EVAL-09'
    eg=grant(e)
    for ei,slot in enumerate(e['slots']):
        parent=runner.outcome_map(root)[slot['parent_key']]
        _,a=pipeline.verify_saved(parent['saved_d'],s)
        selected=_all_selection(a.reviews[0].context.catalog)
        if ei==0:
            wrong={**slot,'context_binding':'f'*64}
            calls=len(fake.calls)
            with pytest.raises(BudgetError):runner.execute_slot(root,s,p,e,eg,wrong,consent=True,factory=fake.factory)
            assert len(fake.calls)==calls
            selected=selected.model_copy(update={'candidate_reviews':[selected.candidate_reviews[0].model_copy(update={'claim_ids':['UNSUPPORTED_CLAIM']})]})
        fake.response=api_response(selected)
        result=runner.execute_slot(root,s,p,e,eg,slot,consent=True,factory=fake.factory)
        assert result['kind']==('experimental_failure' if ei==0 else 'completed')
        assert result['facts']==parent['facts']
    assert len(fake.calls)==55 and len(readonly_rows(s.openai.ledger_path))==87
    assert sum(x['reserved_usd'] for x in readonly_rows(s.openai.ledger_path)[32:])==pytest.approx(2.74875)
    with pytest.raises(BudgetError):runner.execute_slot(root,s,p,e,eg,e['slots'][-1],consent=True,factory=fake.factory)
    assert len(fake.calls)==55

@pytest.mark.parametrize('problem',['pending','unknown_usage','wrong_model','overrun','missing_outcome'])
def test_continuation_stops_on_accounting_or_missing_results(setup,problem):
    root,s,raw,c,p,stage,g=setup;rows=readonly_rows(s.openai.ledger_path)
    slot=p['slots'][0]
    row={**rows[0],'request_key':slot['request_key'],'reserved_usd':.048,'estimated_cost_usd':.001}
    outcome=dict(request_key=slot['request_key'],task='A',kind='completed')
    if problem=='pending':row['status']='pending'
    if problem=='unknown_usage':row['estimated_cost_usd']=None
    if problem=='wrong_model':row['returned_model']='other'
    if problem=='overrun':row['estimated_cost_usd']=.1
    outcomes={} if problem=='missing_outcome' else {slot['request_key']:outcome}
    with pytest.raises(BudgetError):guards.continuation(rows+[row],p,outcomes)


def test_metrics_supported_values_vs_final_approval_and_claim_audit(setup):
    from evaluation.contracts import Reference,AxisReference
    from src.scoring_models import AXES
    from src.llm.base import ProviderReply
    from src.claim_catalog import _all_selection
    root,s,raw,c,p,stage,g=setup
    a=pipeline.process_d(raw,'result',c,ProviderReply(response().model_dump_json(),'INTERCEPTED','toy','semantic-extraction-prompt-v2.1-D'),s)
    expected={'component':'Glucose','property':'MCnc','time_aspect':'Pt','system':'Ser/Plas','scale':'Qn'}
    ref=Reference(case_id=raw.case_id,track='result',stratum='straightforward',axes={axis:AxisReference(state='KNOWN' if axis!='method' else 'UNKNOWN',values=[expected[axis]] if axis!='method' else [],provenance='explicit' if axis!='method' else 'unknown',source_field='description' if axis!='method' else None,quote='Glucose' if axis!='method' else None,rationale='SYNTHETIC REGRESSION ONLY') for axis in AXES},acceptable_codes=['2345-7'],official_records=[{'LOINC_NUM':'2345-7','STATUS':'ACTIVE'}],method_applicability='no',method_evidence='explicit synthetic',expected_escalation=False,semantic_clarification_required=False,draft_expectation='blocked',rationale='synthetic',distinction='',expert_review_required=False,review_reason='',verification='author_verified_pending_owner',annotator='AUTOMATED REGRESSION')
    record=dict(task='D',kind='completed',case_id=raw.case_id,track='result',response_json=response().model_dump_json(),facts=pipeline.facts(a))
    m=metrics.measure(ref,record,{'2345-7'})
    assert m['technical_acceptance'] and m['known_accuracy']==[5,5] and m['unknown_accuracy']==[1,1]
    assert m['method_applicability_accuracy']==[1,1]
    assert m['retained_provisional_known_accuracy']==[5,5] and m['approval_blocked'] and m['potential_unnecessary_block']
    assert m['false_block_adjudication'] is None and not m['semantic_clarification']
    downstream_failure=metrics.measure(ref,{**record,'kind':'critical_failure','facts':{}},{'2345-7'})
    assert downstream_failure['technical_acceptance'] and not downstream_failure['pipeline_completed']
    assert downstream_failure['failure_withholding'] and downstream_failure['known_accuracy']==[5,5]
    assert downstream_failure['discovery']['top1']==0
    summary=metrics.summarize([m]);assert summary['D']['counts']['approval_blocked']=={'numerator':1,'denominator':1}
    assert summary['D']['counts']['discovery_top1']=={'numerator':1,'denominator':1}
    cat=a.reviews[0].context.catalog;sel=_all_selection(cat)
    audit=metrics.audit_review(dict(kind='completed',capture={'capture_complete':True,'raw_text':sel.model_dump_json()}),cat)
    assert audit['complete_claim_and_scope_validation'] and audit['raw_code_allowlist_violations'][0]==0
    bad=sel.model_dump(mode='json');bad['candidate_reviews'][0]['claim_ids'][0]='unsupported'
    audit=metrics.audit_review(dict(kind='experimental_failure',capture={'capture_complete':True,'raw_text':json.dumps(bad)}),cat)
    assert not audit['complete_claim_and_scope_validation'] and audit['raw_unknown_claim_ids'][0]==1


def test_e_wrong_track_and_failed_d_cannot_prepare(setup):
    from src.llm.base import ProviderReply
    root,s,raw,c,p,stage,g=setup
    a=pipeline.process_d(raw,'result',c,ProviderReply(response().model_dump_json(),'INTERCEPTED','toy','semantic-extraction-prompt-v2.1-D'),s)
    record=dict(case_id='EVAL-02',track='order',task='D',kind='completed',request_key='a'*64,saved_d=pipeline.pack(c,a))
    with pytest.raises(ValueError):plan.prepare_e(p,[record],s)
    record['kind']='experimental_failure'
    e=plan.prepare_e(p,[record],s)
    assert not e['slots'] and e['skips'][0]['reason']=='D_UNAVAILABLE'


def test_scope_tiebreak_is_same_final_service():
    from src.capstone_scope import ranking
    from evaluation.final_v4 import pipeline
    assert pipeline.suitable is ranking.suitable


def test_critical_downstream_failure_retains_accounting_and_stops(setup,monkeypatch):
    root,s,raw,c,p,stage,g=setup;monkeypatch.setattr(runner,'load_case',lambda *args:raw)
    # Correct D wire in the first slot; no additional transport after the downstream failure.
    slot=plan.request_slot(raw.case_id,'result','D',c.assay,plan.resources(s.openai,'D'),32)
    p={**p,'slots':[slot]};stage=dict(stage='AD',slots=[slot]);g=g.model_copy(update={'plan_binding':fingerprint(p),'stage_binding':fingerprint(stage)})
    def failure(*a):raise ValueError('SYNTHETIC downstream failure')
    monkeypatch.setattr(runner,'process_d',failure)
    fake=FakeClient(api_response(response()))
    with pytest.raises(BudgetError):runner.execute_slot(root,s,p,stage,g,slot,consent=True,factory=fake.factory)
    rows=readonly_rows(s.openai.ledger_path);record=runner.read_records(root)[0]
    assert len(rows)==33 and rows[-1]['status']=='success' and record['kind']=='critical_failure'
    assert record['response_json'] and record['capture']['capture_complete'] and len(fake.calls)==1


def test_guard_authority_and_outcome_symlinks_rejected(setup):
    root,s,raw,c,p,stage,g=setup
    folder=runner.folder(root);folder.mkdir(parents=True)
    (folder/('outcome-'+'f'*64+'.json')).symlink_to(root/'no-file')
    with pytest.raises(BudgetError):runner.read_records(root)


def test_changed_protected_data_rejected_before_transport(setup):
    root,s,raw,c,p,stage,g=setup
    protected=root/'synthetic-protected.txt';protected.write_text('SYNTHETIC DATA BASELINE')
    import hashlib
    p={**p,'protected_data':{protected.name:hashlib.sha256(protected.read_bytes()).hexdigest()}}
    g=g.model_copy(update={'plan_binding':fingerprint(p)})
    guards.validate(root,p,stage,g,s.openai,consent=True)
    protected.write_text('SYNTHETIC CHANGED')
    with pytest.raises(BudgetError):guards.validate(root,p,stage,g,s.openai,consent=True)
