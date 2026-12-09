"""Narrow prospective extraction permission adapter; no issuer, retries or review authority."""
from dataclasses import dataclass
from datetime import datetime,timezone
from pathlib import Path
import json,hashlib,sqlite3
from pydantic import BaseModel,ConfigDict,Field
from src.extraction import fingerprint
from src.final_live.policy import scoped,reservation
from src.semantic_extraction_v2_1.service import payload,VERSION as PROMPT
from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
from src.llm.usage import UsageLedger,BudgetError
from evaluation.live.authorization import readonly_rows
from .service import VERSION,verify

ROOT=Path(__file__).resolve().parents[2]
FILES=('app_capstone_scope.py','src/capstone_scope/__init__.py','src/capstone_scope/ranking.py','src/capstone_scope/service.py','src/capstone_scope/ui.py','src/capstone_scope/live.py')


def code_binding():
    pins=json.loads((ROOT/'docs/phase6d_scope_binding.json').read_text())['pins'].copy()
    for name,h in pins.items():
        p=ROOT/name
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise BudgetError('Historical application binding changed')
    pins.update({name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in FILES})
    return fingerprint([VERSION,pins])


def plan(case,base):
    verify(case);settings=scoped(base,'extraction');wire,bound,schema=payload(case.assay,settings,task='D')
    if bound>16000:raise BudgetError('Input exceeds approved preparation bound; no truncation')
    key=fingerprint([wire['input'],schema.model_json_schema(),settings.model,8000,wire['reasoning'],PROMPT+'-D'])
    # Automatic source identity is raw content/field/scope-bound, not an invented
    # owner-attested or historical timestamped receipt. Actual receipt remains in Case.
    sources=[{'field':d.source_type,'hash':d.content_sha256,'blocks':[vars(b) for b in d.blocks]} for d in case.documents]
    content=fingerprint([case.assay_json,sources,case.workflow,case.current_code,case.current_codes,case.link,case.component])
    resources={k:v for k,v in settings.model_dump(mode='json').items() if k not in ('enabled','live_approved')}
    record={'version':VERSION,'application_binding':code_binding(),'source_content_binding':content,'request_key':key,'prompt_version':PROMPT+'-D','wire_binding':fingerprint([wire['input'],schema.model_json_schema(),wire['reasoning'],8000]),'resource_binding':fingerprint(resources),'input_bound':bound,'max_input':16000,'max_output':8000,'reservation_usd':reservation(settings),'model':settings.model,'authorized_attempt':31,'review_requests':0}
    return record,settings


class Permission(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,strict=True)
    version:str
    status:str
    plan_binding:str=Field(pattern='^[0-9a-f]{64}$')
    baseline_30_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    owner_record:str=Field(min_length=12)
    expires_at:str
    allowance:int


@dataclass(frozen=True)
class Runtime:
    root:Path
    base:object
    factory:object=None # trusted isolated tests only, not input/config
    @property
    def permission_path(self):return self.root/'runtime/capstone_scope/extraction_permission.json'
    def check(self,p,settings,consent):
        if not self.base.enabled or not self.base.live_approved or consent is not True:raise BudgetError('Separate owner authorization and evidence-transfer consent required')
        if p['application_binding']!=code_binding():raise BudgetError('Application changed')
        if settings.ledger_path!=self.base.ledger_path:raise BudgetError('Persistent ledger changed')
        path=self.permission_path
        try:
            if path.is_symlink() or path.stat().st_size>8192:raise ValueError()
            grant=Permission.model_validate_json(path.read_text())
            expiry=datetime.fromisoformat(grant.expires_at)
            if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc):raise ValueError()
        except (OSError,ValueError):raise BudgetError('Exact expiring capstone permission missing or invalid') from None
        if grant.version!=VERSION or grant.status!='OWNER_APPROVED_ONE_EXTRACTION' or type(grant.allowance) is not int or grant.allowance!=1 or grant.plan_binding!=fingerprint(p):raise BudgetError('Exact single extraction permission differs')
        rows=readonly_rows(settings.ledger_path)
        if len(rows)!=30 or fingerprint(rows)!=grant.baseline_30_sha256 or any(r['status']=='pending' for r in rows):raise BudgetError('History changed, pending, or attempt31 already spent')
        if any(r['request_key']==p['request_key'] for r in rows):raise BudgetError('Canonical request already attempted; no retry')
        return grant
    def provider(self,case,*,consent=False):
        p,settings=plan(case,self.base);self.check(p,settings,consent)
        return OpenAIProviderV21(settings,self.root,consent=consent,client_factory=self.factory,ledger=Ledger(self,p,settings,consent),task='D')


class Ledger(UsageLedger):
    def __init__(self,runtime,p,settings,consent):
        super().__init__(settings.ledger_path);self.runtime,self.p,self.settings,self.consent=runtime,p,settings,consent
    def reserve(self,key,settings,estimated_input,prompt_version,**kw):
        self.runtime.check(self.p,settings,self.consent)
        if key!=self.p['request_key'] or estimated_input!=self.p['input_bound'] or prompt_version!=self.p['prompt_version'] or settings!=self.settings or kw.get('diagnostic_authorization_id') is not None:raise BudgetError('Actual request differs from exact single-use preparation')
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kw)
        except sqlite3.IntegrityError:raise BudgetError('Single-use attempt31 was already consumed') from None
    def _connect(self):
        db=super()._connect();db.create_function('capstone_exact_key',0,lambda:self.p['request_key'])
        db.execute("CREATE TEMP TRIGGER capstone_slot BEFORE INSERT ON main.requests WHEN (SELECT count(*) FROM main.requests)!=30 OR NEW.request_key!=capstone_exact_key() BEGIN SELECT RAISE(ABORT,'capstone single extraction'); END")
        return db
