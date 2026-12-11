"""Explicit staged batch; no implicit activation, retries, or reference access in D/E."""
import argparse,json,fcntl
from dataclasses import replace
from pathlib import Path
from datetime import datetime,timezone
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.usage import BudgetError
from src.llm.openai_provider import OpenAIProviderError
from src.claim_catalog import run_catalog_review
from evaluation.live.authorization import readonly_rows
from evaluation.pilot_execution import activated
from evaluation.contracts import RawCase
from evaluation.semantic_v2_1.pipeline import process as historical_a
from .plan import prepare,prepare_e,resources,ad_request,e_request
from .guards import Grant,Ledger,validate,continuation
from .pipeline import prepare_case,process_d,pack,verify_saved,facts,attach_review,document
from .providers import extraction,ReviewProvider

DIRECTORY='runtime/evaluation_final_v4'


def folder(root):
    p=root/DIRECTORY
    if any(q.is_symlink() for q in (p,*p.parents)):raise BudgetError('Symlink output refused')
    return p


def write(root,name,value):
    import re
    if not re.fullmatch('[A-Za-z0-9_.-]+',name):raise ValueError('Unsafe output name')
    p=folder(root);p.mkdir(parents=True,exist_ok=True)
    text=json.dumps(document(value),ensure_ascii=True,allow_nan=False)
    if len(text.encode())>4*1024*1024:raise BudgetError('Bounded output exceeded; no truncation')
    with (p/name).open('x') as f:f.write(text+'\n')


def read_records(root):
    records=[]
    for p in sorted(folder(root).glob('outcome-*.json')):
        if p.is_symlink() or p.stat().st_size>4*1024*1024:raise BudgetError('Unsafe outcome')
        r=json.loads(p.read_text())
        if p.name!='outcome-'+r['request_key']+'.json':raise BudgetError('Outcome identity differs')
        records.append(r)
    return records


def outcome_map(root):return {r['request_key']:r for r in read_records(root)}


def load_case(root,cid):
    # Raw dataset only. Never open annotations in generation/comparison path.
    freeze=root/'evaluation/freezes'
    p=next(freeze.glob('*/cases.json'))
    raw=json.loads(p.read_text())
    return RawCase.model_validate(next(c for c in raw['cases'] if c['case_id']==cid))


def execute_slot(root,application,plan,stage,grant,slot,*,consent=False,factory=None):
    validate(root,plan,stage,grant,application.openai,consent=consent)
    rows=readonly_rows(application.openai.ledger_path);records=outcome_map(root)
    continuation(rows,plan,records)
    if len(rows)!=slot['previous_attempts']:raise BudgetError('Wrong slot order')
    case=None;analysis=None
    if slot['task'] in ('A','D'):
        raw=load_case(root,slot['case_id']);case=prepare_case(raw,slot['track'])
        wire,bound,schema,key=ad_request(case.assay,resources(application.openai,slot['task']),slot['task'])
        actual=(key,bound,fingerprint(case.assay),fingerprint([wire['input'],schema.model_json_schema(),8000,wire['reasoning']]))
        if actual!=(slot['request_key'],slot['bound'],slot['input_sha256'],slot['wire_binding']):raise BudgetError('Frozen request changed')
    else:
        if stage!=prepare_e(plan,list(records.values()),application):raise BudgetError('E opportunities/contexts differ from current exact D set')
        parent=records.get(slot['parent_key'])
        if not parent or parent['kind']!='completed' or fingerprint(parent)!=slot['parent_record_binding'] or parent['task']!='D' or (parent['case_id'],parent['track'])!=(slot['case_id'],slot['track']):raise BudgetError('E parent differs')
        row=next((r for r in rows if r['request_key']==slot['parent_key']),None)
        if not row or row['status']!='success' or row['estimated_cost_usd'] is None or row['prompt_version']!='semantic-extraction-prompt-v2.1-D' or parent.get('ledger_row')!=row:raise BudgetError('E requires settled successful D')
        case,analysis=verify_saved(parent['saved_d'],application);ctx=analysis.reviews[0].context
        if not ctx or ctx.binding!=slot['context_binding']:raise BudgetError('Stale E context')
        wire,bound,model,key=e_request(ctx.catalog,resources(application.openai,'E'))
        from src.final_live.providers import catalog_payload_scoped
        strict=catalog_payload_scoped(ctx.catalog,resources(application.openai,'E'))[3]
        if (key,bound,fingerprint([wire['input'],strict,8000,wire['reasoning']]))!=(slot['request_key'],slot['bound'],slot['wire_binding']):raise BudgetError('E request differs')
    name=slot['request_key'];target=folder(root)/('outcome-'+name+'.json')
    if target.exists() or (folder(root)/('started-'+name+'.json')).exists():raise BudgetError('Already claimed; no retry')
    write(root,'started-'+name+'.json',dict(request_key=name,task=slot['task'],mode='intercepted' if factory else 'live',claimed=True))
    ledger=Ledger(root,plan,stage,grant,slot,application.openai,consent,records)
    record=dict(request_key=name,task=slot['task'],case_id=slot['case_id'],track=slot['track'],mode='intercepted' if factory else 'live')
    capture=None
    if analysis is not None:record['facts']=facts(analysis)
    try:
        if slot['task'] in ('A','D'):
            provider,capture=extraction(root,slot,case,application.openai,ledger,factory=factory)
            reply=provider.extract_semantics(case.assay)
            if factory is None:reply=replace(reply,mode='live',provider_name='OpenAI Responses API')
            record['metadata']=json.loads(reply.metadata_json);record['response_json']=reply.content
            if slot['task']=='D':
                a=process_d(raw,slot['track'],case,reply,application)
                record.update(saved_d=pack(case,a),facts=facts(a))
            else:
                # A's existing post-generation audit is intentionally historical, not v4.
                result=historical_a(raw,reply,application,task='A',track=slot['track'])
                record['a_result']=document(result)
            record['kind']='completed'
        else:
            provider=ReviewProvider(root,slot,application.openai,ledger,factory=factory);capture=provider.capture
            result=run_catalog_review(analysis.reviews[0].context.catalog,provider,allow_live=True)
            if factory:result=replace(result,mode='toy',provider_name='INTERCEPTED review, not Live')
            updated=attach_review(analysis,result)
            record.update(kind='completed',review=document(result),facts=facts(updated),
                d_facts_binding=fingerprint(facts(analysis)),saved_d_binding=fingerprint(parent['saved_d']),
                metadata=json.loads(result.metadata_json))
    except Exception as exc:
        code=getattr(exc,'code','pipeline')
        # Catalog wrapper may hide transport category; actual ledger remains authoritative.
        latest=next((r for r in readonly_rows(application.openai.ledger_path) if r['request_key']==name),None)
        if latest and latest['status']=='failed':code=latest['error_code']
        record.update(kind='experimental_failure' if code in ('invalid','refusal','incomplete','grounding') else 'critical_failure',code=code,exception_type=type(exc).__name__)
    if capture and capture.record:record['capture']=capture.record
    record['ledger_row']=next((r for r in readonly_rows(application.openai.ledger_path) if r['request_key']==name),None)
    write(root,'outcome-'+name+'.json',record)
    continuation(readonly_rows(application.openai.ledger_path),plan,outcome_map(root))
    return record


def run(root,stage,grant,*,consent=False):
    """One deliberate batch action; each request still passes atomic exact-slot guards."""
    application=load_settings(root);plan=json.loads((root/'evaluation/final_v4/preparation.json').read_text())
    validate(root,plan,stage,grant,application.openai,consent=consent,require_live=False)
    lock=folder(root);lock.mkdir(parents=True,exist_ok=True)
    if (lock/'execution.lock').is_symlink():raise BudgetError('Unsafe lock')
    with (lock/'execution.lock').open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            with activated(root) as current:
                for slot in stage['slots']:
                    current=load_settings(root) # honor gate/config changes before each new request
                    records=outcome_map(root)
                    if slot['request_key'] in records:
                        continuation(readonly_rows(current.openai.ledger_path),plan,records);continue
                    execute_slot(root,current,plan,stage,grant,slot,consent=consent)
        finally:
            # Never reset ledger/holds; archive authority even after interruption.
            permission=folder(root)/(grant.stage+'-authorization.json')
            if permission.exists():permission.rename(permission.with_name(grant.stage+'-authorization-CLOSED.json'))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['preflight','prepare-e','execute-ad','execute-e','metrics','matched-bc'])
    p.add_argument('--consent',action='store_true',help='Actual deliberate synthetic evidence-transfer consent; never supplied by automation on behalf of owner')
    args=p.parse_args();s=load_settings();root=s.project_root
    path=root/'evaluation/final_v4/preparation.json'
    if args.action=='preflight':
        value=prepare(root,s)
        if path.exists():
            if json.loads(path.read_text())!=value:raise BudgetError('Existing preparation differs; never overwrite')
        else:path.write_text(json.dumps(value,indent=2)+'\n')
        print(json.dumps({'status':'PREPARED_NOT_AUTHORIZED','slots':len(value['slots']),'gates_disabled':True}));return
    plan=json.loads(path.read_text())
    if args.action=='prepare-e':
        if s.openai.enabled or s.openai.live_approved:raise BudgetError('Offline only')
        rows=readonly_rows(s.openai.ledger_path);continuation(rows,plan,outcome_map(root))
        if len(rows)!=82:raise BudgetError('All50 AD observations required before E preparation')
        value=prepare_e(plan,read_records(root),s);write(root,'E-plan.json',value)
        print(json.dumps({'conditional_slots':len(value['slots']),'skips':value['skips']}));return
    if args.action in ('metrics','matched-bc'):
        if s.openai.enabled or s.openai.live_approved:raise BudgetError('Offline metrics require disabled gates')
        from .metrics import export_metrics,matched_bc
        if args.action=='metrics':export_metrics(root,s,plan,read_records(root))
        else:matched_bc(root,s,plan)
        return
    stage=dict(stage='AD',slots=plan['slots']) if args.action=='execute-ad' else json.loads((folder(root)/'E-plan.json').read_text())
    grant_path=folder(root)/(stage['stage']+'-authorization.json')
    if grant_path.is_symlink():raise BudgetError('Unsafe grant')
    grant=Grant.model_validate_json(grant_path.read_text())
    run(root,stage,grant,consent=args.consent)

if __name__=='__main__':main()
