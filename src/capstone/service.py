"""capstone-workflow-v1. No execution authority, clinical rules or hidden confirmations."""
from dataclasses import dataclass,asdict
from pathlib import Path
import json,sqlite3,re
from src.models import AssayInput
from src.extraction import fingerprint
from src.web_sources.parser import prepare_manual,mapping_like
from src.web_sources.adapter import digest,verify_packet
from src.web_sources.contracts import ImportPacket,Citation
from src.semantic_extraction_v2_1.service import extract
from src.semantic_extraction_v2_1.contracts import Known
from src.semantic_extraction_v2_1.notices import dispose
from src.semantic_extraction_v2_1.validation import conflict_evidence
from src.scoring_models import ComparisonProfile,SemanticValue,AXES
from src.scoring import score_pool,load_scoring_config
from src.search import search_candidates,SearchResult,_candidate
from src.human_decision import context_for,ReviewSource,DecisionInput,Outcome,checked_report
from src.mapto import direct_review

VERSION='capstone-workflow-v1'
STRUCTURED=('component_hint','specimen','units','result_format','collection_timing','method','instrument','reagent_kit')

@dataclass(frozen=True)
class Case:
    assay_json:str
    packet:ImportPacket
    documents:tuple
    workflow:str
    current_code:str
    link:str
    quarantined:tuple
    component:str=''
    @property
    def assay(self):return AssayInput.model_validate_json(self.assay_json)
    @property
    def binding(self):return fingerprint([VERSION,asdict(self)])


def component_options(data):
    """Explicit component headings only; no inferred panel membership."""
    names=[]
    for field in ('directory','insert','extra'):
        for line in data.get(field,'').splitlines():
            match=re.fullmatch(r'(?:Resultable\s+)?Component\s*:\s*(.+)',line.strip(),re.I)
            if match and match[1] not in names:names.append(match[1])
    return names


def prepare(data):
    """Actual field/scope selections; automatic isolation is never a human attestation."""
    name=data.get('name','').strip();scope=data.get('scope','result')
    if scope not in ('order','result','both') or not name or mapping_like(name):raise ValueError('Provide an independent test name and explicit Order / Result scope.')
    docs=[];quarantine=[];pieces=[];citations=[];offset=0
    components=component_options(data);selected=data.get('component','')
    if len(components)>1 and selected not in components:raise ValueError('Select one explicitly identified resultable component. Shared evidence applicability must be established independently.')
    for field in ('directory','insert','extra'):
        raw=data.get(field,'')
        if not raw.strip():continue
        doc=prepare_manual(raw,title=field,source_type='manual_'+field);docs.append(doc)
        section=None
        for block in doc.blocks:
            heading=re.fullmatch(r'(?:Resultable\s+)?Component\s*:\s*(.+)',block.text.strip(),re.I)
            if heading:section=heading[1]
            if len(components)>1 and section!=selected:
                continue # Unscoped/page-wide facts are not assumed applicable.
            if not block.selectable or re.search(r'\b(?:expected|correct|gold|reference)\s+(?:mapping|code|answer)\b',block.text,re.I):
                quarantine.append((field,block.text));continue
            if pieces:offset+=2
            citations.append(Citation(doc.content_sha256,block.id,0,len(block.text),'description',offset,offset+len(block.text)))
            pieces.append(block.text);offset+=len(block.text)
    # Uncertain isolation never silently drops a potentially material mixed line.
    if quarantine:raise ValueError('A source line contains a mapping identifier or mapping label. Move that line to the current-code field and retain its independent laboratory facts separately.')
    structured={k:data.get(k) or None for k in STRUCTURED}
    if any(mapping_like(v) for v in structured.values() if v):raise ValueError('Keep mapping identifiers out of independent structured evidence.')
    if not pieces and any(structured.values()):
        doc=prepare_manual('\n'.join(k+': '+v for k,v in structured.items() if v),title='Structured details',source_type='manual_structured');docs.append(doc)
        for block in doc.blocks:
            if pieces:offset+=2
            citations.append(Citation(doc.content_sha256,block.id,0,len(block.text),'description',offset,offset+len(block.text)))
            pieces.append(block.text);offset+=len(block.text)
    if not pieces:raise ValueError('Add usable evidence for the selected component, or use test-name-only discovery.')
    for key,value in structured.items():
        if value:docs.append(prepare_manual(value,title=key,source_type='structured_'+key))
    assay=AssayInput(local_name=name,mapping_type=scope,description='\n\n'.join(pieces),**structured)
    if len(assay.description.encode())>50000:raise ValueError('Choose a smaller relevant source excerpt.')
    # Compatible literal packet; scope_rationale explicitly describes AUTOMATED preparation.
    packet_assay=AssayInput(local_name=name,mapping_type=scope,description=assay.description)
    source_docs=tuple(d for d in docs if d.source_type.startswith('manual_'))
    rationale='Automatic field-source isolation; objective and scope selected by user. No human evidence verification asserted. '+VERSION
    values={'input':packet_assay.model_dump(mode='json'),'citations':[asdict(c) for c in citations],'documents':[asdict(d) for d in source_docs],'component':selected or None,'scope_rationale':rationale,'adapter':'web-source-v1'}
    packet=ImportPacket(packet_assay.model_dump_json(),tuple(citations),source_docs,selected or None,rationale,digest(values))
    workflow=data.get('workflow','Find a LOINC Code')
    if workflow not in ('Find a LOINC Code','Review an Existing Mapping'):raise ValueError('Choose a mapping objective.')
    code=(data.get('code') or '').strip() if workflow=='Review an Existing Mapping' else ''
    if workflow=='Review an Existing Mapping':
        from src.normalization import normalize_code
        code=normalize_code(code)
        if not code:raise ValueError('Provide the current LOINC code.')
    link=(data.get('link') or '').strip()
    if link:
        from src.web_sources.directory_policy import load_policy
        load_policy().detail_url(link) # Syntax only. No request, verified retrieval or grant.
    case=Case(assay.model_dump_json(),packet,tuple(docs),workflow,code,link,(),selected)
    verify(case);return case


def verify(case):
    a=case.assay;p=verify_packet(case.packet)
    if (a.local_name,a.mapping_type,a.description)!=(p.local_name,p.mapping_type,p.description):raise ValueError('Source receipt changed.')
    for k in STRUCTURED:
        v=getattr(a,k)
        if v and not any(d.source_type=='structured_'+k and any(b.text==v for b in d.blocks) for d in case.documents):raise ValueError('Structured source changed.')
    return a


@dataclass(frozen=True)
class Analysis:
    case_binding:str
    snapshot:object
    tracks:tuple # report, current-code report, findings, dispositions, query receipts
    @property
    def binding(self):return fingerprint([VERSION,self.case_binding,self.snapshot.__dict__,[(r.model_dump(mode='json'),c.model_dump(mode='json') if c else None,f,d,q) for r,c,f,d,q in self.tracks]])


def profile_for(case,snapshot,track):
    assay=verify(case)
    if snapshot.assay!=assay:raise ValueError('Extraction source changed.')
    p=next(p for p in snapshot.response.profiles if p.track==track)
    findings,dispositions=dispose(assay,p)
    # Independently validate literal source boundaries, including conflicts/uncertainties.
    from src.web_sources.adapter import trace_quote
    for reading in p.readings:
        m=reading.meaning;assertions=[m] if isinstance(m,Known) else getattr(m,'assertions',[])
        quotes=[a.evidence for a in assertions]
        if getattr(getattr(m,'explanation',None),'evidence',None):quotes.append(m.explanation.evidence)
        for q in quotes:
            if q.source_field=='description':trace_quote(case.packet,'description',q.text)
    bad={f.axis for f in findings}
    for d in dispositions:bad.update(d.blocked_axes)
    if 'all' in bad or any(f.rule.startswith(('SOURCE.','TRACK.','QUOTE.ANCHOR')) for f in findings):bad.update((*AXES,'method_applicability'))
    if 'method' in bad:bad.add('method_applicability')
    m=p.by_axis()
    values={a:SemanticValue(value=m[a].value,provenance=m[a].provenance,source='Machine-validated provisional extraction / source-backed correction; NOT human confirmed: '+m[a].evidence.source_field,supporting_text=m[a].evidence.text) if a not in bad and isinstance(m[a],Known) else SemanticValue() for a in AXES}
    app=m['method_applicability'];noapp='unknown';evidence=''
    if 'method_applicability' not in bad and isinstance(app,Known) and app.provenance=='explicit':noapp=app.value;evidence=app.evidence.text
    profile=ComparisonProfile(mapping_type=track,**values,method_distinguishing=noapp,method_context_evidence=evidence)
    return profile,[asdict(f) for f in findings],[asdict(d) for d in dispositions]


def discover(settings,profile,name):
    """At most two lexical searches, up to100 distinct lexical candidates; current lookup separate."""
    from src.semantic_comparison import canonical
    component=profile.component.value or ''
    system=canonical('system',profile.system.value or '') or ''
    property=canonical('property',profile.property.value or '')
    lexical_property={'MCnc':'mass volume','SCnc':'moles volume'}.get(property,'')
    focused=' '.join([component,{'Ser/Plas':'serum plasma','Ser':'serum','Plas':'plasma'}.get(system,profile.system.value or ''),lexical_property]).strip() if component else name
    queries=list(dict.fromkeys(x.strip() for x in [focused,component or name] if x.strip()))[:2]
    records=[];candidates={}
    for query in queries:
        result=search_candidates(settings,query,profile.mapping_type)
        records.append({'query':result.original_query,'normalized':result.normalized_query,'strategy':result.strategy,'limit':result.limit,'inactive_limit':result.inactive_limit,'limited':result.limited,'codes':[c.loinc_num for c in result.candidates],'seconds':result.runtime_seconds})
        for c in result.candidates:candidates.setdefault(c.loinc_num,c)
    pool=SearchResult(' | '.join(queries),' | '.join(queries),profile.mapping_type,VERSION+' bounded lexical union',settings.loinc_version,100,20,active=[c for c in candidates.values() if c.status=='ACTIVE'],inactive=[c for c in candidates.values() if c.status!='ACTIVE'],limited=any(r['limited'] for r in records))
    return score_pool(profile,pool,load_scoring_config(settings.scoring_config_path)),records


def analyze(case,settings,provider):
    verify(case);snapshot=extract(provider,case.assay)
    return compare_snapshot(case,settings,snapshot)


def compare_snapshot(case,settings,snapshot):
    tracks=[]
    for p in snapshot.response.profiles:
        profile,findings,notes=profile_for(case,snapshot,p.track)
        report,queries=discover(settings,profile,case.assay.local_name)
        current=None
        if case.current_code:
            pool=search_candidates(settings,case.current_code,p.track,mode='code')
            current=score_pool(profile,pool,report.config)
        tracks.append((report,current,findings,notes,queries))
    return Analysis(case.binding,snapshot,tuple(tracks))


def material(findings,notes):
    return bool(findings or any(n['blocked_axes'] for n in notes))


def validate_current(case,analysis,settings,index):
    verify(case)
    if case.binding!=analysis.case_binding:raise ValueError('Analysis is stale for these sources.')
    report,current,findings,notes,queries=analysis.tracks[index]
    profile,now_findings,now_notes=profile_for(case,analysis.snapshot,report.profile.mapping_type)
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
    return report,current,findings,notes,queries


@dataclass(frozen=True)
class DecisionReceipt:
    version:str
    case_binding:str
    analysis_binding:str
    context_binding:str
    selected_code:str|None
    outcome:str
    actual_user_attested:bool
    generated_summary:str
    human_rationale:str
    decision_id:str


def decide(case,analysis,settings,index,history,*,outcome,code=None,attested=False,rationale=''):
    report,current,findings,notes,_=validate_current(case,analysis,settings,index)
    if type(attested) is not bool or not attested:raise ValueError('Review the selected mapping and evidence and make an explicit decision.')
    if material(findings,notes):raise ValueError('Resolve material evidence/integrity concerns before final decision or draft.')
    selected_report=current if current and code==case.current_code else report
    if outcome==Outcome.ACCEPT_EXISTING_CANDIDATE and not any(x.candidate.loinc_num==code for x in selected_report.shortlist):raise ValueError('Only a sufficiently supported ACTIVE candidate may be accepted.')
    if outcome!=Outcome.ACCEPT_EXISTING_CANDIDATE and len(rationale.split())<3:raise ValueError('Explain the exceptional decision and next information/investigation needed.')
    links=direct_review(settings,selected_report)
    summary=f'Generated evidence summary: {outcome.value}; selected code {code or "none"}; {selected_report.profile.mapping_type}; source-bound {VERSION}; provisional evidence adopted in deliberate decision-level human review, no individual-axis confirmations.'
    source=ReviewSource(kind='deterministic',provider=analysis.snapshot.provider,prompt_version=analysis.snapshot.prompt_version,contract_version=VERSION)
    context=context_for(selected_report,origin='capstone_decision_level',source=source,evidence_binding=fingerprint([case.binding,analysis.binding,notes,attested]),related_evidence_fingerprint=links.evidence_fingerprint,related_evidence_json=links.model_dump_json())
    history.observe(context)
    request=DecisionInput(outcome=outcome,candidate_code=code if outcome==Outcome.ACCEPT_EXISTING_CANDIDATE else None,human_confirmed=outcome==Outcome.ACCEPT_EXISTING_CANDIDATE,rationale=rationale or summary,clarification_needs=selected_report.missing_information if outcome==Outcome.REQUEST_CLARIFICATION else [])
    if outcome==Outcome.REQUEST_CLARIFICATION and not request.clarification_needs:request=request.model_copy(update={'clarification_needs':[rationale]})
    decision=history.record(context,request)
    receipt=DecisionReceipt(VERSION,case.binding,analysis.binding,context.context_fingerprint,code,outcome.value,True,summary,rationale,decision.decision_id)
    return receipt,context,links


def correct(case,analysis,settings,track,axis,*,state,value,field,quote,rationale):
    """Optional actual user edit, no confirmation tokens or new provider call."""
    from dataclasses import replace
    from src.final_review import service as review
    if case.binding!=analysis.case_binding:raise ValueError('Sources changed.')
    edited=review.edit(review.start(analysis.snapshot),track,axis,state=state,value=value,source_field=field,quote=quote,rationale=rationale)
    snapshot=replace(edited.current,provider=analysis.snapshot.provider+' / source-backed user correction',
        original_input_json=analysis.snapshot.original_input_json or analysis.snapshot.input_json,
        original_response_json=analysis.snapshot.original_response_json or analysis.snapshot.response_json)
    result=compare_snapshot(case,settings,snapshot)
    return result
