"""Six-slot prospective FV2 scope, shared durable ledger; inactive by default."""
import json
import sqlite3
from pathlib import Path
from typing import Literal
from pydantic import Field,model_validator
from evaluation.contracts import Contract
from evaluation.dataset import sha256
from src.extraction import fingerprint
from src.config import load_settings
from src.llm.usage import UsageLedger,BudgetError
from evaluation.live.authorization import readonly_rows
from evaluation.quality.design import ProposedSettings

COMPONENT='semantic-extraction-v2.0'
PREPARATION='evaluation/semantic_v2/live_preparation_v1.json'
DIRECTORY='runtime/semantic_extraction_v2_fresh'


class ScopedSettings(ProposedSettings):
    max_requests: Literal[25] = 25


class Slot(Contract):
    task: Literal['A-v2','D-v2']
    case_id: str = Field(pattern=r'^(?:FV2-0[123]|TOY-[A-Za-z0-9_-]+)$')
    track: Literal['result']
    input_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    request_key: str = Field(pattern=r'^[0-9a-f]{64}$')
    bound: int = Field(gt=0,le=16000)
    previous_attempts: int = Field(ge=19,le=24)


class Authorization(Contract):
    status: Literal['PROPOSED_NOT_APPROVED','APPROVED'] = 'PROPOSED_NOT_APPROVED'
    owner_record: str | None = None
    component: Literal['semantic-extraction-v2.0'] = COMPONENT
    preparation_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    base_attempts: Literal[19] = 19
    ceiling: Literal[25] = 25
    per_attempt_reservation_usd: Literal[0.048] = .048
    combined_reservation_usd: Literal[0.288] = .288
    slots: list[Slot]

    @model_validator(mode='after')
    def six(self):
        if len(self.slots)!=6 or [s.previous_attempts for s in self.slots]!=list(range(19,25)):
            raise ValueError('Exactly six ordered one-attempt slots required')
        if [s.task for s in self.slots]!=['A-v2','D-v2']*3 or len({s.request_key for s in self.slots})!=6:
            raise ValueError('Three unique paired A-v2/D-v2 requests required')
        pairs=[self.slots[i:i+2] for i in (0,2,4)]
        if len({p[0].case_id for p in pairs})!=3 or any(p[0].case_id!=p[1].case_id or p[0].input_sha256!=p[1].input_sha256 for p in pairs):
            raise ValueError('Exact three case pairs required')
        return self


def preparation(root):
    path=root/PREPARATION
    value=json.loads(path.read_text())
    if value['component']!=COMPONENT:raise BudgetError('Wrong component')
    for relative,h in value['pins'].items():
        raw_file=root/relative
        file=raw_file.resolve()
        if not file.is_relative_to(root.resolve()) or raw_file.is_symlink() or sha256(file)!=h:
            raise BudgetError('Prepared code/prompt/schema/input/reference integrity changed')
    settings=load_settings(root)
    if sha256(settings.db_path)!=value['data_pins']['database']:
        raise BudgetError('Terminology database integrity changed')
    for name,h in value['data_pins']['sources'].items():
        if Path(name).name!=name or sha256(settings.source_dir/name)!=h:
            raise BudgetError('Official source integrity changed')
    return value


def validate(root,grant,settings,*,consent,require_live=True):
    if grant.status!='APPROVED' or not (grant.owner_record or '').strip() or not consent:
        raise BudgetError('Separate exact six-request owner approval and transfer consent required')
    if (root/DIRECTORY/'CLOSED.json').exists():raise BudgetError('Authorization closed')
    if sha256(root/PREPARATION)!=grant.preparation_sha256:
        raise BudgetError('Preparation binding changed')
    value=preparation(root)
    if [s.model_dump(mode='json') for s in grant.slots]!=value['slots']:
        raise BudgetError('Task/case/track/fingerprint scope changed')
    expected=value['settings']
    for name in ('model','max_requests','max_input_tokens','max_output_tokens','budget_usd',
                 'input_usd_per_million','output_usd_per_million','timeout_seconds'):
        if getattr(settings,name)!=expected[name]:raise BudgetError('Prepared model/resource configuration changed')
    if require_live and not (settings.enabled and settings.live_approved):
        raise BudgetError('Both live gates required')
    rows=readonly_rows(settings.ledger_path)
    if fingerprint(rows[:19])!=value['baseline_rows_sha256']:
        raise BudgetError('Historical ledger changed')
    if str(settings.ledger_path.resolve().relative_to(root.resolve()))!=value['ledger_relative_path']:
        raise BudgetError('Persistent ledger path changed')
    return value


def safe_continuation(rows,outcomes):
    if any(r['status']=='pending' for r in rows):raise BudgetError('Pending accounting; stop')
    for row in rows[19:]:
        record=outcomes.get(row['request_key'])
        if not record or record.get('request_key')!=row['request_key']:
            raise BudgetError('Durable prior outcome missing')
        if record.get('kind') not in ('completed','experimental_failure'):
            raise BudgetError('Critical or unclassified outcome; stop')
        if row['status'] not in ('success','failed') or row['returned_model']!='gpt-5.4-mini-2026-03-17':
            raise BudgetError('Unexpected status/model')
        if row['estimated_cost_usd'] is None:raise BudgetError('New unknown usage; hold reservation and stop')
        if (row['input_tokens'] is None or row['output_tokens'] is None
            or not 0<=row['input_tokens']<=16000 or not 0<=row['output_tokens']<=8000
            or not 0<=row['estimated_cost_usd']<=row['reserved_usd']+1e-12):
            raise BudgetError('Unexpected spending/token accounting')
        if record['kind']=='experimental_failure' and record.get('code') not in ('invalid','refusal','incomplete','grounding'):
            raise BudgetError('Unclassified failure')


class FreshLedger(UsageLedger):
    def __init__(self,path,root,grant,slot,*,consent):
        super().__init__(path);self.root=root;self.grant=grant;self.slot=slot;self.consent=consent

    def reserve(self,key,settings,estimated_input,prompt_version,**kw):
        validate(self.root,self.grant,settings,consent=self.consent)
        if self.slot not in self.grant.slots or key!=self.slot.request_key or estimated_input!=self.slot.bound or not 0<estimated_input<=16000:
            raise BudgetError('Unapproved or oversized request')
        if prompt_version!='semantic-extraction-prompt-v2.0-'+self.slot.task[0]:raise BudgetError('Prompt version differs')
        if kw.get('diagnostic_authorization_id') is not None:raise BudgetError('No repeats/salted diagnostic grants')
        rows=readonly_rows(self.path)
        safe_continuation(rows,read_outcomes(self.root,rows))
        if self.slot.previous_attempts>=21:verify_checkpoint(self.root,rows)
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kw)
        except sqlite3.IntegrityError:
            raise BudgetError('Atomic exact attempt order rejected') from None

    def _connect(self):
        db=super()._connect()
        db.execute(f"""CREATE TEMP TRIGGER exact_fv2_slot BEFORE INSERT ON main.requests
            WHEN (SELECT count(*) FROM main.requests)!={int(self.slot.previous_attempts)}
            BEGIN SELECT RAISE(ABORT,'exact six-slot attempt order'); END""")
        return db


def read_outcomes(root,rows):
    folder=root/DIRECTORY/'evaluation_live_outcomes'
    return {r['request_key']:json.loads((folder/(r['request_key']+'.json')).read_text())
            for r in rows[19:] if (folder/(r['request_key']+'.json')).is_file()}


def verify_checkpoint(root,rows):
    path=root/DIRECTORY/'FIRST_PAIR_CHECKPOINT.json'
    if not path.is_file() or path.is_symlink():raise BudgetError('First-pair operational checkpoint required')
    value=json.loads(path.read_text())
    if value.get('status')!='OPERATIONAL_PASS_NOT_QUALITY_APPROVAL' or value.get('first21_sha256')!=fingerprint(rows[:21]):
        raise BudgetError('Checkpoint absent/stale')
    for relative,h in value['outcome_hashes'].items():
        target=(root/relative).resolve()
        if not target.is_relative_to((root/DIRECTORY).resolve()) or sha256(target)!=h:
            raise BudgetError('Checkpoint outcome changed')
