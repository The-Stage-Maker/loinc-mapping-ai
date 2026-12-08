"""Prospective metrics-v2. Exact and semantic-equivalence results remain separate."""
from src.semantic_comparison import canonical
from src.extraction import fingerprint

VERSION='semantic-extraction-metrics-v2.1'


def axis_diagnostics(reference,profile,*,domain_accepted,original_input_hash):
    meanings=profile.by_axis() if profile and domain_accepted else {}
    rows=[]
    for axis,ref in reference.axes.items():
        m=meanings.get(axis);raw=getattr(m,'value',None)
        known=getattr(m,'state',None)=='known'
        expected=list(ref.values)
        exact=bool(domain_accepted and known and raw in expected) if ref.state=='KNOWN' else None
        # Literal equality first; approved comparator aliases only. Unknown alias
        # coverage does not erase exact matches or invent a new equivalence rule.
        canon=canonical(axis,raw) if isinstance(raw,str) else None
        expected_canonical=[canonical(axis,v) for v in expected]
        equivalent=bool(exact or (domain_accepted and known and canon is not None and canon in expected_canonical)) if ref.state=='KNOWN' else None
        rows.append({'axis':axis,'reference_state':ref.state,'raw':raw,'canonical':canon,
            'reference_values':expected,'reference_canonical':expected_canonical,
            'exact':exact,'semantic_equivalent':equivalent,
            'unknown_correct':bool(domain_accepted and getattr(m,'state',None)=='unknown') if ref.state=='UNKNOWN' else None,
            'conflict_retained':bool(domain_accepted and getattr(m,'state',None)=='conflicted') if ref.state=='CONFLICTED' else None,
            'provenance':getattr(m,'provenance',None)})
    return {'metric_version':VERSION,'input_binding':original_input_hash,'rows':rows,
            'canonicalization':'Unchanged src.semantic_comparison.canonical; no reference-specific aliases',
            'requires_separate_grounding_and_eligibility_audits':True}
