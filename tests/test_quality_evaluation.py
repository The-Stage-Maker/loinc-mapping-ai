"""Offline quality-first preparation: toy providers only, temporary ledgers."""
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
import openai
import httpx
from pydantic import ValidationError

from evaluation.contracts import RawCase, Inputs
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows, history_digest
from evaluation.live.baseline import BaselineResponse
from evaluation.quality.design import (ProposedSettings, Scheduled, cohort_schedule, track_input,
                                       prepare_ad, reservations)
from evaluation.quality.guards import Grant, QualityLedger, validate_grant, continuation
from evaluation.quality.review import review_payload
from src.extraction import fingerprint
from src.llm.openai_provider import OpenAIProvider, request_payload
from src.llm.openai_settings import OpenAISettings
from src.llm.usage import UsageLedger, BudgetError
from test_openai_provider import fixture_input, api_response


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import socket
    def blocked(*a, **kw):
        raise AssertionError('No external network authorized')
    monkeypatch.setattr(socket.socket, 'connect', blocked)
    monkeypatch.setattr(socket, 'create_connection', blocked)


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-key-not-real')
    settings = ProposedSettings(ledger_path=tmp_path/'runtime/ledger.sqlite3',
                               enabled=True, live_approved=True)
    legacy = OpenAISettings(ledger_path=settings.ledger_path, max_requests=15)
    ledger = UsageLedger(settings.ledger_path)
    for n in range(15):
        key = fingerprint(['toy history', n])
        ledger.reserve(key, legacy, 1, 'toy')
        ledger.finish(key, status='failed' if n == 0 else 'success',
                      returned_model=legacy.model,
                      usage=None if n == 0 else {'input_tokens':0, 'output_tokens':0})
    assay, response = fixture_input()
    cases = [RawCase(case_id='TOY-first', input=assay),
             RawCase(case_id='TOY-second', input=assay.model_copy(update={'local_name':'Different toy glucose'}))]
    slots = []
    for c in cases:
        for task in ('A','D'):
            slot = Scheduled(task=task, case_id=c.case_id, track='result',
                original_input_sha256=fingerprint(c.input), input_sha256=fingerprint(c.input),
                expected_previous_attempts=15+len(slots))
            _, _, _, bound, key = prepare_ad(slot, c, settings)
            slots.append(slot.model_copy(update={'request_key':key,'input_bound':bound}))
    directory = tmp_path/'evaluation/quality'
    directory.mkdir(parents=True)
    plan = directory/'proposal.json'
    historical = history_digest(readonly_rows(settings.ledger_path))
    plan.write_text(json.dumps({'code_hashes':{},'historical_digest':historical,
        'stages':{'pilot':{'base_attempts':15,'ceiling':19,'slots':[s.model_dump(mode='json') for s in slots]}}}))
    grant = Grant(status='APPROVED', owner_record='ISOLATED TEST NOT OWNER APPROVAL',
        stage='pilot', plan_sha256=sha256(plan), historical_digest=historical,
        base_attempts=15, cumulative_ceiling=19, slots=slots)
    return settings, slots, grant, plan, response, cases


def guarded(fixture, index=0, outcomes=None, **kw):
    s, slots, grant, plan, *_ = fixture
    return QualityLedger(s.ledger_path, slots[index], grant, outcomes or {},
                         plan_path=plan, consent=True, **kw)


def test_budget_arithmetic():
    values = reservations()
    assert float(values['ad_per_request']) == .048
    assert float(values['e_per_request']) == .06975
    assert float(values['ad_total']) == 2.592
    assert float(values['e_total']) == .4185
    assert float(values['new_total']) == 3.0105
    assert float(values['cumulative_accounted']) == 3.1134165
    assert float(values['headroom']) == 1.8865835


@pytest.mark.parametrize('field,value', [('max_input_tokens',16001),('max_output_tokens',4000),
    ('budget_usd',6),('max_requests',76),('model','other-model'),('input_usd_per_million',1)])
def test_proposed_limits_typed(tmp_path, field, value):
    with pytest.raises(ValidationError):
        ProposedSettings(ledger_path=tmp_path/'toy.sqlite3', **{field:value})


def test_production_configuration_unchanged(tmp_path):
    s = OpenAISettings(ledger_path=tmp_path/'toy.sqlite3')
    assert not s.enabled and not s.live_approved
    for changes in ({'max_input_tokens':16000}, {'max_output_tokens':8000},
                    {'budget_usd':5}, {'max_requests':75}):
        with pytest.raises(ValidationError):
            OpenAISettings(**{**s.model_dump(), **changes})


def test_same_complete_input_and_settings_only_output_changes(fixture):
    s, slots, _, _, _, cases = fixture
    a = prepare_ad(slots[0], cases[0], s)[0]
    d = prepare_ad(slots[1], cases[0], s)[0]
    old = OpenAISettings(ledger_path=s.ledger_path)
    original = request_payload(cases[0].input, old)[0]
    assert a['input'][1] == d['input'][1] == original['input'][1]
    assert d['input'] == original['input']
    for name in ('reasoning','store','background','tools','tool_choice','truncation','service_tier'):
        assert d[name] == original[name]
    assert d['max_output_tokens'] == 8000


def test_both_tracks_preserve_evidence_and_separate_keys(fixture):
    s, _, _, _, _, cases = fixture
    c = cases[0].model_copy(update={'input':cases[0].input.model_copy(update={'mapping_type':'both'})})
    keys = []
    for track in ('order','result'):
        assay = track_input(c, track)
        assert assay.model_dump(exclude={'mapping_type'}) == c.input.model_dump(exclude={'mapping_type'})
        for task in ('A','D'):
            slot = Scheduled(task=task,case_id=c.case_id,track=track,
                original_input_sha256=fingerprint(c.input),input_sha256=fingerprint(assay))
            payload, _, _, _, key = prepare_ad(slot, c, s)
            assert json.loads(payload['input'][1]['content'])['mapping_type'] == track
            keys.append(key)
    assert len(set(keys)) == 4
    with pytest.raises(ValueError):
        track_input(cases[0], 'order')


def test_source_schedule_stable_and_no_outcome_dependency():
    from evaluation.quality.design import E_STRATA
    assay, _ = fixture_input()
    ids = ['EVAL-01','EVAL-09','EVAL-04','EVAL-10','EVAL-13','EVAL-22','EVAL-03']
    strata = ['straightforward','missing','distinctions','contradictory','mapto','untrusted','straightforward']
    cases = Inputs(version='toy',status='toy',cases=[
        RawCase(case_id=i,input=assay.model_copy(update={'mapping_type':'both' if i=='EVAL-04' else 'result'})) for i in ids])
    annotations = [NS(case_id=c.case_id, track=t, stratum=st) for c,st in zip(cases.cases,strata)
                   for t in (('order','result') if c.input.mapping_type=='both' else ('result',))]
    refs=NS(annotations=annotations)
    slots, reviews=cohort_schedule(cases,refs)
    assert [(s.case_id,s.task) for s in slots[:4]] == [
        ('EVAL-01','A'),('EVAL-01','D'),('EVAL-09','A'),('EVAL-09','D')]
    assert len(slots)==16 and len(reviews)==6
    assert {r['stratum'] for r in reviews}==set(E_STRATA)
    assert cohort_schedule(cases.model_copy(update={'cases':list(reversed(cases.cases))}),
                           NS(annotations=list(reversed(annotations)))) == (slots,reviews)


@pytest.mark.parametrize('change', ['inactive','no-consent','gates','scope','plan','ceiling'])
def test_grant_rejection_before_write(fixture, change):
    s, slots, g, p, *_ = fixture
    before = s.ledger_path.read_bytes()
    consent = True
    if change == 'inactive':g=g.model_copy(update={'status':'PROPOSED_NOT_APPROVED'})
    elif change == 'no-consent':consent=False
    elif change == 'gates':s=s.model_copy(update={'enabled':False})
    elif change == 'scope':g=g.model_copy(update={'slots':list(reversed(slots))})
    elif change == 'plan':p.write_text('{}')
    elif change == 'ceiling':s=s.model_copy(update={'max_requests':69})
    with pytest.raises(BudgetError):
        validate_grant(g,s,p,consent=consent)
    assert s.ledger_path.read_bytes()==before


def test_reservation_settlement_duplicate_and_four_slot_ceiling(fixture):
    s, slots, _, _, _, _ = fixture
    outcomes={}
    initial=readonly_rows(s.ledger_path)[:15]
    for i, slot in enumerate(slots):
        ledger=guarded(fixture,i,outcomes)
        ledger.reserve(slot.request_key,s,slot.input_bound,'toy')
        ledger.finish(slot.request_key,status='success',returned_model=s.model,
                      usage={'input_tokens':100,'output_tokens':200})
        outcomes[slot.request_key]={'kind':'completed','request_key':slot.request_key}
    rows=readonly_rows(s.ledger_path)
    assert len(rows)==19
    assert rows[:15]==initial
    assert rows[-1]['reserved_usd']==pytest.approx(.048)
    assert rows[-1]['estimated_cost_usd']==pytest.approx(.000975)
    with pytest.raises(BudgetError):
        guarded(fixture,0,outcomes).reserve(slots[0].request_key,s,100,'toy')
    assert len(readonly_rows(s.ledger_path))==19


@pytest.mark.parametrize('bound', [16001,-1])
def test_input_rejected_no_truncation(fixture,bound):
    s,slots,*_=fixture
    with pytest.raises(BudgetError):
        guarded(fixture).reserve(slots[0].request_key,s,bound,'toy')
    assert len(readonly_rows(s.ledger_path))==15


def test_order_and_canonical_key_rejection(fixture):
    s,slots,*_=fixture
    with pytest.raises(BudgetError):
        guarded(fixture,1).reserve(slots[1].request_key,s,100,'toy')
    with pytest.raises(BudgetError):
        guarded(fixture).reserve(fingerprint('salted replacement'),s,100,'toy')
    with pytest.raises(BudgetError):
        guarded(fixture).reserve(slots[0].request_key,s,100,'toy',diagnostic_authorization_id='repeat')
    assert len(readonly_rows(s.ledger_path))==15


def test_ordinary_grounding_failure_preserved_and_continues(fixture):
    s,slots,*_=fixture
    ledger=guarded(fixture)
    ledger.reserve(slots[0].request_key,s,100,'toy')
    ledger.finish(slots[0].request_key,status='failed',returned_model=s.model,
                  usage={'input_tokens':100,'output_tokens':100},error_code='invalid')
    outcomes={slots[0].request_key:{'kind':'experimental_failure','code':'grounding','request_key':slots[0].request_key}}
    guarded(fixture,1,outcomes).reserve(slots[1].request_key,s,100,'toy')
    assert readonly_rows(s.ledger_path)[15]['status']=='failed'


@pytest.mark.parametrize('kind,usage', [('critical',True),('experimental_failure',False),('missing',True)])
def test_critical_missing_or_unknown_accounting_stops(fixture,kind,usage):
    s,slots,*_=fixture
    ledger=guarded(fixture)
    ledger.reserve(slots[0].request_key,s,100,'toy')
    ledger.finish(slots[0].request_key,status='failed',returned_model=s.model,
                  usage={'input_tokens':100,'output_tokens':100} if usage else None)
    outcomes={} if kind=='missing' else {slots[0].request_key:{
        'kind':kind,'code':'invalid','request_key':slots[0].request_key}}
    with pytest.raises(BudgetError):
        guarded(fixture,1,outcomes).reserve(slots[1].request_key,s,100,'toy')
    row=readonly_rows(s.ledger_path)[15]
    if not usage:
        assert row['estimated_cost_usd'] is None and row['reserved_usd']==pytest.approx(.048)


def test_revised_shared_transport_interception(fixture):
    s, slots, _, plan, response, cases = fixture
    def handler(request):
        body=json.loads(request.content)
        assert body['max_output_tokens']==8000 and body['store'] is False
        assert body['text']['format']['strict'] and not body['tools']
        return httpx.Response(200,json={'id':'resp_toy','object':'response','created_at':0,'status':'completed',
            'model':s.model,'output':[{'id':'msg_toy','type':'message','role':'assistant','status':'completed',
            'content':[{'type':'output_text','text':response.model_dump_json(),'annotations':[]}]}],
            'usage':{'input_tokens':100,'output_tokens':100,'total_tokens':200}})
    def factory(**kw):
        assert kw['max_retries']==0
        return openai.OpenAI(**kw,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    provider=OpenAIProvider(s,plan.parents[2],consent=True,client_factory=factory)
    provider.ledger=guarded(fixture,1)
    # Exact A slot must be accounted first; no second network call is needed.
    first=guarded(fixture)
    first.reserve(slots[0].request_key,s,100,'toy')
    first.finish(slots[0].request_key,status='success',returned_model=s.model,
                 usage={'input_tokens':1,'output_tokens':1})
    provider.ledger=guarded(fixture,1,{slots[0].request_key:{'kind':'completed','request_key':slots[0].request_key}})
    result=provider.extract_semantics(cases[0].input)
    assert json.loads(result.content)['profiles'][0]['component']=='Glucose'


def test_review_sizing_reuses_unchanged_catalog(fixture):
    from src.claim_catalog import build_catalog
    from src.candidate_review import ContextSnapshot
    from src.llm.catalog_review_provider import catalog_payload
    s,*_=fixture
    prior=json.loads(Path('docs/candidate_review_preflight_results.json').read_text())
    snap=build_catalog(ContextSnapshot(json.dumps(prior['cases'][0]['context'])))
    payload,bound,model,schema,key=review_payload(snap,s)
    old=OpenAISettings(ledger_path=s.ledger_path,review_max_input_tokens=45000)
    original,oldbound,_,oldschema=catalog_payload(snap,old)
    assert payload['input']==original['input'] and schema==oldschema and bound>=oldbound
    assert payload['max_output_tokens']==8000
    assert bound<=45000


def test_budget_admission_independent_of_attempt_limit(fixture):
    import sqlite3
    s, slots, grant, plan, *_ = fixture
    # Only this isolated ledger is changed; historical real reservations untouched.
    with sqlite3.connect(s.ledger_path) as db:
        db.execute('update requests set estimated_cost_usd=4.98 where request_key=?',
                   (readonly_rows(s.ledger_path)[0]['request_key'],))
    digest=history_digest(readonly_rows(s.ledger_path))
    data=json.loads(plan.read_text());data['historical_digest']=digest
    plan.write_text(json.dumps(data))
    grant=grant.model_copy(update={'historical_digest':digest,'plan_sha256':sha256(plan)})
    ledger=QualityLedger(s.ledger_path,slots[0],grant,{},plan_path=plan,consent=True)
    with pytest.raises(BudgetError):
        ledger.reserve(slots[0].request_key,s,100,'toy')
    assert len(readonly_rows(s.ledger_path))==15


def test_proposed_E_unbound_context_is_never_admitted(fixture):
    s, slots, grant, plan, *_ = fixture
    data=json.loads(plan.read_text())
    data['stages']['review']=data['stages']['pilot']
    plan.write_text(json.dumps(data))
    grant=grant.model_copy(update={'stage':'review','plan_sha256':sha256(plan)})
    with pytest.raises(BudgetError,match='context-unobserved'):
        validate_grant(grant,s,plan,consent=True)


def test_empty_review_skipped_without_provider(fixture):
    s,*_=fixture
    with pytest.raises(ValueError,match='NOT_APPLICABLE'):
        review_payload(NS(legacy=NS(eligible=[])),s)


def test_unexpected_usage_stops_without_reset(fixture):
    s,slots,*_=fixture
    ledger=guarded(fixture)
    ledger.reserve(slots[0].request_key,s,100,'toy')
    ledger.finish(slots[0].request_key,status='success',returned_model=s.model,
                  usage={'input_tokens':16001,'output_tokens':8001})
    outcomes={slots[0].request_key:{'kind':'completed','request_key':slots[0].request_key}}
    with pytest.raises(BudgetError,match='Unexpected usage'):
        guarded(fixture,1,outcomes).reserve(slots[1].request_key,s,100,'toy')
    assert len(readonly_rows(s.ledger_path))==16


def test_preflight_cli_summary_has_no_execution_path(monkeypatch,capsys,tmp_path):
    import evaluation.quality.preflight as module
    monkeypatch.setattr('sys.argv',['preflight'])
    monkeypatch.setattr(module,'load_settings',lambda:NS(project_root=tmp_path))
    slots=[{'task':task,'input_bound':100} for task in ('A','D')]
    monkeypatch.setattr(module,'prepare',lambda *a:{
        'status':'PROPOSED_NOT_APPROVED','stages':{'pilot':{'slots':slots},'remaining':{'slots':[]}},
        'reviews':[],'review_development_sizing':[],'review_size_status':'UNOBSERVED','reservations':{}})
    module.main()
    report=json.loads(capsys.readouterr().out)
    assert report['calls']==0 and report['status']=='PROPOSED_NOT_APPROVED'


def test_shutdown_leaves_durable_pending_and_blocks_next(fixture):
    s,slots,*_=fixture
    ledger=guarded(fixture)
    ledger.reserve(slots[0].request_key,s,100,'toy')
    # Simulate process interruption after atomic reservation, before any settlement.
    with pytest.raises(KeyboardInterrupt):
        raise KeyboardInterrupt()
    with pytest.raises(BudgetError,match='Pending accounting'):
        guarded(fixture,1).reserve(slots[1].request_key,s,100,'toy')
    rows=readonly_rows(s.ledger_path)
    assert len(rows)==16 and rows[-1]['status']=='pending'
    assert rows[-1]['reserved_usd']==pytest.approx(.048)
