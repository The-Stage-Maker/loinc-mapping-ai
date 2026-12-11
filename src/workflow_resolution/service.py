"""Automatic context preparation and fail-safe advisory review; decisions stay human."""
from dataclasses import dataclass,replace,asdict
import json
from . import comparison as scope
from .comparison import (STRUCTURED,component_options,verify,profile_for,material,
    load_scoring_config,search_candidates,score_pool,SemanticValue,AXES,AssayInput,conflict_evidence,prepare)
from src.semantic_extraction_v2_1.service import extract
from src.extraction import fingerprint
from src.claim_catalog import run_catalog_review,CatalogReviewResult,CatalogSelection,expand_selection
from src.llm.catalog_review_provider import MockCatalogReviewProvider
from src.llm.usage import BudgetError
from . import catalog

VERSION='capstone-source-resolution-v5'

@dataclass(frozen=True)
class Parent:
    case_binding:str
    request_key:str
    response_binding:str
    source_content_binding:str
    metadata_json:str
    intercepted:bool=False
    original_case_binding:str|None=None
    offline_replay:bool=False

@dataclass(frozen=True)
class ReviewState:
    track:str
    context:catalog.BoundContext|None
    status:str='pending'
    result:CatalogReviewResult|None=None

@dataclass(frozen=True)
class Analysis(scope.Analysis):
    reviews:tuple[ReviewState,...]=()
    parent:Parent|None=None
    resolutions:tuple=()
    @property
    def clinical_binding(self):return super().binding
    @property
    def binding(self):return fingerprint([VERSION,self.clinical_binding,[asdict(x) for x in self.reviews],[asdict(x) for x in self.resolutions],asdict(self.parent) if self.parent else None])


def prepare_reviews(case,settings,old,parent=None):
    a=Analysis(old.case_binding,old.snapshot,old.tracks,parent=parent)
    states=[]
    for i,(report,*_) in enumerate(a.tracks):
        try:
            context=catalog.prepare(case,a,settings,i);status='pending' if context else 'unsuitable'
        except (ValueError,OSError):context=None;status='unavailable'
        states.append(ReviewState(report.profile.mapping_type,context,status))
    return replace(a,reviews=tuple(states))


def analyze(case,settings,provider):
    # Capture the actual validated provider reply, without logging its input/output.
    class Capture:
        reply=None
        def extract_semantics(self,assay):
            self.reply=provider.extract_semantics(assay);return self.reply
    captured=Capture();snapshot=extract(captured,case.assay)
    old=scope.compare_snapshot(case,settings,snapshot);parent=None
    plan=getattr(provider,'prepared_plan',None)
    if plan is not None:
        meta=json.loads(captured.reply.metadata_json)
        if meta.get('request_key')!=plan['request_key']:raise ValueError('Extraction receipt differs from request')
        parent=Parent(case.binding,plan['request_key'],fingerprint(snapshot.response_json),plan['source_content_binding'],captured.reply.metadata_json,getattr(provider,'intercepted',False))
    a=prepare_reviews(case,settings,old,parent)
    if snapshot.mode=='mock':
        states=[]
        for state in a.reviews:
            if state.context:
                try:
                    result=run_catalog_review(state.context.catalog,MockCatalogReviewProvider())
                    state=replace(state,status='demo',result=result)
                except (ValueError,OSError):state=replace(state,status='failed')
            states.append(state)
        return replace(a,reviews=tuple(states))
    runtime=getattr(provider,'review_runtime',None)
    return continue_review(case,a,settings,runtime,consent=getattr(provider,'transfer_consent',False)) if runtime else a


def validate_current(case,analysis,settings,index):
    original=scope.validate_current(case,analysis,settings,index)
    from .policy import check_resolutions
    check_resolutions(case,analysis,index,original[0],original[1],original[2],original[3])
    state=analysis.reviews[index]
    try:expected=catalog.prepare(case,analysis,settings,index)
    except (ValueError,OSError):expected=None
    if state.track!=original[0].profile.mapping_type or state.context!=expected:raise ValueError('Advisory review context is stale')
    if state.result:
        if not state.context or state.status not in ('complete','demo'):raise ValueError('Invalid advisory state')
        expanded=expand_selection(state.context.catalog,CatalogSelection.model_validate_json(state.result.selection_json))
        if expanded.model_dump_json()!=state.result.legacy_response_json:raise ValueError('Advisory result was modified')
    elif state.status in ('complete','demo'):raise ValueError('Missing advisory result')
    return original


def continue_review(case,analysis,settings,runtime,*,consent=False):
    states=list(analysis.reviews)
    for i,state in enumerate(states):
        validate_current(case,analysis,settings,i)
        if state.status!='pending' or state.context is None or analysis.parent is None:continue
        try:
            provider=runtime.review_provider(case,analysis,settings,i,consent=consent)
        except (ValueError,OSError):continue # missing authority is not a failed AI call
        try:
            result=run_catalog_review(state.context.catalog,provider,allow_live=True)
            states[i]=replace(state,status='complete',result=result)
        except (ValueError,OSError):states[i]=replace(state,status='failed',result=None)
    return replace(analysis,reviews=tuple(states))


def decide(case,analysis,settings,index,history,**kwargs):
    validate_current(case,analysis,settings,index)
    receipt,context,links=scope.decide(case,analysis,settings,index,history,**kwargs)
    return replace(receipt,version=VERSION,generated_summary=receipt.generated_summary+' Advisory context bound under '+VERSION),context,links


def correct(case,analysis,settings,*args,**kwargs):
    # A changed interpretation cannot reuse a previously prepared review permission.
    old=scope.correct(case,analysis,settings,*args,**kwargs)
    return prepare_reviews(case,settings,old,analysis.parent)


def resolve_concern(case,analysis,settings,index,notice_index,*,quote,rationale,source_field,attested=False):
    """Actual focused user investigation, not an extraction or mapping approval."""
    report,current,findings,notes,_=validate_current(case,analysis,settings,index)
    from .policy import resolve
    action=resolve(case,analysis,index,report,current,findings,notes,notice_index,quote=quote,rationale=rationale,source_field=source_field,attested=attested)
    retained=tuple(a for a in analysis.resolutions if (a.track,a.notice_index)!=(action.track,action.notice_index))
    return replace(analysis,resolutions=(*retained,action))
