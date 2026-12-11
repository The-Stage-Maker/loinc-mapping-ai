"""Exact attempt31 extraction / conditional attempt32 review. No permission issuer."""
from dataclasses import dataclass
from datetime import datetime,timezone
from pathlib import Path
from typing import Literal
import json,hashlib,sqlite3
from pydantic import BaseModel,ConfigDict,Field
from src.capstone_scope import live as prior
from src.final_live.policy import scoped,ScopedSettings,reservation,MODEL
from src.final_live.providers import catalog_payload_scoped,FinalCatalogProvider
from src.semantic_extraction_v2_1.providers import OpenAIProviderV21
from src.claim_catalog import PROMPT_VERSION
from src.extraction import fingerprint
from src.llm.usage import UsageLedger,BudgetError
from evaluation.live.authorization import readonly_rows
from .service import VERSION,validate_current

ROOT=Path(__file__).resolve().parents[2]
FILES=('app_capstone_notice.py','src/evidence_lanes/__init__.py','src/evidence_lanes/policy.py','src/evidence_lanes/profile.py','src/evidence_lanes/comparison.py','src/evidence_lanes/catalog.py','src/evidence_lanes/service.py','src/evidence_lanes/live.py','src/evidence_lanes/presentation.py','src/evidence_lanes/ui.py','src/evidence_lanes/replay.py')


def code_binding():
    pins=json.loads((ROOT/'docs/phase7a1_application_binding.json').read_text())['pins'].copy()
    for name,h in pins.items():
        p=ROOT/name
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise BudgetError('Frozen product changed')
    pins.update({n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest() for n in FILES})
    return fingerprint([VERSION,pins])

class ReviewSettings(ScopedSettings):
    max_requests:Literal[32]=32


def review_settings(base):
    settings=scoped(base,'review')
    return ReviewSettings.model_validate({**settings.model_dump(),'max_requests':32})


def plan(case,base):
    p,s=prior.plan(case,base)
    return {**p,'version':VERSION,'application_binding':code_binding()},s


class Permission(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,strict=True)
    version:Literal['capstone-evidence-lanes-v4']
    task:Literal['extraction','review']
    status:Literal['OWNER_APPROVED_ONE_REQUEST']
    plan_binding:str=Field(pattern='^[0-9a-f]{64}$')
    baseline_30_sha256:str=Field(pattern='^[0-9a-f]{64}$')
    owner_record:str=Field(min_length=12)
    expires_at:str
    allowance:Literal[1]
    parent_request_key:str|None
    parent_response_binding:str|None


def review_plan(case,analysis,settings,index,base):
    validate_current(case,analysis,settings,index)
    state=analysis.reviews[index];parent=analysis.parent
    if not state.context or state.status!='pending' or parent is None:raise BudgetError('No current pending eligible review with extraction parent')
    original=analysis.snapshot.original_response_json or analysis.snapshot.response_json
    extraction,_=plan(case,base)
    if parent.case_binding!=case.binding or parent.request_key!=extraction['request_key'] or parent.source_content_binding!=extraction['source_content_binding'] or parent.response_binding!=fingerprint(original):raise BudgetError('Extraction parent/source differs')
    local=review_settings(base);wire,bound,model,schema=catalog_payload_scoped(state.context.catalog,local)
    if bound>45000:raise BudgetError('Review input exceeds bound; no truncation')
    canonical=state.context.catalog.wire;canonical.pop('context_id')
    key=fingerprint(['candidate_review',PROMPT_VERSION,canonical,wire['input'][0],schema,MODEL,8000,wire['reasoning']])
    p={'version':VERSION,'application_binding':code_binding(),'request_key':key,'prompt_version':PROMPT_VERSION,
       'source_content_binding':extraction['source_content_binding'],'context_binding':state.context.binding,
       'parent_request_key':parent.request_key,'parent_response_binding':parent.response_binding,
       'wire_binding':fingerprint([wire['input'],schema,8000,wire['reasoning']]),
       'resource_binding':fingerprint({k:v for k,v in local.model_dump(mode='json').items() if k not in ('enabled','live_approved')}),
       'input_bound':bound,'max_input':45000,'max_output':8000,'model':MODEL,'reservation_usd':reservation(local),'authorized_attempt':32}
    return p,local

@dataclass(frozen=True)
class Runtime:
    root:Path
    base:object
    factory:object=None # intercepted TEMP tests only, never UI/config input
    def permission_path(self,task):return self.root/'runtime/evidence_lanes'/(task+'_permission.json')
    def check(self,p,settings,consent,*,task='extraction'):
        expected=scoped(self.base,'extraction') if task=='extraction' else review_settings(self.base)
        if task not in ('extraction','review') or settings!=expected or not self.base.enabled or not self.base.live_approved or consent is not True:raise BudgetError('Exact task settings, both gates and deliberate consent required')
        resource=fingerprint({k:v for k,v in settings.model_dump(mode='json').items() if k not in ('enabled','live_approved')})
        if (p['version']!=VERSION or p['application_binding']!=code_binding() or p['resource_binding']!=resource or p['model']!=MODEL or p['max_output']!=8000 or p['max_input']!=settings.max_input_tokens or p['input_bound']>settings.max_input_tokens or p['reservation_usd']!=reservation(settings) or p['authorized_attempt']!=(31 if task=='extraction' else 32)):raise BudgetError('Task plan changed')
        path=self.permission_path(task)
        try:
            if path.is_symlink() or path.stat().st_size>8192:raise ValueError()
            grant=Permission.model_validate_json(path.read_text());expiry=datetime.fromisoformat(grant.expires_at)
            if expiry.tzinfo is None or expiry<=datetime.now(timezone.utc):raise ValueError()
        except (OSError,ValueError):raise BudgetError('Exact expiring task permission unavailable') from None
        if type(grant.allowance) is not int or grant.task!=task or grant.plan_binding!=fingerprint(p):raise BudgetError('Permission does not match task/context')
        rows=readonly_rows(settings.ledger_path)
        if len(rows)!=(30 if task=='extraction' else 31) or fingerprint(rows[:30])!=grant.baseline_30_sha256 or any(r['status']=='pending' for r in rows):raise BudgetError('History changed, pending or slot consumed')
        if any(r['request_key']==p['request_key'] for r in rows):raise BudgetError('Canonical request already attempted; no retry')
        if task=='extraction':
            if grant.parent_request_key is not None or grant.parent_response_binding is not None:raise BudgetError('Extraction cannot inherit review authority')
        else:
            parent=rows[30]
            if (grant.parent_request_key!=p['parent_request_key'] or grant.parent_response_binding!=p['parent_response_binding'] or parent['request_key']!=grant.parent_request_key or parent['status']!='success' or parent['requested_model']!=MODEL or parent['returned_model']!=MODEL or parent['prompt_version']!='semantic-extraction-prompt-v2.1-D' or parent['estimated_cost_usd'] is None or parent['estimated_cost_usd']>parent['reserved_usd']+1e-12 or parent['input_tokens'] is None or not 0<=parent['input_tokens']<=16000 or parent['output_tokens'] is None or not 0<=parent['output_tokens']<=8000):raise BudgetError('Parent is not a successful settled approved extraction')
        return grant
    def provider(self,case,*,consent=False):
        p,s=plan(case,self.base);self.check(p,s,consent)
        provider=OpenAIProviderV21(s,self.root,consent=consent,client_factory=self.factory,ledger=Ledger(self,p,s,consent,'extraction'),task='D')
        provider.prepared_plan=p;provider.review_runtime=self;provider.transfer_consent=consent;provider.intercepted=self.factory is not None
        return provider
    def review_provider(self,case,analysis,settings,index,*,consent=False):
        p,s=review_plan(case,analysis,settings,index,self.base);self.check(p,s,consent,task='review')
        return CatalogProvider(self,p,s,consent)


class Ledger(UsageLedger):
    def __init__(self,runtime,p,settings,consent,task):
        super().__init__(settings.ledger_path);self.runtime,self.p,self.settings,self.consent,self.task=runtime,p,settings,consent,task
    def reserve(self,key,settings,estimated_input,prompt_version,**kw):
        self.runtime.check(self.p,settings,self.consent,task=self.task)
        if key!=self.p['request_key'] or settings!=self.settings or estimated_input!=self.p['input_bound'] or prompt_version!=self.p['prompt_version'] or kw.get('diagnostic_authorization_id') is not None:raise BudgetError('Request differs from single-use plan')
        try:return super().reserve(key,settings,estimated_input,prompt_version,**kw)
        except sqlite3.IntegrityError:raise BudgetError('Exact slot consumed') from None
    def _connect(self):
        db=super()._connect();db.create_function('rag_exact_key',0,lambda:self.p['request_key']);count=30 if self.task=='extraction' else 31
        db.execute(f"CREATE TEMP TRIGGER rag_slot BEFORE INSERT ON main.requests WHEN (SELECT count(*) FROM main.requests)!={count} OR NEW.request_key!=rag_exact_key() BEGIN SELECT RAISE(ABORT,'single final RAG task'); END")
        return db


class CatalogProvider(FinalCatalogProvider):
    def __init__(self,runtime,p,settings,consent):
        # Reuse unchanged structured transport/content callback and catalog expansion.
        from types import SimpleNamespace
        from src.llm.openai_provider import OpenAIProvider
        OpenAIProvider.__init__(self,settings,runtime.root,consent=consent,client_factory=runtime.factory)
        self.ledger=Ledger(runtime,p,settings,consent,'review')
        self.plan=SimpleNamespace(wire_binding=p['wire_binding'],request_key=p['request_key'])
