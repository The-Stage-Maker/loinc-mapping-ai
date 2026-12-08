"""Source-only adapters and post-generation audits; no reference answers enter here."""
import json
import sqlite3
from dataclasses import asdict
from src.extraction import ExtractionSnapshot,ExtractionResponse
from src.extraction_review import confirmation_token,review_profile,to_comparison_profile
from src.evidence_validation import validate_evidence,quote_exists
from src.scoring_models import AXES
from src.scoring import score_pool,load_scoring_config
from src.search import SearchResult,CANDIDATE_COLUMNS,search_candidates
from src.models import Candidate
from evaluation.harness import raw_query
from evaluation.metrics import Observation,Counts
from evaluation.live.baseline import BaselineResponse

def source_only_review(snapshot):
    assay=snapshot.assay;profile=snapshot.response.profiles[0]
    issues=validate_evidence(assay,profile)
    blocked={i.axis for i in issues}
    notices=bool(profile.ambiguities or profile.contradictory_evidence or profile.extraction_warnings)
    if 'all' in blocked or notices:blocked.update((*AXES,'method_applicability'))
    actions=[];tokens={};evidence={e.field_name:e for e in profile.evidence}
    for axis in AXES:
        e=evidence[axis]
        if axis in blocked:action='WITHHELD_UNSUPPORTED_OR_UNRESOLVED'
        elif e.inference_type=='unknown':action='UNKNOWN_UNCHANGED'
        else:
            # Every token follows source anchor/interpretation/consistency checks.
            tokens[axis]=confirmation_token(snapshot,profile,axis)
            action='SIMULATED_SOURCE_CHECK_EXPLICIT' if e.inference_type=='explicit' else 'ACKNOWLEDGED_INFERENCE_NOT_UPGRADED'
        actions.append({'axis':axis,'action':action,'provenance':e.inference_type,
            'reviewer':'AUTOMATED SIMULATED bounded source check; not owner/clinical approval'})
    method=profile.method_applicability
    if 'method_applicability' not in blocked and method.inference_type=='explicit':
        tokens['method_applicability']=confirmation_token(snapshot,profile,'method_applicability')
        ma='SIMULATED_SOURCE_CHECK_EXPLICIT'
    else:ma='UNCONFIRMED_APPLICABILITY_UNCHANGED'
    actions.append({'axis':'method_applicability','action':ma,'reviewer':'AUTOMATED SIMULATED bounded source check'})
    reviewed=review_profile(snapshot,assay,profile,tokens,notices_reviewed=False)
    comparison,findings=to_comparison_profile(snapshot,assay,reviewed)
    return comparison,actions,[asdict(i) for i in findings]

def evidence_audit(assay,profile):
    issues=validate_evidence(assay,profile)
    blocked={i.axis for i in issues}
    emitted=[e for e in profile.evidence if e.inference_type!='unknown']
    supported=sum(e.field_name not in blocked and 'all' not in blocked for e in emitted)
    method=profile.method_applicability;method_item=method.inference_type!='unknown'
    if method_item and 'method_applicability' not in blocked and 'all' not in blocked:supported+=1
    total=len(emitted)+int(method_item)
    anchored=sum(quote_exists(assay,e.source_field,e.supporting_text) for e in emitted)
    if method_item:anchored+=int(quote_exists(assay,method.source_field,method.supporting_text))
    return {'items':total,'anchored':anchored,'supported_bounded':supported,'unsupported_or_unresolved':total-supported,
            'findings':[asdict(i) for i in issues],
            'claim_capture_scope':'Structured axes and Method-applicability assertions only; narrative claims require separate review, never assumed supported',
            'limitation':'Anchors/bounded interpretation are checked, not independently established clinical truth'}

def _snapshot(assay,profile,reply):
    response=ExtractionResponse(mapping_type=assay.mapping_type,profiles=[profile])
    return ExtractionSnapshot(assay.model_dump_json(),response.model_dump_json(),reply.provider_name,
        reply.mode,reply.prompt_version,reply.metadata_json)

def audit_a(case,reply,settings,*,observation_mode):
    result=BaselineResponse.model_validate_json(reply.content)
    comparison,actions,issues=source_only_review(_snapshot(case.input,result.profile,reply))
    codes=[p.code for p in result.proposals];official={};invalid=[]
    # Post-generation primary-key validation only. No FTS, MapTo, backfill or gold.
    with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        for code in codes:
            row=db.execute('select * from loinc where LOINC_NUM=?',(code,)).fetchone()
            if row is None:invalid.append(code);continue
            official[code]=Candidate(**{name:row[col] for name,col in CANDIDATE_COLUMNS.items()},loinc_version=settings.loinc_version)
    unique=list(official.values())
    pool=SearchResult('MODEL_PROPOSALS_ONLY','MODEL_PROPOSALS_ONLY',case.input.mapping_type,
        'A_POST_GENERATION_PK_AUDIT',settings.loinc_version,5,5,
        active=[x for x in unique if x.status=='ACTIVE'],inactive=[x for x in unique if x.status!='ACTIVE'])
    scored=score_pool(comparison,pool,load_scoring_config(settings.scoring_config_path))
    records={x.candidate.loinc_num:x for x in scored.ranked_active+scored.other_status}
    guarded=[c for c in codes if c in records and records[c].candidate.status=='ACTIVE' and not records[c].hard_conflicts]
    ev=evidence_audit(case.input,result.profile)
    observation=Observation(case_id=case.case_id,track=case.input.mapping_type,condition='A',mode=observation_mode,
        status='completed',raw_ranked=codes,ranked=guarded,axes={a:getattr(result.profile,a) for a in AXES},provenance={e.field_name:e.inference_type for e in result.profile.evidence},semantic_escalation=bool(result.clarification_questions or result.profile.missing_information or result.profile.contradictory_evidence),
        audited={'raw_invalid_codes':Counts(correct=len(invalid),total=len(codes)),
                 'validated_invalid_codes':Counts(correct=0,total=len(guarded)),
                 'raw_unsupported_claims':Counts(correct=ev['unsupported_or_unresolved'],total=ev['items'])})
    return {'observation':observation.model_dump(mode='json'),'original_order':codes,'guarded_order':guarded,
            'original_extraction_profile':result.profile.model_dump(mode='json'),'model_abstain':result.abstain,
            'clarification_questions':result.clarification_questions,'uncertainties':result.uncertainties,
            'official_records':{k:v.model_dump(mode='json') for k,v in official.items()},
            'post_generation_comparisons':scored.model_dump(mode='json'),'simulated_actions':actions,
            'evidence_audit':ev,'source_findings':issues,'requires_human_review':True,'assigned_code':None,
            'note':'A guard preserves model order; scoring only audits hard conflicts, never reranks/backfills. Unknown eligibility is not assignment.'}

def process_d(case,reply,settings,*,observation_mode):
    response=ExtractionResponse.model_validate_json(reply.content)
    if response.mapping_type!=case.input.mapping_type or len(response.profiles)!=1:raise ValueError('Exact single-track D input required')
    snapshot=ExtractionSnapshot(case.input.model_dump_json(),response.model_dump_json(),reply.provider_name,reply.mode,reply.prompt_version,reply.metadata_json)
    comparison,actions,findings=source_only_review(snapshot)
    # Exactly the frozen raw query rule. No corrected/adapted-component requery.
    found=search_candidates(settings,raw_query(case),case.input.mapping_type)
    scored=score_pool(comparison,found,load_scoring_config(settings.scoring_config_path))
    clarification=bool(findings or response.profiles[0].missing_information or response.profiles[0].contradictory_evidence
        or any(getattr(comparison,a).provenance=='unknown' for a in AXES[:-1]) or comparison.method_distinguishing=='unknown')
    ev=evidence_audit(case.input,response.profiles[0])
    o=Observation(case_id=case.case_id,track=case.input.mapping_type,condition='D',mode=observation_mode,
        status='completed',axes={a:getattr(response.profiles[0],a) for a in AXES},
        provenance={e.field_name:e.inference_type for e in response.profiles[0].evidence},
        audited={'evidence_anchor':Counts(correct=ev['anchored'],total=ev['items']),
                 'evidence_interpretation':Counts(correct=ev['supported_bounded'],total=ev['items'])},pool=[x.loinc_num for x in found.candidates],
        ranked=[x.candidate.loinc_num for x in scored.ranked_active[:5]],
        eligible_ranked=[x.candidate.loinc_num for x in scored.shortlist],semantic_escalation=clarification,
        investigation_escalation=not bool(scored.shortlist) and not clarification)
    return {'observation':o.model_dump(mode='json'),'query':raw_query(case),'strategy':found.strategy,
        'original_extraction':response.model_dump(mode='json'),'adapted_profile':comparison.model_dump(mode='json'),
        'simulated_actions':actions,'source_findings':findings,'evidence_audit':evidence_audit(case.input,response.profiles[0]),
        'retrieved_candidates':[x.model_dump(mode='json') for x in found.candidates],
        'scoring':scored.model_dump(mode='json'),'E_enabled':False,'assigned_code':None}
