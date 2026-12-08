"""OFFLINE ONLY: development fixtures, isolated ledgers and intercepted responses."""
import json
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
import httpx
import openai
from openai.lib._parsing._responses import type_to_text_format_param
from evaluation.contracts import RawCase
from evaluation.dataset import sha256
from evaluation.live.baseline import BaselineResponse,baseline_payload,task_fingerprint
from evaluation.live.authorization import Authorization,Slot,readonly_rows,history_digest,validate_grant
from evaluation.live.providers import GuardedTask
from evaluation.live.capture import Capture,MAX_CAPTURE_BYTES
from evaluation.live.metrics import raw_audit
from evaluation.live.session import PairedSession
from src.config import load_settings
from src.extraction import ExtractionSnapshot,fingerprint
from src.llm.openai_provider import request_payload,OpenAIProviderError
from src.llm.openai_schema import OpenAIExtractionResponse,validate_wire_shape
from src.llm.usage import UsageLedger,BudgetError
from test_openai_provider import fixture_input,api_response,FakeClient

@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def blocked(*a,**k):raise AssertionError('No network in evaluation preparation tests')
    monkeypatch.setattr(socket.socket,'connect',blocked)
    monkeypatch.setattr(socket,'create_connection',blocked)

@pytest.fixture
def development(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=load_settings(tmp_path,environ={'LOINC_VERSION':'9.99','OPENAI_MAX_REQUESTS':'15',
        'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    s=s.model_copy(update={'scoring_config_path':Path('config/scoring.json').resolve()})
    assay,extracted=fixture_input()
    cases=[RawCase(case_id='TOY-one',input=assay),RawCase(case_id='TOY-two',input=assay.model_copy(update={'local_name':'Different isolated toy assay'}))]
    ledger=UsageLedger(s.openai.ledger_path)
    for i in range(15):
        k=f'{i:064x}';ledger.reserve(k,s.openai,1,'toy historical baseline')
        ledger.finish(k,status='failed' if i==0 else 'success',returned_model=s.openai.model,
            usage=None if i==0 else {'input_tokens':0,'output_tokens':0})
    rows=readonly_rows(s.openai.ledger_path);slots=[]
    for c in cases:
        for task in ('A','D'):
            payload,_,version=baseline_payload(c.input,s.openai) if task=='A' else request_payload(c.input,s.openai)
            schema=BaselineResponse if task=='A' else OpenAIExtractionResponse
            slots.append(Slot(task=task,case_id=c.case_id,track='result',input_sha256=fingerprint(c.input),
                request_key=task_fingerprint(payload,schema,s.openai,version),expected_previous_attempts=15+len(slots)))
    directory=tmp_path/'evaluation/live';directory.mkdir(parents=True)
    selection={'selected':[{'case_id':c.case_id,'track':'result','raw_sha256':fingerprint(c.input)} for c in cases]}
    (directory/'selection.json').write_text(json.dumps(selection))
    (tmp_path/'toy-code.txt').write_text('Frozen toy preparation')
    prep={'slots':[s.model_dump() for s in slots],'code_hashes':{'toy-code.txt':sha256(tmp_path/'toy-code.txt')}}
    (directory/'preparation.json').write_text(json.dumps(prep))
    grant=Authorization(status='APPROVED',owner_approval_record='ISOLATED TEST APPROVAL, NOT OWNER',
        selection_sha256=sha256(directory/'selection.json'),preparation_sha256=sha256(directory/'preparation.json'),
        baseline_history_sha256=history_digest(rows),slots=slots)
    return s,cases,extracted,grant,ledger

def a_response(profile,code='2345-7'):
    return BaselineResponse(mapping_type='result',profile=profile,proposals=[{'code':code}],abstain=False,
        clarification_questions=[],uncertainties=[],requires_human_review=True)

def test_strict_schema_serialization_and_invalid_ids_auditable(development):
    s,cases,extracted,_,_=development
    response=a_response(extracted.profiles[0],'999999999-9')
    schema=BaselineResponse.model_json_schema()
    assert type_to_text_format_param(BaselineResponse)['schema']==schema
    validate_wire_shape(response.model_dump(mode='json'),schema)
    payload,bound,_=baseline_payload(cases[0].input,s.openai)
    assert bound<8000 and not payload['tools'] and not payload['background'] and payload['store'] is False
    assert payload['input'][1]['content']==request_payload(cases[0].input,s.openai)[0]['input'][1]['content']
    assert 'acceptable_codes' not in payload['input'][1]['content']

@pytest.mark.parametrize('gate',['proposal','enabled','approved','consent'])
def test_no_authorization_no_client_or_ledger_write(development,gate):
    s,cases,_,grant,ledger=development;settings=s.openai;consent=True
    if gate=='proposal':grant=grant.model_copy(update={'status':'PROPOSED_NOT_APPROVED'})
    if gate=='enabled':settings=settings.model_copy(update={'enabled':False})
    if gate=='approved':settings=settings.model_copy(update={'live_approved':False})
    if gate=='consent':consent=False
    def forbidden(**k):raise AssertionError('No client before authorization')
    before=sha256(settings.ledger_path)
    with pytest.raises(BudgetError):GuardedTask(settings,s.project_root,grant,grant.slots[0],consent=consent,client_factory=forbidden).execute(cases[0])
    assert sha256(settings.ledger_path)==before and ledger.summary()['attempts']==15
    assert settings.max_requests==15

def test_exact_case_and_prompt_binding_before_client(development):
    s,cases,_,g,ledger=development
    p=GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=lambda **k:pytest.fail('No client'))
    for c in [cases[1],cases[0].model_copy(update={'input':cases[0].input.model_copy(update={'description':'Changed input'})})]:
        with pytest.raises(BudgetError):p.execute(c)
    (s.project_root/'toy-code.txt').write_text('changed')
    with pytest.raises(BudgetError):p.execute(cases[0])
    assert ledger.summary()['attempts']==15

def test_shared_transport_usage_and_raw_capture(development):
    s,cases,response,g,ledger=development;fake=FakeClient(api_response(a_response(response.profiles[0],'INVALID-ID')))
    reply=GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    assert BaselineResponse.model_validate_json(reply.content).proposals[0].code=='INVALID-ID'
    assert fake.options[0]['max_retries']==0 and fake.calls[0]['store'] is False
    record=json.loads((s.project_root/'runtime/evaluation_live_audit'/ (g.slots[0].request_key+'.json')).read_text())
    assert raw_audit(record)['codes']==['INVALID-ID']
    assert ledger.summary()['attempts']==16
    with pytest.raises(BudgetError):GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    assert len(fake.calls)==1

def test_four_scoped_requests_never_exceed19_and_preserve_unknown(development):
    s,cases,response,g,ledger=development
    for index,slot in enumerate(g.slots):
        body=a_response(response.profiles[0]) if slot.task=='A' else response
        GuardedTask(s.openai,s.project_root,g,slot,consent=True,client_factory=FakeClient(api_response(body)).factory).execute(cases[index//2])
        out=s.openai.ledger_path.parent/'evaluation_live_outcomes';out.mkdir(exist_ok=True)
        (out/(slot.request_key+'.json')).write_text(json.dumps({'status':'completed','request_key':slot.request_key}))
    rows=readonly_rows(s.openai.ledger_path)
    assert len(rows)==19 and rows[0]['estimated_cost_usd'] is None and rows[0]['reserved_usd']==.024
    assert s.openai.max_requests==15
    with pytest.raises(BudgetError):GuardedTask(s.openai,s.project_root,g,g.slots[-1],consent=True).execute(cases[1])

def test_failed_request_and_missing_usage_stop_next_slot(development):
    s,cases,_,g,ledger=development
    fake=FakeClient(error=ValueError('synthetic transport failure'))
    with pytest.raises(OpenAIProviderError):GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    rows=readonly_rows(s.openai.ledger_path);assert rows[-1]['status']=='failed' and rows[-1]['estimated_cost_usd'] is None and rows[-1]['reserved_usd']==.024
    with pytest.raises(BudgetError):GuardedTask(s.openai,s.project_root,g,g.slots[1],consent=True,client_factory=fake.factory).execute(cases[0])
    assert len(fake.calls)==1

def test_pipeline_outcome_required_for_continuation(development):
    s,cases,response,g,ledger=development
    GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=FakeClient(api_response(a_response(response.profiles[0]))).factory).execute(cases[0])
    with pytest.raises(BudgetError,match='outcome absent'):GuardedTask(s.openai,s.project_root,g,g.slots[1],consent=True).execute(cases[0])
    assert ledger.summary()['attempts']==16

def test_capture_redacts_secret_bounds_and_never_logs_prompt(tmp_path):
    capture=Capture(tmp_path,'a'*64)
    capture.acquire({'output':[{'type':'message','content':[{'type':'output_text','text':'synthetic-secret '+ 'x'*(MAX_CAPTURE_BYTES+20)}]}]},'synthetic-secret')
    text=(tmp_path/'runtime/evaluation_live_audit'/('a'*64+'.json')).read_text()
    assert 'synthetic-secret' not in text and capture.record['truncated'] and capture.record['credential_redacted']
    assert raw_audit(capture.record)['state']=='unobserved'
    assert raw_audit({'capture_complete':True,'raw_text':'not json'})['codes'] is None

def test_source_only_confirmation_rejects_unsupported_preserves_unknown(development):
    from evaluation.live.pipeline import source_only_review
    s,cases,response,_,_=development;p=response.profiles[0].model_copy(deep=True)
    p.evidence[0].supporting_text='A fabricated quote absent from the original source'
    snap=ExtractionSnapshot(cases[0].input.model_dump_json(),
        response.model_copy(update={'profiles':[p]}).model_dump_json(),'INTERCEPTED DEVELOPMENT ONLY','toy','semantic_extraction_v1')
    comparison,actions,findings=source_only_review(snap)
    assert comparison.component.provenance=='unknown' and comparison.method.value is None
    assert next(x for x in actions if x['axis']=='component')['action'].startswith('WITHHELD')
    assert findings

def test_d_reuses_original_provider_and_frozen_raw_query(development,monkeypatch):
    from evaluation.live.pipeline import process_d
    from src.llm.base import ProviderReply
    from src.search import SearchResult
    import evaluation.live.pipeline as pipe
    s,cases,response,_,_=development;queries=[]
    def fake(settings,query,track):
        queries.append(query);return SearchResult(query,query,track,'TOY','9.99',50,10)
    monkeypatch.setattr(pipe,'search_candidates',fake)
    reply=ProviderReply(response.model_dump_json(),'INTERCEPTED DEVELOPMENT ONLY','toy')
    result=process_d(cases[0],reply,s,observation_mode='toy')
    assert queries==[cases[0].input.component_hint]
    assert result['E_enabled'] is False and result['assigned_code'] is None
    assert result['observation']['mode']=='toy'

def test_sdk_intercepted_strict_request_no_endpoint_claim(development):
    s,cases,response,g,_=development;captured=[]
    def handler(request):
        captured.append(json.loads(request.content));body=a_response(response.profiles[0]).model_dump(mode='json')
        return httpx.Response(200,json={'id':'resp_toy','object':'response','created_at':0,'status':'completed',
            'model':s.openai.model,'output':[{'id':'msg_toy','type':'message','role':'assistant','status':'completed','content':[{'type':'output_text','text':json.dumps(body),'annotations':[]}]}],
            'usage':{'input_tokens':100,'output_tokens':100,'total_tokens':200}})
    def factory(**kwargs):return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    reply=GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=factory).execute(cases[0])
    assert reply.mode=='live' # Existing provider label; this TEST is intercepted, never a live observation.
    assert captured[0]['text']['format']['strict'] and captured[0]['tools']==[]

def test_model_mismatch_and_schema_failure_record_actual_usage(development):
    s,cases,response,g,ledger=development;fake=FakeClient(api_response(a_response(response.profiles[0])))
    fake.response.model='gpt-unapproved'
    with pytest.raises(OpenAIProviderError):GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    rows=readonly_rows(s.openai.ledger_path)
    assert rows[-1]['status']=='failed' and rows[-1]['input_tokens']==1000
    assert len(fake.calls)==1

def test_selection_invariant_to_input_order_and_no_outcome_input(development):
    from evaluation.live.selection import select_subset
    s,cases,_,_,_=development
    refs=NS(annotations=[NS(case_id=c.case_id,track='result',acceptable_codes=['SYNTHETIC'],stratum='straightforward' if i==0 else 'missing',expected_escalation=bool(i)) for i,c in enumerate(cases)])
    rules={'live_subset':{'seed':'toy seed'}}
    a=select_subset(NS(cases=cases),refs,rules);b=select_subset(NS(cases=list(reversed(cases))),refs,rules)
    assert a['selected']==b['selected'] and a['optional_E']['case_id']==cases[0].case_id

def test_input_size_guard_never_truncates_or_reserves(development,monkeypatch):
    import evaluation.live.providers as module
    s,cases,_,g,ledger=development;original=module.baseline_payload
    def oversized(*a,**k):
        payload,_,version=original(*a,**k);return payload,8001,version
    monkeypatch.setattr(module,'baseline_payload',oversized)
    fake=FakeClient()
    with pytest.raises(ValueError,match='Nothing was truncated'):
        GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    assert not fake.calls and ledger.summary()['attempts']==15

def test_budget_cap_independent_of_slot_allowance(development):
    import sqlite3
    s,cases,response,g,ledger=development
    with sqlite3.connect(s.openai.ledger_path) as db:
        db.execute('update requests set estimated_cost_usd=.249 where request_key=?',('0'*64,))
    g=g.model_copy(update={'baseline_history_sha256':history_digest(readonly_rows(s.openai.ledger_path))})
    fake=FakeClient(api_response(a_response(response.profiles[0])))
    with pytest.raises(BudgetError):GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    assert not fake.calls and ledger.summary()['attempts']==15

def test_success_missing_usage_retains_reservation(development):
    s,cases,response,g,ledger=development
    fake=FakeClient(api_response(a_response(response.profiles[0])));fake.response.usage=None
    GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory).execute(cases[0])
    row=readonly_rows(s.openai.ledger_path)[-1]
    assert row['status']=='success' and row['estimated_cost_usd'] is None and row['reserved_usd']==.024
    assert ledger.summary()['unknown_usage']==2 # Historical unknown plus this isolated test call.

def test_schema_failure_capture_recovers_raw_codes_without_repair(development):
    s,cases,response,g,ledger=development;fake=FakeClient(api_response(a_response(response.profiles[0])))
    fake.response.output[0].content[0].text=json.dumps({'proposals':[{'code':'MADE-UP'}]})
    task=GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory)
    with pytest.raises(OpenAIProviderError):task.execute(cases[0])
    assert raw_audit(task.capture.record)['codes']==['MADE-UP']
    assert readonly_rows(s.openai.ledger_path)[-1]['status']=='failed'

def test_secret_in_output_quarantined_after_metadata_before_domain(development):
    s,cases,response,g,ledger=development;fake=FakeClient(api_response(a_response(response.profiles[0])))
    fake.response.output[0].content[0].text='synthetic-test-secret'
    task=GuardedTask(s.openai,s.project_root,g,g.slots[0],consent=True,client_factory=fake.factory)
    with pytest.raises(OpenAIProviderError):task.execute(cases[0])
    assert 'synthetic-test-secret' not in json.dumps(task.capture.record)
    row=readonly_rows(s.openai.ledger_path)[-1]
    assert row['input_tokens']==1000 and row['status']=='failed'

def test_inference_is_not_promoted_by_simulated_confirmation(development):
    from evaluation.live.pipeline import source_only_review
    s,cases,response,_,_=development;p=response.profiles[0].model_copy(deep=True)
    e=next(e for e in p.evidence if e.field_name=='component')
    e.inference_type='inferred';e.inference_rationale='Synthetic source-based interpretation, not independently confirmed'
    snap=ExtractionSnapshot(cases[0].input.model_dump_json(),response.model_copy(update={'profiles':[p]}).model_dump_json(),'INTERCEPTED','toy','semantic_extraction_v1')
    comparison,actions,_=source_only_review(snap)
    assert comparison.component.provenance=='inferred'
    assert next(x for x in actions if x['axis']=='component')['action']=='ACKNOWLEDGED_INFERENCE_NOT_UPGRADED'

def test_a_guard_preserves_order_filters_invalid_and_hard_conflict_only(development):
    import test_search,test_mapto_readiness
    from evaluation.live.pipeline import audit_a
    from src.llm.base import ProviderReply
    s,cases,response,_,_=development
    synthetic=test_mapto_readiness.mapping.__wrapped__(test_search.search_settings.__wrapped__(s.project_root))
    s=s.model_copy(update={'db_path':synthetic.db_path})
    domain=a_response(response.profiles[0]).model_copy(update={'proposals':[
        __import__('evaluation.live.baseline',fromlist=['Proposal']).Proposal(code=c)
        for c in [test_mapto_readiness.A,'INVALID',test_mapto_readiness.B,test_mapto_readiness.A]]})
    result=audit_a(cases[0],ProviderReply(domain.model_dump_json(),'INTERCEPTED','toy','semantic_extraction_v1'),s,observation_mode='toy')
    assert result['original_order']==[test_mapto_readiness.A,'INVALID',test_mapto_readiness.B,test_mapto_readiness.A]
    assert result['guarded_order']==[test_mapto_readiness.A,test_mapto_readiness.A]
    assert result['observation']['pool']==[] and result['assigned_code'] is None
    assert result['observation']['audited']['raw_invalid_codes']=={'correct':1,'total':4}

def test_session_persists_pipeline_failure_and_blocks_next(development):
    s,cases,response,g,ledger=development
    # The intentionally absent toy DB causes a post-generation pipeline failure.
    session=PairedSession(s,s.project_root,g,consent=True,
        client_factory=FakeClient(api_response(a_response(response.profiles[0]))).factory,observation_mode='toy')
    import sqlite3
    with pytest.raises(sqlite3.OperationalError):session.execute_slot(0,cases[0])
    file=s.openai.ledger_path.parent/'evaluation_live_outcomes'/(g.slots[0].request_key+'.json')
    assert json.loads(file.read_text())['status']=='failed'
    with pytest.raises(BudgetError):GuardedTask(s.openai,s.project_root,g,g.slots[1],consent=True).execute(cases[0])
    assert ledger.summary()['attempts']==16

def test_safe_outcome_export_no_overwrite_or_symlink(tmp_path):
    from evaluation.live.session import write_outcome
    p=tmp_path/'runtime/evaluation_live_outcomes'/('a'*64+'.json');write_outcome(p,{'mode':'toy'},root=tmp_path)
    with pytest.raises(FileExistsError):write_outcome(p,{},root=tmp_path)
    folder=tmp_path/'link';folder.symlink_to(p.parent,target_is_directory=True)
    with pytest.raises(ValueError):write_outcome(folder/('b'*64+'.json'),{},root=tmp_path)

def test_no_condition_e_slot_or_implicit_interception_as_live(development):
    from pydantic import ValidationError
    s,_,_,g,_=development
    with pytest.raises(ValidationError):Slot(**{**g.slots[0].model_dump(),'task':'E'})
    with pytest.raises(ValueError):PairedSession(s,s.project_root,g,client_factory=FakeClient().factory)

def test_paired_session_positive_development_flow_persists_modes_and_usage(development):
    import test_search,test_mapto_readiness
    s,cases,response,g,ledger=development
    synthetic=test_mapto_readiness.mapping.__wrapped__(test_search.search_settings.__wrapped__(s.project_root))
    s=s.model_copy(update={'db_path':synthetic.db_path,'source_dir':synthetic.source_dir})
    clients=[]
    def factory(**kwargs):
        data=a_response(response.profiles[0]) if not clients else response
        fake=FakeClient(api_response(data));clients.append(fake)
        return fake.factory(**kwargs)
    session=PairedSession(s,s.project_root,g,consent=True,client_factory=factory,observation_mode='toy')
    a=session.execute_slot(0,cases[0]);d=session.execute_slot(1,cases[0])
    assert a['status']==d['status']=='completed'
    assert d['result']['observation']['mode']=='toy' and d['result']['observation']['attempts']==1
    assert d['result']['observation']['input_tokens']==1000
    assert d['result']['E_enabled'] is False and ledger.summary()['attempts']==17
    with pytest.raises(BudgetError):session.execute_slot(1,cases[0])
    assert len(clients)==2

def test_paired_metrics_preserve_frozen_a_na_and_separate_profile_audit(development):
    from test_evaluation import toy
    from evaluation.live.metrics import paired_metrics
    from evaluation.metrics import Observation
    _,reference=toy.__wrapped__()
    _,_,response,_,_=development
    o=Observation(case_id=reference.case_id,track='result',condition='A',mode='toy',status='completed',ranked=['toy-a'])
    metrics=paired_metrics(reference,o,response.profiles[0])
    assert metrics['frozen_condition_metrics']['recall_at_50']['value'] is None
    assert metrics['frozen_condition_metrics']['known_axis_accuracy']['value'] is None
    assert metrics['supplemental_profile_audit']['known_axis_accuracy']=={'numerator':0,'denominator':1,'value':0}
    assert metrics['frozen_condition_metrics']['top1']['value']==1

def test_unattempted_pair_remains_in_ranking_denominator_without_fake_api_attempt(development):
    from evaluation.live.metrics import scheduled_failure
    from evaluation.metrics import track_metrics
    from test_evaluation import toy
    _,_,_,g,_=development;_,r=toy.__wrapped__()
    slot=g.slots[0].model_copy(update={'case_id':r.case_id})
    record=scheduled_failure(slot,attempted=False,mode='toy')
    assert record['schedule_status']=='unobserved_after_stop'
    assert record['observation'].attempts==0 and record['observation'].status=='withheld'
    assert track_metrics(r,record['observation'])['top1']['denominator']==1
