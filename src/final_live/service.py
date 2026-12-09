"""Final human workspace integration. Preflight is read-only; execution is deliberate."""
from dataclasses import dataclass,replace
import json
from src.workspace import service as ws
from src.final_review import service as rv
from src.semantic_extraction_v2_1.service import extract
from src.candidate_review import build_review_context
from src.claim_catalog import build_catalog,run_catalog_review
from src.extraction import fingerprint
from src.llm.usage import BudgetError
from .execution import Runtime
from .providers import extraction_plan,extraction_provider,review_plan,FinalCatalogProvider


@dataclass(frozen=True)
class ParentReceipt:
    case_binding:str
    request_key:str
    response_binding:str


def runtime_for(settings):return Runtime(settings.project_root,settings.openai)


def preflight_extraction(runtime,bundle,*,consent=False):
    ws.verify(bundle)
    plan,settings=extraction_plan(bundle,runtime.base_settings)
    runtime.authorize(plan,settings,consent=consent)
    return plan,settings


def analyze(runtime,bundle,*,consent=False):
    plan,settings=preflight_extraction(runtime,bundle,consent=consent)
    snapshot=extract(extraction_provider(runtime,plan,settings,consent=consent),bundle.assay)
    if runtime.client_factory is not None:
        snapshot=replace(snapshot,mode='live',provider='INTERCEPTED OpenAI extraction — offline integration test')
    # Whole envelope and every imported-source literal lineage checked; no partial salvage.
    review=ws.bind_review(bundle,rv.start(snapshot))
    receipt=ParentReceipt(bundle.binding,plan.request_key,fingerprint(review.original.response))
    return review,receipt


def catalog_context(bundle,review,saved,kind='alternatives'):
    report,audit=ws.downstream(bundle,review,saved,kind)
    if not report.shortlist:raise BudgetError('No eligible current candidates; no AI review request')
    origin='manual_assertion' if review.manual or review.edits else 'extraction_review'
    snapshot=build_catalog(build_review_context(report,profile_origin=origin,
        revision_token=fingerprint([bundle.binding,review.binding,audit])))
    if not snapshot.legacy.eligible:raise BudgetError('No eligible catalog context')
    return snapshot


def preflight_review(runtime,bundle,review,saved,parent,*,kind='alternatives',consent=False):
    if parent is None or parent.case_binding!=bundle.binding or parent.response_binding!=fingerprint(review.original.response):
        raise BudgetError('Current source-bound Live extraction receipt required')
    # Recompute exact extraction key from this input; source/code changes cannot reuse a stale receipt.
    extraction,_=extraction_plan(bundle,runtime.base_settings)
    if extraction.request_key!=parent.request_key:raise BudgetError('Parent extraction input differs')
    snapshot=catalog_context(bundle,review,saved,kind)
    plan,settings=review_plan(bundle,review,snapshot,runtime.base_settings,parent.request_key)
    grant=runtime.authorize(plan,settings,consent=consent)
    if grant.parent_extraction_key!=parent.request_key:raise BudgetError('Review owner grant has a different parent')
    return plan,settings,snapshot


def review_candidates(runtime,bundle,review,saved,parent,*,kind='alternatives',consent=False):
    plan,settings,snapshot=preflight_review(runtime,bundle,review,saved,parent,kind=kind,consent=consent)
    result=run_catalog_review(snapshot,FinalCatalogProvider(runtime,plan,settings,consent=consent),allow_live=True)
    if runtime.client_factory is not None:result=replace(result,provider_name='INTERCEPTED OpenAI Candidate Review V2 — offline integration test')
    return result
