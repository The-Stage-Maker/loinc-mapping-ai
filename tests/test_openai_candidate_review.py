"""OFFLINE fake/intercepted review responses; no actual model evidence or spending."""
import json
from dataclasses import replace
from pathlib import Path
import pytest
import httpx
import openai
from test_candidate_review import report,profile,candidate
from test_openai_provider import FakeClient,api_response,fixture_input
from src.candidate_review import build_review_context,run_review,CandidateReviewResponse,ReviewError
from src.llm.mock_candidate_review import MockCandidateReviewProvider
from src.llm.openai_candidate_review import OpenAICandidateReviewProvider,OpenAICandidateReviewResponse,review_payload
from src.llm.openai_provider import OpenAIProvider,OpenAIProviderError
from src.llm.openai_settings import load_openai_settings
from src.llm.usage import BudgetError


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import socket
    def blocked(*a,**k):raise AssertionError('Network forbidden')
    monkeypatch.setattr(socket.socket,'connect',blocked)
    monkeypatch.setattr(socket,'create_connection',blocked)


@pytest.fixture
def setup(tmp_path,monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=load_openai_settings(tmp_path,{'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    # Isolated review-only limit ONLY in isolated fake-client tests. Production stays 8000.
    s=s.model_copy(update={'review_max_input_tokens':45000})
    snapshot=build_review_context(report(),profile_origin='synthetic_test')
    data=CandidateReviewResponse.model_validate_json(MockCandidateReviewProvider().review_candidates(snapshot.context).content)
    return tmp_path,s,snapshot,data


def make(setup,response=None):
    root,s,snapshot,data=setup;fake=FakeClient(api_response(data) if response is None else response)
    p=OpenAICandidateReviewProvider(s,root,consent=True,client_factory=fake.factory)
    return p,fake


def test_valid_response_strict_wire_and_shared_acquisition(setup):
    root,s,snapshot,data=setup;p,fake=make(setup)
    result=run_review(snapshot,p,allow_live=True)
    assert result.mode=='live' and result.response_json==data.model_dump_json()
    assert len(fake.calls)==1 and fake.options[0]['max_retries']==0
    wire=fake.calls[0]
    assert wire['model']==s.model and wire['store'] is False and wire['background'] is False
    assert wire['tools']==[] and wire['tool_choice']=='none' and wire['truncation']=='disabled'
    assert wire['max_output_tokens']==4000
    from openai.lib._parsing._responses import type_to_text_format_param
    assert wire['text']['format']==type_to_text_format_param(OpenAICandidateReviewResponse)
    assert json.loads(wire['input'][1]['content'])['context_id']==snapshot.context.context_id
    meta=json.loads(result.metadata_json)
    assert meta['usage']['input_tokens']==1000 and meta['usage']['reasoning_tokens']==500
    assert p.ledger.summary()['successful']==1
    with pytest.raises(BudgetError):p.review_candidates(snapshot.context)
    assert len(fake.calls)==1


@pytest.mark.parametrize('fault',['fabricated','promoted','contradiction','bad_ref','cross_track','points','coverage','malformed','missing_required','wrong_outcome','wrong_model','false_approval'])
def test_rejected_content_accounted_and_sanitized(setup,fault):
    root,s,snapshot,data=setup;value=data.model_dump();claims=value['candidate_reviews'][0]['claims']
    if fault=='fabricated':value['candidate_reviews'][0]['candidate_code']='PRIVATE-UNAPPROVED'
    elif fault=='promoted':value['candidate_reviews'][0]['candidate_code']='SYNTHETIC-X'
    elif fault=='contradiction':claims[0]['kind']='AXIS_CONFLICT'
    elif fault=='bad_ref':claims[0]['evidence_refs']=['PRIVATE-UNKNOWN']
    elif fault=='cross_track':claims[0]['evidence_refs']=[claims[0]['evidence_refs'][0].replace('result:','order:')]
    elif fault in {'points','coverage'}:value['candidate_reviews'][0][fault]=100
    elif fault=='missing_required':del value['requires_human_review']
    elif fault=='wrong_outcome':value['outcome']='NO_ELIGIBLE_IN_POOL'
    elif fault=='false_approval':value['requires_human_review']=False
    response=api_response(data);response.output[0].content[0].text='PRIVATE MALFORMED' if fault=='malformed' else json.dumps(value)
    if fault=='wrong_model':response.model='gpt-wrong-snapshot'
    p,fake=make(setup,response)
    with pytest.raises(OpenAIProviderError) as caught:p.review_candidates(snapshot.context)
    assert caught.value.code=='invalid' and p.ledger.summary()['failed']==1
    assert p.ledger.summary()['unknown_usage']==0
    assert p.ledger.summary()['estimated_or_reserved_usd']==pytest.approx(.00975)
    diagnostic=json.dumps(caught.value.diagnostics)
    assert 'PRIVATE' not in diagnostic and 'synthetic-test-secret' not in diagnostic
    files=list(s.ledger_path.with_suffix('.diagnostics').glob('*.json'));assert len(files)==1
    assert 'PRIVATE' not in files[0].read_text() and snapshot.context.profile.component.supporting_text not in files[0].read_text()
    with pytest.raises(BudgetError):p.review_candidates(snapshot.context)
    assert len(fake.calls)==1


@pytest.mark.parametrize('kind',['refusal','incomplete','transport','sdk_parse'])
def test_failure_no_fallback_usage_or_retained_reservation(setup,kind):
    root,s,snapshot,data=setup;r=api_response(data)
    if kind=='refusal':r.output[0].content=[type(r)(type='refusal',refusal='PRIVATE')]
    if kind=='incomplete':r.status='incomplete'
    p,fake=make(setup,r)
    if kind=='transport':fake.error=openai.APIConnectionError(request=httpx.Request('POST','https://example.invalid'))
    if kind=='sdk_parse':
        original=fake.create
        def create(**kwargs):
            raw=original(**kwargs)
            def fail():raise ValueError('PRIVATE SDK failure')
            raw.parse=fail;return raw
        fake.create=create
    with pytest.raises(ReviewError):run_review(snapshot,p,allow_live=True)
    assert len(fake.calls)==1 and p.ledger.summary()['failed']==1
    assert p.ledger.summary()['unknown_usage']==(1 if kind=='transport' else 0)


def test_shared_limits_between_extraction_and_review(setup):
    root,s,snapshot,data=setup;s=s.model_copy(update={'max_requests':1});fake=FakeClient(api_response(fixture_input()[1]))
    extraction=OpenAIProvider(s,root,consent=True,client_factory=fake.factory)
    extraction.extract_semantics(fixture_input()[0])
    review=OpenAICandidateReviewProvider(s,root,consent=True,client_factory=fake.factory)
    with pytest.raises(BudgetError):review.review_candidates(snapshot.context)
    assert len(fake.calls)==1 and review.ledger.summary()['attempts']==1
    # Reverse direction and cost limit: same ledger blocks extraction after review.
    s=s.model_copy(update={'max_requests':10,'budget_usd':.06})
    with pytest.raises(BudgetError):review.ledger.reserve('f'*64,review.settings.model_copy(update={'budget_usd':.06}),1000,'candidate_review_v1')
    assert review.ledger.summary()['attempts']==1


def test_gates_size_and_empty_shortlist_never_construct_client(setup):
    root,s,snapshot,data=setup;p,fake=make(setup)
    p.settings=s.model_copy(update={'enabled':False})
    with pytest.raises(OpenAIProviderError):p.review_candidates(snapshot.context)
    p.settings=s.model_copy(update={'max_input_tokens':8000})
    with pytest.raises(ValueError,match='exceeds'):p.review_candidates(snapshot.context)
    p.settings=s;p.consent=False
    with pytest.raises(OpenAIProviderError):p.review_candidates(snapshot.context)
    empty=build_review_context(report(profile(property=None)))
    result=run_review(empty,p,allow_live=True)
    assert result.mode=='deterministic' and not fake.calls and not fake.options and not s.ledger_path.exists()
    with pytest.raises(ValueError):p.review_candidates(empty.context)


def test_actual_sdk_envelope_intercepted_offline(setup):
    root,s,snapshot,data=setup;calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200,headers={'x-request-id':'req_0123456789abcdef'},json={
            'id':'resp_synthetic','object':'response','created_at':0,'status':'completed','model':s.model,
            'output':[{'id':'msg_synthetic','type':'message','role':'assistant','status':'completed',
                'content':[{'type':'output_text','text':data.model_dump_json(),'annotations':[]}]}],
            'usage':{'input_tokens':1000,'output_tokens':2000,'total_tokens':3000},'tools':[],'parallel_tool_calls':False})
    def factory(**kwargs):return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    p=OpenAICandidateReviewProvider(s,root,consent=True,client_factory=factory)
    assert p.review_candidates(snapshot.context).mode=='live' and len(calls)==1
    assert calls[0]['text']['format']['strict']


def test_offline_controller_rejects_live_provider_before_execution(setup):
    p,fake=make(setup)
    with pytest.raises(ReviewError):run_review(setup[2],p)
    assert not fake.calls and not fake.options


def test_review_then_extraction_shared_count_and_budget(setup):
    root,s,snapshot,data=setup;p,fake=make(setup)
    p.review_candidates(snapshot.context)
    shared=OpenAIProvider(s.model_copy(update={'max_requests':1}),root,consent=True,client_factory=fake.factory)
    with pytest.raises(BudgetError):shared.extract_semantics(fixture_input()[0])
    shared.settings=s.model_copy(update={'budget_usd':.03})
    with pytest.raises(BudgetError):shared.extract_semantics(fixture_input()[0])
    assert len(fake.calls)==1 and shared.ledger.summary()['attempts']==1


def test_saved_schema_matches_installed_strict_sdk():
    from openai.lib._parsing._responses import type_to_text_format_param
    saved=json.loads(Path('docs/openai_candidate_review_schema.json').read_text())
    assert saved==OpenAICandidateReviewResponse.model_json_schema()
    assert saved==type_to_text_format_param(OpenAICandidateReviewResponse)['schema']


def test_persistent_duplicate_guard_ignores_ephemeral_ui_revision(setup):
    p,fake=make(setup);p.review_candidates(setup[2].context)
    renewed=build_review_context(report(),profile_origin='synthetic_test',revision_token='fresh-search')
    assert renewed.context.context_id!=setup[2].context.context_id
    with pytest.raises(BudgetError):p.review_candidates(renewed.context)
    assert len(fake.calls)==1 and p.ledger.summary()['attempts']==1


def test_custom_pydantic_rejection_keeps_acquired_usage(setup,monkeypatch):
    from pydantic import ValidationError
    p,fake=make(setup)
    def reject(*a,**k):
        raise ValidationError.from_exception_data('Simulated future custom validator',[
            {'type':'value_error','loc':('candidate_reviews',),'input':'PRIVATE',
             'ctx':{'error':ValueError('PRIVATE')}}])
    monkeypatch.setattr(OpenAICandidateReviewResponse,'model_validate',reject)
    with pytest.raises(OpenAIProviderError) as caught:p.review_candidates(setup[2].context)
    assert caught.value.diagnostics['stage']=='domain_validation'
    assert caught.value.diagnostics['exception_category']=='pydantic_validation'
    assert 'PRIVATE' not in json.dumps(caught.value.diagnostics)
    assert p.ledger.summary()['unknown_usage']==0 and p.ledger.summary()['failed']==1


def test_safe_preflight_script_has_no_client_or_send_option(setup,monkeypatch,tmp_path):
    from scripts import candidate_review_preflight as script
    root,s,snapshot,_=setup
    from src.config import load_settings
    settings=load_settings(root,environ={})
    monkeypatch.setattr(script,'load_settings',lambda:settings)
    monkeypatch.setattr(script,'contexts',lambda _:iter([('synthetic_offline',snapshot.context)]))
    monkeypatch.setattr(openai,'OpenAI',lambda **k:(_ for _ in ()).throw(AssertionError('No client in preflight')))
    output=tmp_path/'safe.json'
    monkeypatch.setattr('sys.argv',['candidate_review_preflight.py','--output',str(output)])
    assert script.main()==0
    record=json.loads(output.read_text())['cases'][0]
    assert record['conservative_input_bound']>8000 and not record['input_limit_pass']
    assert not s.ledger_path.exists()


def test_owner_approved_review_limits_preserve_extraction_limits(tmp_path):
    from pydantic import ValidationError
    from src.llm.openai_settings import review_settings
    s=load_openai_settings(tmp_path,{'OPENAI_MAX_REQUESTS':'11','OPENAI_REVIEW_MAX_INPUT_TOKENS':'45000'})
    assert (s.max_input_tokens,s.max_output_tokens)==(8000,4000)
    review=review_settings(s)
    assert (review.max_input_tokens,review.max_output_tokens,review.max_requests)==(45000,4000,11)
    assert (review.max_input_tokens*review.input_usd_per_million+review.max_output_tokens*review.output_usd_per_million)/1e6==pytest.approx(.05175)
    for env in [{'OPENAI_MAX_REQUESTS':'16'},{'OPENAI_REVIEW_MAX_INPUT_TOKENS':'45001'},
                {'OPENAI_MAX_INPUT_TOKENS':'45000'},{'OPENAI_REVIEW_MAX_OUTPUT_TOKENS':'4001'}]:
        with pytest.raises(ValidationError):load_openai_settings(tmp_path,env)


@pytest.mark.parametrize('failure',[False,True])
def test_single_case_cli_fake_result_and_gate_restore(setup,monkeypatch,tmp_path,failure):
    from scripts import live_candidate_review_smoke as script
    from src.config import load_settings
    from src.candidate_review import ValidatedReview
    root,s,snapshot,data=setup
    settings=load_settings(root,environ={'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    monkeypatch.setattr(script,'load_settings',lambda:settings)
    monkeypatch.setattr(script,'prepare',lambda _:(snapshot.context,{'case':script.CASE}))
    monkeypatch.setattr(script,'OpenAICandidateReviewProvider',lambda *a,**k:object())
    calls=[]
    def execute(*a,**k):
        calls.append(1)
        if failure:raise ValueError('PRIVATE RESPONSE NEVER LOG')
        return ValidatedReview(snapshot.context.context_id,data.model_dump_json(),'SIMULATED','live','candidate_review_v1','{}')
    monkeypatch.setattr(script,'run_review',execute)
    output=tmp_path/'single.json'
    monkeypatch.setattr('sys.argv',['live_candidate_review_smoke.py','--send','--confirm-external-transfer','--output',str(output)])
    assert script.main()==(1 if failure else 0) and len(calls)==1
    result=json.loads(output.read_text());assert result['gates_disabled_after']
    assert 'PRIVATE' not in output.read_text()
    import os
    assert os.environ['OPENAI_LIVE_ENABLED']=='false' and os.environ['OPENAI_LIVE_APPROVED']=='false'


def test_single_case_cli_defaults_offline_and_requires_transfer(setup,monkeypatch,capsys):
    from scripts import live_candidate_review_smoke as script
    from src.config import load_settings
    monkeypatch.setattr(script,'load_settings',lambda:load_settings(setup[0],environ={}))
    monkeypatch.setattr(script,'prepare',lambda _:(setup[2].context,{'case':script.CASE}))
    monkeypatch.setattr(script,'OpenAICandidateReviewProvider',lambda *a,**k:(_ for _ in ()).throw(AssertionError('Offline must not construct provider')))
    monkeypatch.setattr('sys.argv',['live_candidate_review_smoke.py'])
    assert script.main()==0 and 'offline_preflight' in capsys.readouterr().out
    monkeypatch.setattr('sys.argv',['live_candidate_review_smoke.py','--send'])
    with pytest.raises(SystemExit):script.main()
