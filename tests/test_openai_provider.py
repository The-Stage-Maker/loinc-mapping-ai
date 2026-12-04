"""Offline SDK/provider tests only; fake clients and an intercepted SDK HTTP transport."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace as NS

import httpx
import openai
import pytest
from openai.lib._pydantic import to_strict_json_schema

from src.config import load_settings
from src.extraction import ExtractionResponse, extract_semantics
from src.extraction_review import confirmation_token, review_profile, to_comparison_profile
from src.llm.mock_provider import MockLLMProvider, load_mock_cases
from src.llm.openai_provider import OpenAIProvider, OpenAIProviderError, request_payload
from src.llm.openai_schema import OpenAIExtractionResponse
from src.llm.openai_settings import load_openai_settings
from src.llm.usage import BudgetError, UsageLedger
from src.models import AssayInput
from src.scoring_models import AXES


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def blocked(*args, **kwargs):
        raise AssertionError('Network forbidden in automated tests')
    monkeypatch.setattr(socket.socket, 'connect', blocked)
    monkeypatch.setattr(socket, 'create_connection', blocked)


def fixture_input(case='glucose_mass'):
    data = next(c for c in load_mock_cases() if c['id']==case)
    assay = AssayInput.model_validate(data['input'])
    response = extract_semantics(MockLLMProvider(case), assay).response
    return assay, response


def api_response(data):
    return NS(status='completed', model='gpt-5.4-mini-2026-03-17',
              output=[NS(type='message', role='assistant', content=[NS(type='output_text',text=data.model_dump_json())])],
              output_parsed=data,
              usage=NS(input_tokens=1000, output_tokens=2000,
                       input_tokens_details=NS(cached_tokens=250),
                       output_tokens_details=NS(reasoning_tokens=500)))


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response=response; self.error=error; self.calls=[]; self.options=[]
        self.responses=self
        self.with_raw_response=self
    def factory(self, **kwargs):
        self.options.append(kwargs)
        return self
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error: raise self.error
        def plain(value):
            if isinstance(value,NS):return {k:plain(v) for k,v in vars(value).items() if k!='output_parsed'}
            if isinstance(value,list):return [plain(v) for v in value]
            return value
        response=self.response
        return NS(status_code=200,headers={'x-request-id':'req_0123456789abcdef'},
                  http_response=httpx.Response(200,json=plain(response)),parse=lambda:response)


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', 'synthetic-test-secret')
    settings=load_openai_settings(tmp_path, {'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    return settings,tmp_path


def provider(live, fake):
    return OpenAIProvider(live[0], live[1], consent=True, client_factory=fake.factory)


def test_default_mock_and_inert_construction(tmp_path, monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY', raising=False)
    settings=load_settings(tmp_path, environ={})
    assert not settings.openai.enabled and not settings.openai.live_approved
    def forbidden(**kwargs): raise AssertionError('Client must be lazy')
    instance=OpenAIProvider(settings.openai,tmp_path,client_factory=forbidden)
    assert not instance.ledger.path.exists()
    assay,_=fixture_input()
    with pytest.raises(OpenAIProviderError,match='not authorized'): instance.extract_semantics(assay)


@pytest.mark.parametrize('enabled,approved,consent',[(False,False,False),(True,False,True),(False,True,True),(True,True,False)])
def test_live_gates(live, enabled,approved,consent):
    settings,root=live; settings=settings.model_copy(update={'enabled':enabled,'live_approved':approved})
    fake=FakeClient()
    with pytest.raises(OpenAIProviderError): OpenAIProvider(settings,root,consent=consent,client_factory=fake.factory).extract_semantics(fixture_input()[0])
    assert not fake.calls and not fake.options and not settings.ledger_path.exists()


def test_schema_is_strict_without_duplicating_domain():
    schema=to_strict_json_schema(OpenAIExtractionResponse)
    def check(node):
        if isinstance(node,dict):
            assert 'default' not in node
            if node.get('type')=='object':
                assert node['additionalProperties'] is False
                assert set(node['required'])==set(node['properties'])
            for value in node.values(): check(value)
        elif isinstance(node,list):
            for value in node: check(value)
    check(schema)
    assert set(OpenAIExtractionResponse.model_fields)==set(ExtractionResponse.model_fields)
    assert schema['$defs']['AssaySemanticProfile']['properties']['system']['anyOf'][-1]['type']=='null'


def test_request_usage_metadata_dedup_and_no_retry(live):
    assay,data=fixture_input();fake=FakeClient(api_response(data));p=provider(live,fake)
    snapshot=extract_semantics(p,assay)
    request=fake.calls[0]
    assert request['store'] is False and request['background'] is False
    assert request['tools']==[] and request['tool_choice']=='none'
    assert request['truncation']=='disabled' and request['text']['format']['schema']==OpenAIExtractionResponse.model_json_schema()
    assert request['max_output_tokens']==4000 and request['reasoning']=={'effort':'low'}
    assert request['service_tier']=='default'
    assert 'untrusted' in request['input'][0]['content']
    assert json.loads(request['input'][1]['content'])==assay.model_dump()
    assert fake.options[0]['max_retries']==0 and fake.options[0]['timeout']==60
    assert snapshot.response==data and snapshot.mode=='live'
    assert json.loads(snapshot.metadata_json)['returned_model']==fake.response.model
    summary=p.ledger.summary()
    assert summary['successful']==1 and summary['unknown_usage']==0
    assert summary['estimated_or_reserved_usd']==pytest.approx(.00975) # no extra reasoning charge/cache discount
    with pytest.raises(BudgetError,match='Duplicate'): provider(live,fake).extract_semantics(assay)
    assert len(fake.calls)==1
    with sqlite3.connect(live[0].ledger_path) as db:
        row=db.execute('SELECT input_tokens,output_tokens,reasoning_tokens,cached_tokens FROM requests').fetchone()
    assert row==(1000,2000,500,250)
    raw=live[0].ledger_path.read_bytes()
    assert b'synthetic-test-secret' not in raw and assay.description.encode() not in raw


@pytest.mark.parametrize('case',['glucose_mass','glucose_molar','both_tracks','blood_unspecified','urine_creatinine','property_contradiction','fabricated_evidence'])
def test_live_adapter_keeps_existing_evidence_human_review_and_tracks(live,case):
    assay,data=fixture_input(case);fake=FakeClient(api_response(data))
    snapshot=extract_semantics(provider(live,fake),assay)
    original=snapshot.response_json
    for draft in snapshot.response.profiles:
        unchecked=review_profile(snapshot,assay,draft,{})
        compared,_=to_comparison_profile(snapshot,assay,unchecked)
        assert compared.component.value is None
        tokens={a:confirmation_token(snapshot,draft,a) for a in (*AXES,'method_applicability')}
        checked=review_profile(snapshot,assay,draft,tokens,notices_reviewed=True)
        compared,issues=to_comparison_profile(snapshot,assay,checked)
        assert compared.mapping_type==draft.mapping_type
        if case=='blood_unspecified': assert compared.system.value is None
        if case=='urine_creatinine': assert compared.property.provenance=='inferred' and compared.time_aspect.value is None
        if case=='property_contradiction': assert compared.property.value is None and issues
        if case=='fabricated_evidence': assert compared.component.value is None and issues
        if case=='both_tracks' and draft.mapping_type=='order': assert compared.property.value is None
    assert snapshot.response_json==original
    edited=assay.model_copy(update={'description':assay.description+' changed'})
    with pytest.raises(ValueError): to_comparison_profile(snapshot,edited,checked)


@pytest.mark.parametrize('fault',['missing_parsed','incomplete','refusal','malformed','extra','wrong_track','unexpected','no_model','no_message','multiple_parts'])
def test_failed_responses_are_never_profiles(live,fault):
    assay,data=fixture_input();r=api_response(data)
    if fault=='missing_parsed': r.output[0].content[0].text=''
    elif fault=='incomplete': r.status='incomplete'
    elif fault=='refusal': r.output[0].content=[NS(type='refusal')]
    elif fault=='malformed': r.output[0].content[0].text=json.dumps({'profiles':[]})
    elif fault=='extra': r.output[0].content[0].text=json.dumps(data.model_dump()|{'recommended_loinc':'invented'})
    elif fault=='wrong_track': r.output[0].content[0].text=fixture_input('both_tracks')[1].model_dump_json()
    elif fault=='unexpected': r.output=[NS(type='function_call')]
    elif fault=='no_model': r.model=None
    elif fault=='no_message': r.output=[]
    else: r.output[0].content.append(NS(type='output_text'))
    fake=FakeClient(r);p=provider(live,fake)
    with pytest.raises(OpenAIProviderError): extract_semantics(p,assay)
    assert len(fake.calls)==1 and p.ledger.summary()['failed']==1


def error(kind):
    request=httpx.Request('POST','https://api.openai.com/v1/responses')
    response=httpx.Response(400,request=request)
    if kind=='timeout': return openai.APITimeoutError(request)
    if kind=='network': return openai.APIConnectionError(request=request,message='synthetic-test-secret')
    classes={'authentication':openai.AuthenticationError,'rate_limit':openai.RateLimitError,'credits':openai.RateLimitError,
             'model':openai.NotFoundError,'request':openai.BadRequestError}
    return classes[kind]('synthetic-test-secret',response=response,body={'code':'insufficient_quota'} if kind=='credits' else None)


@pytest.mark.parametrize('kind',['authentication','network','rate_limit','credits','timeout','model','request'])
def test_api_errors_redacted_single_attempt_unknown_usage_reserved(live,kind):
    fake=FakeClient(error=error(kind));p=provider(live,fake)
    with pytest.raises(OpenAIProviderError) as caught: extract_semantics(p,fixture_input()[0])
    assert caught.value.code==kind and 'synthetic-test-secret' not in str(caught.value)
    assert caught.value.__suppress_context__
    assert len(fake.calls)==1 and len(fake.options)==1
    summary=p.ledger.summary()
    assert summary['failed']==1 and summary['unknown_usage']==1
    assert summary['estimated_or_reserved_usd']==pytest.approx(.024)
    assert b'synthetic-test-secret' not in live[0].ledger_path.read_bytes()


def test_over_limit_never_truncates_or_sends(live):
    assay,_=fixture_input();assay=assay.model_copy(update={'description':'Important clinical synthetic context. '*1000})
    fake=FakeClient();p=provider(live,fake)
    with pytest.raises(ValueError,match='Nothing was truncated or sent'): p.extract_semantics(assay)
    assert not fake.calls and not p.ledger.path.exists()


def test_prompt_schema_overhead_and_order_result_estimates(live):
    for case in ['glucose_mass','both_tracks']:
        assay,_=fixture_input(case)
        for track in ['order','result','both']:
            modified=assay.model_copy(update={'mapping_type':track})
            _,estimate,_=request_payload(modified,live[0])
            assert len(modified.model_dump_json().encode())+1024 < estimate <= 8000


def test_budget_request_count_and_persistence(live):
    settings,root=live;ledger=UsageLedger(settings.ledger_path)
    small=settings.model_copy(update={'budget_usd':.025})
    ledger.reserve('a',small,7000,'v1')
    with pytest.raises(BudgetError,match='limit'): UsageLedger(settings.ledger_path).reserve('b',small,7000,'v1')
    assert ledger.summary()['pending']==1
    ledger.finish('a',status='failed')
    one=settings.model_copy(update={'max_requests':1})
    with pytest.raises(BudgetError,match='limit'): ledger.reserve('c',one,7000,'v1')


def test_atomic_concurrent_duplicate_guard(live):
    settings,_=live
    # Initialize schema before concurrent transactions (ordinary cold-start is tested separately).
    ledger=UsageLedger(settings.ledger_path);ledger._connect().close()
    def reserve(_):
        try: UsageLedger(settings.ledger_path).reserve('same',settings,7000,'v1');return True
        except BudgetError:return False
    with ThreadPoolExecutor(max_workers=2) as executor: results=list(executor.map(reserve,range(2)))
    assert sorted(results)==[False,True] and ledger.summary()['attempts']==1


def test_missing_usage_is_unknown_not_zero(live):
    assay,data=fixture_input();r=api_response(data);r.usage=None
    p=provider(live,FakeClient(r));extract_semantics(p,assay)
    assert p.ledger.summary()['unknown_usage']==1
    assert p.ledger.summary()['estimated_or_reserved_usd']==pytest.approx(.024)


def test_real_sdk_parsing_via_mock_http_transport(live):
    assay,data=fixture_input();requests=[]
    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200,json={'id':'resp_synthetic','object':'response','created_at':0,
            'status':'completed','model':live[0].model,'output':[{'id':'msg_synthetic','type':'message',
            'role':'assistant','status':'completed','content':[{'type':'output_text','text':data.model_dump_json(),'annotations':[]}]}],
            'parallel_tool_calls':False,'tool_choice':'none','tools':[]})
    def factory(**kwargs):
        return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    snapshot=extract_semantics(OpenAIProvider(live[0],live[1],consent=True,client_factory=factory),assay)
    assert snapshot.response==data and len(requests)==1
    schema=requests[0]['text']['format']
    assert schema['strict'] is True and schema['type']=='json_schema'
    assert requests[0]['store'] is False


def test_ledger_path_cannot_target_official_data(tmp_path):
    with pytest.raises(ValueError,match='runtime'): load_openai_settings(tmp_path,{'OPENAI_USAGE_PATH':'data/loinc/loinc.sqlite3'})


def test_real_sdk_does_not_retry_rate_limit(live):
    requests=[]
    def handler(request):
        requests.append(request)
        return httpx.Response(429,json={'error':{'message':'synthetic-test-secret','type':'rate_limit','code':'rate_limit'}})
    def factory(**kwargs):
        return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    p=OpenAIProvider(live[0],live[1],consent=True,client_factory=factory)
    with pytest.raises(OpenAIProviderError,match='rate limit'): p.extract_semantics(fixture_input()[0])
    assert len(requests)==1 and p.ledger.summary()['unknown_usage']==1


def test_ten_worst_case_unknown_attempts_fit_but_eleven_does_not(live):
    settings,_=live;ledger=UsageLedger(settings.ledger_path)
    for index in range(10):
        ledger.reserve(str(index),settings,8000,'semantic_extraction_v1')
        ledger.finish(str(index),status='failed')
    assert ledger.summary()['estimated_or_reserved_usd']==pytest.approx(.24)
    with pytest.raises(BudgetError): ledger.reserve('eleven',settings,8000,'semantic_extraction_v1')


def test_actual_returned_model_and_zero_usage_distinct(live):
    assay,data=fixture_input();r=api_response(data);r.model='gpt-returned-test'
    r.usage=NS(input_tokens=0,output_tokens=0)
    snapshot=extract_semantics(provider(live,FakeClient(r)),assay)
    assert json.loads(snapshot.metadata_json)['returned_model']=='gpt-returned-test'
    summary=UsageLedger(live[0].ledger_path).summary()
    assert summary['unknown_usage']==0 and summary['estimated_or_reserved_usd']==0


def test_planned_live_cases_preflight_fit_and_no_execution(tmp_path,monkeypatch,capsys):
    from scripts import live_extraction_smoke as script
    cases=json.loads(script.PLAN.read_text())['cases']
    assert len(cases)==9
    for case in cases:
        assay=AssayInput.model_validate(case['input'])
        settings=load_openai_settings(tmp_path,{})
        assert request_payload(assay,settings)[1]<=8000
    monkeypatch.setattr('sys.argv',['live_extraction_smoke.py','--case','glucose_mass'])
    monkeypatch.setattr(script,'OpenAIProvider',lambda *a,**k: (_ for _ in ()).throw(AssertionError('Preflight never constructs a provider')))
    assert script.main()==0
    assert 'preflight' in capsys.readouterr().out


def test_live_cli_requires_both_send_and_transfer_flags(tmp_path,monkeypatch):
    from scripts import live_extraction_smoke as script
    monkeypatch.setattr('sys.argv',['live_extraction_smoke.py','--case','glucose_mass','--send'])
    monkeypatch.setattr(script,'OpenAIProvider',lambda *a,**k: (_ for _ in ()).throw(AssertionError('Unapproved CLI never constructs provider')))
    with pytest.raises(SystemExit): script.main()


def test_reported_cost_overrun_blocks_next_request(live):
    assay,data=fixture_input();r=api_response(data)
    r.usage=NS(input_tokens=9000,output_tokens=60000)
    p=provider(live,FakeClient(r));extract_semantics(p,assay)
    # Billing estimates are not a guarantee; reported overruns must still stop further requests.
    assert p.ledger.summary()['estimated_or_reserved_usd'] > .25
    with pytest.raises(BudgetError): p.extract_semantics(fixture_input('glucose_molar')[0])


def test_missing_key_and_bad_ledger_fail_before_network(live,monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    fake=FakeClient();p=provider(live,fake)
    with pytest.raises(ValueError,match='not configured'): p.extract_semantics(fixture_input()[0])
    assert not fake.calls and not p.ledger.path.exists()
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    p.ledger.path.parent.mkdir(parents=True)
    p.ledger.path.write_bytes(b'not a SQLite ledger')
    with pytest.raises(sqlite3.Error): p.extract_semantics(fixture_input()[0])
    assert not fake.calls


def test_transport_schema_document_matches():
    saved=json.loads(Path('docs/openai_transport_schema.json').read_text())
    assert saved==OpenAIExtractionResponse.model_json_schema()


# SIMULATED failures below, not reproduction of the unavailable live molar response.
@pytest.mark.parametrize('fault,stage,error_type',[
    ('missing_field','schema_validation','schema_required'),
    ('invalid_literal','schema_validation','schema_enum'),
    ('wrong_type','schema_validation','schema_type'),
    ('inferred_no_rationale','domain_validation','value_error'),
    ('unknown_with_quote','domain_validation','value_error'),
    ('duplicate_tracks','domain_validation','value_error'),
    ('malformed_json','schema_validation','json_invalid'),
    ('truncated_json','schema_validation','json_invalid'),
])
def test_simulated_rejections_capture_stage_usage_without_raw_content(live,fault,stage,error_type):
    assay,data=fixture_input();value=data.model_dump()
    if fault=='missing_field':del value['profiles'][0]['method_applicability']
    elif fault=='invalid_literal':value['profiles'][0]['evidence'][0]['inference_type']='SENSITIVE RAW VALUE'
    elif fault=='wrong_type':value['profiles'][0]['component']=42
    elif fault=='inferred_no_rationale':value['profiles'][0]['evidence'][0]['inference_type']='inferred'
    elif fault=='unknown_with_quote':value['profiles'][0]['evidence'][-1]['supporting_text']='SENSITIVE RAW VALUE'
    elif fault=='duplicate_tracks':value['profiles'].append(value['profiles'][0])
    r=api_response(data)
    text='not JSON SENSITIVE RAW VALUE' if fault=='malformed_json' else '{"profiles":' if fault=='truncated_json' else json.dumps(value)
    r.output[0].content[0].text=text
    fake=FakeClient(r);p=provider(live,fake)
    with pytest.raises(OpenAIProviderError) as caught:extract_semantics(p,assay)
    diag=caught.value.diagnostics
    assert diag['stage']==stage and diag['validation_errors'][0]['type']==error_type
    assert diag['http_status']==200 and diag['api_request_id']=='req_0123456789abcdef'
    assert diag['returned_model']==live[0].model and diag['api_completion_status']=='completed'
    assert diag['usage']['input_tokens']==1000 and diag['usage']['output_tokens']==2000
    assert p.ledger.summary()['failed']==1 and p.ledger.summary()['unknown_usage']==0
    assert p.ledger.summary()['estimated_or_reserved_usd']==pytest.approx(.00975)
    files=list(live[0].ledger_path.with_suffix('.diagnostics').glob('*.json'));assert len(files)==1
    log=files[0].read_text()
    assert 'SENSITIVE RAW VALUE' not in log and text not in log
    assert assay.description not in log and 'synthetic-test-secret' not in log
    assert 'input' not in diag['validation_errors'][0] and 'ctx' not in diag['validation_errors'][0]
    with pytest.raises(BudgetError):p.extract_semantics(assay)
    assert len(fake.calls)==1
    if fault=='inferred_no_rationale':assert diag['validation_errors'][0]['rule_id']=='EVIDENCE.INFERRED_RATIONALE'


def test_native_wire_format_is_identical_to_installed_sdk_parse_formatter(live):
    from openai.lib._parsing._responses import type_to_text_format_param
    assay,data=fixture_input();fake=FakeClient(api_response(data));extract_semantics(provider(live,fake),assay)
    assert fake.calls[0]['text']['format']==type_to_text_format_param(OpenAIExtractionResponse)


@pytest.mark.parametrize('reason',['max_output_tokens','content_filter'])
def test_incomplete_metadata_preserved_before_content_parse(live,reason):
    assay,data=fixture_input();r=api_response(data)
    r.status='incomplete';r.incomplete_details=NS(reason=reason)
    r.output[0].content[0].text='truncated PRIVATE INPUT'
    p=provider(live,FakeClient(r))
    with pytest.raises(OpenAIProviderError) as caught:extract_semantics(p,assay)
    assert caught.value.code=='incomplete'
    assert caught.value.diagnostics['incomplete_reason']==reason
    assert caught.value.diagnostics['stage']=='sdk_parsing'
    assert p.ledger.summary()['unknown_usage']==0


def test_refusal_metadata_preserved_without_refusal_text(live):
    assay,data=fixture_input();r=api_response(data)
    r.output[0].content=[NS(type='refusal',refusal='PRIVATE REFUSAL synthetic-test-secret')]
    with pytest.raises(OpenAIProviderError) as caught:extract_semantics(provider(live,FakeClient(r)),assay)
    diag=caught.value.diagnostics
    assert diag['refusal'] is True and caught.value.code=='refusal'
    assert 'PRIVATE' not in json.dumps(diag) and 'synthetic-test-secret' not in json.dumps(diag)


def test_sdk_envelope_parse_error_still_preserves_preparse_metadata(live):
    from pydantic import ValidationError
    assay,data=fixture_input()
    class BrokenSDK(FakeClient):
        def create(self,**kwargs):
            raw=super().create(**kwargs)
            def fail():
                raise ValidationError.from_exception_data('Synthetic SDK envelope',[{'type':'missing','loc':('SENSITIVE RAW KEY',),'input':'synthetic-test-secret'}])
            raw.parse=fail
            return raw
    p=provider(live,BrokenSDK(api_response(data)))
    with pytest.raises(OpenAIProviderError) as caught:extract_semantics(p,assay)
    diag=caught.value.diagnostics
    assert diag['stage']=='sdk_parsing' and diag['exception_category']=='pydantic_validation'
    assert diag['validation_errors'][0]['location']==['[redacted]']
    assert p.ledger.summary()['unknown_usage']==0
    assert 'SENSITIVE' not in json.dumps(diag)


def test_invalid_envelope_json_keeps_http_metadata_unknown_usage(live):
    assay,data=fixture_input()
    class BadJSON(FakeClient):
        def create(self,**kwargs):
            raw=super().create(**kwargs)
            raw.http_response=httpx.Response(200,text='{"PRIVATE INCOMPLETE')
            return raw
    p=provider(live,BadJSON(api_response(data)))
    with pytest.raises(OpenAIProviderError) as caught:extract_semantics(p,assay)
    assert caught.value.diagnostics['http_status']==200
    assert caught.value.diagnostics['stage']=='sdk_parsing'
    assert p.ledger.summary()['unknown_usage']==1
    assert p.ledger.summary()['estimated_or_reserved_usd']==pytest.approx(.024)


def test_evidence_stage_retains_existing_withholding_policy(live):
    assay,data=fixture_input('property_contradiction')
    snapshot=extract_semantics(provider(live,FakeClient(api_response(data))),assay)
    diagnostic=json.loads(snapshot.metadata_json)['diagnostics']
    assert diagnostic['stage']=='evidence_validation' and diagnostic['evidence_findings']
    profile=snapshot.response.profiles[0]
    reviewed=review_profile(snapshot,assay,profile,{a:confirmation_token(snapshot,profile,a) for a in (*AXES,'method_applicability')},notices_reviewed=True)
    compared,issues=to_comparison_profile(snapshot,assay,reviewed)
    assert issues and compared.property.value is None and snapshot.response==data


def test_diagnostics_metadata_rejects_arbitrary_strings_and_bad_usage():
    from src.llm.diagnostics import metadata
    diag=metadata({'model':'PRIVATE TEXT','status':{'private':'x'},'incomplete_details':{'reason':['PRIVATE']},
                   'usage':{'input_tokens':'1000','output_tokens':-1}},200,'PRIVATE HEADER')
    assert diag['returned_model'] is None and diag['api_request_id'] is None
    assert diag['api_completion_status'] is None and diag['incomplete_reason']=='unrecognized'
    assert diag['usage']['input_tokens'] is None and diag['usage']['output_tokens'] is None
    assert 'PRIVATE' not in json.dumps(diag)


def test_simulated_native_sdk_custom_rejection_is_not_original_incident(live):
    from pydantic import ValidationError
    from src.llm.diagnostics import safe_errors
    assay,data=fixture_input();bad=data.model_dump()
    bad['profiles'][0]['evidence'][0]['inference_type']='inferred'
    calls=[]
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200,headers={'x-request-id':'req_0123456789abcdef'},json={
            'id':'resp_synthetic','object':'response','created_at':0,'status':'completed',
            'model':live[0].model,'output':[{'id':'msg_synthetic','type':'message','role':'assistant',
            'status':'completed','content':[{'type':'output_text','text':json.dumps(bad),'annotations':[]}]}],
            'usage':{'input_tokens':1000,'output_tokens':2000,'total_tokens':3000,
                     'input_tokens_details':{'cached_tokens':0},'output_tokens_details':{'reasoning_tokens':500}},
            'parallel_tool_calls':False,'tool_choice':'none','tools':[]})
    def factory(**kwargs):return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    payload,_,_=request_payload(assay,live[0])
    with factory(api_key='synthetic-test-secret',max_retries=0) as client:
        with pytest.raises(ValidationError) as old_error:client.responses.parse(**payload)
    assert safe_errors(old_error.value)[0]['rule_id']=='EVIDENCE.INFERRED_RATIONALE'
    p=OpenAIProvider(live[0],live[1],consent=True,client_factory=factory)
    with pytest.raises(OpenAIProviderError) as new_error:p.extract_semantics(assay)
    diagnostic=new_error.value.diagnostics
    assert diagnostic['stage']=='domain_validation' and diagnostic['http_status']==200
    assert diagnostic['validation_errors'][0]['rule_id']=='EVIDENCE.INFERRED_RATIONALE'
    assert diagnostic['usage']['output_tokens']==2000
    assert len(calls)==2  # two separate OFFLINE implementations compared, one HTTP call each
    old_wire={k:v for k,v in calls[0].items() if k!='stream'}
    new_wire={k:v for k,v in calls[1].items() if k!='stream'}
    assert old_wire==new_wire


def test_original_positive_control_preserved_extraction_revalidates_offline():
    from src.llm.openai_schema import validate_wire_shape
    report=json.loads(Path('docs/openai_live_smoke_results.json').read_text())
    original=report['cases'][0]['original_extraction']
    validate_wire_shape(original)
    parsed=OpenAIExtractionResponse.model_validate(original)
    assert parsed.model_dump()==original
    assert report['cases'][1]['original_extraction'] is None
    # Final batch records execution while retaining the earlier unrun-state history.
    previous=next(item for item in report['case_status_history'] if item['scope']=='Before final owner-authorized seven-case batch')
    assert len([case for case in previous['cases'] if case['result']=='NOT_RUN'])==7
    assert not any(case['result']=='NOT_RUN' for case in report['cases'])
    assert report['cases'][1]['result']=='FAIL' and report['diagnostic_repeats'][0]['result']=='PASS'


def test_credential_in_returned_metadata_is_rejected_and_redacted(live):
    assay,data=fixture_input();r=api_response(data)
    r.model='gpt-synthetic-test-secret'
    p=provider(live,FakeClient(r))
    with pytest.raises(OpenAIProviderError) as caught:extract_semantics(p,assay)
    assert 'synthetic-test-secret' not in json.dumps(caught.value.diagnostics)
    assert 'synthetic-test-secret' not in live[0].ledger_path.read_bytes().decode('utf-8',errors='ignore')
    for path in live[0].ledger_path.with_suffix('.diagnostics').glob('*.json'):
        assert 'synthetic-test-secret' not in path.read_text()


# Single-use authorization tests use isolated ledgers/fake clients only.
def repeat_seed(live, *, grant=True):
    from src.extraction import fingerprint
    assay,data=fixture_input('glucose_molar');settings,_=live
    payload,estimate,version=request_payload(assay,settings)
    key=fingerprint([payload['input'],OpenAIExtractionResponse.model_json_schema(),settings.model,
                     settings.max_output_tokens,payload['reasoning'],version])
    ledger=UsageLedger(settings.ledger_path)
    ledger.reserve(key,settings,estimate,version)
    ledger.finish(key,status='failed',error_code='invalid')
    authorization=ledger.authorize_diagnostic_repeat(key,key,reason='investigate_parsing_failure') if grant else None
    return assay,data,ledger,key,authorization


def repeated_provider(live,fake,authorization):
    return OpenAIProvider(live[0],live[1],consent=True,client_factory=fake.factory,
                          diagnostic_authorization_id=authorization)


def test_repeat_disabled_by_default_and_unauthorized_ids_blocked(live):
    assay,data,ledger,key,authorization=repeat_seed(live,grant=False)
    fake=FakeClient(api_response(data))
    with pytest.raises(BudgetError,match='Duplicate'):provider(live,fake).extract_semantics(assay)
    with pytest.raises(BudgetError):repeated_provider(live,fake,'diag_unauthorized').extract_semantics(assay)
    assert not fake.calls and ledger.summary()['attempts']==1


def test_repeat_grant_bound_to_failed_parent_fingerprint_reason(live):
    assay,data,ledger,key,_=repeat_seed(live,grant=False)
    for parent,fingerprint,reason in [(key,'0'*64,'investigate_parsing_failure'),
                                    ('0'*64,'0'*64,'investigate_parsing_failure'),
                                    (key,key,''),(key,key,'private arbitrary description')]:
        with pytest.raises(BudgetError):ledger.authorize_diagnostic_repeat(parent,fingerprint,reason=reason)
    authorization=ledger.authorize_diagnostic_repeat(key,key,reason='investigate_parsing_failure')
    fake=FakeClient(api_response(data))
    with pytest.raises(BudgetError):repeated_provider(live,fake,authorization).extract_semantics(fixture_input()[0])
    assert not fake.calls and ledger.authorization_status(authorization)['consumed_at'] is None


def test_repeat_permitted_once_parent_preserved_and_normal_duplicate_still_blocked(live):
    assay,data,ledger,key,authorization=repeat_seed(live)
    with sqlite3.connect(ledger.path) as db:before=db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
    fake=FakeClient(api_response(data));p=repeated_provider(live,fake,authorization)
    snapshot=extract_semantics(p,assay)
    assert snapshot.response==data and len(fake.calls)==1
    audit=ledger.authorization_status(authorization)
    assert audit['parent_request_key']==key and audit['request_fingerprint']==key
    assert audit['consumed_at'] and audit['repeat_request_key']!=key
    assert json.loads(snapshot.metadata_json)['request_key']==audit['repeat_request_key']
    assert audit['reason']=='investigate_parsing_failure'
    with pytest.raises(BudgetError):p.extract_semantics(assay)
    with pytest.raises(BudgetError):provider(live,fake).extract_semantics(assay)
    with pytest.raises(BudgetError):ledger.authorize_diagnostic_repeat(key,key,reason='investigate_parsing_failure')
    with sqlite3.connect(ledger.path) as db:after=db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
    assert before==after and len(fake.calls)==1 and ledger.summary()['attempts']==2


@pytest.mark.parametrize('outcome',['network_failure','interruption','invalid_output'])
def test_repeat_consumed_even_if_failed_interrupted_or_invalid(live,outcome):
    assay,data,ledger,key,authorization=repeat_seed(live)
    fake=FakeClient(api_response(data),error=error('network') if outcome=='network_failure' else None)
    if outcome=='interruption':
        def interrupt(**kwargs):raise KeyboardInterrupt()
        fake.factory=interrupt
    if outcome=='invalid_output':fake.response.output[0].content[0].text='{'
    p=repeated_provider(live,fake,authorization)
    with pytest.raises(KeyboardInterrupt if outcome=='interruption' else OpenAIProviderError):extract_semantics(p,assay)
    assert ledger.authorization_status(authorization)['consumed_at']
    with pytest.raises(BudgetError):p.extract_semantics(assay)
    assert ledger.summary()['attempts']==2
    assert ledger.summary()['pending']==(1 if outcome=='interruption' else 0)


def test_repeat_concurrent_only_one_fake_client_request(live):
    assay,data,ledger,key,authorization=repeat_seed(live);fake=FakeClient(api_response(data))
    def execute(_):
        try:extract_semantics(repeated_provider(live,fake,authorization),assay);return True
        except BudgetError:return False
    with ThreadPoolExecutor(max_workers=2) as executor:results=list(executor.map(execute,range(2)))
    assert sorted(results)==[False,True] and len(fake.calls)==1 and ledger.summary()['attempts']==2


@pytest.mark.parametrize('limit',['budget','attempts','reservation'])
def test_repeat_limits_prevent_network_and_do_not_consume_grant(live,limit):
    assay,data,ledger,key,authorization=repeat_seed(live)
    settings,root=live
    changes={'budget_usd':.03} if limit=='budget' else {'max_requests':1} if limit=='attempts' else {'input_usd_per_million':1.0}
    constrained=settings.model_copy(update=changes);fake=FakeClient(api_response(data))
    with pytest.raises(BudgetError):extract_semantics(repeated_provider((constrained,root),fake,authorization),assay)
    assert not fake.calls and not fake.options
    assert ledger.authorization_status(authorization)['consumed_at'] is None and ledger.summary()['attempts']==1


def test_repeat_unfinished_reservation_is_durable_and_has_parent_link(live):
    assay,data,ledger,key,authorization=repeat_seed(live)
    _,estimate,version=request_payload(assay,live[0])
    new_key=ledger.reserve(key,live[0],estimate,version,diagnostic_authorization_id=authorization)
    # Simulated process loss after commit, BEFORE any fake/API client call.
    reopened=UsageLedger(ledger.path)
    assert reopened.authorization_status(authorization)['repeat_request_key']==new_key
    assert reopened.summary()['pending']==1
    with pytest.raises(BudgetError):reopened.reserve(key,live[0],estimate,version,diagnostic_authorization_id=authorization)
