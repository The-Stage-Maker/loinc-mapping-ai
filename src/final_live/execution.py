"""Exact future permission and shared-ledger accounting, with no grant writer."""
from dataclasses import dataclass
from datetime import datetime,timezone
from pathlib import Path
from typing import Literal
import hashlib,json,sqlite3
from pydantic import BaseModel,ConfigDict,Field
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from evaluation.live.authorization import readonly_rows
from .policy import VERSION,MODEL,reservation

ROOT=Path(__file__).resolve().parents[2]
NEW_FILES=('app_live_ready.py','src/final_live/__init__.py','src/final_live/policy.py',
           'src/final_live/execution.py','src/final_live/providers.py','src/final_live/service.py','src/final_live/ui.py')


def code_pins():
    pins=json.loads((ROOT/'docs/phase6b3_application_binding.json').read_text())['pins'].copy()
    for name,h in pins.items():
        path=(ROOT/name).resolve()
        if not path.is_relative_to(ROOT) or (ROOT/name).is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=h:
            raise BudgetError('Historical application/policy binding changed')
    pins.update({name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in NEW_FILES})
    return pins


def code_binding():return fingerprint([VERSION,code_pins()])


class Plan(BaseModel):
    model_config=ConfigDict(frozen=True,extra='forbid',strict=True)
    task:Literal['extraction','review']
    request_key:str
    case_binding:str
    content_binding:str
    wire_binding:str
    prompt_version:str
    input_bound:int
    max_output:int
    reservation_usd:float
    model:str
    application_binding:str
    resource_binding:str
    @property
    def binding(self):return fingerprint(self.model_dump(mode='json'))


class Grant(BaseModel):
    model_config=ConfigDict(frozen=True,extra='forbid',strict=True)
    version:Literal['final-ui-live-v1']
    status:Literal['OWNER_APPROVED_SINGLE_REQUEST']
    owner_record:str=Field(min_length=12)
    plan_binding:str=Field(pattern='^[0-9a-f]{64}$')
    baseline_29_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    expires_at:str
    allowance:Literal[1]
    parent_extraction_key:str|None


@dataclass(frozen=True)
class Runtime:
    root:Path
    base_settings:object
    # Injection is trusted test infrastructure, never UI/JSON/webpage configuration.
    client_factory:object=None
    @property
    def grant_dir(self):return self.root/'runtime/final_live'

    def authorize(self,plan,settings,*,consent):
        if not (self.base_settings.enabled and self.base_settings.live_approved and settings.enabled and settings.live_approved and consent):
            raise BudgetError('Owner approval and both Live gates plus transfer consent are required')
        if plan.application_binding!=code_binding():raise BudgetError('Application binding changed')
        resource={k:v for k,v in settings.model_dump(mode='json').items() if k not in ('enabled','live_approved')}
        if plan.resource_binding!=fingerprint(resource) or plan.model!=MODEL or plan.max_output!=8000 or plan.input_bound>settings.max_input_tokens or plan.reservation_usd!=reservation(settings):
            raise BudgetError('Exact task resource scope changed')
        if settings.ledger_path.resolve()!=self.base_settings.ledger_path.resolve():raise BudgetError('Persistent ledger path changed')
        path=self.grant_dir/(plan.task+'_grant.json')
        try:
            if path.is_symlink() or path.stat().st_size>8192:raise ValueError()
            grant=Grant.model_validate_json(path.read_text())
            expires=datetime.fromisoformat(grant.expires_at)
            if expires.tzinfo is None or expires<=datetime.now(timezone.utc):raise ValueError()
        except (ValueError,OSError):raise BudgetError('Exact owner grant missing, invalid or expired') from None
        if grant.plan_binding!=plan.binding:raise BudgetError('Owner grant is for different source/input/review context')
        rows=readonly_rows(settings.ledger_path)
        expected=29 if plan.task=='extraction' else 30
        if len(rows)!=expected or fingerprint(rows[:29])!=grant.baseline_29_sha256 or any(r['status']=='pending' for r in rows):
            raise BudgetError('Persistent history/attempt order changed or request already attempted')
        if any(r['request_key']==plan.request_key for r in rows):raise BudgetError('Canonical request already attempted; no repeat')
        if plan.task=='extraction':
            if grant.parent_extraction_key is not None:raise BudgetError('Extraction cannot reuse another task grant')
        else:
            parent=rows[-1]
            if (parent['request_key']!=grant.parent_extraction_key or parent['status']!='success'
                    or parent['requested_model']!=MODEL or parent['returned_model']!=MODEL
                    or parent['prompt_version']!='semantic-extraction-prompt-v2.1-D'
                    or parent['estimated_cost_usd'] is None or parent['estimated_cost_usd']>parent['reserved_usd']+1e-12
                    or parent['input_tokens'] is None or not 0<=parent['input_tokens']<=16000
                    or parent['output_tokens'] is None or not 0<=parent['output_tokens']<=8000):
                raise BudgetError('Prior extraction is not a successful known-usage approved parent')
        return grant


class ScopedLedger(UsageLedger):
    """Reuse reservation/finish/holds; TEMP triggers make exact insertion order atomic."""
    def __init__(self,runtime,plan,settings,consent):
        super().__init__(settings.ledger_path)
        self.runtime,self.plan,self.settings,self.consent=runtime,plan,settings,consent

    def reserve(self,key,settings,estimated_input,prompt_version,**kwargs):
        self.runtime.authorize(self.plan,settings,consent=self.consent)
        if (key!=self.plan.request_key or estimated_input!=self.plan.input_bound or prompt_version!=self.plan.prompt_version
                or kwargs.get('diagnostic_authorization_id') is not None):raise BudgetError('Request differs from the exact approved plan; no repeats')
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kwargs)
        except sqlite3.IntegrityError:raise BudgetError('Exact one-use attempt order rejected') from None

    def _connect(self):
        db=super()._connect()
        count=29 if self.plan.task=='extraction' else 30
        # Values are bound through the closure in SQL, never user string interpolation.
        db.create_function('final_exact_key',0,lambda:self.plan.request_key)
        db.execute(f"""CREATE TEMP TRIGGER final_ui_exact_slot BEFORE INSERT ON main.requests
          WHEN (SELECT count(*) FROM main.requests)!={count} OR NEW.request_key!=final_exact_key()
          BEGIN SELECT RAISE(ABORT,'final application single-use slot'); END""")
        return db
