"""Provisional facts and approval concerns are separate, source-bound lanes."""
from dataclasses import asdict
from src.capstone_scope.service import verify
from src.semantic_extraction_v2_1.contracts import Known
from src.semantic_extraction_v2_1.validation import Finding
from src.scoring_models import ComparisonProfile,SemanticValue,AXES
from src.web_sources.adapter import trace_quote
from .policy import dispose


def profile_for(case,snapshot,track):
    assay=verify(case)
    if snapshot.assay!=assay:raise ValueError('Extraction source changed')
    if snapshot.response.mapping_type!=assay.mapping_type:raise ValueError('Response-wide scope mismatch')
    p=next(p for p in snapshot.response.profiles if p.track==track)
    findings,dispositions=dispose(assay,p)
    for reading in p.readings:
        m=reading.meaning;assertions=[m] if isinstance(m,Known) else getattr(m,'assertions',[])
        quotes=[a.evidence for a in assertions]
        if getattr(getattr(m,'explanation',None),'evidence',None):quotes.append(m.explanation.evidence)
        for q in quotes:
            if q.source_field=='description':
                try:trace_quote(case.packet,'description',q.text)
                except ValueError:findings.append(Finding(reading.axis,'SOURCE.LINEAGE'))
    # Per-reading role/quote/scope defects are localizable. A broken source packet
    # or envelope fails verify/decode above; an explicit global integrity risk
    # withholds everything. No model notice can waive independent findings.
    bad={f.axis for f in findings}
    for d in dispositions:bad.update(d.blocked_axes)
    if 'all' in bad or any(d.integrity_failure for d in dispositions):bad.update((*AXES,'method_applicability'))
    if 'method' in bad:bad.add('method_applicability')
    m=p.by_axis()
    values={a:SemanticValue(value=m[a].value,provenance=m[a].provenance,source='Independently validated provisional evidence; NOT human confirmed: '+m[a].evidence.source_field,supporting_text=m[a].evidence.text) if a not in bad and isinstance(m[a],Known) else SemanticValue() for a in AXES}
    app=m['method_applicability'];app_value='unknown';support=''
    if 'method_applicability' not in bad and isinstance(app,Known) and app.provenance=='explicit':app_value=app.value;support=app.evidence.text
    return ComparisonProfile(mapping_type=track,**values,method_distinguishing=app_value,method_context_evidence=support),[asdict(f) for f in findings],[asdict(d) for d in dispositions]


def material(findings,notes):
    return bool(any(f.get('blocking',True) for f in findings) or any(n['approval_blocked'] for n in notes))
