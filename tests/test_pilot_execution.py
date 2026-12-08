"""Offline activation tests with development glucose fixtures, never held-out profiles."""
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from evaluation import pilot_execution as module
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows, history_digest
from evaluation.live.baseline import BaselineResponse
from evaluation.quality.design import Scheduled, prepare_ad
from evaluation.quality.guards import Grant
from src.extraction import fingerprint
from src.llm.usage import BudgetError, UsageLedger
from src.llm.openai_settings import OpenAISettings
from test_openai_provider import fixture_input, api_response, FakeClient


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def block(*a,**kw):
        raise AssertionError('No live test transport')
    monkeypatch.setattr(socket.socket,'connect',block)
    monkeypatch.setattr(socket,'create_connection',block)


@pytest.fixture
def toy(tmp_path,monkeypatch):
    from evaluation.contracts import RawCase
    root=tmp_path
    monkeypatch.delenv('OPENAI_LIVE_ENABLED',raising=False)
    monkeypatch.delenv('OPENAI_LIVE_APPROVED',raising=False)
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    (root/'.env').write_text('OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\nUNCHANGED=keep\n')
    settings=module.load_settings(root)
    settings=settings.model_copy(update={'scoring_config_path':Path('config/scoring.json').resolve()})
    s=module.scoped_settings(settings.openai)
    ledger=UsageLedger(s.ledger_path)
    original=OpenAISettings(ledger_path=s.ledger_path,max_requests=15)
    for i in range(15):
        key=fingerprint(['toy historical',i]);ledger.reserve(key,original,1,'toy')
        ledger.finish(key,status='failed' if i==0 else 'success',
            returned_model=s.model,usage=None if i==0 else {'input_tokens':0,'output_tokens':0})
    assay,response=fixture_input()
    # IDs follow controller scope, but all contents are development glucose fixtures,
    # not the held-out Urate/Ferritin profiles.
    cases=[RawCase(case_id='EVAL-01',input=assay),RawCase(case_id='EVAL-09',
        input=assay.model_copy(update={'local_name':'Second toy glucose fixture'}))]
    slots=[]
    for c in cases:
        for task in ('A','D'):
            slot=Scheduled(task=task,case_id=c.case_id,track='result',
                input_sha256=fingerprint(c.input),original_input_sha256=fingerprint(c.input),
                expected_previous_attempts=15+len(slots))
            *_,bound,key=prepare_ad(slot,c,s)
            slots.append(slot.model_copy(update={'input_bound':bound,'request_key':key}))
    rows=readonly_rows(s.ledger_path)
    plan=root/'evaluation/quality/proposal.json';plan.parent.mkdir(parents=True)
    plan.write_text(json.dumps({'code_hashes':{},'historical_digest':history_digest(rows),
        'stages':{'pilot':{'base_attempts':15,'ceiling':19,'slots':[x.model_dump(mode='json') for x in slots]}}}))
    grant=Grant(status='APPROVED',owner_record='TEST ONLY NOT OWNER APPROVAL',stage='pilot',
        plan_sha256=sha256(plan),historical_digest=history_digest(rows),base_attempts=15,cumulative_ceiling=19,slots=slots)
    manifest={'status':'APPROVED_EXACT_PILOT_ONLY','grant':grant.model_dump(mode='json'),
              'pins':{},'ledger_relative_path':str(s.ledger_path.relative_to(root)),
              'historical_all_fields_sha256':fingerprint(rows)}
    module.write_control(root,'manifest.json',manifest)
    (root/'evaluation/freezes/toy').mkdir(parents=True)
    (root/'evaluation/freezes/toy/manifest.json').write_text('{}')
    monkeypatch.setattr(module,'load_frozen',lambda *a:({},NS(cases=cases),None))
    def process(case,reply,settings,*,observation_mode):
        return {'observation':{'case_id':case.case_id,'condition':slots[0].task,
                              'mode':observation_mode,'status':'completed'},
                'assigned_code':None,'test_scope':'DEVELOPMENT INTERCEPTION ONLY'}
    monkeypatch.setattr(module,'audit_a',process)
    monkeypatch.setattr(module,'process_d',process)
    a=BaselineResponse(mapping_type='result',profile=response.profiles[0],proposals=[],
        abstain=True,clarification_questions=[],uncertainties=[],requires_human_review=True)
    return root,s,slots,response,a,ledger


def test_exact_four_calls_close_restore_gates_and_preserve_history(toy):
    root,s,slots,d,a,ledger=toy
    initial=readonly_rows(s.ledger_path)
    for i in range(4):
        fake=FakeClient(api_response(a if i%2==0 else d))
        record=module.execute_slot(root,i,consent=True,client_factory=fake.factory,mode='toy')
        assert len(fake.calls)==1 and fake.options[0]['max_retries']==0
        assert fake.calls[0]['max_output_tokens']==8000 and not fake.calls[0]['store']
        assert record['kind']=='completed'
        assert (root/'.env').read_text()=='OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\nUNCHANGED=keep\n'
    assert readonly_rows(s.ledger_path)[:15]==initial
    assert ledger.summary()['attempts']==19
    assert (root/module.DIRECTORY/'CLOSED.json').exists()
    with pytest.raises(BudgetError,match='closed'):
        module.execute_slot(root,0,consent=True,mode='toy')


@pytest.mark.parametrize('index,consent',[(4,True),(-1,True),(0,False),(1,True)])
def test_unapproved_scope_order_consent_never_calls(toy,index,consent):
    root,s,slots,d,a,ledger=toy;fake=FakeClient(api_response(a))
    with pytest.raises(BudgetError):
        module.execute_slot(root,index,consent=consent,client_factory=fake.factory,mode='toy')
    assert not fake.calls and ledger.summary()['attempts']==15
    assert not module.load_settings(root).openai.enabled


def test_injected_client_cannot_be_labeled_live(toy):
    root,*_=toy
    with pytest.raises(BudgetError,match='toy'):
        module.execute_slot(root,0,consent=True,client_factory=FakeClient().factory,mode='live')


@pytest.mark.parametrize('error', [KeyboardInterrupt(),RuntimeError('toy operational fault')])
def test_exception_or_interruption_restores_gates_closes_and_keeps_attempt(toy,monkeypatch,error):
    root,s,slots,d,a,ledger=toy
    def fail(*a,**kw):
        raise error
    monkeypatch.setattr(module,'audit_a',fail)
    fake=FakeClient(api_response(a))
    with pytest.raises(type(error)):
        module.execute_slot(root,0,consent=True,client_factory=fake.factory,mode='toy')
    assert len(fake.calls)==1 and ledger.summary()['attempts']==16
    assert not module.load_settings(root).openai.enabled
    assert not module.load_settings(root).openai.live_approved
    assert json.loads((root/module.DIRECTORY/'CLOSED.json').read_text())['status']=='CLOSED_CRITICAL_STOP'


def test_ordinary_validation_error_continues_no_retry(toy):
    root,s,slots,d,a,ledger=toy
    bad=api_response(a)
    bad.output[0].content[0].text='{"unexpected":"invalid response"}'
    fake=FakeClient(bad)
    result=module.execute_slot(root,0,consent=True,client_factory=fake.factory,mode='toy')
    assert result['kind']=='experimental_failure' and len(fake.calls)==1
    second=FakeClient(api_response(d))
    module.execute_slot(root,1,consent=True,client_factory=second.factory,mode='toy')
    assert len(second.calls)==1 and ledger.summary()['attempts']==17
    assert readonly_rows(s.ledger_path)[15]['status']=='failed'


def test_duplicate_claim_blocks_even_without_attempt(toy):
    root,s,slots,d,a,ledger=toy
    path=root/'runtime/evaluation_live_outcomes'/(slots[0].request_key+'.started.json')
    module.write_outcome(path,{'status':'CLAIMED'},root=root)
    fake=FakeClient(api_response(a))
    with pytest.raises(BudgetError,match='claimed'):
        module.execute_slot(root,0,consent=True,client_factory=fake.factory,mode='toy')
    assert not fake.calls and ledger.summary()['attempts']==15


def test_gate_context_restores_after_early_interrupt(toy):
    root,*_=toy
    with pytest.raises(KeyboardInterrupt):
        with module.activated(root):
            assert module.load_settings(root).openai.enabled
            raise KeyboardInterrupt()
    assert not module.load_settings(root).openai.enabled
    assert 'UNCHANGED=keep' in (root/'.env').read_text()
