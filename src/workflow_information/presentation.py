"""Professional display from validated facts; no clinical/ranking policy changes."""
from src.capstone import presentation as view
from src.semantic_extraction_v2_1.contracts import Known,Conflicted,Unknown,Uncertainty

VERSION='professional-information-design-v1'


def summary(item,*,blocked=False,retaining=False):
    if blocked:return 'This comparison is provisional. Resolve the issues below before accepting a code.'
    if not item.eligible_for_shortlist:return view.assessment(item)
    prefix='The source-backed characteristics support retaining this code.' if retaining else 'The source-backed characteristics support this code for your review.'
    compatible=[view.LABELS[c.axis] for c in item.comparisons if c.state=='COMPATIBLE']
    if compatible:prefix+=' '+', '.join(compatible)+' are compatible rather than identical; check the differences.'
    return prefix


def differences(item,profile,primary=None):
    messages=view.limitations(item,profile)
    if messages:return list(dict.fromkeys(messages))
    if primary:
        changed=[f'{view.LABELS[a]}: {view.value(a,getattr(item.candidate,a),official=True)}' for a in ('component','property','time_aspect','system','scale','method') if getattr(item.candidate,a)!=getattr(primary.candidate,a)]
        if changed:return changed
        return ['Same six characteristic values as the recommendation; official intended use: '+view.intended_use(item.candidate.order_obs)+'. This does not determine the final mapping.']
    return ['Review the official definition and supported characteristics before selecting this code.']


def evidence_rows(analysis,track,findings,notes):
    """Identical literal quotations appear once, even when reused by several axes."""
    raw=next(p for p in analysis.snapshot.response.profiles if p.track==track)
    bad={f['axis'] for f in findings};grouped={}
    for axis,meaning in raw.by_axis().items():
        assertions=[meaning] if isinstance(meaning,Known) else meaning.assertions if isinstance(meaning,Conflicted) else []
        quotes=[a.evidence for a in assertions]
        if isinstance(meaning,Unknown) and isinstance(meaning.explanation,Uncertainty):quotes.append(meaning.explanation.evidence)
        for q in quotes:
            key=(q.source_field,q.text)
            group=grouped.setdefault(key,{'axes':[],'status':[]})
            group['axes'].append(view.LABELS[axis])
            group['status'].append('Needs correction or clarification' if axis in bad or 'all' in bad else 'Inferred; not confirmed' if getattr(meaning,'provenance',None)=='inferred' else 'Conflicting assertions' if isinstance(meaning,Conflicted) else 'Original evidence')
    return [{'Characteristic':', '.join(dict.fromkeys(g['axes'])),'Original evidence':text,'Source':view.LABELS.get(field,field),'Review':'; '.join(dict.fromkeys(g['status']))} for (field,text),g in grouped.items()]


def name_only(data,structured):
    return bool(data.get('name','').strip()) and not any(str(data.get(k) or '').strip() for k in ('directory','insert','extra',*structured))
