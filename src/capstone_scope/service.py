"""Versioned final orchestration; reuse all historical semantic/source/decision guards."""
from dataclasses import dataclass,fields,asdict,replace
from src.capstone import service as base
from src.capstone.service import (STRUCTURED,component_options,verify,profile_for,material,load_scoring_config,
    search_candidates,score_pool,SemanticValue,AXES,AssayInput,conflict_evidence)
from src.semantic_extraction_v2_1.service import extract
from src.extraction import fingerprint
from src.search import SearchResult
from src.normalization import normalize_code
from src.human_decision import DecisionInput,Outcome,ReviewSource,context_for
from src.mapto import direct_review
from . import ranking

VERSION='capstone-scope-workflow-v2'
discover=base.discover # Exact historical retrieval queries/pools/limits preserved.

@dataclass(frozen=True)
class Case(base.Case):
    current_codes:tuple[tuple[str,str],...]=()
    @property
    def binding(self):return fingerprint([VERSION,asdict(self)])
    def code_for(self,track):return dict(self.current_codes).get(track,'')


def prepare(data):
    original=data.copy();scope=data.get('scope','result');review=data.get('workflow')=='Review an Existing Mapping'
    codes=[]
    if review and scope=='both':
        for track in ('order','result'):
            code=normalize_code((data.get('code_'+track) or '').strip())
            if not code:raise ValueError('Provide current LOINC codes for Order and Result separately.')
            codes.append((track,code))
        # Reuse automatic source preparation, without inserting either code into evidence.
        original.update(workflow='Find a LOINC Code',code='')
    raw=base.prepare(original)
    if review and scope!='both':codes=[(scope,raw.current_code)]
    values={f.name:getattr(raw,f.name) for f in fields(base.Case)}
    values['workflow']=data.get('workflow','Find a LOINC Code')
    if scope=='both':values['current_code']='' # Never silently reuse a legacy shared code.
    return Case(**values,current_codes=tuple(codes))

@dataclass(frozen=True)
class Analysis(base.Analysis):
    @property
    def binding(self):return fingerprint([VERSION,ranking.VERSION,super().binding])


def analyze(case,settings,provider):
    verify(case);return compare_snapshot(case,settings,extract(provider,case.assay))


def compare_snapshot(case,settings,snapshot):
    tracks=[]
    for p in snapshot.response.profiles:
        profile,findings,notes=profile_for(case,snapshot,p.track)
        report,queries=discover(settings,profile,case.assay.local_name)
        code=case.code_for(p.track);current=None
        if code:current=score_pool(profile,search_candidates(settings,code,p.track,mode='code'),report.config)
        tracks.append((report,current,findings,notes,queries))
    return Analysis(case.binding,snapshot,tuple(tracks))


def validate_current(case,analysis,settings,index):
    result=base.validate_current(case,analysis,settings,index)
    current=result[1];code=case.code_for(result[0].profile.mapping_type)
    if bool(current is not None)!=bool(code):raise ValueError('Current-code context does not match this track.')
    if current and any(x.candidate.loinc_num!=code for x in current.ranked_active+current.other_status):raise ValueError('Current mapping belongs to a different track.')
    return result

@dataclass(frozen=True)
class DecisionReceipt(base.DecisionReceipt):
    ranking_policy:str=ranking.VERSION
    proposal_codes:tuple=()


def selected_verification(report,code):
    """Fresh exact-candidate verification, not a falsified historic shortlist/rank."""
    item=next(x for x in report.ranked_active if x.candidate.loinc_num==code)
    pool=SearchResult('Exact verification of selected code '+code,'Exact verification of selected code '+code,report.profile.mapping_type,
        'EXACT_SELECTED_FROM_SCOPE_RANKED_BOUNDED_POOL',report.loinc_version,1,1,active=[item.candidate],limited=report.retrieval_limited)
    return score_pool(report.profile,pool,report.config)


def decide(case,analysis,settings,index,history,*,outcome,code=None,attested=False,rationale=''):
    report,current,findings,notes,_=validate_current(case,analysis,settings,index)
    if type(attested) is not bool or not attested:raise ValueError('Actual decision-level review required.')
    if material(findings,notes):raise ValueError('Material evidence concerns block final acceptance or draft disposition.')
    current_code=case.code_for(report.profile.mapping_type)
    proposals=ranking.suitable(report,exclude=current_code,limit=200)
    if outcome==Outcome.ACCEPT_EXISTING_CANDIDATE:
        if current_code and code==current_code:
            if not current or not any(x.candidate.loinc_num==code for x in current.shortlist):raise ValueError('Current mapping is not sufficiently supported.')
            selected_report=current
        else:
            if not any(x.candidate.loinc_num==code for x in proposals):raise ValueError('Select a current sufficiently supported proposal.')
            selected_report=selected_verification(report,code)
    else:
        selected_report=report
        if code is not None:raise ValueError('Do not attach a code to a non-acceptance decision.')
        if len(rationale.split())<3:raise ValueError('Explain the investigation or missing information.')
    links=direct_review(settings,selected_report)
    proposal_codes=tuple(x.candidate.loinc_num for x in proposals)
    verification=('Exact current-code verification; full original pool bound separately.' if current_code and code==current_code else 'Exact selected-candidate verification; full original pool bound separately.') if outcome==Outcome.ACCEPT_EXISTING_CANDIDATE else 'Full original bounded investigation retained.'
    summary=f'Generated decision summary: {outcome.value}; code {code or "none"}; track {report.profile.mapping_type}; {VERSION}/{ranking.VERSION}. {verification} No per-axis human confirmations fabricated.'
    source=ReviewSource(kind='deterministic',provider=analysis.snapshot.provider,prompt_version=analysis.snapshot.prompt_version,contract_version=VERSION)
    context=context_for(selected_report,origin='capstone_scope_decision_level',source=source,
        evidence_binding=fingerprint([VERSION,case.binding,analysis.binding,ranking.VERSION,proposal_codes,notes,attested]),
        related_evidence_fingerprint=links.evidence_fingerprint,related_evidence_json=links.model_dump_json())
    history.observe(context)
    request=DecisionInput(outcome=outcome,candidate_code=code if outcome==Outcome.ACCEPT_EXISTING_CANDIDATE else None,
        human_confirmed=outcome==Outcome.ACCEPT_EXISTING_CANDIDATE,rationale=rationale or summary,
        clarification_needs=(selected_report.missing_information or [rationale]) if outcome==Outcome.REQUEST_CLARIFICATION else [])
    decision=history.record(context,request)
    return DecisionReceipt(VERSION,case.binding,analysis.binding,context.context_fingerprint,code,outcome.value,True,summary,rationale,decision.decision_id,
        ranking_policy=ranking.VERSION,proposal_codes=proposal_codes),context,links


def correct(case,analysis,settings,track,axis,*,state,value,field,quote,rationale):
    from src.final_review import service as review
    if case.binding!=analysis.case_binding:raise ValueError('Sources changed.')
    edited=review.edit(review.start(analysis.snapshot),track,axis,state=state,value=value,source_field=field,quote=quote,rationale=rationale)
    snapshot=replace(edited.current,provider=analysis.snapshot.provider+' / source-backed user correction',
        original_input_json=analysis.snapshot.original_input_json or analysis.snapshot.input_json,
        original_response_json=analysis.snapshot.original_response_json or analysis.snapshot.response_json)
    return compare_snapshot(case,settings,snapshot)
