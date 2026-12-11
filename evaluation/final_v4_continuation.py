"""Exact33-baseline A/D continuation; preserves historical failure and all policies."""
import argparse,ctypes,fcntl,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
from typing import Literal
from dataclasses import replace
from pydantic import Field
from evaluation.contracts import Contract
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows
from evaluation.pilot_execution import activated,set_gates
from evaluation.final_v4 import runner as old,plan as original
from evaluation.final_v4.pipeline import prepare_case,process_d,pack,facts,document
from evaluation.semantic_v2_1.pipeline import process as historical_a
from evaluation.live.capture import Capture,CaptureFactory
from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError

VERSION='final-v4-ad-continuation-v1'
PREPARATION='evaluation/final_v4_continuation_preparation.json'
AUTHORIZATION='AD-continuation-authorization.json'

class Settings(original.Resources):
    max_requests:Literal[82]=82


def settings_for(base):
    return Settings.model_validate({**original.resources(base,'D').model_dump(),'max_requests':82})

class Grant(Contract):
    version:Literal['final-v4-ad-continuation-v1']=VERSION
    status:Literal['PROPOSED_NOT_APPROVED','APPROVED']='PROPOSED_NOT_APPROVED'
    preparation_binding:str=Field(pattern='^[a-f0-9]{64}$')
    baseline33:str=Field(pattern='^[a-f0-9]{64}$')
    owner_record:str|None=None
    expires_at:str
    network_execution:Literal['require_escalated']
    acknowledge_retained_unknown_holds:Literal[True]
    failed33_handling:Literal['preserve_failed_unknown_usage_no_retry']
    max_requests:Literal[49]=49
    ceiling:Literal[82]=82
    maximum_reservation:Literal[2.352]=2.352


def require_network_execution(mode):
    """Permission query only; never DNS/socket/probe. Out-of-band tool approval also required."""
    if mode!='require_escalated':raise BudgetError('Explicit require_escalated launch required')
    if sys.platform!='darwin':raise BudgetError('This execution-permission guard is macOS only')
    try:
        lib=ctypes.CDLL('/usr/lib/libsandbox.1.dylib',use_errno=True)
        check=lib.sandbox_check;check.restype=ctypes.c_int
        check.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int]
        ctypes.set_errno(0)
        result=check(os.getpid(),b'network-outbound',0)
    except (OSError,AttributeError):raise BudgetError('Cannot establish local network execution permission') from None
    if result!=0:raise BudgetError('Process network permission restricted or unknown; no request')
    # No environment flag is used as permission evidence. This cannot authenticate
    # Codex tool provenance; the operator must actually launch require_escalated.


def parent(root):
    path=root/'evaluation/final_v4/preparation.json'
    if path.is_symlink():raise BudgetError('Unsafe original preparation')
    return json.loads(path.read_text())


def verify_pins(root,p):
    for n,h in p['pins'].items():
        path=root/n
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()) or sha256(path)!=h:raise BudgetError('Pinned code/protocol changed')
    for n,h in p.get('protected_data',{}).items():
        if (root/n).is_symlink() or sha256(root/n)!=h:raise BudgetError('Official data changed')


def prepare(root,settings):
    if settings.openai.enabled or settings.openai.live_approved:raise BudgetError('Offline disabled gates required')
    p=parent(root);verify_pins(root,p);rows=readonly_rows(settings.openai.ledger_path)
    if len(rows)!=33 or fingerprint(rows[:32])!=p['baseline32'] or any(r['status']=='pending' for r in rows):raise BudgetError('Exact33 baseline required')
    failed=rows[32];key=p['slots'][0]['request_key']
    outcomes=old.outcome_map(root);record=outcomes.get(key)
    if (failed['request_key']!=key or failed['status']!='failed' or failed['error_code']!='network'
        or failed['estimated_cost_usd'] is not None or failed['reserved_usd']!=.048
        or not record or record['kind']!='critical_failure' or record['code']!='network'
        or record['ledger_row']!=failed):raise BudgetError('Original transport failure differs')
    holds=sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None)
    if abs(holds-.072)>1e-12:raise BudgetError('Both unknown holds must remain retained')
    if (root/old.DIRECTORY/'AD-authorization.json').exists() or (root/old.DIRECTORY/AUTHORIZATION).exists():raise BudgetError('No active authority during preparation')
    pins=p['pins'].copy()
    for n in ('evaluation/final_v4_continuation.py','tests/test_final_v4_continuation.py','evaluation/final_v4/preparation.json'):
        pins[n]=sha256(root/n)
    evidence={str(Path(old.DIRECTORY)/('outcome-'+key+'.json')):sha256(root/old.DIRECTORY/('outcome-'+key+'.json')),
        str(Path(old.DIRECTORY)/('started-'+key+'.json')):sha256(root/old.DIRECTORY/('started-'+key+'.json')),
        str(settings.openai.ledger_path.with_suffix('.diagnostics').relative_to(root)/(key+'.json')):sha256(settings.openai.ledger_path.with_suffix('.diagnostics')/(key+'.json')),
        str(Path(old.DIRECTORY)/'AD-authorization-CLOSED.json'):sha256(root/old.DIRECTORY/'AD-authorization-CLOSED.json')}
    slots=p['slots'][1:]
    if len(slots)!=49 or [x['previous_attempts'] for x in slots]!=list(range(33,82)) or any(x['task'] not in ('A','D') or x['reservation']!=.048 for x in slots):raise BudgetError('Original remaining slots differ')
    if sum(x['task']=='A' for x in slots)!=24 or sum(x['task']=='D' for x in slots)!=25:raise BudgetError('Wrong task counts')
    if any(r['request_key']==x['request_key'] for r in rows for x in slots):raise BudgetError('Historical canonical duplicate')
    return dict(version=VERSION,status='PREPARED_NOT_AUTHORIZED',parent_binding=fingerprint(p),
        baseline33=fingerprint(rows),baseline_count=33,ledger_relative_path=p['ledger_relative_path'],
        failed33_key=key,failed33_record_binding=fingerprint(record),unknown_holds=.072,
        slots=slots,pins=pins,protected_data=p['protected_data'],evidence_hashes=evidence,
        maximum_new_requests=49,ceiling=82,maximum_reservation=2.352,
        network_execution='require_escalated',E_authorized=False)


def verify(root,prepared,base):
    p=parent(root)
    if (prepared['version']!=VERSION or prepared['parent_binding']!=fingerprint(p)
        or prepared['slots']!=p['slots'][1:] or len(prepared['slots'])!=49
        or prepared['ceiling']!=82 or prepared['maximum_reservation']!=2.352 or prepared['E_authorized'] is not False):raise BudgetError('Exact remaining49 scope differs')
    if base.ledger_path.resolve()!=(root/prepared['ledger_relative_path']).resolve():raise BudgetError('Ledger moved')
    verify_pins(root,prepared)
    for n,h in prepared['evidence_hashes'].items():
        path=root/n
        if path.is_symlink() or sha256(path)!=h:raise BudgetError('Original33 evidence changed')
    settings_for(base)


def admission_history(root,prepared,base,outcomes):
    rows=readonly_rows(base.ledger_path)
    if not 33<=len(rows)<=82 or fingerprint(rows[:33])!=prepared['baseline33'] or any(r['status']=='pending' for r in rows):raise BudgetError('Baseline33 changed, pending or outside ceiling')
    record=outcomes.get(prepared['failed33_key'])
    if not record or fingerprint(record)!=prepared['failed33_record_binding']:raise BudgetError('Failure33 must remain unchanged')
    #33 is an acknowledged immutable historical failure, never reclassified.
    # Every NEW failure is governed by the same strict ordinary/critical rules.
    for slot,row in zip(prepared['slots'],rows[33:]):
        result=outcomes.get(row['request_key'])
        if row['request_key']!=slot['request_key'] or not result or (result['task'],result['case_id'],result['track'])!=(slot['task'],slot['case_id'],slot['track']) or result.get('ledger_row')!=row:raise BudgetError('Missing/changed/out-of-order durable result')
        if result['kind'] not in ('completed','experimental_failure') or result['kind']=='experimental_failure' and result.get('code') not in ('invalid','refusal','incomplete','grounding'):raise BudgetError('New critical/unclassified failure; stop')
        if (row['status'] not in ('success','failed') or row['returned_model']!=original.MODEL
            or row['estimated_cost_usd'] is None or not 0<=row['estimated_cost_usd']<=.048+1e-12
            or row['input_tokens'] is None or not 0<=row['input_tokens']<=16000
            or row['output_tokens'] is None or not 0<=row['output_tokens']<=8000
            or row['reserved_usd']!=.048):raise BudgetError('New unknown/mismatched/overrun usage; stop')
    return rows


def authorize(root,prepared,grant,base,*,consent,network_execution,require_live=True):
    verify(root,prepared,base)
    expiry=datetime.fromisoformat(grant.expires_at)
    if (grant.status!='APPROVED' or not grant.owner_record or len(grant.owner_record.strip())<12
        or consent is not True or grant.preparation_binding!=fingerprint(prepared)
        or grant.baseline33!=prepared['baseline33'] or expiry.tzinfo is None or expiry<=datetime.now(timezone.utc)):
        raise BudgetError('Fresh exact owner approval, hold acknowledgement, consent and expiry required')
    if network_execution!=grant.network_execution:raise BudgetError('Network launch mode differs')
    if require_live:
        require_network_execution(network_execution)
        if not base.enabled or not base.live_approved:raise BudgetError('Both Live gates required')


class Ledger(UsageLedger):
    def __init__(self,root,prepared,grant,slot,base,consent,mode):
        super().__init__(base.ledger_path)
        self.root,self.prepared,self.grant,self.slot,self.base,self.consent,self.mode=root,prepared,grant,slot,base,consent,mode
    def reserve(self,key,settings,estimated_input,prompt_version,**kwargs):
        authorize(self.root,self.prepared,self.grant,self.base,consent=self.consent,network_execution=self.mode)
        rows=admission_history(self.root,self.prepared,self.base,old.outcome_map(self.root));slot=self.slot
        if (slot not in self.prepared['slots'] or slot['task'] not in ('A','D')
            or (key,estimated_input,prompt_version)!=(slot['request_key'],slot['bound'],slot['prompt_version'])
            or settings!=settings_for(self.base) or kwargs.get('diagnostic_authorization_id') is not None
            or len(rows)!=slot['previous_attempts'] or len(rows)>=82 or any(r['request_key']==key for r in rows)):
            raise BudgetError('Exact unconsumed AD slot required; no E/retry/replacement')
        import sqlite3
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kwargs)
        except sqlite3.IntegrityError:raise BudgetError('Atomic continuation slot consumed') from None
    def _connect(self):
        db=super()._connect();db.create_function('continuation_exact_key',0,lambda:self.slot['request_key'])
        db.execute(f"CREATE TEMP TRIGGER exact_continuation BEFORE INSERT ON main.requests WHEN (SELECT count(*) FROM main.requests)!={int(self.slot['previous_attempts'])} OR NEW.request_key!=continuation_exact_key() BEGIN SELECT RAISE(ABORT,'exact remaining slot'); END")
        return db


def execute_slot(root,application,prepared,grant,slot,*,consent=False,network_execution=None,factory=None):
    authorize(root,prepared,grant,application.openai,consent=consent,network_execution=network_execution)
    rows=admission_history(root,prepared,application.openai,old.outcome_map(root))
    if slot not in prepared['slots'] or slot['task'] not in ('A','D') or len(rows)!=slot['previous_attempts']:raise BudgetError('Exact remaining ordered AD slot required')
    raw=old.load_case(root,slot['case_id']);case=prepare_case(raw,slot['track']);settings=settings_for(application.openai)
    wire,bound,schema,key=original.ad_request(case.assay,settings,slot['task'])
    if (key,bound,fingerprint(case.assay),fingerprint([wire['input'],schema.model_json_schema(),8000,wire['reasoning']]))!=(slot['request_key'],slot['bound'],slot['input_sha256'],slot['wire_binding']):raise BudgetError('Original request binding changed')
    folder=old.folder(root)
    if any((folder/(prefix+key+'.json')).exists() for prefix in ('started-','outcome-')):raise BudgetError('Already claimed; no resend')
    old.write(root,'started-'+key+'.json',dict(request_key=key,task=slot['task'],mode='intercepted' if factory else 'live',claimed=True,continuation_version=VERSION))
    record=dict(request_key=key,task=slot['task'],case_id=slot['case_id'],track=slot['track'],mode='intercepted' if factory else 'live',continuation_version=VERSION)
    capture=Capture(root,key)
    import openai
    ledger=Ledger(root,prepared,grant,slot,application.openai,consent,network_execution)
    provider=OpenAIProviderV21(settings,root,consent=True,client_factory=CaptureFactory(factory or openai.OpenAI,capture),ledger=ledger,task=slot['task'])
    try:
        reply=provider.extract_semantics(case.assay)
        if factory is None:reply=replace(reply,mode='live',provider_name='OpenAI Responses API')
        record.update(response_json=reply.content,metadata=json.loads(reply.metadata_json))
        if slot['task']=='D':
            analysis=process_d(raw,slot['track'],case,reply,application)
            record.update(saved_d=pack(case,analysis),facts=facts(analysis))
        else:record['a_result']=document(historical_a(raw,reply,application,task='A',track=slot['track']))
        record['kind']='completed'
    except Exception as exc:
        code=getattr(exc,'code','pipeline')
        latest=next((r for r in readonly_rows(settings.ledger_path) if r['request_key']==key),None)
        if latest and latest['status']=='failed':code=latest['error_code']
        record.update(kind='experimental_failure' if code in ('invalid','refusal','incomplete','grounding') else 'critical_failure',code=code,exception_type=type(exc).__name__)
    if capture.record:record['capture']=capture.record
    record['ledger_row']=next((r for r in readonly_rows(settings.ledger_path) if r['request_key']==key),None)
    old.write(root,'outcome-'+key+'.json',record)
    admission_history(root,prepared,application.openai,old.outcome_map(root))
    return record


def run(root,prepared,grant,*,consent=False,network_execution=None):
    folder=old.folder(root);folder.mkdir(parents=True,exist_ok=True)
    try:
        settings=load_settings(root)
        authorize(root,prepared,grant,settings.openai,consent=consent,network_execution=network_execution,require_live=False)
        require_network_execution(network_execution) # BEFORE activation/claim/reservation/client
        lock=folder/'execution.lock'
        if lock.is_symlink():raise BudgetError('Unsafe execution lock')
        with lock.open('a') as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with activated(root):
                for slot in prepared['slots']:
                    current=load_settings(root);records=old.outcome_map(root)
                    admission_history(root,prepared,current.openai,records)
                    if slot['request_key'] in records:continue
                    execute_slot(root,current,prepared,grant,slot,consent=consent,network_execution=network_execution)
    finally:
        # Also close a refused/default-sandbox launch; never leave paid authority active.
        set_gates(root,False)
        path=folder/AUTHORIZATION
        if path.exists():
            closed=folder/'AD-continuation-authorization-CLOSED.json'
            if closed.exists():raise BudgetError('Closure archive exists; no overwrite')
            path.rename(closed)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('preflight','execute'))
    parser.add_argument('--consent',action='store_true')
    parser.add_argument('--network-execution',choices=('require_escalated',))
    args=parser.parse_args();settings=load_settings();root=settings.project_root;path=root/PREPARATION
    if args.action=='preflight':
        p=prepare(root,settings)
        if path.exists():
            if json.loads(path.read_text())!=p:raise BudgetError('Existing continuation preparation differs; no overwrite')
        else:
            with path.open('x') as f:json.dump(p,f,indent=2);f.write('\n')
        print(json.dumps({'status':'PREPARED_NOT_AUTHORIZED','remaining_AD':49,'max_reservation':2.352,'E_authorized':False}));return
    prepared=json.loads(path.read_text());grantpath=old.folder(root)/AUTHORIZATION
    if grantpath.is_symlink():raise BudgetError('Unsafe permission')
    grant=Grant.model_validate_json(grantpath.read_text())
    run(root,prepared,grant,consent=args.consent,network_execution=args.network_execution)

if __name__=='__main__':main()
