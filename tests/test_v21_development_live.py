"""Exact-scope transport/controller checks on isolated synthetic inputs/ledgers only."""
import json,copy
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from src.llm.openai_provider import OpenAIProviderError
from src.semantic_extraction_v2_1.providers import development_cases
from src.semantic_extraction_v2_1.service import payload,decode,VERSION
from src.semantic_extraction_v2_1.review import Snapshot,source_only_comparison
from src.semantic_extraction_v2_1.contracts import Response
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows
from evaluation.semantic_v2_1 import development_controller as ctl
from evaluation.semantic_v2_1.development_guards import Authorization,Slot,PREPARATION,DIRECTORY
from evaluation.semantic_v2_1.development_provider import request_key
from test_openai_provider import api_response,FakeClient
from test_semantic_extraction_v2 import scored,pool

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr('socket.socket.connect',lambda *a,**k:(_ for _ in ()).throw(AssertionError('No network')))

@pytest.fixture
def toy(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    monkeypatch.delenv('OPENAI_LIVE_ENABLED',raising=False);monkeypatch.delenv('OPENAI_LIVE_APPROVED',raising=False)
    root=tmp_path;(root/'.env').write_text('OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\nLOINC_SOURCE_DIR=SYNTHETIC_SOURCES\nKEEP=unrelated\n')
    base=load_settings(root);config=ctl.settings_for(base.openai)
    base.db_path.parent.mkdir(parents=True,exist_ok=True);base.db_path.write_text('SYNTHETIC hash-only database; not official')
    base.source_dir.mkdir();(base.source_dir/'Loinc.csv').write_text('SYNTHETIC source hash fixture; not official rows')
    ledger=UsageLedger(config.ledger_path)
    for i in range(25):
        k=fingerprint(['TOY history',i]);ledger.reserve(k,config,0,'TOY-history')
        ledger.finish(k,status='success' if i<19 else 'failed',returned_model=config.model,usage=None if i==0 else {'input_tokens':0,'output_tokens':0})
    cases=development_cases();data={};inputs=[];slots=[];annotations=[]
    for i,c in enumerate(cases):
        cid=f'TOY-CASE-{i}';assay=c['assay'].model_copy(update={'local_name':f'Synthetic isolated fixture {i}'})
        data[cid]=c['response'].model_dump(mode='json');inputs.append({'case_id':cid,'input':assay.model_dump(mode='json')})
        axes={a:{'state':m.state.upper(),'values':[m.value] if m.state=='known' else []} for a,m in c['response'].profiles[0].by_axis().items() if a!='method_applicability'}
        annotations.append({'case_id':cid,'track':'result','axes':axes,'raw_input_sha256':fingerprint(assay),'method_applicability':'UNKNOWN' if i==1 else 'no','discovery_reference_codes':[],'contrast_codes':[],'conditional_comparison_codes':[],'complete_reference_ranking_denominator':0})
        for task in (['A-v2.1','D-v2.1'] if i==0 else ['D-v2.1']):
            wire,bound,schema=payload(assay,config,task=task[0]);slots.append(Slot(task=task,case_id=cid,track='result',input_sha256=fingerprint(assay),request_key=request_key(wire,schema,config,task[0]),bound=bound,previous_attempts=25+len(slots)))
    folder=root/'evaluation/semantic_v2_1';folder.mkdir(parents=True)
    (folder/'inputs.json').write_text(json.dumps(inputs));(folder/'expectations.json').write_text(json.dumps({'annotations':annotations}))
    prepared={'component':ctl.COMPONENT,'settings':config.model_dump(mode='json',exclude={'ledger_path'}),'input_file':'evaluation/semantic_v2_1/inputs.json','reference_file':'evaluation/semantic_v2_1/expectations.json','ledger_relative_path':str(config.ledger_path.relative_to(root)),'baseline_rows_sha256':fingerprint(readonly_rows(config.ledger_path)),'data_pins':{'database':sha256(base.db_path),'sources':{'Loinc.csv':sha256(base.source_dir/'Loinc.csv')}},'slots':[x.model_dump(mode='json') for x in slots],'pins':{'evaluation/semantic_v2_1/inputs.json':sha256(folder/'inputs.json'),'evaluation/semantic_v2_1/expectations.json':sha256(folder/'expectations.json')}}
    (root/PREPARATION).write_text(json.dumps(prepared))
    grant=Authorization(status='APPROVED',owner_record='ISOLATED TEST APPROVAL not owner approval',preparation_sha256=sha256(root/PREPARATION),slots=slots)
    def process(case,reply,settings,*,task,track):
        parsed=decode(json.loads(reply.content),case.input,task=task)
        content={k:v for k,v in parsed.model_dump(mode='json').items() if k not in ('proposals','abstain')}
        snap=Snapshot(case.input.model_dump_json(),Response.model_validate(content).model_dump_json(),'INTERCEPTED test','toy',VERSION)
        comp,audit=source_only_comparison(snap,track);report=scored(comp)
        result={'condition':task+'-v2.1','snapshot':snap,'comparison':comp,'audit':audit,'assigned_code':None,'requires_human_review':True}
        if task=='D':result.update(scoring=report,retrieval=pool())
        else:result.update(raw_codes=parsed.proposals,guarded_codes=parsed.proposals,invalid_codes=[])
        return result
    monkeypatch.setattr(ctl,'process',process)
    return NS(root=root,config=config,ledger=ledger,slots=slots,grant=grant,data=data,inputs=inputs)

def body(toy,index):
    data=copy.deepcopy(toy.data[toy.slots[index].case_id])
    if index==0:data.update(proposals=[],abstain=True)
    response=api_response(NS(model_dump_json=lambda:json.dumps(data)));response.model=toy.config.model
    return response

def run(toy,index,response=None):
    fake=FakeClient(response or (body(toy,index) if 0<=index<4 else None))
    record=ctl.execute(toy.root,index,component=ctl.COMPONENT,consent=True,client_factory=fake.factory,mode='toy')
    return record,fake.calls

def gates(toy):
    s=load_settings(toy.root);assert not s.openai.enabled and not s.openai.live_approved


def test_four_exact_calls_checkpoint_closure_and_history(toy):
    before=readonly_rows(toy.config.ledger_path);ctl.install_authorization(toy.root,toy.grant)
    for i in (0,1):
        record,calls=run(toy,i);assert record['kind']=='completed' and len(calls)==1;gates(toy)
    with pytest.raises(BudgetError):run(toy,2)
    ctl.checkpoint(toy.root,consent=True)
    for i in (2,3):
        record,calls=run(toy,i);assert record['kind']=='completed' and len(calls)==1;gates(toy)
    rows=readonly_rows(toy.config.ledger_path);assert len(rows)==29 and rows[:25]==before and all(x['reserved_usd']==.048 for x in rows[25:])
    assert json.loads((toy.root/DIRECTORY/'CLOSED.json').read_text())['additional_authorized_calls']==0
    with pytest.raises(BudgetError):run(toy,0)

@pytest.mark.parametrize('index',[-1,4,5])
def test_extra_tasks_never_enter_client(toy,index):
    ctl.install_authorization(toy.root,toy.grant)
    with pytest.raises(BudgetError):run(toy,index)
    assert len(readonly_rows(toy.config.ledger_path))==25


def test_missing_approval_and_wrong_component_block(toy):
    with pytest.raises(BudgetError):run(toy,0)
    ctl.install_authorization(toy.root,toy.grant)
    with pytest.raises(BudgetError):ctl.execute(toy.root,0,component='Condition E',consent=True)
    with pytest.raises(BudgetError):ctl.execute(toy.root,0,component=ctl.COMPONENT,consent=False)
    assert len(readonly_rows(toy.config.ledger_path))==25

@pytest.mark.parametrize('change',['wrong_version','wrong_track'])
def test_domain_errors_preserved_without_retry(toy,change):
    ctl.install_authorization(toy.root,toy.grant);response=body(toy,0);data=json.loads(response.output[0].content[0].text)
    if change=='wrong_version':data['component_version']='semantic-extraction-v2.0'
    else:data['mapping_type']='order'
    response.output[0].content[0].text=json.dumps(data);record,calls=run(toy,0,response)
    assert record['kind']=='experimental_failure' and len(calls)==1 and len(readonly_rows(toy.config.ledger_path))==26;gates(toy)
    with pytest.raises(BudgetError):run(toy,0)
    assert len(run(toy,1)[1])==1

@pytest.mark.parametrize('change',['missing_usage','wrong_model','missing_model'])
def test_critical_errors_close_and_keep_accounting(toy,change):
    ctl.install_authorization(toy.root,toy.grant);response=body(toy,0)
    if change=='missing_usage':response.usage=None
    else:response.model=None if change=='missing_model' else 'wrong-model'
    with pytest.raises((BudgetError,OpenAIProviderError)):run(toy,0,response)
    rows=readonly_rows(toy.config.ledger_path);assert len(rows)==26
    if change=='missing_usage':assert rows[-1]['estimated_cost_usd'] is None and rows[-1]['reserved_usd']==.048
    assert (toy.root/DIRECTORY/'CLOSED.json').exists();gates(toy)


def test_duplicate_pin_change_and_shutdown(toy):
    ctl.install_authorization(toy.root,toy.grant)
    (toy.root/'evaluation/semantic_v2_1/inputs.json').write_text('changed SYNTHETIC input')
    with pytest.raises(BudgetError):run(toy,0)
    assert len(readonly_rows(toy.config.ledger_path))==25
    ctl.shutdown(toy.root);gates(toy);assert (toy.root/DIRECTORY/'CLOSED.json').exists()


def test_native_sdk_interception_strict_real_controller(toy):
    import httpx,openai
    ctl.install_authorization(toy.root,toy.grant);calls=[];data=json.loads(body(toy,0).output[0].content[0].text)
    def handler(request):
        wire=json.loads(request.content);calls.append(wire)
        assert wire['text']['format']['strict'] and not wire['store'] and not wire['background'] and wire['tools']==[]
        assert wire['max_output_tokens']==8000 and wire['reasoning']=={'effort':'low'}
        assert 'reference_file' not in json.dumps(wire) and 'expected_workflow' not in json.dumps(wire)
        return httpx.Response(200,json={'id':'resp_toy','object':'response','created_at':0,'model':toy.config.model,'status':'completed','output':[{'id':'msg_toy','type':'message','role':'assistant','status':'completed','content':[{'type':'output_text','text':json.dumps(data),'annotations':[]}]}],'usage':{'input_tokens':100,'output_tokens':100,'total_tokens':200}})
    def factory(**kw):
        assert kw['max_retries']==0
        return openai.OpenAI(**kw,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    record=ctl.execute(toy.root,0,component=ctl.COMPONENT,consent=True,client_factory=factory,mode='toy')
    assert record['kind']=='completed' and len(calls)==1 and record['mode']=='toy';gates(toy)


def test_interruption_closes_gates_keeps_pending_reservation(toy):
    ctl.install_authorization(toy.root,toy.grant)
    def interrupted(**kw):raise KeyboardInterrupt()
    with pytest.raises(KeyboardInterrupt):ctl.execute(toy.root,0,component=ctl.COMPONENT,consent=True,client_factory=interrupted,mode='toy')
    rows=readonly_rows(toy.config.ledger_path);assert len(rows)==26 and rows[-1]['status']=='pending' and rows[-1]['reserved_usd']==.048
    assert (toy.root/DIRECTORY/'CLOSED.json').exists();gates(toy)


def test_unapproved_binding_and_budget_settings_rejected(toy):
    with pytest.raises(BudgetError):ctl.install_authorization(toy.root,toy.grant.model_copy(update={'status':'PROPOSED_NOT_APPROVED'}))
    ctl.install_authorization(toy.root,toy.grant)
    from evaluation.semantic_v2_1.development_guards import FreshLedger
    slot=toy.slots[0];ledger=FreshLedger(toy.config.ledger_path,toy.root,toy.grant,slot,consent=True)
    for config in [toy.config.model_copy(update={'enabled':True,'live_approved':True,'budget_usd':.001}),toy.config.model_copy(update={'enabled':True,'live_approved':True,'max_requests':99})]:
        with pytest.raises(BudgetError):ledger.reserve(slot.request_key,config,slot.bound,VERSION+'-A')
    assert len(readonly_rows(toy.config.ledger_path))==25
