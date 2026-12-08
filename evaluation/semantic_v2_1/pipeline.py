"""Opt-in V2 adapter; original raw query, scoring and final human safeguards unchanged."""
import json
import sqlite3
from src.semantic_extraction_v2_1.service import decode
from src.semantic_extraction_v2_1.contracts import Response
from src.semantic_extraction_v2_1.review import Snapshot,source_only_comparison
from src.scoring import score_pool,load_scoring_config
from src.search import search_candidates,CANDIDATE_COLUMNS,SearchResult
from src.models import Candidate
from src.extraction import fingerprint
from evaluation.quality.design import track_input
from evaluation.harness import raw_query
from src.semantic_extraction_v2_1.workflow import compare,audit_identifiers


def process(case,reply,settings,*,task,track):
    if task not in ('A','D'):raise ValueError('A/D only')
    assay=track_input(case,track)
    parsed=decode(json.loads(reply.content),assay,task=task)
    response=Response.model_validate({k:v for k,v in parsed.model_dump(mode='json').items()
                                     if k not in ('proposals','abstain')})
    snapshot=Snapshot(assay.model_dump_json(),response.model_dump_json(),reply.provider_name,
        reply.mode,reply.prompt_version,case.input.model_dump_json(),response.model_dump_json())
    comparison,audit=source_only_comparison(snapshot,track)
    policy=load_scoring_config(settings.scoring_config_path)
    if task=='D':
        return {'condition':'D-v2.1','snapshot':snapshot,**compare(snapshot,settings,track,simulated=True,query=raw_query(case))}
    # A never receives database or reference data during generation. This is only
    # post-generation exact membership/hard-conflict auditing; no backfill.
    codes=parsed.proposals;official={};invalid=[]
    with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        for code in codes:
            row=db.execute('select * from loinc where LOINC_NUM=?',(code,)).fetchone()
            if row is None:invalid.append(code)
            else:official[code]=Candidate(**{k:row[v] for k,v in CANDIDATE_COLUMNS.items()},loinc_version=settings.loinc_version)
    pool=SearchResult('MODEL_PROPOSALS_ONLY','MODEL_PROPOSALS_ONLY',track,'A_V2_PK_AUDIT',
        settings.loinc_version,5,5,active=[c for c in official.values() if c.status=='ACTIVE'],
        inactive=[c for c in official.values() if c.status!='ACTIVE'])
    scoring=score_pool(comparison,pool,policy)
    rows={s.candidate.loinc_num:s for s in scoring.ranked_active+scoring.other_status}
    guarded=[c for c in codes if c in rows and rows[c].candidate.status=='ACTIVE' and not rows[c].hard_conflicts]
    identifiers=audit_identifiers(codes,settings)
    for item in identifiers:
        scored=rows.get(item['raw'])
        item['semantic_disposition']=('not_comparable_invalid_exact_identifier' if scored is None else
            'confirmed_hard_conflict' if scored.hard_conflicts else
            'non_ACTIVE_investigation' if scored.candidate.status!='ACTIVE' else
            'eligible_for_human_review' if scored.eligible_for_shortlist else 'valid_but_unsupported_or_insufficient')
    return {'condition':'A-v2.1','raw_codes':codes,'guarded_codes':guarded,'invalid_codes':invalid,'identifier_diagnostics':identifiers,
        'official':official,'snapshot':snapshot,'comparison':comparison,'audit':audit,
        'post_generation_comparisons':scoring,'assigned_code':None,'requires_human_review':True,
        'abstain':parsed.abstain,'guarded_is_not_application_eligibility':True}
