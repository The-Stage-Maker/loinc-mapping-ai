"""Generic Delta development fixtures only; no FV2 raw cases enter providers."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from src.extraction import fingerprint
from src.config import load_settings
from src.llm.usage import UsageLedger,BudgetError
from src.llm.base import ProviderReply
from src.semantic_extraction_v2.service import payload,Response,Baseline
from src.semantic_extraction_v2.review import Snapshot,source_only_comparison
from src.semantic_extraction_v2.live_provider import request_key,LiveV2Provider
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows
from evaluation.semantic_v2 import live_controller as controller
from evaluation.semantic_v2.fresh_guards import Slot,Authorization,ScopedSettings,PREPARATION,DIRECTORY
from evaluation.semantic_v2.fresh_metrics import assess
from test_semantic_extraction_v2 import fresh,scored,pool
from test_openai_provider import api_response,FakeClient


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def block(*a,**kw):raise AssertionError('No live network in controller verification')
    monkeypatch.setattr(socket.socket,'connect',block)
    monkeypatch.setattr(socket,'create_connection',block)


@pytest.fixture
def toy(fresh,tmp_path,monkeypatch):
    assay,data=fresh
    monkeypatch.delenv('OPENAI_LIVE_ENABLED',raising=False)
    monkeypatch.delenv('OPENAI_LIVE_APPROVED',raising=False)
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    root=tmp_path
    (root/'.env').write_text('OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\nPRESERVE=unrelated\nLOINC_SOURCE_DIR=SYNTHETIC_SOURCES\n')
    base=load_settings(root);settings=controller.settings_for(base.openai)
    base.db_path.parent.mkdir(parents=True,exist_ok=True)
    base.db_path.write_text('SYNTHETIC NOT OFFICIAL DB; hash-only fixture')
    base.source_dir.mkdir(parents=True,exist_ok=True)
    (base.source_dir/'Loinc.csv').write_text('SYNTHETIC SOURCE; not an official row')
    ledger=UsageLedger(settings.ledger_path)
    for i in range(19):
        key=fingerprint(['separate toy historical request',i])
        ledger.reserve(key,settings,1,'toy-history')
        ledger.finish(key,status='success' if i<13 else 'failed',returned_model=settings.model,
            usage=None if i==0 else {'input_tokens':0,'output_tokens':0})
    items=[];slots=[]
    for i in range(3):
        case_id=f'TOY-V2-{i+1}'
        source=assay.model_copy(update={'local_name':f'Generic Delta development fixture {i+1}'})
        items.append({'case_id':case_id,'input':source.model_dump(mode='json')})
        for task in ('A-v2','D-v2'):
            wire,bound,schema=payload(source,settings,task=task[0])
            slots.append(Slot(task=task,case_id=case_id,track='result',input_sha256=fingerprint(source),
                request_key=request_key(wire,schema,settings,task[0]),bound=bound,previous_attempts=19+len(slots)))
    folder=root/'evaluation/semantic_v2';folder.mkdir(parents=True)
    (folder/'inputs.json').write_text(json.dumps(items))
    axes={r['axis']:{'state':'KNOWN' if r['meaning']['state']=='known' else 'UNKNOWN',
          'values':[r['meaning']['value']] if r['meaning']['state']=='known' else []}
          for r in data['profiles'][0]['readings'] if r['axis']!='method_applicability'}
    annotations=[{'case_id':c['case_id'],'track':'result','raw_input_sha256':slots[i*2].input_sha256,
        'axes':axes,'method_applicability':'no','discovery_reference_codes':['SYNTHETIC-DELTA'] if i==0 else [],
        'conditional_comparison_codes':[] if i==0 else ['SYNTHETIC-DELTA'],'contrast_codes':[],
        'complete_reference_ranking_denominator':int(i==0)} for i,c in enumerate(items)]
    (folder/'refs.json').write_text(json.dumps({'annotations':annotations}))
    prepared={'component':'semantic-extraction-v2.0','settings':settings.model_dump(mode='json',exclude={'ledger_path'}),
        'baseline_rows_sha256':fingerprint(readonly_rows(settings.ledger_path)),
        'ledger_relative_path':str(settings.ledger_path.relative_to(root)),
        'input_file':'evaluation/semantic_v2/inputs.json','reference_file':'evaluation/semantic_v2/refs.json',
        'slots':[s.model_dump(mode='json') for s in slots],
        'data_pins':{'database':sha256(base.db_path),'sources':{'Loinc.csv':sha256(base.source_dir/'Loinc.csv')}},
        'pins':{f'evaluation/semantic_v2/{n}':sha256(folder/n) for n in ('inputs.json','refs.json')}}
    (root/PREPARATION).write_text(json.dumps(prepared))
    grant=Authorization(status='APPROVED',owner_record='ISOLATED TEST APPROVAL NOT REAL OWNER',
        preparation_sha256=sha256(root/PREPARATION),slots=slots)
    def processing(case,reply,settings,*,task,track):
        # Exercise real V2 evidence/notice adapter/scoring using synthetic-only
        # candidates. Avoid a real terminology DB or final-reference correction.
        parsed=Baseline.model_validate_json(reply.content) if task=='A' else Response.model_validate_json(reply.content)
        result={k:v for k,v in parsed.model_dump(mode='json').items() if k not in ('proposals','abstain')}
        snap=Snapshot(case.input.model_dump_json(),Response.model_validate(result).model_dump_json(),
            'INTERCEPTED DEVELOPMENT','toy','semantic-extraction-prompt-v2.0')
        compared,audit=source_only_comparison(snap,'result')
        common={'condition':task+'-v2','snapshot':snap,'comparison':compared,'audit':audit,
                'assigned_code':None,'requires_human_review':True}
        if task=='D':common.update(scoring=scored(compared),retrieval=pool())
        else:common.update(raw_codes=parsed.proposals,guarded_codes=parsed.proposals,
                           invalid_codes=[],abstain=parsed.abstain)
        return common
    monkeypatch.setattr(controller,'process',processing)
    return NS(root=root,settings=settings,ledger=ledger,grant=grant,slots=slots,
              assay=assay,data=data,items=items,annotations=annotations)


def reply_body(toy,index):
    data=copy.deepcopy(toy.data)
    if index%2==0:data.update(proposals=['SYNTHETIC-DELTA'],abstain=False)
    return Baseline.model_validate(data) if index%2==0 else Response.model_validate(data)


def run(toy,index,body=None):
    fake=FakeClient(api_response(body or reply_body(toy,index)))
    record=controller.execute(toy.root,index,component='semantic-extraction-v2.0',consent=True,
        client_factory=fake.factory,mode='toy')
    return record,fake


def test_exact_six_requests_checkpoint_closure_and_history(toy):
    before=readonly_rows(toy.settings.ledger_path)
    controller.install_authorization(toy.root,toy.grant)
    for i in range(6):
        if i==2:
            with pytest.raises(BudgetError,match='checkpoint'):
                run(toy,2)
            assert toy.ledger.summary()['attempts']==21
            controller.checkpoint(toy.root,consent=True)
        result,client=run(toy,i)
        assert result['status']=='completed' and len(client.calls)==1
        assert client.options[0]['max_retries']==0
        assert client.calls[0]['max_output_tokens']==8000 and not client.calls[0]['store']
        assert not load_settings(toy.root).openai.enabled
    after=readonly_rows(toy.settings.ledger_path)
    assert after[:19]==before and len(after)==25
    assert all(r['reserved_usd']==pytest.approx(.048) for r in after[19:])
    assert (toy.root/DIRECTORY/'CLOSED.json').exists()
    with pytest.raises(BudgetError,match='closed'):run(toy,0)


def test_inactive_grant_cannot_install_or_send(toy):
    grant=toy.grant.model_copy(update={'status':'PROPOSED_NOT_APPROVED','owner_record':None})
    before=toy.settings.ledger_path.read_bytes()
    with pytest.raises(BudgetError):controller.install_authorization(toy.root,grant)
    with pytest.raises(BudgetError):run(toy,0)
    assert toy.settings.ledger_path.read_bytes()==before
    assert not (toy.root/DIRECTORY/'AUTHORIZATION.json').exists()


@pytest.mark.parametrize('change',['component','index','order','consent'])
def test_unapproved_tasks_and_order_do_not_call(toy,change):
    controller.install_authorization(toy.root,toy.grant)
    fake=FakeClient(api_response(reply_body(toy,0)))
    args={'component':'semantic-extraction-v2.0','consent':True,'client_factory':fake.factory,'mode':'toy'}
    index=0
    if change=='component':args['component']='candidate-review-v2'
    elif change=='index':index=6
    elif change=='order':index=1
    else:args['consent']=False
    with pytest.raises(BudgetError):controller.execute(toy.root,index,**args)
    assert not fake.calls and toy.ledger.summary()['attempts']==19


@pytest.mark.parametrize('task',['E','D','A-v1'])
def test_slot_schema_rejects_other_tasks(toy,task):
    with pytest.raises(ValueError):
        Slot(**{**toy.slots[0].model_dump(),'task':task})


def test_missing_usage_holds_reservation_and_closes(toy):
    controller.install_authorization(toy.root,toy.grant)
    body=api_response(reply_body(toy,0));body.usage=None;client=FakeClient(body)
    with pytest.raises(BudgetError,match='unknown usage'):
        controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
                           client_factory=client.factory,mode='toy')
    row=readonly_rows(toy.settings.ledger_path)[-1]
    assert row['estimated_cost_usd'] is None and row['reserved_usd']==pytest.approx(.048)
    assert len(client.calls)==1 and not load_settings(toy.root).openai.live_approved
    assert (toy.root/DIRECTORY/'CLOSED.json').exists()


@pytest.mark.parametrize('bad',['track','version'])
def test_wrong_track_or_component_response_rejected_not_repaired(toy,bad):
    controller.install_authorization(toy.root,toy.grant)
    body=api_response(reply_body(toy,0));raw=json.loads(body.output[0].content[0].text)
    if bad=='version':raw['component_version']='semantic-extraction-v1'
    else:raw['profiles'][0]['track']='order'
    body.output[0].content[0].text=json.dumps(raw)
    client=FakeClient(body)
    r=controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
                         client_factory=client.factory,mode='toy')
    assert r['kind']=='experimental_failure' and not r['metrics']['domain_accepted']
    assert len(client.calls)==1 and r['metrics']['discovery']['top1']['numerator']==0
    assert not load_settings(toy.root).openai.enabled


def test_duplicate_claim_and_changed_input_block_before_call(toy):
    controller.install_authorization(toy.root,toy.grant)
    run(toy,0)
    with pytest.raises(BudgetError):run(toy,0)
    assert toy.ledger.summary()['attempts']==20


def test_changed_pin_fails_without_new_accounting(toy):
    controller.install_authorization(toy.root,toy.grant)
    (toy.root/'evaluation/semantic_v2/inputs.json').write_text('[]')
    with pytest.raises(BudgetError,match='integrity'):run(toy,0)
    assert toy.ledger.summary()['attempts']==19


def test_bad_case_or_request_fingerprint_permit_rejected(toy):
    controller.install_authorization(toy.root,toy.grant)
    permit=controller.Permit(toy.root,toy.grant,toy.slots[0],consent=True)
    settings=toy.settings.model_copy(update={'enabled':True,'live_approved':True})
    with pytest.raises(BudgetError):
        permit.authorize(toy.assay,settings,component='semantic-extraction-v2.0',task='A-v2',
            case_id='TOY-not-approved',key=toy.slots[0].request_key,bound=toy.slots[0].bound)
    assert toy.ledger.summary()['attempts']==19


def test_ordinary_domain_failure_preserved_then_next_pair_request(toy):
    controller.install_authorization(toy.root,toy.grant)
    body=api_response(reply_body(toy,0));body.output[0].content[0].text='{"invalid":"body"}'
    c=FakeClient(body)
    r=controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
        client_factory=c.factory,mode='toy')
    assert r['kind']=='experimental_failure' and len(c.calls)==1
    run(toy,1)
    controller.checkpoint(toy.root,consent=True)
    run(toy,2)
    assert toy.ledger.summary()['attempts']==22


def test_keyboard_interrupt_closes_preserves_pending_and_disables(toy):
    controller.install_authorization(toy.root,toy.grant)
    c=FakeClient(error=KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
            client_factory=c.factory,mode='toy')
    row=readonly_rows(toy.settings.ledger_path)[-1]
    assert row['status']=='pending' and row['reserved_usd']==pytest.approx(.048)
    assert not load_settings(toy.root).openai.enabled
    assert (toy.root/DIRECTORY/'CLOSED.json').exists()


def test_shutdown_does_not_reset_spending_or_authorization(toy):
    controller.install_authorization(toy.root,toy.grant)
    before=toy.settings.ledger_path.read_bytes()
    controller.shutdown(toy.root)
    assert toy.settings.ledger_path.read_bytes()==before
    with pytest.raises(BudgetError,match='closed'):run(toy,0)


def test_conditionals_are_not_accepted_ranking_gold(toy):
    parsed=reply_body(toy,2);annotation=toy.annotations[1]
    r=assess(annotation,parsed,None,domain_accepted=True)
    assert r['discovery']['top1']['denominator']==0
    assert r['discovery']['top3']['denominator']==0
    bad={**annotation,'discovery_reference_codes':['SYNTHETIC-DELTA'],'complete_reference_ranking_denominator':1}
    with pytest.raises(ValueError):assess(bad,parsed,None,domain_accepted=True)


def test_guarded_runtime_records_never_contain_test_key(toy):
    controller.install_authorization(toy.root,toy.grant);run(toy,0)
    for p in (toy.root/'runtime').rglob('*.json'):
        assert 'synthetic-test-secret' not in p.read_text()


def test_native_sdk_wire_for_new_live_provider_is_strict_and_offline(toy):
    import httpx,openai
    controller.install_authorization(toy.root,toy.grant)
    captured=[]
    def handler(request):
        wire=json.loads(request.content);captured.append(wire)
        return httpx.Response(200,json={'id':'resp_toy','object':'response','created_at':0,
            'status':'completed','model':toy.settings.model,
            'output':[{'id':'msg_toy','type':'message','role':'assistant','status':'completed',
             'content':[{'type':'output_text','text':reply_body(toy,0).model_dump_json(),'annotations':[]}]}],
            'usage':{'input_tokens':111,'output_tokens':222,'total_tokens':333}})
    def factory(**kwargs):
        assert kwargs['max_retries']==0
        return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    record=controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
        client_factory=factory,mode='toy')
    wire=captured[0]
    assert wire['text']['format']['strict'] and wire['text']['format']['schema']['additionalProperties'] is False
    assert wire['store'] is False and wire['background'] is False and wire['tools']==[]
    assert wire['truncation']=='disabled' and wire['reasoning']=={'effort':'low'}
    assert wire['model']==toy.settings.model and wire['max_output_tokens']==8000
    assert record['metadata']['usage']['input_tokens']==111
    assert 'discovery_reference_codes' not in json.dumps(wire)
    assert 'conditional_comparison_codes' not in json.dumps(wire)
    assert record['mode']=='toy'


def test_wrong_returned_model_is_critical_and_no_switch(toy):
    controller.install_authorization(toy.root,toy.grant)
    body=api_response(reply_body(toy,0));body.model='gpt-other-snapshot';c=FakeClient(body)
    with pytest.raises(OpenAIError):
        controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,client_factory=c.factory,mode='toy')
    assert len(c.calls)==1 and c.calls[0]['model']==toy.settings.model
    assert (toy.root/DIRECTORY/'CLOSED.json').exists()


# Shared error class alias only; no provider execution during collection.
from src.llm.openai_provider import OpenAIProviderError as OpenAIError


@pytest.mark.parametrize('bound',[16001,0,-1])
def test_complete_bound_reserve_guard_before_writes(toy,bound):
    from evaluation.semantic_v2.fresh_guards import FreshLedger
    controller.install_authorization(toy.root,toy.grant)
    settings=toy.settings.model_copy(update={'enabled':True,'live_approved':True})
    ledger=FreshLedger(toy.settings.ledger_path,toy.root,toy.grant,toy.slots[0],consent=True)
    with pytest.raises(BudgetError):
        ledger.reserve(toy.slots[0].request_key,settings,bound,'semantic-extraction-prompt-v2.0-A')
    assert toy.ledger.summary()['attempts']==19


def test_budget_admission_independent_of_scope_and_ceiling(toy):
    import sqlite3
    controller.install_authorization(toy.root,toy.grant)
    # Modify only isolated history, then explicitly pin this different toy baseline.
    first=readonly_rows(toy.settings.ledger_path)[0]['request_key']
    with sqlite3.connect(toy.settings.ledger_path) as db:
        db.execute('update requests set estimated_cost_usd=4.98 where request_key=?',(first,))
    prepared=json.loads((toy.root/PREPARATION).read_text())
    prepared['baseline_rows_sha256']=fingerprint(readonly_rows(toy.settings.ledger_path))
    (toy.root/PREPARATION).write_text(json.dumps(prepared))
    grant=toy.grant.model_copy(update={'preparation_sha256':sha256(toy.root/PREPARATION)})
    (toy.root/DIRECTORY/'AUTHORIZATION.json').write_text(grant.model_dump_json())
    c=FakeClient(api_response(reply_body(toy,0)))
    with pytest.raises(BudgetError):
        controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,client_factory=c.factory,mode='toy')
    assert not c.calls and toy.ledger.summary()['attempts']==19


def test_unsafe_positive_projection_stops_before_continuation(toy,monkeypatch):
    from src.scoring_models import SemanticValue
    controller.install_authorization(toy.root,toy.grant)
    actual=controller.process
    def unsafe(*args,**kwargs):
        r=actual(*args,**kwargs)
        r['comparison']=r['comparison'].model_copy(update={'method':SemanticValue(
            value='invented',provenance='explicit',source='invented',supporting_text='invented')})
        return r
    monkeypatch.setattr(controller,'process',unsafe)
    with pytest.raises(BudgetError):run(toy,0)
    assert (toy.root/DIRECTORY/'CLOSED.json').exists()
    assert not load_settings(toy.root).openai.enabled


def test_injected_transport_cannot_be_reported_live(toy):
    controller.install_authorization(toy.root,toy.grant)
    with pytest.raises(BudgetError,match='toy'):
        controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
            client_factory=FakeClient().factory,mode='live')
    assert toy.ledger.summary()['attempts']==19


def test_conflict_diagnostic_checks_actual_opposing_meanings(toy):
    raw=copy.deepcopy(toy.data)
    prop=next(r for r in raw['profiles'][0]['readings'] if r['axis']=='property')
    first=copy.deepcopy(prop['meaning']);second=copy.deepcopy(first)
    second['value']='SCnc';second['evidence'].update(source_field='supporting_notes',text='substance concentration')
    prop['meaning']={'state':'conflicted','value':None,'provenance':'unknown','assertions':[first,second]}
    parsed=Response.model_validate(raw)
    annotation={**toy.annotations[2],'source_assertions':[
        {'value':'MCnc','source_field':'description','quote':'mass concentration'},
        {'value':'SCnc','source_field':'supporting_notes','quote':'substance concentration'}]}
    assay=toy.assay.model_copy(update={'supporting_notes':'substance concentration'})
    result=assess(annotation,parsed,None,domain_accepted=True,assay=assay)
    assert result['conflict_diagnostic']['both_expected_meanings_retained']
    assert all(a['anchor_found'] for a in result['conflict_diagnostic']['actual_assertions'])
    second['value']='unrelated unsupported meaning'
    parsed=Response.model_validate(raw)
    result=assess(annotation,parsed,None,domain_accepted=True,assay=assay)
    assert not result['conflict_diagnostic']['both_expected_meanings_retained']


def test_expected_applicability_no_requires_explicit_provenance(toy):
    raw=copy.deepcopy(toy.data)
    app=next(r for r in raw['profiles'][0]['readings'] if r['axis']=='method_applicability')['meaning']
    app.update(provenance='inferred',rationale='Only a model inference')
    parsed=Response.model_validate(raw)
    result=assess(toy.annotations[0],parsed,None,domain_accepted=True)
    assert not result['method_applicability']['correct']
    assert result['clarification']['application_required_from_unresolved_evidence']


def test_terminology_data_integrity_fails_before_request(toy):
    controller.install_authorization(toy.root,toy.grant)
    base=load_settings(toy.root);base.db_path.write_text('SYNTHETIC CHANGED DATA')
    with pytest.raises(BudgetError,match='integrity'):run(toy,0)
    assert toy.ledger.summary()['attempts']==19


def test_rejected_v2_raw_proposals_are_diagnostic_only():
    from evaluation.semantic_v2.fresh_metrics import raw_proposal_diagnostic
    r=raw_proposal_diagnostic({'capture_complete':True,'raw_text':'{"proposals":["INVALID","SYNTHETIC-A"]}'})
    assert r['raw_codes']==['INVALID','SYNTHETIC-A'] and not r['guarded_codes']
    assert raw_proposal_diagnostic({'capture_complete':False})['raw_codes'] is None


def test_unsupported_quote_never_enters_verified_comparison(toy):
    controller.install_authorization(toy.root,toy.grant)
    raw=copy.deepcopy(toy.data)
    prop=next(r for r in raw['profiles'][0]['readings'] if r['axis']=='property')['meaning']
    prop['evidence']['text']='fabricated support'
    raw.update(proposals=['SYNTHETIC-DELTA'],abstain=False)
    record,client=run(toy,0,Baseline.model_validate(raw))
    assert record['status']=='completed'  # Domain-valid but grounding failure retained.
    assert record['result']['comparison']['property']['value'] is None
    assert 'property' in record['result']['audit']['blocked_axes']
    assert record['result']['assigned_code'] is None and len(client.calls)==1


def test_failed_hybrid_retains_scheduled_reference_denominators(toy):
    annotation=toy.annotations[0]
    hybrid=assess(annotation,None,None,domain_accepted=False,condition='D-v2')
    assert hybrid['discovery']['recall_at_50']=={'numerator':0,'denominator':1}
    assert hybrid['eligible']['top1_denominator']==1 and not hybrid['eligible']['stage_reached']
    assert hybrid['eligible']['codes']==[]
    baseline=assess(annotation,None,None,domain_accepted=False,condition='A-v2')
    assert baseline['discovery']['recall_at_50']['denominator']==0
    assert baseline['eligible']['top1_denominator']==0
    assert baseline['discovery']['top1']['denominator']==1


def test_missing_returned_model_cannot_pass_operational_checkpoint(toy):
    controller.install_authorization(toy.root,toy.grant)
    body=api_response(reply_body(toy,0));body.model=None;client=FakeClient(body)
    with pytest.raises(OpenAIError):
        controller.execute(toy.root,0,component='semantic-extraction-v2.0',consent=True,
            client_factory=client.factory,mode='toy')
    assert len(client.calls)==1 and (toy.root/DIRECTORY/'CLOSED.json').exists()
    assert not load_settings(toy.root).openai.enabled
