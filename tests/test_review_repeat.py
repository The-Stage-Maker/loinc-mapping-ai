"""Isolated synthetic audited review grants/fake calls. No project ledger or network."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
import pytest
from test_grounding_diagnostics import independent
from test_candidate_review import report
from test_openai_provider import FakeClient,api_response,fixture_input
from src.candidate_review import build_review_context,CandidateReviewResponse,run_review,ReviewError
from src.llm.openai_candidate_review import OpenAICandidateReviewProvider,review_fingerprint,review_binding
from src.llm.openai_provider import OpenAIProvider,OpenAIProviderError
from src.llm.openai_settings import load_openai_settings
from src.llm.usage import UsageLedger,BudgetError


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def blocked(*a,**k):raise AssertionError('Network forbidden in offline repeat tests')
    monkeypatch.setattr(socket.socket,'connect',blocked)
    monkeypatch.setattr(socket,'create_connection',blocked)


@pytest.fixture
def seed(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=load_openai_settings(tmp_path,{'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true','OPENAI_MAX_REQUESTS':'12','OPENAI_REVIEW_MAX_INPUT_TOKENS':'45000'})
    snapshot=build_review_context(report(),profile_origin='synthetic_test');c=snapshot.context
    data=CandidateReviewResponse.model_validate(independent(c));fake=FakeClient(api_response(data))
    p=OpenAICandidateReviewProvider(s,tmp_path,consent=True,client_factory=fake.factory)
    key=review_fingerprint(c,p.settings);binding=review_binding(c,p.settings)
    p.ledger.reserve(key,p.settings,20000,'candidate_review_v1')
    p.ledger.finish(key,status='failed',usage={'input_tokens':1000,'output_tokens':2000},error_code='invalid')
    grant=p.ledger.authorize_review_diagnostic_repeat(key,key,binding=binding,reason='investigate_grounding_failure')
    return s,tmp_path,snapshot,data,fake,p.ledger,key,binding,grant


def provider(seed,**changes):
    s,root,_,_,fake,_,_,_,grant=seed
    return OpenAICandidateReviewProvider(s.model_copy(update=changes),root,consent=True,
        client_factory=fake.factory,diagnostic_authorization_id=grant)


def test_exactly_once_atomic_parent_unchanged(seed):
    s,root,snapshot,_,fake,ledger,key,binding,grant=seed
    with sqlite3.connect(ledger.path) as db:before=db.execute('SELECT * FROM requests').fetchall()
    result=run_review(snapshot,provider(seed),allow_live=True)
    assert result.mode=='live' and len(fake.calls)==1
    audit=ledger.authorization_status(grant)
    assert audit['consumed_at'] and audit['repeat_request_key']!=key
    assert audit['request_fingerprint']==key and audit['max_reservation_usd']==.05175
    assert all(audit[k]==v for k,v in binding.items())
    with sqlite3.connect(ledger.path) as db:
        assert db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()==before[0]
        assert db.execute('SELECT reserved_usd FROM requests WHERE request_key=?',(audit['repeat_request_key'],)).fetchone()[0]==.05175
    with pytest.raises(BudgetError):provider(seed).review_candidates(snapshot.context)
    with pytest.raises(BudgetError):ledger.authorize_review_diagnostic_repeat(key,key,binding=binding,reason='investigate_grounding_failure')
    ordinary=OpenAICandidateReviewProvider(s,root,consent=True,client_factory=fake.factory)
    with pytest.raises(BudgetError):ordinary.review_candidates(snapshot.context)
    assert len(fake.calls)==1 and ledger.summary()['attempts']==2


@pytest.mark.parametrize('change',['extraction','other_review','context_revision','schema_hash','prompt_hash','payload_hash','model','reason'])
def test_binding_misuse_blocked_before_client(seed,change):
    s,root,snapshot,_,fake,ledger,key,binding,grant=seed
    if change=='reason':
        with pytest.raises(BudgetError):ledger.authorize_review_diagnostic_repeat(key,key,binding=binding,reason='private arbitrary reason')
    elif change=='extraction':
        p=OpenAIProvider(s,root,consent=True,client_factory=fake.factory,diagnostic_authorization_id=grant)
        with pytest.raises(BudgetError):p.extract_semantics(fixture_input()[0])
    elif change in {'schema_hash','prompt_hash','payload_hash'}:
        modified=dict(binding);modified[change.replace('_hash','_sha256')]='0'*64
        with pytest.raises(BudgetError):ledger.reserve(key,provider(seed).settings,20000,'candidate_review_v1',diagnostic_authorization_id=grant,request_binding=modified)
    elif change=='model':
        with pytest.raises(BudgetError):provider(seed,model='gpt-wrong-model').review_candidates(snapshot.context)
    else:
        context=build_review_context(report(),profile_origin='manual_assertion' if change=='other_review' else 'synthetic_test',revision_token='new-revision').context
        with pytest.raises(BudgetError):provider(seed).review_candidates(context)
    assert not fake.calls and not fake.options and ledger.authorization_status(grant)['consumed_at'] is None


@pytest.mark.parametrize('limit',['count','budget','reservation','tokens'])
def test_caps_do_not_consume_grant(seed,limit):
    _,_,snapshot,_,fake,ledger,_,_,grant=seed
    changes={'max_requests':1} if limit=='count' else {'budget_usd':.02} if limit=='budget' else {'input_usd_per_million':1.0} if limit=='reservation' else {'review_max_input_tokens':44999}
    with pytest.raises(BudgetError):provider(seed,**changes).review_candidates(snapshot.context)
    assert not fake.calls and not fake.options and ledger.authorization_status(grant)['consumed_at'] is None
    assert ledger.summary()['attempts']==1


def test_concurrent_grant_only_one_fake_request(seed):
    _,_,snapshot,_,fake,ledger,_,_,grant=seed
    def execute(_):
        try:provider(seed).review_candidates(snapshot.context);return True
        except BudgetError:return False
    with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(execute,range(2)))
    assert sorted(outcomes)==[False,True] and len(fake.calls)==1 and ledger.summary()['attempts']==2


@pytest.mark.parametrize('outcome',['rejected','transport','interruption'])
def test_failed_or_interrupted_repeat_remains_consumed(seed,outcome):
    _,_,snapshot,_,fake,ledger,_,_,grant=seed
    if outcome=='rejected':fake.response.output[0].content[0].text='{"PRIVATE incomplete'
    elif outcome=='transport':fake.error=ValueError('PRIVATE fake transport')
    else:
        def interrupt(**kwargs):raise KeyboardInterrupt()
        fake.factory=interrupt
    p=provider(seed)
    with pytest.raises(KeyboardInterrupt if outcome=='interruption' else OpenAIProviderError):p.review_candidates(snapshot.context)
    assert ledger.authorization_status(grant)['consumed_at']
    with pytest.raises(BudgetError):p.review_candidates(snapshot.context)
    assert ledger.summary()['attempts']==2
    assert ledger.summary()['pending']==(1 if outcome=='interruption' else 0)


def test_parent_type_required_and_no_unapproved_binding(seed):
    _,_,_,_,_,ledger,key,binding,_=seed
    with pytest.raises(BudgetError):ledger.authorize_review_diagnostic_repeat('0'*64,'0'*64,binding=binding,reason='investigate_grounding_failure')
    for field in ['task','model','prompt_version']:
        invalid=dict(binding);invalid[field]='unauthorized'
        with pytest.raises(BudgetError):ledger.authorize_review_diagnostic_repeat(key,key,binding=invalid,reason='investigate_grounding_failure')


def test_legacy_extraction_repeat_ceiling_and_table_unchanged_with_review_table(seed):
    s,root,_,_,_,ledger,_,_,review_grant=seed
    from src.llm.openai_provider import request_payload
    from src.llm.openai_schema import OpenAIExtractionResponse
    from src.extraction import fingerprint
    assay,data=fixture_input();payload,estimate,version=request_payload(assay,s)
    key=fingerprint([payload['input'],OpenAIExtractionResponse.model_json_schema(),s.model,s.max_output_tokens,payload['reasoning'],version])
    ledger.reserve(key,s,estimate,version);ledger.finish(key,status='failed',error_code='invalid')
    grant=ledger.authorize_diagnostic_repeat(key,key,reason='investigate_parsing_failure')
    with sqlite3.connect(ledger.path) as db:
        schema=db.execute("SELECT sql FROM sqlite_master WHERE name='diagnostic_authorizations'").fetchone()[0]
        assert 'max_reservation_usd<=0.024' in schema
    fake=FakeClient(api_response(data));p=OpenAIProvider(s,root,consent=True,client_factory=fake.factory,diagnostic_authorization_id=grant)
    p.extract_semantics(assay)
    assert ledger.authorization_status(grant)['max_reservation_usd']==.024
    assert ledger.authorization_status(grant)['consumed_at'] and len(fake.calls)==1
    assert ledger.authorization_status(review_grant)['consumed_at'] is None
    with pytest.raises(BudgetError):p.extract_semantics(assay)


def test_cli_repeat_flag_issues_one_explicit_grant_and_restores_gates(seed,monkeypatch,tmp_path):
    from scripts import live_candidate_review_smoke as script
    from src.config import load_settings
    from src.candidate_review import ValidatedReview
    s,root,snapshot,data,_,ledger,key,binding,grant=seed
    settings=load_settings(root,environ={'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    monkeypatch.setattr(script,'load_settings',lambda:settings)
    monkeypatch.setattr(script,'prepare',lambda settings,**k:(snapshot.context,{'parent_request_key':key,'request_binding':binding,'reason':'investigate_grounding_failure'}))
    grants=[]
    def authorize(self,*a,**k):grants.append(1);return grant
    monkeypatch.setattr(script.UsageLedger,'authorize_review_diagnostic_repeat',authorize)
    calls=[]
    class Provider:
        def __init__(self,*a,**k):assert k['diagnostic_authorization_id']==grant
    monkeypatch.setattr(script,'OpenAICandidateReviewProvider',Provider)
    def run(*a,**k):calls.append(1);return ValidatedReview(snapshot.context.context_id,data.model_dump_json(),'FAKE','live','candidate_review_v1','{}')
    monkeypatch.setattr(script,'run_review',run)
    output=tmp_path/'cli.json'
    monkeypatch.setattr('sys.argv',['live_candidate_review_smoke.py','--grounding-diagnostic-repeat','--send','--confirm-external-transfer','--output',str(output)])
    assert script.main()==0 and len(grants)==len(calls)==1
    result=json.loads(output.read_text());assert result['diagnostic_authorization_id']==grant and result['gates_disabled_after']


def test_absent_or_unrelated_grant_never_constructs_client(seed):
    s,root,snapshot,_,fake,_,_,_,_=seed
    p=OpenAICandidateReviewProvider(s,root,consent=True,client_factory=fake.factory,diagnostic_authorization_id='review_diag_unauthorized')
    with pytest.raises(BudgetError):p.review_candidates(snapshot.context)
    assert not fake.calls and not fake.options


def test_repeat_with_intercepted_installed_sdk(seed):
    import openai
    import httpx
    s,root,snapshot,data,_,ledger,_,_,grant=seed;calls=[]
    def handler(request):
        calls.append(1)
        return httpx.Response(200,headers={'x-request-id':'req_0123456789abcdef'},json={
            'id':'resp_synthetic','object':'response','created_at':0,'status':'completed','model':s.model,
            'output':[{'id':'msg_synthetic','type':'message','role':'assistant','status':'completed','content':[
                {'type':'output_text','text':data.model_dump_json(),'annotations':[]}]}],
            'usage':{'input_tokens':1000,'output_tokens':2000,'total_tokens':3000},'tools':[],'parallel_tool_calls':False})
    def factory(**kwargs):return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    p=OpenAICandidateReviewProvider(s,root,consent=True,client_factory=factory,diagnostic_authorization_id=grant)
    assert p.review_candidates(snapshot.context).mode=='live' and len(calls)==1
    assert ledger.authorization_status(grant)['consumed_at']
    with pytest.raises(BudgetError):p.review_candidates(snapshot.context)
    assert len(calls)==1
