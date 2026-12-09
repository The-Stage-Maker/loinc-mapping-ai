"""Final scoped integration: intercepted requests and isolated synthetic ledger only."""
import json,socket,sqlite3
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from pathlib import Path
from types import SimpleNamespace as NS
import httpx,openai,pytest
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from src.final_live.execution import Runtime,Grant,code_binding
from src.final_live.policy import scoped,reservation
from src.final_live.providers import extraction_plan,review_plan,catalog_payload_scoped
from src.final_live import service as live
from src.workspace import service as ws
from src.final_review import service as rv
from src.semantic_extraction_v2_1.providers import development_cases
from src.claim_catalog import _all_selection
from evaluation.live.authorization import readonly_rows
from test_workspace import bundle,checked
from test_openai_provider import FakeClient,api_response

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('External network forbidden')
    monkeypatch.setattr(socket.socket,'connect',no);monkeypatch.setattr(socket,'getaddrinfo',no)
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-offline-test-key')


@pytest.fixture
def setup(tmp_path):
    base=load_settings(tmp_path,environ={'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'}).openai
    ledger=UsageLedger(base.ledger_path)
    with ledger._connect() as db:
        for i in range(29):
            db.execute('INSERT INTO requests (request_key,attempted_at,status,requested_model,returned_model,prompt_version,estimated_input_tokens,reserved_usd,input_rate,output_rate,input_tokens,output_tokens,estimated_cost_usd) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
             (f'{i+1:064x}',f'2026-12-01T00:00:{i:02}+00:00','success' if i<23 else 'failed',base.model,base.model,'SYNTHETIC HISTORICAL ROW',1,.024,.75,4.5,1,1,None if i==28 else .14668875 if i==0 else 0.))
    return Runtime(tmp_path,base),bundle()


def approve(runtime,plan,*,parent=None):
    runtime.grant_dir.mkdir(parents=True,exist_ok=True)
    rows=readonly_rows(runtime.base_settings.ledger_path)
    grant=Grant(version='final-ui-live-v1',status='OWNER_APPROVED_SINGLE_REQUEST',
        owner_record='SYNTHETIC AUTOMATED TEST PERMISSION ONLY; NOT OWNER APPROVAL',plan_binding=plan.binding,
        baseline_29_sha256=fingerprint(rows[:29]),expires_at=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat(),allowance=1,parent_extraction_key=parent)
    path=runtime.grant_dir/(plan.task+'_grant.json');path.write_text(grant.model_dump_json());return path


def client_for_response(name='normal'):
    response=next(c['response'] for c in development_cases() if c['id']==name)
    return FakeClient(api_response(response))


def extract_approved(setup):
    runtime,b=setup;fake=client_for_response();runtime=replace(runtime,client_factory=fake.factory)
    plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    review,parent=live.analyze(runtime,b,consent=True)
    return runtime,b,review,parent,fake


def confirmed_review(r):
    p=r.current.response.profiles[0];track=p.track
    confirmations={a:rv.token(r,track,a) for a,m in p.by_axis().items() if m.state=='known'}
    actions={}
    for i,n in enumerate(p.notices):
        proof=rv.caution_proof(r,track,i)
        if proof:
            q=proof[0];actions[i]=rv.investigate(r,track,i,rationale='AUTOMATED TEST full explanation and source investigation only.',source_field=q.get('source_field','method'),quote=q.get('text',''),human_investigation_confirmed=True,other_material_concern=False)
    return confirmations,actions


def test_scoped_limits_reservations_no_global_settings_change(setup):
    runtime,b=setup;before=runtime.base_settings.model_dump()
    a=scoped(runtime.base_settings,'extraction');d=scoped(runtime.base_settings,'review')
    assert (a.max_input_tokens,a.max_output_tokens,a.max_requests,a.budget_usd)==(16000,8000,31,5.)
    assert (d.max_input_tokens,d.max_output_tokens)==(45000,8000)
    assert reservation(a)==.048 and reservation(d)==.06975 and round(reservation(a)+reservation(d),8)==.11775
    assert runtime.base_settings.model_dump()==before and runtime.base_settings.max_requests<=15

@pytest.mark.parametrize('case',['gates','consent','missing','expired','source','code','price'])
def test_unauthorized_preflight_never_constructs_client_or_writes_ledger(setup,case):
    runtime,b=setup;fake=client_for_response();runtime=replace(runtime,client_factory=fake.factory)
    before=runtime.base_settings.ledger_path.read_bytes();plan,_=extraction_plan(b,runtime.base_settings)
    path=approve(runtime,plan)
    if case=='gates':runtime=replace(runtime,base_settings=runtime.base_settings.model_copy(update={'enabled':False}))
    if case=='missing':path.unlink()
    if case=='expired':d=json.loads(path.read_text());d['expires_at']='2020-01-01T00:00:00+00:00';path.write_text(json.dumps(d))
    if case=='source':b=replace(b,workflow='Existing Mapping Review')
    if case=='code':d=json.loads(path.read_text());d['plan_binding']='0'*64;path.write_text(json.dumps(d))
    if case=='price':runtime=replace(runtime,base_settings=runtime.base_settings.model_copy(update={'input_usd_per_million':1.}))
    with pytest.raises(ValueError):live.analyze(runtime,b,consent=case!='consent')
    assert not fake.calls and not fake.options and runtime.base_settings.ledger_path.read_bytes()==before


def test_approved_extraction_reuses_domain_source_binding_and_reserves_once(setup):
    runtime,b,r,parent,fake=extract_approved(setup)
    assert len(fake.calls)==1 and fake.options[0]['max_retries']==0
    wire=fake.calls[0];assert wire['max_output_tokens']==8000 and wire['store'] is False and wire['tools']==[] and wire['background'] is False
    assert r.current.assay==b.assay and r.current.mode=='live' and 'INTERCEPTED' in r.current.provider
    assert parent.case_binding==b.binding and not any(r.meaning.value is None for r in r.current.response.profiles[0].readings if r.axis=='component')
    rows=readonly_rows(runtime.base_settings.ledger_path);assert len(rows)==30 and rows[-1]['reserved_usd']==.048
    assert len([x for x in rows if x['estimated_cost_usd'] is None])==1
    with pytest.raises(ValueError):live.analyze(runtime,b,consent=True)
    assert len(fake.calls)==1

@pytest.mark.parametrize('failure',['invalid','incomplete','wrong_model','network'])
def test_failed_attempts_never_retry_preserve_accounting(setup,failure):
    runtime,b=setup;fake=client_for_response()
    if failure=='invalid':fake.response.output[0].content[0].text='{}'
    if failure=='incomplete':fake.response.status='incomplete'
    if failure=='wrong_model':fake.response.model='unapproved-model'
    if failure=='network':fake.error=openai.APIConnectionError(request=httpx.Request('POST','https://example.invalid'))
    runtime=replace(runtime,client_factory=fake.factory);plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    with pytest.raises(ValueError):live.analyze(runtime,b,consent=True)
    rows=readonly_rows(runtime.base_settings.ledger_path);assert len(rows)==30 and rows[-1]['status']=='failed'
    if failure=='network':assert rows[-1]['estimated_cost_usd'] is None and rows[-1]['reserved_usd']==.048
    with pytest.raises(ValueError):live.analyze(runtime,b,consent=True)
    assert len(fake.calls)==1


def test_current_eligible_review_requires_new_grant_parent_and_unchanged_catalog(setup):
    runtime,b,r,parent,fake=extract_approved(setup);c,a=confirmed_review(r)
    saved=ws.compare(b,r,load_settings(),'result',c,a,'Zinc')
    snapshot=live.catalog_context(b,r,saved)
    plan,settings=review_plan(b,r,snapshot,runtime.base_settings,parent.request_key)
    with pytest.raises(ValueError):live.review_candidates(runtime,b,r,saved,parent,consent=True)
    assert len(fake.calls)==1
    approve(runtime,plan,parent=parent.request_key)
    fake.response=api_response(_all_selection(snapshot))
    result=live.review_candidates(runtime,b,r,saved,parent,consent=True)
    assert result.mode=='live' and 'INTERCEPTED' in result.provider_name and len(fake.calls)==2
    rows=readonly_rows(runtime.base_settings.ledger_path);assert len(rows)==31 and rows[-1]['reserved_usd']==.06975
    assert saved['result']['report'].shortlist[0].weighted_score==92
    assert saved['result']['assigned_code'] is None
    with pytest.raises(ValueError):live.review_candidates(runtime,b,r,saved,parent,consent=True)
    assert len(fake.calls)==2


def test_review_guard_rejects_concerns_empty_context_and_stale_parent(setup):
    runtime,b,r,parent,fake=extract_approved(setup);c,a=confirmed_review(r)
    pending=ws.compare(b,r,load_settings(),'result',c,{},'Zinc')
    with pytest.raises(ValueError):live.catalog_context(b,r,pending)
    empty=ws.compare(b,r,load_settings(),'result',c,a,'unfindable_test_xyz')
    with pytest.raises(ValueError):live.catalog_context(b,r,empty)
    good=ws.compare(b,r,load_settings(),'result',c,a,'Zinc')
    with pytest.raises(ValueError):live.preflight_review(runtime,b,r,good,replace(parent,case_binding='changed'),consent=True)
    assert len(fake.calls)==1


def test_native_SDK_interception_schema_model_flags_and_existing_code_isolation(setup):
    runtime,_=setup;b=bundle(workflow='Existing Mapping Review',code='5763-8');seen=[]
    data=next(c['response'].model_dump(mode='json') for c in development_cases() if c['id']=='normal')
    def handler(request):
        value=json.loads(request.content);seen.append(value)
        assert value['model']==runtime.base_settings.model and value['text']['format']['strict'] is True
        assert '5763-8' not in value['input'][1]['content']
        return httpx.Response(200,json={'id':'resp_test','object':'response','created_at':0,'model':runtime.base_settings.model,'status':'completed','output':[{'id':'msg_test','type':'message','role':'assistant','status':'completed','content':[{'type':'output_text','text':json.dumps(data),'annotations':[]}]}],'usage':{'input_tokens':100,'output_tokens':100,'total_tokens':200}})
    def factory(**kw):
        assert kw['max_retries']==0
        return openai.OpenAI(**kw,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    runtime=replace(runtime,client_factory=factory);plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    r,parent=live.analyze(runtime,b,consent=True);assert len(seen)==1 and r.current.assay==b.assay


def test_catalog_resource_bridge_keeps_legacy_prompt_schema_and_claim_validation(setup):
    from src.llm.catalog_review_provider import catalog_payload
    from src.claim_catalog import selection_schema
    runtime,b,r,parent,fake=extract_approved(setup);c,a=confirmed_review(r);saved=ws.compare(b,r,load_settings(),'result',c,a,'Zinc')
    snapshot=live.catalog_context(b,r,saved);new=scoped(runtime.base_settings,'review')
    wire,bound,_,schema=catalog_payload_scoped(snapshot,new)
    old,_,_,old_schema=catalog_payload(snapshot,runtime.base_settings)
    assert schema==old_schema and wire['input']==old['input'] and wire['reasoning']==old['reasoning']
    assert wire['max_output_tokens']==8000 and old['max_output_tokens']==4000 and bound<=45000
    plan,_=review_plan(b,r,snapshot,runtime.base_settings,parent.request_key);approve(runtime,plan,parent=parent.request_key)
    bad=_all_selection(snapshot).model_dump(mode='json');bad['candidate_reviews'][0]['claim_ids']=['invented_claim']
    fake.response=api_response(NS(model_dump_json=lambda:json.dumps(bad)))
    with pytest.raises(ValueError):live.review_candidates(runtime,b,r,saved,parent,consent=True)
    assert readonly_rows(runtime.base_settings.ledger_path)[-1]['status']=='failed' and len(fake.calls)==2

@pytest.mark.parametrize('source',['directory','insert','extra','mixed','structured'])
def test_arbitrary_source_combinations_reach_prepared_live_boundary_without_call(setup,source):
    runtime,_=setup;d={'name':'Synthetic final source test','scope':'result','workflow':'New Test Mapping'}
    if source=='mixed':d|={'directory':'Glucose mass concentration.','insert':'Serum or plasma.','extra':'Quantitative point in time.'}
    elif source=='structured':d['component_hint']='Glucose'
    else:d[source]='Glucose mass concentration, quantitative in serum or plasma.'
    b=ws.prepare(d,independent=True,scope=True,rationale='AUTOMATED TEST source and scope review')
    before=runtime.base_settings.ledger_path.read_bytes();plan,settings=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    assert live.preflight_extraction(runtime,b,consent=True)[0]==plan and plan.input_bound<=16000
    assert runtime.base_settings.ledger_path.read_bytes()==before


def test_oversize_input_not_sent_or_truncated(setup):
    runtime,_=setup;b=ws.prepare({'name':'Synthetic long input','scope':'result','directory':'Glucose '*3000},independent=True,scope=True,rationale='AUTOMATED TEST source review')
    fake=client_for_response();runtime=replace(runtime,client_factory=fake.factory)
    plan,_=extraction_plan(b,runtime.base_settings);assert plan.input_bound>16000;approve(runtime,plan)
    with pytest.raises(ValueError):live.analyze(runtime,b,consent=True)
    assert not fake.calls and len(readonly_rows(runtime.base_settings.ledger_path))==29


def test_atomic_concurrent_exact_request_cannot_duplicate(setup):
    from concurrent.futures import ThreadPoolExecutor
    runtime,b=setup;fake=client_for_response();runtime=replace(runtime,client_factory=fake.factory)
    plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    def call(_):
        try:live.analyze(runtime,b,consent=True);return 'accepted'
        except ValueError:return 'blocked'
    with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(call,[0,1]))
    assert outcomes.count('accepted')==1 and len(fake.calls)==1
    assert len(readonly_rows(runtime.base_settings.ledger_path))==30


def test_both_tracks_strict_whole_envelope_separation(setup):
    runtime,_=setup;b=ws.prepare({'name':'Synthetic order and result','scope':'both','directory':'Order test and separately reported observation; details not established.'},independent=True,scope=True,rationale='AUTOMATED TEST both scope review')
    r=rv.manual_snapshot(b.assay).response
    fake=FakeClient(api_response(r));runtime=replace(runtime,client_factory=fake.factory)
    plan,_=extraction_plan(b,runtime.base_settings);approve(runtime,plan)
    review,parent=live.analyze(runtime,b,consent=True)
    assert {p.track for p in review.current.response.profiles}=={'order','result'}
    assert all(m.meaning.state=='unknown' for p in review.current.response.profiles for m in p.readings)
