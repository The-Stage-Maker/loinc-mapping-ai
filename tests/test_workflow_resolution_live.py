"""Exact attempt83 guards on SYNTHETIC TEMP histories/intercepted SDK only."""
from pathlib import Path
from dataclasses import replace
from datetime import datetime,timedelta,timezone
from copy import deepcopy
import json,socket,sqlite3
import httpx,openai,pytest
from streamlit.testing.v1 import AppTest
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from src.llm.openai_settings import load_openai_settings
from src.workflow_resolution import live,service,ui
from src.semantic_extraction_v2_1.contracts import Response
from evaluation.live.authorization import readonly_rows
from test_openai_provider import FakeClient,api_response

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args,**kwargs):raise AssertionError('No DNS or network in verification')
    monkeypatch.setattr(socket.socket,'connect',deny);monkeypatch.setattr(socket,'getaddrinfo',deny)
    monkeypatch.setenv('OPENAI_API_KEY','SYNTHETIC OFFLINE KEY')


def fixture_response():
    # Intercepted fixture, not observed model output or a new reference label.
    values=[('component','Chloride','The measured component is Chloride.'),('property','substance concentration','The reported property is substance concentration.'),('time_aspect','point in time','Timing is point in time.'),('system','serum or plasma','The specimen is serum or plasma.'),('scale','quantitative','Results are quantitative and reported in mmol/L.'),('method_applicability','no','For this synthetic test, Method is explicitly not clinically distinguishing.')]
    readings=[{'axis':a,'meaning':{'state':'known','value':v,'provenance':'explicit','evidence':{'track':'result','source_field':'description','text':q,'item_index':None},'rationale':None}} for a,v,q in values]
    readings.append({'axis':'method','meaning':{'state':'unknown','value':None,'provenance':'unknown','explanation':{'kind':'absence','track':'result','source_field':'method'}}})
    return Response.model_validate({'component_version':'semantic-extraction-v2.1','mapping_type':'result','profiles':[{'track':'result','readings':readings,'notices':[]}]})

@pytest.fixture
def setup(tmp_path,monkeypatch):
    (tmp_path/'.env').write_text('OPENAI_LIVE_ENABLED=true\nOPENAI_LIVE_APPROVED=true\nUNRELATED_SYNTHETIC_SETTING=keep\n')
    base=load_openai_settings(tmp_path,environ={});ledger=UsageLedger(base.ledger_path)
    with ledger._connect() as db:
        for i in range(82):
            unknown=i in (28,32);failed=i in (5,6,7,8,9,10,28,32)
            db.execute('INSERT INTO requests (request_key,attempted_at,status,requested_model,returned_model,prompt_version,estimated_input_tokens,reserved_usd,input_rate,output_rate,input_tokens,output_tokens,estimated_cost_usd) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (f'{i+1:064x}',f'2026-12-01T00:{i//60:02}:{i%60:02}+00:00','failed' if failed else 'success',base.model,None if unknown else base.model,'SYNTHETIC HISTORY ONLY',1,.024 if i==28 else .048,.75,4.5,None if unknown else 1,None if unknown else 1,None if unknown else .4369095 if i==0 else 0.))
    prep=deepcopy(live.preparation());prep['baseline82']=fingerprint(readonly_rows(base.ledger_path))
    monkeypatch.setattr(live,'preparation',lambda root=live.ROOT:prep)
    monkeypatch.setattr(live,'require_network_execution',lambda mode:None) # no real permission/probe; test interception only
    fake=FakeClient(api_response(fixture_response()));rt=live.Runtime(tmp_path,base,fake.factory)
    case=service.prepare(prep['input_fields']);p,s=live.plan(case,base)
    return rt,case,p,s,fake,prep


def grant(rt,p,**changes):
    value=dict(version=live.ADAPTER,task='extraction',status='OWNER_APPROVED_ONE_EXTRACTION',plan_binding=fingerprint(p),baseline82=p['baseline82'],source_receipt_content_binding=p['source_receipt_content_binding'],owner_record='AUTOMATED SYNTHETIC TEMP permission only; not owner approval',expires_at=(datetime.now(timezone.utc)+timedelta(minutes=30)).isoformat(),allowance=1,authorized_attempt=83,maximum_reservation_usd=.048,acknowledge_unknown_holds=True,network_execution='require_escalated')
    value.update(changes);rt.permission_path.parent.mkdir(parents=True,exist_ok=True);rt.permission_path.write_text(json.dumps(value))


def test_safe_plan_is_exact_case_only_and_readonly(setup):
    rt,c,p,s,fake,prep=setup;before=rt.base.ledger_path.read_bytes()
    again=service.prepare(prep['input_fields']);assert live.plan(again,rt.base)[0]==p
    assert p['authorized_attempt']==83 and p['review_requests']==0 and p['reservation_usd']==.048
    assert p['request_key']=='90a8171477b8df1e1528a9cbcd85b8d140a196e1076572fd53f12a1f7ac2f969' and p['input_bound']==11470
    assert (s.max_requests,s.max_input_tokens,s.max_output_tokens,s.budget_usd)==(83,16000,8000,5.)
    assert '2075-0' not in c.assay_json and not rt.permission_path.exists() and not fake.calls
    assert rt.base.ledger_path.read_bytes()==before
    for changes in ({'extra':'New evidence'}, {'name':'Different test'}, {'scope':'order'},{'workflow':'Review an Existing Mapping','code':'2075-0'}):
        with pytest.raises(ValueError):live.plan(service.prepare({**prep['input_fields'],**changes}),rt.base)

@pytest.mark.parametrize('reason',['missing','consent','gates','disk_gates','expired','plan','source','baseline','hold_ack','network','closed','settings','attempt'])
def test_denial_never_calls_or_reserves(setup,monkeypatch,reason):
    rt,c,p,s,fake,prep=setup
    if reason!='missing':grant(rt,p)
    if reason=='gates':rt=replace(rt,base=rt.base.model_copy(update={'enabled':False}));s=live.settings_for(rt.base)
    if reason=='disk_gates':(rt.root/'.env').write_text('OPENAI_LIVE_ENABLED=false\nOPENAI_LIVE_APPROVED=false\n')
    if reason=='expired':grant(rt,p,expires_at='2020-01-01T00:00:00+00:00')
    if reason=='plan':p={**p,'wire_binding':'0'*64}
    if reason=='source':grant(rt,p,source_receipt_content_binding='0'*64)
    if reason=='baseline':grant(rt,p,baseline82='0'*64)
    if reason=='hold_ack':grant(rt,p,acknowledge_unknown_holds=False)
    if reason=='attempt':grant(rt,p,authorized_attempt=84)
    if reason=='network':monkeypatch.setattr(live,'require_network_execution',lambda mode:(_ for _ in ()).throw(BudgetError('Restricted OS permission')))
    if reason=='closed':rt.permission_path.with_name('extraction_permission-CLOSED.json').write_text('SYNTHETIC closed marker')
    if reason=='settings':s=s.model_copy(update={'max_output_tokens':4000})
    before=rt.base.ledger_path.read_bytes()
    with pytest.raises(ValueError):rt.check(p,s,reason!='consent')
    assert rt.base.ledger_path.read_bytes()==before and not fake.options and not fake.calls


def test_one_intercepted_request_settles_closes_and_never_reviews_or_retries(setup):
    rt,c,p,s,fake,prep=setup;grant(rt,p);before=readonly_rows(rt.base.ledger_path)
    app=load_settings().model_copy(update={'project_root':rt.root,'openai':rt.base})
    a=service.analyze(c,app,rt.provider(c,consent=True))
    assert len(fake.calls)==1 and fake.options[0]['max_retries']==0
    assert fake.calls[0]['max_output_tokens']==8000 and fake.calls[0]['reasoning']=={'effort':'low'}
    assert fake.calls[0]['store'] is False and fake.calls[0]['tools']==[] and fake.calls[0]['background'] is False
    assert a.parent.intercepted and a.reviews[0].status=='pending' and a.reviews[0].context
    assert a.tracks[0][0].shortlist[0].candidate.loinc_num=='2075-0' and a.tracks[0][0].shortlist[0].weighted_score==92
    rows=readonly_rows(rt.base.ledger_path);assert len(rows)==83 and rows[:82]==before and rows[-1]['status']=='success'
    assert not rt.permission_path.exists() and rt.permission_path.with_name('extraction_permission-CLOSED.json').exists()
    assert not load_openai_settings(rt.root).enabled and not load_openai_settings(rt.root).live_approved
    assert 'UNRELATED_SYNTHETIC_SETTING=keep' in (rt.root/'.env').read_text()
    assert round(sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None),8)==.072
    with pytest.raises(ValueError):rt.provider(c,consent=True)
    with pytest.raises(ValueError):rt.review_provider(c,a,app,0,consent=True)
    assert len(fake.calls)==1

@pytest.mark.parametrize('failure',['invalid','network'])
def test_classified_failure_closes_and_preserves_cost_or_hold(setup,failure):
    rt,c,p,s,fake,prep=setup;grant(rt,p)
    if failure=='invalid':fake.response.output[0].content[0].text='{}'
    else:fake.error=openai.APIConnectionError(request=httpx.Request('POST','https://example.invalid'))
    with pytest.raises(ValueError):rt.provider(c,consent=True).extract_semantics(c.assay)
    rows=readonly_rows(rt.base.ledger_path);assert len(rows)==83 and rows[-1]['status']=='failed'
    assert rows[-1]['estimated_cost_usd'] is None if failure=='network' else rows[-1]['estimated_cost_usd'] is not None
    assert not rt.permission_path.exists() and not load_openai_settings(rt.root).enabled
    with pytest.raises(ValueError):rt.provider(c,consent=True)
    assert len(fake.calls)==1


def test_changed_history_budget_and_pending_reject_before_client(setup):
    rt,c,p,s,fake,prep=setup;grant(rt,p)
    with sqlite3.connect(rt.base.ledger_path) as db:db.execute("UPDATE requests SET status='pending' WHERE request_key=?",(f'{1:064x}',))
    with pytest.raises(ValueError):rt.check(p,s,True)
    assert not fake.calls


def test_atomic_insert_checks_entire_baseline_and_exact_key(setup):
    rt,c,p,s,fake,prep=setup;grant(rt,p);ledger=live.Ledger(rt,p,s,True)
    # Exercise the trigger directly inside the actual shared BEGIN IMMEDIATE path.
    original=rt.check;rt_check=live.Runtime.check
    try:
        live.Runtime.check=lambda *a,**kw:None # trusted test race after successful preflight, not an application bypass
        with sqlite3.connect(rt.base.ledger_path) as db:db.execute("UPDATE requests SET estimated_cost_usd=4.99 WHERE request_key=?",(f'{1:064x}',))
        with pytest.raises(ValueError):ledger.reserve(p['request_key'],s,p['input_bound'],p['prompt_version'])
        assert len(readonly_rows(rt.base.ledger_path))==82 and not fake.calls
    finally:live.Runtime.check=rt_check


def test_actual_live_ui_with_temp_grant_is_one_call_no_owner_approval(setup,monkeypatch):
    rt,c,p,s,fake,prep=setup;grant(rt,p)
    settings=load_settings().model_copy(update={'project_root':rt.root,'openai':rt.base})
    monkeypatch.setattr(ui,'load_settings',lambda:settings);monkeypatch.setattr(ui,'runtime_for',lambda *a:rt)
    a=AppTest.from_file(str(Path('app_capstone_resolution.py').resolve()))
    a.session_state['cap_data']={**prep['input_fields'],'mode':'Live'}
    a.run(timeout=25)
    assert not a.exception and a.button(key='cap_analyze').disabled and not fake.calls
    a.checkbox(key='cap_transfer_consent').check().run() # AUTOMATED TEST consent on synthetic TEMP grant, never owner consent.
    a.button(key='cap_analyze').click().run(timeout=25)
    assert not a.exception and len(fake.calls)==1 and a.session_state['cap_analysis'].parent.intercepted
    assert 'cap_decision' not in a.session_state
    a.run();assert len(fake.calls)==1


def test_budget_includes_both_unknown_holds_before_any_request(setup):
    rt,c,p,s,fake,prep=setup
    # Independent TEMP budget scenario: exact baseline legitimately binds the
    # synthetic expensive history, so rejection exercises cost rather than a stale hash.
    with sqlite3.connect(rt.base.ledger_path) as db:db.execute('UPDATE requests SET estimated_cost_usd=4.9 WHERE request_key=?',(f'{1:064x}',))
    prep['baseline82']=fingerprint(readonly_rows(rt.base.ledger_path))
    p,s=live.plan(c,rt.base);grant(rt,p)
    before=rt.base.ledger_path.read_bytes()
    with pytest.raises(BudgetError,match='budget'):rt.check(p,s,True)
    assert not fake.options and rt.base.ledger_path.read_bytes()==before


def test_concurrent_reservations_admit_only_one_exact_attempt83(setup):
    from concurrent.futures import ThreadPoolExecutor
    rt,c,p,s,fake,prep=setup;grant(rt,p);before=readonly_rows(rt.base.ledger_path)
    def reserve():
        try:return live.Ledger(rt,p,s,True).reserve(p['request_key'],s,p['input_bound'],p['prompt_version'])
        except BudgetError:return 'DENIED'
    with ThreadPoolExecutor(max_workers=2) as pool:outcomes=list(pool.map(lambda _:reserve(),range(2)))
    rows=readonly_rows(rt.base.ledger_path)
    assert outcomes.count(p['request_key'])==1 and outcomes.count('DENIED')==1
    assert len(rows)==83 and rows[:82]==before and rows[-1]['status']=='pending' and not fake.calls


def test_alternate_task_key_or_repeat_cannot_consume_grant(setup):
    rt,c,p,s,fake,prep=setup;grant(rt,p);ledger=live.Ledger(rt,p,s,True)
    with pytest.raises(ValueError):ledger.reserve('a'*64,s,p['input_bound'],p['prompt_version'])
    with pytest.raises(ValueError):ledger.reserve(p['request_key'],s,p['input_bound'],'candidate_review_v2')
    with pytest.raises(ValueError):ledger.reserve(p['request_key'],s,p['input_bound'],p['prompt_version'],diagnostic_authorization_id='SYNTHETIC_REPEAT')
    assert len(readonly_rows(rt.base.ledger_path))==82 and not fake.calls
