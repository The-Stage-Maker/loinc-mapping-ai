"""Inactive proposal; exact task/case/fingerprint scope on the shared ledger."""
import sqlite3
import json
from pathlib import Path
from typing import Literal
from pydantic import Field
from evaluation.contracts import Contract
from src.extraction import fingerprint
from src.llm.openai_settings import OpenAISettings
from src.llm.usage import UsageLedger,BudgetError
from evaluation.live.baseline import MODEL

class Slot(Contract):
    task: Literal['A','D']
    case_id: str
    track: Literal['result']
    input_sha256: str
    request_key: str
    expected_previous_attempts: int = Field(ge=15,le=18)

class Authorization(Contract):
    status: Literal['PROPOSED_NOT_APPROVED','APPROVED'] = 'PROPOSED_NOT_APPROVED'
    owner_approval_record: str | None = None
    selection_sha256: str
    preparation_sha256: str
    baseline_history_sha256: str
    baseline_attempts: Literal[15] = 15
    cumulative_ceiling: Literal[19] = 19
    per_request_reservation_usd: Literal[0.024] = .024
    four_attempt_reservations_usd: Literal[0.096] = .096
    model: Literal['gpt-5.4-mini-2026-03-17'] = MODEL
    max_input_tokens: Literal[8000] = 8000
    max_output_tokens: Literal[4000] = 4000
    budget_usd: Literal[0.25] = .25
    slots: list[Slot]

class _ApprovedScopedSettings(OpenAISettings):
    # Not configuration loading. Used only after FUTURE approved slot + real gates.
    max_requests: Literal[19] = 19

def readonly_rows(path: Path):
    if not path.is_file():return []
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        return [dict(r) for r in db.execute('select * from requests order by attempted_at,request_key')]

def history_digest(rows):
    return fingerprint([{k:r.get(k) for k in ('request_key','status','requested_model','returned_model','reserved_usd','estimated_cost_usd')} for r in rows[:15]])

def validate_grant(grant: Authorization,settings: OpenAISettings,*,consent: bool):
    if grant.status!='APPROVED' or not grant.owner_approval_record or not consent:
        raise BudgetError('Approved owner task/case/attempt grant and transfer consent required')
    if not settings.enabled or not settings.live_approved:raise BudgetError('Both live gates remain mandatory')
    if (settings.model!=MODEL or settings.max_input_tokens!=8000 or settings.max_output_tokens!=4000
        or settings.budget_usd!=.25 or settings.input_usd_per_million!=.75 or settings.output_usd_per_million!=4.5):
        raise BudgetError('Fixed approved model/token/cost settings mismatch')
    slots=grant.slots
    if len(slots)!=4 or len({x.request_key for x in slots})!=4 or [x.expected_previous_attempts for x in slots]!=list(range(15,19)):
        raise BudgetError('Require exactly four unique ordered one-attempt slots')
    pairs={x.case_id for x in slots}
    if len(pairs)!=2 or any({x.task for x in slots if x.case_id==case}!={'A','D'} for case in pairs):
        raise BudgetError('Require two exact A/D case pairs')
    return _ApprovedScopedSettings.model_validate({**settings.model_dump(),'max_requests':19})

class ScopedLedger(UsageLedger):
    def __init__(self,path,grant,slot):
        super().__init__(path);self.grant=grant;self.slot=slot
    def reserve(self,key,settings,estimated_input,prompt_version,**kwargs):
        if key!=self.slot.request_key or self.slot not in self.grant.slots:
            raise BudgetError('Fingerprint outside exact authorized task/case slot')
        if kwargs.get('diagnostic_authorization_id') is not None:raise BudgetError('No diagnostic repeats')
        if estimated_input>8000:raise BudgetError('Input bound exceeds scope; no truncation')
        rows=readonly_rows(self.path)
        if history_digest(rows)!=self.grant.baseline_history_sha256 or len(rows)!=self.slot.expected_previous_attempts:
            raise BudgetError('Persistent history/order changed or slot already attempted')
        if any(r['status']!='success' or r['returned_model']!=self.grant.model for r in rows[15:]):
            raise BudgetError('Prior paired attempt failed/model mismatch; stop')
        for prior in rows[15:]:
            outcome=self.path.parent/'evaluation_live_outcomes'/(prior['request_key']+'.json')
            if not outcome.is_file():
                raise BudgetError('Prior evaluation pipeline outcome absent; stop')
            recorded=json.loads(outcome.read_text())
            if recorded.get('status')!='completed' or recorded.get('request_key')!=prior['request_key']:
                raise BudgetError('Prior evaluation pipeline failed; stop')
        if settings.max_requests!=19 or settings.max_input_tokens!=8000 or settings.max_output_tokens!=4000:
            raise BudgetError('Scoped ceiling/token limits differ')
        return super().reserve(key,settings,estimated_input,prompt_version,**kwargs)
