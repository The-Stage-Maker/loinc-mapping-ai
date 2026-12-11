"""TEMP-only33-row accounting, intercepted transport; no real authority or requests."""
import json,socket,hashlib
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from pathlib import Path
import pytest
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from src.models import AssayInput
from src.capstone.demo import TEXT,response
from evaluation.contracts import RawCase
from evaluation.live.authorization import readonly_rows
from evaluation.final_v4 import runner as old,plan as original
from evaluation import final_v4_continuation as c
from test_openai_provider import FakeClient,api_response

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No DNS/socket/API authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC_INTERCEPTED_KEY_ONLY')

@pytest.fixture
def setup(tmp_path,monkeypatch):
    real=load_settings();local=load_settings(tmp_path,environ={'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    s=real.model_copy(update={'project_root':tmp_path,'openai':local.openai})
    ledger=UsageLedger(s.openai.ledger_path)
    raw=RawCase(case_id='TOY-continuation',input=AssayInput(local_name='Synthetic continuation regression',mapping_type='result',description=TEXT))
    case=c.prepare_case(raw,'result')
    # Independent synthetic next D and A payloads; original parent has49 more slots in real preparation.
    slots=[original.request_slot(raw.case_id,'result',task,case.assay,c.settings_for(s.openai),33+i) for i,task in enumerate(('D','A'))]
    # Contract tests use49 entries but only first two are executed; untouched fillers cannot run.
    slots+= [{**slots[0],'request_key':f'{1000+i:064x}','previous_attempts':35+i} for i in range(47)]
    failed_key='f'*64
    with ledger._connect() as db:
        for i in range(33):
            db.execute('INSERT INTO requests (request_key,attempted_at,status,requested_model,returned_model,prompt_version,estimated_input_tokens,reserved_usd,input_rate,output_rate,input_tokens,output_tokens,estimated_cost_usd,error_code) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (failed_key if i==32 else f'{i+1:064x}','2026-12-01','failed' if i>=26 else 'success',original.MODEL,None if i==32 else original.MODEL,'synthetic',1,.048 if i==32 else .024,.75,4.5,None if i==32 else 1,None if i==32 else 1,None if i in (31,32) else .16262625 if i==0 else 0.,'network' if i==32 else None))
    rows=readonly_rows(s.openai.ledger_path)
    failed=dict(request_key=failed_key,kind='critical_failure',code='network',task='A',case_id='TOY-first',track='result',ledger_row=rows[-1])
    old.write(tmp_path,'outcome-'+failed_key+'.json',failed)
    parent=dict(slots=[{'request_key':failed_key}]+slots)
    prep=dict(version=c.VERSION,parent_binding=fingerprint(parent),baseline33=fingerprint(rows),baseline_count=33,ledger_relative_path=str(s.openai.ledger_path.relative_to(tmp_path)),slots=slots,failed33_key=failed_key,failed33_record_binding=fingerprint(failed),pins={},protected_data={},evidence_hashes={},ceiling=82,maximum_reservation=2.352,E_authorized=False)
    monkeypatch.setattr(c,'parent',lambda root:parent)
    monkeypatch.setattr(old,'load_case',lambda *args:raw)
    # Simulated permission ONLY in tests, never an execution switch/configuration option.
    monkeypatch.setattr(c,'require_network_execution',lambda mode: None if mode=='require_escalated' else (_ for _ in ()).throw(BudgetError('Wrong launch')))
    grant=c.Grant(status='APPROVED',preparation_binding=fingerprint(prep),baseline33=prep['baseline33'],owner_record='SYNTHETIC TEMP TEST ONLY NOT OWNER',expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),network_execution='require_escalated',acknowledge_retained_unknown_holds=True,failed33_handling='preserve_failed_unknown_usage_no_retry')
    return tmp_path,s,raw,prep,grant,rows


def test_intercepted_continuation_preserves33_and_holds(setup):
    root,s,raw,p,g,before=setup
    failed_path=old.folder(root)/('outcome-'+p['failed33_key']+'.json');h=hashlib.sha256(failed_path.read_bytes()).hexdigest()
    fake=FakeClient(api_response(response()))
    r=c.execute_slot(root,s,p,g,p['slots'][0],consent=True,network_execution='require_escalated',factory=fake.factory)
    assert r['kind']=='completed' and r['task']=='D' and r['facts']['suitable']==['2345-7']
    assert r['facts']['approval_blocked'] and not r['facts']['human_confirmation_records']
    rows=readonly_rows(s.openai.ledger_path)
    assert len(rows)==34 and rows[:33]==before and sum(x['reserved_usd'] for x in rows if x['estimated_cost_usd'] is None)==pytest.approx(.072)
    assert hashlib.sha256(failed_path.read_bytes()).hexdigest()==h and len(fake.calls)==1
    assert fake.options[0]['max_retries']==0 and not fake.calls[0]['store']
    with pytest.raises(BudgetError):c.execute_slot(root,s,p,g,p['slots'][0],consent=True,network_execution='require_escalated',factory=fake.factory)
    assert len(fake.calls)==1

@pytest.mark.parametrize('what',['failed33','E','slot_order','key','grant','consent','mode','expiry','gate','hold_ack'])
def test_rejects_before_transport(setup,what):
    root,s,raw,p,g,before=setup;slot=p['slots'][0];consent=True;mode='require_escalated'
    if what=='failed33':slot={**slot,'request_key':p['failed33_key'],'previous_attempts':32}
    if what=='E':slot={**slot,'task':'E'}
    if what=='slot_order':slot=p['slots'][1]
    if what=='key':slot={**slot,'request_key':'a'*64}
    if what=='grant':g=g.model_copy(update={'status':'PROPOSED_NOT_APPROVED'})
    if what=='consent':consent=False
    if what=='mode':mode=None
    if what=='expiry':g=g.model_copy(update={'expires_at':'2026-01-01T00:00:00+00:00'})
    if what=='gate':s=s.model_copy(update={'openai':s.openai.model_copy(update={'enabled':False})})
    if what=='hold_ack':
        value=g.model_dump();value['acknowledge_retained_unknown_holds']=False
        with pytest.raises(ValueError):c.Grant.model_validate(value)
        return
    fake=FakeClient(api_response(response()))
    with pytest.raises((ValueError,BudgetError)):c.execute_slot(root,s,p,g,slot,consent=consent,network_execution=mode,factory=fake.factory)
    assert not fake.calls and readonly_rows(s.openai.ledger_path)==before

@pytest.mark.parametrize('what',['history','pending','unknown','critical','missing'])
def test_new_failures_and_history_changes_still_stop(setup,what):
    root,s,raw,p,g,before=setup
    if what=='history':
        ledger=UsageLedger(s.openai.ledger_path)
        with ledger._connect() as db:db.execute('UPDATE requests SET reserved_usd=0 WHERE request_key=?',(p['failed33_key'],))
    else:
        slot=p['slots'][0]
        ledger=UsageLedger(s.openai.ledger_path);settings=c.settings_for(s.openai)
        ledger.reserve(slot['request_key'],settings,slot['bound'],slot['prompt_version'])
        if what!='pending':ledger.finish(slot['request_key'],status='failed' if what=='critical' else 'success',returned_model=original.MODEL,usage={'input_tokens':1,'output_tokens':1} if what!='unknown' else None,latency=.1,error_code='network' if what=='critical' else None)
        if what not in ('pending','missing'):
            row=readonly_rows(s.openai.ledger_path)[-1]
            old.write(root,'outcome-'+slot['request_key']+'.json',dict(request_key=slot['request_key'],task='D',case_id=slot['case_id'],track='result',kind='critical_failure' if what=='critical' else 'completed',ledger_row=row))
    with pytest.raises(BudgetError):c.admission_history(root,p,s.openai,old.outcome_map(root))


def test_ordinary_invalid_output_is_recorded_without_repeating(setup):
    root,s,raw,p,g,before=setup
    fake=FakeClient(api_response(response()))
    c.execute_slot(root,s,p,g,p['slots'][0],consent=True,network_execution='require_escalated',factory=fake.factory)
    # D-shaped response for A lacks proposals => known-usage ordinary invalid failure.
    r=c.execute_slot(root,s,p,g,p['slots'][1],consent=True,network_execution='require_escalated',factory=fake.factory)
    assert r['kind']=='experimental_failure' and r['code']=='invalid'
    assert len(c.admission_history(root,p,s.openai,old.outcome_map(root)))==35 and len(fake.calls)==2


def test_actual_preparation_is_metadata_only():
    s=load_settings();p=c.prepare(s.project_root,s);parent=json.loads(Path('evaluation/final_v4/preparation.json').read_text())
    assert p['slots']==parent['slots'][1:] and len(p['slots'])==49
    assert sum(x['task']=='A' for x in p['slots'])==24 and sum(x['task']=='D' for x in p['slots'])==25
    assert p['slots'][0]['previous_attempts']==33 and p['slots'][-1]['previous_attempts']==81
    assert p['maximum_reservation']==2.352 and not p['E_authorized'] and p['unknown_holds']==.072


def test_real_permission_guard_denies_without_any_connectivity_call(monkeypatch):
    class Check:
        def __call__(self,*a):return 1
    class Lib:sandbox_check=Check()
    monkeypatch.setattr(c.ctypes,'CDLL',lambda *a,**k:Lib())
    monkeypatch.setattr(c.sys,'platform','darwin')
    with pytest.raises(BudgetError):c.require_network_execution('require_escalated')
    with pytest.raises(BudgetError):c.require_network_execution(None)


def test_exact_resource_contracts(setup):
    _,s,_,p,g,_=setup
    settings=c.settings_for(s.openai)
    assert (settings.max_requests,settings.max_input_tokens,settings.max_output_tokens)==(82,16000,8000)
    for key,value in [('max_requests',87),('max_input_tokens',45000),('max_output_tokens',4000)]:
        d=settings.model_dump();d[key]=value
        if key=='max_input_tokens':
            # Parent resource type permits review input, but exact AD settings equality rejects it.
            altered=c.Settings.model_validate(d);assert altered!=settings
        else:
            with pytest.raises(ValueError):c.Settings.model_validate(d)
    for key,value in [('max_requests',50),('ceiling',87),('maximum_reservation',2.4)]:
        d=g.model_dump();d[key]=value
        with pytest.raises(ValueError):c.Grant.model_validate(d)


def test_refused_launch_closes_authority_and_gates_without_reservation(setup,monkeypatch):
    root,s,raw,p,g,before=setup
    (root/'.env').write_text('OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\n')
    path=old.folder(root)/c.AUTHORIZATION;path.write_text(g.model_dump_json())
    monkeypatch.setattr(c,'load_settings',lambda *a:s)
    def denied(*a):raise BudgetError('SYNTHETIC permission denial')
    monkeypatch.setattr(c,'require_network_execution',denied)
    with pytest.raises(BudgetError):c.run(root,p,g,consent=True,network_execution='require_escalated')
    assert not path.exists() and (old.folder(root)/'AD-continuation-authorization-CLOSED.json').exists()
    assert readonly_rows(s.openai.ledger_path)==before
    assert (root/'.env').read_text()=='OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\n'
