"""Reference-free final-product bridge, durable D contexts and advisory-only E."""
import json
from dataclasses import asdict, replace
from src.extraction import fingerprint
from src.models import AssayInput
from src.evidence_lanes import service as final
from src.evidence_lanes.comparison import compare_snapshot
from src.evidence_lanes.catalog import BoundContext
from src.capstone_scope.ranking import suitable
from src.semantic_extraction_v2_1.review import Snapshot
from src.semantic_extraction_v2_1.service import decode
from src.web_sources.parser import prepare_manual
from src.web_sources.contracts import Block, PublishedMapping, SourceDocument, Citation, ImportPacket
from src.scoring_models import ScoringReport
from src.claim_catalog import CatalogReviewResult, CatalogSelection, expand_selection
from evaluation.quality.design import track_input


def prepare_case(raw, track):
    """Preserve every typed raw field; automatic receipt is NOT human review."""
    assay = track_input(raw, track)
    # Frozen typed fields already ARE the experiment's independent source units.
    # The UI parser normalizes line breaks; do not run it on frozen experiment bytes.
    # Reuse the packet/citation verifier with whole-field literal source records.
    from hashlib import sha256
    from src.web_sources.adapter import digest
    from src.capstone_scope.service import Case
    docs=[]
    for key,value in assay.model_dump().items():
        if key in ('local_name','mapping_type') or not value:continue
        texts=value if isinstance(value,list) else [value]
        blocks=tuple(Block(str(i),key,text,'frozen field '+key) for i,text in enumerate(texts))
        docs.append(SourceDocument(None,None,'FROZEN_INPUT_NOT_HTTP',
            'structured_'+key if key in final.STRUCTURED else 'frozen_'+key,
            key,blocks,(),sha256(json.dumps([key,value],ensure_ascii=False).encode()).hexdigest(),
            ('Automatic frozen-source receipt; not human review or website retrieval.',)))
    desc=next((d for d in docs if d.title=='description'),None)
    if not desc:raise ValueError('Frozen description is required')
    packet_assay=AssayInput(local_name=assay.local_name,mapping_type=track,description=assay.description)
    citations=(Citation(desc.content_sha256,desc.blocks[0].id,0,len(assay.description),'description',0,len(assay.description)),)
    rationale='Automatic exact frozen field provenance; requested track only. NOT human approval.'
    values={'input':packet_assay.model_dump(mode='json'),'citations':[asdict(c) for c in citations],
        'documents':[asdict(desc)],'component':None,'scope_rationale':rationale,'adapter':'web-source-v1'}
    packet=ImportPacket(packet_assay.model_dump_json(),citations,(desc,),None,rationale,digest(values))
    case=Case(assay.model_dump_json(),packet,tuple(docs),'Find a LOINC Code','','',(),'',())
    if final.verify(case)!=assay:raise ValueError('Original frozen fields differ')
    return case


def process_d(raw, track, case, reply, settings):
    if case.assay != track_input(raw,track):raise ValueError('D source differs')
    parsed = decode(json.loads(reply.content),case.assay,task='D')
    snapshot = Snapshot(case.assay_json,parsed.model_dump_json(),reply.provider_name,reply.mode,
        reply.prompt_version,raw.input.model_dump_json(),parsed.model_dump_json())
    analysis = final.prepare_reviews(case,settings,compare_snapshot(case,settings,snapshot))
    final.validate_current(case,analysis,settings,0)
    return analysis


def facts(analysis):
    report,_,findings,notes,queries = analysis.tracks[0]
    pool = list(dict.fromkeys(c for q in queries for c in q['codes']))
    return document(dict(discovery=[x.candidate.loinc_num for x in report.ranked_active[:5]],
        suitable=[x.candidate.loinc_num for x in suitable(report)],pool=pool,
        queries=queries,profile=report.profile.model_dump(mode='json'),
        findings=findings,notices=notes,approval_blocked=final.material(findings,notes),
        human_confirmation_records={},final_human_decision=None,
        candidate_correctness='post-output reference audit only',
        workflow_completion='unmeasured: no human decision performed',
        ranking_policy='scope-suitable-tiebreak-v1',
        candidate_audit=[dict(code=x.candidate.loinc_num,status=x.candidate.status,points=x.weighted_score,coverage=x.compared_axes,weighted_coverage=sum(report.config.weights[c.axis] for c in x.comparisons if c.state!='UNKNOWN'),coverage_max=sum(report.config.weights.values()),suitable=x.eligible_for_shortlist,hard_conflicts=len(x.hard_conflicts)) for x in report.ranked_active+report.other_status]))


def document(value):
    if hasattr(value,'model_dump'):return value.model_dump(mode='json')
    if hasattr(value,'__dataclass_fields__'):return document(asdict(value))
    if isinstance(value,dict):return {k:document(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [document(v) for v in value]
    return value


def pack(case,analysis):
    return {'case':document(case),'analysis':document(analysis)}


def _doc(v):
    return SourceDocument(**{**v,'blocks':tuple(Block(**b) for b in v['blocks']),
        'mappings':tuple(PublishedMapping(**m) for m in v['mappings']),
        'limitations':tuple(v['limitations'])})


def unpack(value, settings):
    c=dict(value['case']);p=dict(c['packet'])
    p['citations']=tuple(Citation(**x) for x in p['citations'])
    p['source_documents']=tuple(_doc(x) for x in p['source_documents'])
    c.update(packet=ImportPacket(**p),documents=tuple(_doc(x) for x in c['documents']),
        quarantined=tuple(c['quarantined']),current_codes=tuple(tuple(x) for x in c['current_codes']))
    from src.capstone_scope.service import Case
    case=Case(**c);a=dict(value['analysis'])
    a['snapshot']=Snapshot(**a['snapshot'])
    a['tracks']=tuple((ScoringReport.model_validate(r),ScoringReport.model_validate(cur) if cur else None,f,[{**note,'blocked_axes':tuple(note['blocked_axes'])} for note in n],q)
        for r,cur,f,n,q in a['tracks'])
    states=[]
    for state in a['reviews']:
        s=dict(state);ctx=s['context']
        if ctx:s['context']=BoundContext(**{**ctx,'ranked_codes':tuple(ctx['ranked_codes'])})
        if s['result']:s['result']=CatalogReviewResult(**s['result'])
        states.append(final.ReviewState(**s))
    a['reviews']=tuple(states)
    if a['parent']:a['parent']=final.Parent(**a['parent'])
    analysis=final.Analysis(**a)
    final.validate_current(case,analysis,settings,0)
    return case,analysis


def verify_saved(value, settings):
    case,analysis=unpack(value,settings)
    if fingerprint(pack(case,analysis))!=fingerprint(value):raise ValueError('D roundtrip differs')
    return case,analysis


def attach_review(analysis, result):
    state=analysis.reviews[0]
    if not state.context or state.status!='pending':raise ValueError('E context unavailable')
    expand_selection(state.context.catalog,CatalogSelection.model_validate_json(result.selection_json))
    before=fingerprint(facts(analysis))
    updated=replace(analysis,reviews=(replace(state,status='complete',result=result),))
    if fingerprint(facts(updated))!=before:raise ValueError('E changed D evidence/ranking')
    return updated
