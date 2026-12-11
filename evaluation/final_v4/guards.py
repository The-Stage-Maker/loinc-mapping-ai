"""Exact stage authority and atomic cumulative ceiling on the existing ledger."""
import json,sqlite3
from datetime import datetime,timezone
from pathlib import Path
from typing import Literal
from pydantic import Field
from evaluation.contracts import Contract
from evaluation.dataset import sha256
from evaluation.live.authorization import readonly_rows
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from .plan import resources,MODEL,VERSION

class Grant(Contract):
    version:Literal['final-v4-evaluation-v1']=VERSION
    status:Literal['PROPOSED_NOT_APPROVED','APPROVED']='PROPOSED_NOT_APPROVED'
    stage:Literal['AD','E']
    plan_binding:str=Field(pattern='^[a-f0-9]{64}$')
    stage_binding:str=Field(pattern='^[a-f0-9]{64}$')
    baseline32:str=Field(pattern='^[a-f0-9]{64}$')
    owner_record:str|None=None
    expires_at:str
    max_new_requests:Literal[55]=55
    cumulative_ceiling:Literal[87]=87
    max_reservation:Literal[2.74875]=2.74875


def validate(root,plan,stage,grant,base,*,consent,require_live=True):
    if grant.status!='APPROVED' or not grant.owner_record or len(grant.owner_record.strip())<12 or consent is not True:
        raise BudgetError('Separate exact stage approval and deliberate transfer consent required')
    expiry=datetime.fromisoformat(grant.expires_at)
    if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc):raise BudgetError('Expired authority')
    if grant.plan_binding!=fingerprint(plan) or grant.stage_binding!=fingerprint(stage) or grant.baseline32!=plan['baseline32']:
        raise BudgetError('Plan/stage/history binding differs')
    if grant.stage!=stage['stage']:raise BudgetError('Wrong stage')
    if plan['version']!=VERSION or plan['baseline_count']!=32 or plan['ceiling']!=87 or plan['maximum_new_requests']!=55 or plan['reservation_total']!=2.74875:
        raise BudgetError('Wrong final evaluation scope')
    if base.ledger_path.resolve()!=(root/plan['ledger_relative_path']).resolve():raise BudgetError('Ledger moved')
    for n,h in plan['pins'].items():
        p=root/n
        if p.is_symlink() or not p.resolve().is_relative_to(root.resolve()) or sha256(p)!=h:raise BudgetError('Pinned implementation changed')
    for n,h in plan.get('protected_data',{}).items():
        p=root/n
        if p.is_symlink() or sha256(p)!=h:raise BudgetError('Official database/source changed')
    if require_live and not (base.enabled and base.live_approved):raise BudgetError('Both gates required')
    resources(base,'E' if grant.stage=='E' else 'D')
    if grant.stage=='AD':
        if stage!=dict(stage='AD',slots=plan['slots']):raise BudgetError('AD schedule changed')
    elif stage.get('base_plan_binding')!=fingerprint(plan) or len(stage['slots'])>5:
        raise BudgetError('E must bind the same prepared plan, at most five contexts')
    if any(s['task'] not in (('A','D') if grant.stage=='AD' else ('E',)) for s in stage['slots']):raise BudgetError('Task outside stage')
    if any(s['reservation']!=(.06975 if s['task']=='E' else .048) for s in stage['slots']):raise BudgetError('Reservation scope changed')


def continuation(rows,plan,outcomes):
    if len(rows)<32 or len(rows)>87 or fingerprint(rows[:32])!=plan['baseline32'] or any(r['status']=='pending' for r in rows):
        raise BudgetError('Baseline changed, pending reservation, or ceiling exceeded')
    for index,row in enumerate(rows[32:]):
        if index<len(plan['slots']) and row['request_key']!=plan['slots'][index]['request_key']:
            raise BudgetError('Recorded AD request is outside exact ordered schedule')
        record=outcomes.get(row['request_key'])
        if not record or record['request_key']!=row['request_key'] or record['kind'] not in ('completed','experimental_failure'):
            raise BudgetError('Missing durable outcome or critical failure')
        if record['kind']=='experimental_failure' and record.get('code') not in ('invalid','refusal','incomplete','grounding'):
            raise BudgetError('Unclassified failure')
        bound=45000 if record['task']=='E' else 16000
        if row['returned_model']!=MODEL or row['estimated_cost_usd'] is None or row['input_tokens'] is None or row['output_tokens'] is None or not 0<=row['input_tokens']<=bound or not 0<=row['output_tokens']<=8000 or not 0<=row['estimated_cost_usd']<=row['reserved_usd']+1e-12:
            raise BudgetError('Unknown/mismatched/overrun accounting; no continuation')
        if row['status'] not in ('success','failed'):raise BudgetError('Invalid settlement')


class Ledger(UsageLedger):
    def __init__(self,root,plan,stage,grant,slot,base,consent,outcomes):
        super().__init__(base.ledger_path)
        self.root,self.plan,self.stage,self.grant,self.slot,self.base,self.consent,self.outcomes=root,plan,stage,grant,slot,base,consent,outcomes
    def reserve(self,key,settings,estimated_input,prompt_version,**kw):
        validate(self.root,self.plan,self.stage,self.grant,self.base,consent=self.consent)
        slot=self.slot
        if slot not in self.stage['slots'] or (key,estimated_input,prompt_version)!=(slot['request_key'],slot['bound'],slot['prompt_version']):raise BudgetError('Exact request binding required')
        if settings!=resources(self.base,slot['task']) or kw.get('diagnostic_authorization_id') is not None:raise BudgetError('Exact resource scope/no repeats required')
        rows=readonly_rows(self.path);continuation(rows,self.plan,self.outcomes)
        if len(rows)!=slot['previous_attempts'] or any(r['request_key']==key for r in rows):raise BudgetError('Wrong order or duplicate')
        if len(rows)>=82 and slot['task']!='E' or slot['task']=='E' and len(rows)<82:raise BudgetError('Wrong conditional stage')
        if slot['previous_attempts']>=87:raise BudgetError('Ceiling consumed')
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kw)
        except sqlite3.IntegrityError:raise BudgetError('Atomic slot consumed') from None
    def _connect(self):
        db=super()._connect();db.create_function('final_exact_key',0,lambda:self.slot['request_key'])
        db.execute(f"CREATE TEMP TRIGGER final_exact_slot BEFORE INSERT ON main.requests WHEN (SELECT count(*) FROM main.requests)!={int(self.slot['previous_attempts'])} OR NEW.request_key!=final_exact_key() BEGIN SELECT RAISE(ABORT,'final exact slot'); END")
        return db
