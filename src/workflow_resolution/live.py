"""Exact v5 Chloride extraction83 adapter; no permission issuer or review authority."""
from dataclasses import dataclass,asdict
from datetime import datetime,timezone,timedelta
from pathlib import Path
from typing import Literal
import hashlib,json,sqlite3
from pydantic import BaseModel,ConfigDict,Field,model_validator
from src.extraction import fingerprint
from src.final_live.policy import ScopedSettings,scoped,reservation
from src.llm.openai_settings import load_openai_settings
from src.llm.usage import UsageLedger,BudgetError
from src.semantic_extraction_v2_1.service import payload,VERSION as PROMPT
from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
from evaluation.live.authorization import readonly_rows
from evaluation.final_v4_continuation import require_network_execution
from .service import VERSION,prepare,verify

ROOT=Path(__file__).resolve().parents[2]
ADAPTER='v5-chloride-extraction83-v1'
PREPARATION='docs/phase8b1_execution_preparation.json'
BINDING='docs/phase8b1_application_binding.json'


def preparation(root=ROOT):
    path=root/PREPARATION
    if path.is_symlink() or path.stat().st_size>20000:raise BudgetError('Unsafe preparation')
    p=json.loads(path.read_text())
    if (p['version']!=ADAPTER or p['status']!='PREPARATION_ONLY_NO_EXECUTION_AUTHORITY'
            or p['attempt']!=83 or p['maximum_reservation_usd']!=.048 or p['review_requests']!=0
            or p['unknown_hold_usd']!=.072):raise BudgetError('Preparation scope changed')
    return p


def code_binding():
    """Preserve every parent pin except the explicitly archived offline adapter."""
    parent=json.loads((ROOT/'docs/phase8a_application_binding.json').read_text())
    current=json.loads((ROOT/BINDING).read_text())
    replaced='src/workflow_resolution/live.py'
    archive=ROOT/'docs/history/phase8a_live_offline.py.txt'
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=parent['pins'][replaced]:raise BudgetError('Original offline adapter changed')
    for name,h in parent['pins'].items():
        if name==replaced:continue
        path=ROOT/name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=h:raise BudgetError('v5 clinical application changed')
    for name,h in current['pins'].items():
        path=ROOT/name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=h:raise BudgetError('Bound adapter or preparation changed')
    bound=fingerprint([VERSION,ADAPTER,current['pins']])
    if current['application_binding']!=bound:raise BudgetError('Application binding differs')
    return bound


class ExtractionSettings(ScopedSettings):
    max_requests:Literal[83]=83
    max_input_tokens:Literal[16000]=16000


def settings_for(base):
    return ExtractionSettings.model_validate({**scoped(base,'extraction').model_dump(),'max_requests':83})


def source_binding(case):
    # Bind current automatically prepared source/field/component/scope identity,
    # not preparation timestamps or invented owner attestations.
    sources=[{'field':d.source_type,'hash':d.content_sha256,'blocks':[asdict(b) for b in d.blocks]} for d in case.documents]
    return fingerprint([case.assay_json,sources,case.workflow,case.current_code,case.current_codes,case.link,case.component,
                        case.packet.input_json,[asdict(c) for c in case.packet.citations]])


def plan(case,base):
    verify(case);approved=preparation();expected=prepare(approved['input_fields'])
    if (case.assay.model_dump(mode='json')!=approved['independent_input']
            or source_binding(case)!=source_binding(expected)):
        raise BudgetError('Only the exact prepared independent Chloride case is admitted')
    local=settings_for(base);wire,bound,schema=payload(case.assay,local,task='D')
    key=fingerprint([wire['input'],schema.model_json_schema(),local.model,8000,wire['reasoning'],PROMPT+'-D'])
    wire_binding=fingerprint([wire['input'],schema.model_json_schema(),wire['reasoning'],8000])
    if (bound>16000 or bound!=approved['input_bound'] or key!=approved['canonical_request_key']
            or wire_binding!=approved['wire_binding'] or reservation(local)!=.048):raise BudgetError('Prepared extraction request changed')
    resource=fingerprint({k:v for k,v in local.model_dump(mode='json').items() if k not in ('enabled','live_approved')})
    return {'version':VERSION,'adapter':ADAPTER,'task':'extraction','authorized_attempt':83,
            'application_binding':code_binding(),'preparation_binding':fingerprint(approved),
            'source_content_binding':source_binding(case),'source_receipt_content_binding':source_binding(case),
            'input_binding':fingerprint(case.assay),'request_key':key,'prompt_version':PROMPT+'-D',
            'wire_binding':wire_binding,'resource_binding':resource,'model':local.model,
            'input_bound':bound,'max_input':16000,'max_output':8000,'reasoning':'low',
            'reservation_usd':.048,'baseline82':approved['baseline82'],'review_requests':0},local


class Permission(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,strict=True,allow_inf_nan=False)
    version:Literal['v5-chloride-extraction83-v1']
    task:Literal['extraction']
    status:Literal['OWNER_APPROVED_ONE_EXTRACTION']
    plan_binding:str=Field(pattern='^[0-9a-f]{64}$')
    baseline82:str=Field(pattern='^[0-9a-f]{64}$')
    source_receipt_content_binding:str=Field(pattern='^[0-9a-f]{64}$')
    owner_record:str=Field(min_length=12)
    expires_at:str
    allowance:Literal[1]
    authorized_attempt:Literal[83]
    maximum_reservation_usd:Literal[0.048]
    acknowledge_unknown_holds:Literal[True]
    network_execution:Literal['require_escalated']

    @model_validator(mode='before')
    @classmethod
    def exact_types(cls,value):
        if isinstance(value,dict) and (type(value.get('allowance')) is not int or type(value.get('authorized_attempt')) is not int or value.get('acknowledge_unknown_holds') is not True):
            raise ValueError('Exact integer allowance/attempt and actual hold acknowledgement required')
        return value


@dataclass(frozen=True)
class Runtime:
    root:Path=ROOT
    base:object=None
    factory:object=None # trusted TEMP interception only; never UI/config input
    def __post_init__(self):
        if self.base is None:object.__setattr__(self,'base',load_openai_settings(self.root))
    @property
    def permission_path(self):return self.root/'runtime/workflow_resolution83/extraction_permission.json'
    def check(self,p,settings,consent):
        if self.factory is None and self.root.resolve()!=ROOT.resolve():raise BudgetError('Use the existing project and ledger location')
        fresh=load_openai_settings(self.root)
        if (not self.base.enabled or not self.base.live_approved or not fresh.enabled or not fresh.live_approved
                or consent is not True or settings!=settings_for(self.base) or settings!=settings_for(fresh)):
            raise BudgetError('Both current Live gates, exact settings and actual consent are required')
        approved=preparation();expected,expected_settings=plan(prepare(approved['input_fields']),self.base)
        if p!=expected or settings!=expected_settings:raise BudgetError('Exact extraction plan differs')
        if settings.ledger_path!=(self.root/approved['ledger_relative_path']).resolve():raise BudgetError('Persistent ledger cannot be relocated')
        path=self.permission_path
        try:
            if path.is_symlink() or path.parent.is_symlink() or path.stat().st_size>8192 or path.with_name('extraction_permission-CLOSED.json').exists():raise ValueError()
            grant=Permission.model_validate_json(path.read_text());expiry=datetime.fromisoformat(grant.expires_at)
            now=datetime.now(timezone.utc)
            if expiry.tzinfo is None or not now<expiry<=now+timedelta(hours=2):raise ValueError()
        except (OSError,ValueError):raise BudgetError('Exact expiring one-use extraction permission is unavailable') from None
        if (grant.plan_binding!=fingerprint(p) or grant.baseline82!=approved['baseline82']
                or grant.source_receipt_content_binding!=p['source_receipt_content_binding']):raise BudgetError('Permission differs from current source/plan')
        rows=readonly_rows(settings.ledger_path)
        if len(rows)!=82 or fingerprint(rows)!=approved['baseline82'] or any(r['status']=='pending' for r in rows):raise BudgetError('82-row history changed, pending or attempt83 consumed')
        holds=round(sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None),8)
        spent=sum(r['estimated_cost_usd'] if r['estimated_cost_usd'] is not None else r['reserved_usd'] for r in rows)
        if holds!=.072 or spent+.048>settings.budget_usd+1e-12:raise BudgetError('Retained holds or budget changed')
        if any(r['request_key']==p['request_key'] for r in rows):raise BudgetError('Canonical duplicate; no retry')
        require_network_execution(grant.network_execution) # local OS permission query, no connectivity probe
        return grant
    def provider(self,case,*,consent=False):
        if case is None:raise BudgetError('Actual current source preparation required')
        p,settings=plan(case,self.base);self.check(p,settings,consent)
        return Extraction(self,case,p,settings,consent)
    def review_provider(self,*args,**kwargs):raise BudgetError('Candidate Review is not authorized by extraction83')


class Ledger(UsageLedger):
    def __init__(self,runtime,p,settings,consent):
        super().__init__(settings.ledger_path);self.runtime,self.p,self.settings,self.consent=runtime,p,settings,consent
    def reserve(self,key,settings,estimated_input,prompt_version,**kwargs):
        self.runtime.check(self.p,settings,self.consent)
        if (settings!=self.settings or key!=self.p['request_key'] or estimated_input!=self.p['input_bound']
                or prompt_version!=self.p['prompt_version'] or kwargs.get('diagnostic_authorization_id') is not None
                or kwargs.get('request_binding') is not None):raise BudgetError('Exact ordinary request only; no diagnostic repeat or alternate task')
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kwargs)
        except sqlite3.IntegrityError:raise BudgetError('Atomic single-use extraction slot rejected') from None
    def _connect(self):
        db=super()._connect()
        db.create_function('v5_exact_key',0,lambda:self.p['request_key'])
        # Also check the entire historical prefix inside the shared BEGIN IMMEDIATE
        # reservation transaction, preventing a prior-row edit between preflight and insert.
        def history_ok():
            rows=[dict(r) for r in db.execute('SELECT * FROM requests ORDER BY attempted_at,request_key')]
            return int(len(rows)==82 and fingerprint(rows)==self.p['baseline82'])
        db.create_function('v5_history_ok',0,history_ok)
        db.execute("""CREATE TEMP TRIGGER v5_exact83 BEFORE INSERT ON main.requests
          WHEN (SELECT count(*) FROM main.requests)!=82 OR NEW.request_key!=v5_exact_key() OR v5_history_ok()!=1
          BEGIN SELECT RAISE(ABORT,'v5 one-use extraction83'); END""")
        return db


class Extraction:
    """Shared provider only, no review_runtime; no calls on construction or rerun."""
    def __init__(self,runtime,case,p,settings,consent):
        self.runtime,self.case,self.prepared_plan,self.settings,self.transfer_consent=runtime,case,p,settings,consent
        self.intercepted=runtime.factory is not None
    def extract_semantics(self,assay):
        if assay!=self.case.assay:raise BudgetError('Extraction input differs from approved current sources')
        p,settings=plan(self.case,self.runtime.base)
        if p!=self.prepared_plan or settings!=self.settings:raise BudgetError('Prepared request is stale')
        self.runtime.check(p,settings,self.transfer_consent)
        provider=OpenAIProviderV21(settings,self.runtime.root,consent=self.transfer_consent,client_factory=self.runtime.factory,
                                  ledger=Ledger(self.runtime,p,settings,self.transfer_consent),task='D')
        try:return provider.extract_semantics(assay)
        finally:
            # A reserved attempt is spent even on failure or unknown usage. Preserve
            # its accounting and close authority; never retry or reconcile a hold here.
            if any(r['request_key']==p['request_key'] for r in readonly_rows(settings.ledger_path)):
                from evaluation.pilot_execution import set_gates
                try:
                    path=self.runtime.permission_path;closed=path.with_name('extraction_permission-CLOSED.json')
                    if path.exists():
                        if closed.exists():raise BudgetError('Closed permission already exists; no overwrite')
                        path.rename(closed)
                finally:set_gates(self.runtime.root,False)


def review_plan(*args,**kwargs):raise BudgetError('Candidate Review is not authorized by extraction83')
