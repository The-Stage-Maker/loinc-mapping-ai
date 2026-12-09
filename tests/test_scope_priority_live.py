"""No real authorization or remote calls: isolated TEMP history and intercepted SDK."""
from dataclasses import replace
import socket
import pytest
from test_final_live import setup
from test_capstone_live import prepared as historical_prepared,grant as historical_grant
from src.capstone_scope import live,service
from src.capstone.demo import data
from src.config import load_settings
from src.extraction import fingerprint
from evaluation.live.authorization import readonly_rows
from datetime import datetime,timezone,timedelta

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network authorized')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC INTERCEPTED KEY')


def prepared(setup):
    old,_,_,_,fake=historical_prepared(setup)
    runtime=live.Runtime(old.root,old.base,fake.factory);case=service.prepare(data());p,s=live.plan(case,runtime.base)
    return runtime,case,p,s,fake


def synthetic_permission(runtime,p):
    runtime.permission_path.parent.mkdir(parents=True)
    grant=live.Permission(version=service.VERSION,status='OWNER_APPROVED_ONE_EXTRACTION',plan_binding=fingerprint(p),baseline_30_sha256=fingerprint(readonly_rows(runtime.base.ledger_path)),owner_record='SYNTHETIC AUTOMATED TEST; no owner authorization',expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),allowance=1)
    runtime.permission_path.write_text(grant.model_dump_json())

@pytest.mark.parametrize('reason',['disabled','missing','consent','historical','source'])
def test_new_condition_keeps_exact_authority_gates(setup,reason):
    runtime,case,p,s,fake=prepared(setup)
    if reason=='historical':
        # An old condition's grant at its own path cannot activate the new condition.
        from src.capstone.live import Runtime
        historical_grant(Runtime(runtime.root,runtime.base),p)
    elif reason!='missing':synthetic_permission(runtime,p)
    if reason=='disabled':runtime=replace(runtime,base=runtime.base.model_copy(update={'enabled':False}))
    if reason=='source':p={**p,'source_content_binding':'changed'}
    with pytest.raises(ValueError):runtime.check(p,s,reason!='consent')
    assert not fake.calls and len(readonly_rows(runtime.base.ledger_path))==30


def test_intercepted_new_condition_single_use_and_per_track_subject_binding(setup):
    runtime,case,p,s,fake=prepared(setup);synthetic_permission(runtime,p)
    a=service.analyze(case,load_settings(),runtime.provider(case,consent=True))
    assert a.snapshot.mode=='toy' and len(fake.calls)==1
    assert len(readonly_rows(runtime.base.ledger_path))==31
    with pytest.raises(ValueError):runtime.provider(case,consent=True)
    assert len(fake.calls)==1 and p['reservation_usd']==.048 and p['authorized_attempt']==31 and p['review_requests']==0
    d=data();d.update(scope='both',workflow='Review an Existing Mapping',code_order='2345-7',code_result='2951-2')
    both=service.prepare(d);bp,_=live.plan(both,runtime.base)
    d['code_result']='2345-7';changed=service.prepare(d);cp,_=live.plan(changed,runtime.base)
    assert bp['request_key']==cp['request_key'] and bp['source_content_binding']!=cp['source_content_binding']
    assert '2345-7' not in both.assay_json and '2951-2' not in both.assay_json
