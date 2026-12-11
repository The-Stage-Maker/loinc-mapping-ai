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
from src.capstone_scope import ranking
from src.human_decision import checked_report
from src.search import _candidate
import sqlite3

VERSION='source-grounded-resolution-v1'
discover=base.discover # Exact historical retrieval queries/pools/limits preserved.

from src.capstone_scope.service import Case,prepare
from src.evidence_lanes.profile import profile_for
from .policy import material,decorate,decision_notes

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
        notes=decorate(case,snapshot,p.track,report,current,findings,notes)
        tracks.append((report,current,findings,notes,queries))
    return Analysis(case.binding,snapshot,tuple(tracks))


def validate_current(case,analysis,settings,index):
    verify(case)
    if case.binding!=analysis.case_binding:raise ValueError('Analysis is stale for these sources.')
    report,current,findings,notes,queries=analysis.tracks[index]
    profile,now_findings,now_notes=profile_for(case,analysis.snapshot,report.profile.mapping_type)
    now_notes=decorate(case,analysis.snapshot,report.profile.mapping_type,report,current,now_findings,now_notes)
    if profile!=report.profile or findings!=now_findings or notes!=now_notes:raise ValueError('Profile/findings changed.')
    if load_scoring_config(settings.scoring_config_path)!=report.config:raise ValueError('Scoring policy changed.')
    for r in [report,current]:
        if r is None:continue
        if r.profile!=profile:raise ValueError('Current mapping and alternatives use different profiles.')
        checked_report(r)
        with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
            db.row_factory=sqlite3.Row
            for item in r.ranked_active+r.other_status:
                row=db.execute('SELECT * FROM loinc WHERE LOINC_NUM=?',(item.candidate.loinc_num,)).fetchone()
                if row is None or _candidate(row,settings.loinc_version).model_dump(exclude={'lexical_score','rejection_reasons'})!=item.candidate.model_dump(exclude={'lexical_score','rejection_reasons'}):raise ValueError('Official record changed.')
    code=case.code_for(report.profile.mapping_type)
    if bool(current is not None)!=bool(code) or current and any(i.candidate.loinc_num!=code for i in current.ranked_active+current.other_status):raise ValueError('Current-code context changed')
    return report,current,findings,notes,queries


@dataclass(frozen=True)
class DecisionReceipt(base.DecisionReceipt):
    ranking_policy:str=ranking.VERSION
    proposal_codes:tuple=()
    notice_resolution_json:str="[]"


def selected_verification(report,code):
    """Fresh exact-candidate verification, not a falsified historic shortlist/rank."""
    item=next(x for x in report.ranked_active if x.candidate.loinc_num==code)
    pool=SearchResult('Exact verification of selected code '+code,'Exact verification of selected code '+code,report.profile.mapping_type,
        'EXACT_SELECTED_FROM_SCOPE_RANKED_BOUNDED_POOL',report.loinc_version,1,1,active=[item.candidate],limited=report.retrieval_limited)
    return score_pool(report.profile,pool,report.config)


def decide(case,analysis,settings,index,history,*,outcome,code=None,attested=False,rationale=''):
    report,current,findings,notes,_=validate_current(case,analysis,settings,index)
    if type(attested) is not bool or not attested:raise ValueError('Actual decision-level review required.')
    notes=decision_notes(case,analysis,index,report,current,findings,notes,code=code,attested=attested)
    if material(findings,notes) and outcome in (Outcome.ACCEPT_EXISTING_CANDIDATE,Outcome.CONSIDER_NEW_TERM):raise ValueError('Material evidence concerns block final acceptance or draft disposition.')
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
        ranking_policy=ranking.VERSION,proposal_codes=proposal_codes,notice_resolution_json=__import__("json").dumps(notes,sort_keys=True)),context,links


def correct(case,analysis,settings,track,axis,*,state,value,field,quote,rationale):
    from src.final_review import service as review
    if case.binding!=analysis.case_binding:raise ValueError('Sources changed.')
    edited=review.edit(review.start(analysis.snapshot),track,axis,state=state,value=value,source_field=field,quote=quote,rationale=rationale)
    snapshot=replace(edited.current,provider=analysis.snapshot.provider+' / source-backed user correction',
        original_input_json=analysis.snapshot.original_input_json or analysis.snapshot.input_json,
        original_response_json=analysis.snapshot.original_response_json or analysis.snapshot.response_json)
    return compare_snapshot(case,settings,snapshot)
