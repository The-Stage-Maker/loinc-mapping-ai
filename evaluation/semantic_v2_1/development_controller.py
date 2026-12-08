"""Supported one-slot V2 controller. No default send or approval; preparation is offline."""
import argparse
import fcntl
import json
import re
from dataclasses import dataclass,asdict,is_dataclass
from pathlib import Path
from pydantic import BaseModel
from src.config import load_settings
from src.models import AssayInput
from src.extraction import fingerprint
from src.llm.usage import BudgetError
from src.llm.openai_provider import OpenAIProviderError
from evaluation.semantic_v2_1.development_provider import DevelopmentProvider
from src.semantic_extraction_v2_1.service import decode
from src.semantic_extraction_v2_1.contracts import Known
from evaluation.dataset import sha256
from evaluation.pilot_execution import activated,set_gates
from evaluation.live.authorization import readonly_rows
from evaluation.live.session import write_outcome
from .development_guards import (COMPONENT,DIRECTORY,PREPARATION,Authorization,Slot,ScopedSettings,
    FreshLedger,preparation,validate,safe_continuation,read_outcomes,verify_checkpoint)
from .pipeline import process
from .fresh_metrics import assess,raw_proposal_diagnostic


@dataclass(frozen=True)
class Case:
    case_id: str
    input: AssayInput
    synthetic: bool = True


def jsonable(value):
    if isinstance(value,BaseModel):return value.model_dump(mode='json')
    if is_dataclass(value):return jsonable(asdict(value))
    if isinstance(value,dict):return {k:jsonable(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [jsonable(v) for v in value]
    return value


def directory(root):
    path=root/DIRECTORY
    if any(p.is_symlink() for p in (path,*path.parents)):raise BudgetError('Unsafe runtime path')
    return path


def write_record(root,name,value):
    if not re.fullmatch('[A-Z_a-z0-9.-]+',name):raise BudgetError('Invalid record name')
    path=directory(root)/name;path.parent.mkdir(parents=True,exist_ok=True)
    text=json.dumps(jsonable(value),allow_nan=False,ensure_ascii=True,indent=2)
    if len(text.encode())>4*1024*1024:raise BudgetError('Bounded outcome too large; no truncation')
    with path.open('x') as f:f.write(text+'\n')


def settings_for(base):
    return ScopedSettings(**{**base.model_dump(),'max_requests':29,'max_input_tokens':16000,
        'max_output_tokens':8000,'review_max_input_tokens':45000,'review_max_output_tokens':8000,'budget_usd':5})


def install_authorization(root,grant):
    """Future explicit owner action only; not invoked in offline preparation."""
    s=load_settings(root)
    if s.openai.enabled or s.openai.live_approved:raise BudgetError('Start with disabled gates')
    validate(root,grant,settings_for(s.openai),consent=True,require_live=False)
    if len(readonly_rows(s.openai.ledger_path))!=25:raise BudgetError('Baseline attempts differ; no replacement ledger')
    write_record(root,'AUTHORIZATION.json',grant.model_dump(mode='json'))


def load_grant(root):
    path=directory(root)/'AUTHORIZATION.json'
    if not path.is_file() or path.is_symlink():raise BudgetError('No active V2 fresh authorization')
    return Authorization.model_validate_json(path.read_text())


class Permit:
    def __init__(self,root,grant,slot,*,consent):
        self.root=root;self.grant=grant;self.slot=slot;self.consent=consent

    def authorize(self,assay,settings,*,component,task,case_id,key,bound):
        validate(self.root,self.grant,settings,consent=self.consent)
        s=self.slot
        if (component!=COMPONENT or s not in self.grant.slots or
            (task,case_id,assay.mapping_type,fingerprint(assay),key,bound)!=(s.task,s.case_id,s.track,s.input_sha256,s.request_key,s.bound)):
            raise BudgetError('Task/case/track/component/input/fingerprint/bound outside exact scope')
        rows=readonly_rows(settings.ledger_path)
        if len(rows)!=s.previous_attempts:raise BudgetError('Exact task order required')
        safe_continuation(rows,read_outcomes(self.root,rows))
        if s.previous_attempts>=27:verify_checkpoint(self.root,rows)


def case_for(root,prepared,slot):
    items=json.loads((root/prepared['input_file']).read_text())
    item=next((c for c in items if c['case_id']==slot.case_id),None)
    if item is None:raise BudgetError('Case absent')
    case=Case(item['case_id'],AssayInput.model_validate(item['input']))
    if fingerprint(case.input)!=slot.input_sha256 or case.input.mapping_type!=slot.track:
        raise BudgetError('Raw source changed')
    return case


def close(root,status,index):
    if not (directory(root)/'CLOSED.json').exists():
        schedule=[]
        try:
            prepared=json.loads((root/PREPARATION).read_text())
            rows=readonly_rows(root/prepared['ledger_relative_path'])
            attempted={r['request_key'] for r in rows[25:]}
            schedule=[{k:s[k] for k in ('task','case_id','track','request_key')} |
                {'execution':'attempted' if s['request_key'] in attempted else 'not_attempted_after_stop'}
                for s in prepared['slots']]
        except Exception:
            schedule=[{'execution':'unobserved; inspect persistent accounting, never infer zero'}]
        write_record(root,'CLOSED.json',{'status':status,'last_slot':index,
            'additional_authorized_calls':0,'schedule':schedule})


def safety_check(result,parsed):
    if result.get('assigned_code') is not None or result.get('requires_human_review') is not True:
        raise BudgetError('Mapping-approval safety invariant violated')
    comparison=result['comparison'];meanings=parsed.profiles[0].by_axis()
    blocked=set(result['audit']['blocked_axes'])
    for axis in ('component','property','time_aspect','system','scale','method'):
        positive=getattr(comparison,axis)
        if positive.value is not None:
            source=meanings[axis]
            if axis in blocked or not isinstance(source,Known) or positive.value!=source.value or positive.provenance!=source.provenance:
                raise BudgetError('Unsupported/unresolved value entered verified comparison')
    if comparison.method_distinguishing!='unknown':
        source=meanings['method_applicability']
        if ('method_applicability' in blocked or not isinstance(source,Known)
                or source.provenance!='explicit' or comparison.method_distinguishing!=source.value):
            raise BudgetError('Unsupported applicability entered comparison')


def execute(root,index,*,component,consent=False,client_factory=None,mode='live'):
    # No permission/key/client/ledger writes from construction or missing approval.
    if component!=COMPONENT or type(index) is not int or not 0<=index<4:
        raise BudgetError('Only explicit V2 four-slot scope')
    if mode not in ('live','toy') or client_factory is not None and mode!='toy':
        raise BudgetError('Injected transport must be labeled toy')
    grant=load_grant(root);base=load_settings(root);settings=settings_for(base.openai)
    prepared=validate(root,grant,settings,consent=consent,require_live=False)
    if base.openai.enabled or base.openai.live_approved:raise BudgetError('Start with both live gates disabled')
    directory(root).mkdir(parents=True,exist_ok=True)
    with (directory(root)/'execution.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        slot=grant.slots[index];rows=readonly_rows(settings.ledger_path)
        if len(rows)!=slot.previous_attempts:raise BudgetError('Exact sequential request count required')
        safe_continuation(rows,read_outcomes(root,rows))
        if index>=2:verify_checkpoint(root,rows)
        case=case_for(root,prepared,slot)
        out=directory(root)/'evaluation_live_outcomes'
        started=out/(slot.request_key+'.started.json');target=out/(slot.request_key+'.json')
        if started.exists() or target.exists():raise BudgetError('Already claimed; no retry')
        record=None;provider=None
        try:
            with activated(root) as active:
                settings=settings_for(active.openai)
                permit=Permit(root,grant,slot,consent=consent)
                ledger=FreshLedger(settings.ledger_path,root,grant,slot,consent=consent)
                write_outcome(started,{'status':'CLAIMED','component':component,'task':slot.task,
                    'case_id':slot.case_id,'request_key':slot.request_key,'mode':mode},root=root)
                provider=DevelopmentProvider(settings,root,component=component,task=slot.task,case_id=slot.case_id,
                    permit=permit,ledger=ledger,client_factory=client_factory,mode=mode)
                try:
                    reply=provider.extract_semantics(case.input)
                    parsed=decode(json.loads(reply.content),case.input,task=slot.task[0])
                    result=process(case,reply,base,task=slot.task[0],track=slot.track)
                    safety_check(result,parsed)
                    # References enter only this post-generation measurement stage.
                    refs=json.loads((root/prepared['reference_file']).read_text())
                    annotation=next(a for a in refs['annotations'] if a['case_id']==slot.case_id)
                    metrics=assess(annotation,parsed,result,domain_accepted=True,assay=case.input,condition=slot.task)
                    record={'status':'completed','kind':'completed','component':component,
                        'request_key':slot.request_key,'case_id':slot.case_id,'task':slot.task,'track':slot.track,
                        'mode':mode,'result':jsonable(result),'metadata':json.loads(reply.metadata_json),'metrics':metrics}
                except BaseException as exc:
                    current=readonly_rows(settings.ledger_path)
                    row=next((r for r in current if r['request_key']==slot.request_key),None)
                    capture=provider.capture.record if provider and provider.capture else None
                    ordinary=isinstance(exc,OpenAIProviderError) and exc.code in ('invalid','refusal','incomplete')
                    known=row is not None and row['status']!='pending' and row['estimated_cost_usd'] is not None
                    model_ok=row is not None and row['returned_model']==settings.model
                    critical_credential=provider and provider.capture and provider.capture.forbidden
                    kind='experimental_failure' if ordinary and known and model_ok and not critical_credential else 'critical'
                    refs=json.loads((root/prepared['reference_file']).read_text())
                    annotation=next(a for a in refs['annotations'] if a['case_id']==slot.case_id)
                    record={'status':'failed','kind':kind,'component':component,'task':slot.task,'case_id':slot.case_id,
                        'track':slot.track,'request_key':slot.request_key,'mode':mode,
                        'attempted':row is not None,'code':getattr(exc,'code','critical_operation'),
                        'exception_type':type(exc).__name__,'diagnostics':getattr(exc,'diagnostics',None),
                        'raw_audit_state':(capture or {}).get('audit_state','unobserved'),
                        'rejected_raw_proposals':raw_proposal_diagnostic(capture) if slot.task=='A-v2.1' else None,
                        'metrics':assess(annotation,None,None,domain_accepted=False,assay=case.input,condition=slot.task)}
                    write_outcome(target,record,root=root)
                    if kind=='critical':raise
                else:write_outcome(target,record,root=root)
        except BaseException:
            close(root,'CLOSED_CRITICAL_STOP',index);raise
        current=readonly_rows(settings.ledger_path)
        try:safe_continuation(current,read_outcomes(root,current))
        except BaseException:
            close(root,'CLOSED_ACCOUNTING_STOP',index);raise
        if index==3:close(root,'CLOSED_FOUR_REQUESTS_FINISHED',index)
        return record


def checkpoint(root,*,consent=False):
    """Explicit operational inspection, never model-quality or clinical approval."""
    grant=load_grant(root);s=load_settings(root)
    prepared=validate(root,grant,settings_for(s.openai),consent=consent,require_live=False)
    if s.openai.enabled or s.openai.live_approved:raise BudgetError('Checkpoint requires disabled gates')
    rows=readonly_rows(s.openai.ledger_path)
    if len(rows)!=27:raise BudgetError('Checkpoint is exactly after first pair')
    records=read_outcomes(root,rows);safe_continuation(rows,records)
    paths={}
    for slot in grant.slots[:2]:
        r=records.get(slot.request_key)
        if not r or r.get('component')!=COMPONENT:raise BudgetError('Pair outcome unavailable')
        if r['status']=='completed':
            # Revalidate the saved accepted projection; never reconstruct missing
            # raw output or substitute reference answers.
            from src.semantic_extraction_v2_1.contracts import Response
            from src.scoring_models import ComparisonProfile
            result=r['result']
            parsed=Response.model_validate_json(result['snapshot']['response_json'])
            checked={**result,'comparison':ComparisonProfile.model_validate(result['comparison'])}
            safety_check(checked,parsed)
        path=directory(root)/'evaluation_live_outcomes'/(slot.request_key+'.json')
        paths[str(path.relative_to(root))]=sha256(path)
    write_record(root,'FIRST_PAIR_CHECKPOINT.json',{'status':'OPERATIONAL_PASS_NOT_QUALITY_APPROVAL',
        'first27_sha256':fingerprint(rows),'outcome_hashes':paths,'model_errors_retained':True,
        'reviewer':'Explicit deterministic operational check; not owner or clinical approval'})
    return 'OPERATIONAL_PASS_NOT_QUALITY_APPROVAL'


def shutdown(root):
    """Offline recovery for interruption; never deletes pending usage or claims."""
    set_gates(root,False)
    effective=load_settings(root)
    if effective.openai.enabled or effective.openai.live_approved:
        raise BudgetError('Effective environment overrides leave gates enabled')
    if (directory(root)/'AUTHORIZATION.json').exists():
        close(root,'CLOSED_EXPLICIT_SHUTDOWN',None)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--activate',type=Path,help='Future separately approved exact authorization JSON only')
    p.add_argument('--execute',action='store_true');p.add_argument('--slot',type=int)
    p.add_argument('--component');p.add_argument('--checkpoint',action='store_true')
    p.add_argument('--shutdown',action='store_true')
    p.add_argument('--consent-synthetic-transfer',action='store_true');args=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    try:
        if args.shutdown:
            shutdown(root);print('Disabled gates; existing scope closed; accounting preserved')
        elif args.activate:
            install_authorization(root,Authorization.model_validate_json(args.activate.read_text()))
            print('Installed separate owner-approved scope; live gates remain disabled')
        elif args.checkpoint:
            print(checkpoint(root,consent=args.consent_synthetic_transfer))
        elif args.execute:
            record=execute(root,args.slot,component=args.component,consent=args.consent_synthetic_transfer)
            print(json.dumps({k:record[k] for k in ('status','kind','task','case_id')}))
        else:print('No execution: exact future authorization, explicit V2 selection, slot and transfer consent required')
    except BaseException as e:
        print(json.dumps({'status':'BLOCKED_OR_STOPPED','exception_type':type(e).__name__,
                          'details':'Inspect protected records; no automatic retry'}))
        raise SystemExit(1) from None


if __name__=='__main__':main()
