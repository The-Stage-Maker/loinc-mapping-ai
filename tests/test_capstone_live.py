"""Prospective one-use authority in isolated TEMP records; no real grants or network."""
import json,socket
from dataclasses import replace
from datetime import datetime,timedelta,timezone
import pytest
from test_final_live import setup
from test_openai_provider import FakeClient,api_response
from src.capstone import live,service
from src.capstone.demo import data,response
from src.final_live.policy import scoped
from src.llm.usage import UsageLedger
from src.extraction import fingerprint
from src.config import load_settings
from evaluation.live.authorization import readonly_rows

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*a,**k):raise AssertionError('No network')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC CAPSTONE TEST KEY')


def prepared(setup):
    old,_=setup;settings=scoped(old.base_settings,'extraction');ledger=UsageLedger(settings.ledger_path)
    k='c'*64;ledger.reserve(k,settings,100,'SYNTHETIC historical attempt30');ledger.finish(k,status='success',returned_model=settings.model,usage={'input_tokens':100,'output_tokens':10},latency=.01,error_code=None)
    fake=FakeClient(api_response(response()));runtime=live.Runtime(old.root,old.base_settings,fake.factory)
    case=service.prepare(data());p,s=live.plan(case,runtime.base)
    return runtime,case,p,s,fake


def grant(runtime,p,expired=False):
    path=runtime.permission_path;path.parent.mkdir(parents=True)
    record=live.Permission(version=service.VERSION,status='OWNER_APPROVED_ONE_EXTRACTION',plan_binding=fingerprint(p),baseline_30_sha256=fingerprint(readonly_rows(runtime.base.ledger_path)),owner_record='SYNTHETIC AUTOMATED TEST permission only; no owner or clinical approval',expires_at=(datetime.now(timezone.utc)+timedelta(hours=-1 if expired else 1)).isoformat(),allowance=1)
    path.write_text(record.model_dump_json())

@pytest.mark.parametrize('reason',['disabled','missing','consent','expired','source','application'])
def test_capstone_preflight_rejects_without_client_or_attempt(setup,reason):
    runtime,case,p,s,fake=prepared(setup)
    if reason!='missing':grant(runtime,p,expired=reason=='expired')
    if reason=='disabled':runtime=replace(runtime,base=runtime.base.model_copy(update={'enabled':False}))
    if reason=='source':p={**p,'source_content_binding':'wrong'}
    if reason=='application':p={**p,'application_binding':'wrong'}
    with pytest.raises(ValueError):runtime.check(p,s,reason!='consent')
    assert not fake.calls and len(readonly_rows(runtime.base.ledger_path))==30


def test_scoped_single_attempt31_and_content_bound_not_old_receipt(setup):
    runtime,case,p,s,fake=prepared(setup);grant(runtime,p)
    again=service.prepare(data());fresh,_=live.plan(again,runtime.base)
    assert case.binding!=again.binding and p==fresh # new automatic source contract, not owner timestamp attestations
    a=service.analyze(case,load_settings(),runtime.provider(case,consent=True))
    assert len(fake.calls)==1 and len(readonly_rows(runtime.base.ledger_path))==31
    assert a.tracks[0][0].shortlist and a.snapshot.mode=='toy'
    with pytest.raises(ValueError):runtime.provider(case,consent=True)
    assert len(fake.calls)==1
    assert p['authorized_attempt']==31 and p['review_requests']==0 and p['reservation_usd']==.048


def test_changed_current_mapping_invalidates_permission_but_not_independent_payload(setup):
    runtime,case,p,s,fake=prepared(setup);grant(runtime,p)
    d=data();d.update(workflow='Review an Existing Mapping',code='2345-7');new=service.prepare(d);newplan,local=live.plan(new,runtime.base)
    assert p['request_key']==newplan['request_key'] and p['source_content_binding']!=newplan['source_content_binding']
    with pytest.raises(ValueError):runtime.check(newplan,local,True)
    assert not fake.calls
