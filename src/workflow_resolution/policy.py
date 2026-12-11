"""Proof closure and deliberate source review; no natural-language notice guessing."""
from dataclasses import dataclass,asdict,replace
import json,re
from src.extraction import fingerprint
from src.final_review import service as prior
from src.semantic_extraction_v2_1.contracts import Known
from src.semantic_comparison import canonical
from src.capstone_scope import ranking

VERSION='source-grounded-resolution-v1'


def material(findings,notes):
    return bool(any(f.get('blocking',True) for f in findings) or any(n['approval_blocked'] for n in notes))


def selected_items(report,current):
    items=ranking.suitable(report,limit=200)
    if current:items+=current.shortlist
    return items


def comparison_proof(notice,item):
    """Prove the finite caution against this exact official comparison, not a score."""
    if not item.eligible_for_shortlist or item.hard_conflicts or item.candidate.status!='ACTIVE':return False
    if notice.code=='preserve_specimen_scope':
        c=next(c for c in item.comparisons if c.axis=='system')
        a=canonical('system',c.local.value or '');b=canonical('system',c.candidate_value or '')
        return a is not None and a==b
    if notice.code in ('method_identity_unspecified','do_not_infer_method'):
        return not item.candidate.method and next(c for c in item.comparisons if c.axis=='method').local.value is None
    return False


def complete_source_assertion(detail,proof,profile,axis):
    """A whole anchored field assertion, not arbitrary prose containing a valid value.

    Generic field/value grammar plus existing whole-value equivalence only. This
    does not interpret instructions or grant truth to extra quoted assertions.
    """
    if not detail or not detail.strip():return True
    if not proof or not any(detail==x.get('text') for x in proof):return False
    m=profile.by_axis().get(axis)
    if not isinstance(m,Known) or m.provenance!='explicit':return False
    from src.semantic_extraction_v2_1.validation import ROLES
    from src.capstone.presentation import LABELS
    labels={axis.replace('_',' '),LABELS[axis].casefold()}|{x.replace('_',' ') for x in ROLES[axis]}
    field=re.fullmatch(r'([A-Za-z_ /]+?)(?: is |: )(.+?)[.]?',detail)
    if not field or field[1].strip().casefold() not in labels:return False
    value=field[2].strip()
    # Entire value must resolve. A quotation that happens to mention a supported
    # value alongside another claim does not provide full-text proof.
    if axis=='method_applicability':return value==m.value
    a=canonical(axis,value);b=canonical(axis,m.value)
    return a is not None and a==b


def decorate(case,snapshot,track,report,current,findings,notes):
    review=prior.start(snapshot);p=next(p for p in snapshot.response.profiles if p.track==track)
    out=[];items=selected_items(report,current)
    for old in notes:
        n=p.notices[old['notice_index']]
        proof=prior.caution_proof(review,track,old['notice_index'])
        # Full-text proof is deliberately narrow: complete text must itself be an
        # independently validated source assertion. No word/phrase allowlist,
        # severity, confidence, missing error or typed code proves extra prose.
        detail_proven=complete_source_assertion(n.detail,proof,p,n.axis) if n.axis in p.by_axis() else not (n.detail or '').strip()
        comparison_proven=bool(items) and all(comparison_proof(n,x) for x in items)
        grounded=bool(proof and not findings and not old['blocked_axes'] and not old['integrity_failure'] and comparison_proven)
        automatic=grounded and detail_proven
        out.append({**old,'resolution_policy':VERSION,'source_proof':proof or [],
            'comparison_proven':comparison_proven,'full_detail_proven':detail_proven,
            'automatic_resolution':automatic,'final_review_available':grounded and not automatic,
            'approval_blocked':False if automatic else old['approval_blocked'],
            'resolution_state':'proven_satisfied' if automatic else 'human_source_review_required' if grounded else old['classification'],
            'resolution_binding':fingerprint([VERSION,case.binding,snapshot.__dict__,track,n.model_dump(mode='json'),proof,
                report.model_dump(mode='json'),current.model_dump(mode='json') if current else None])})
    return out


@dataclass(frozen=True)
class Resolution:
    track:str
    notice_index:int
    binding:str
    source_field:str
    quote:str
    rationale:str
    actual_human_attested:bool
    origin:str


def resolve(case,analysis,index,report,current,findings,notes,notice_index,*,source_field,quote,rationale,attested=False,origin='focused_human_investigation'):
    if type(attested) is not bool or not attested:raise ValueError('Deliberate source review is required')
    n=next(n for n in notes if n['notice_index']==notice_index)
    if findings or n['integrity_failure'] or n['blocked_axes']:raise ValueError('Evidence or integrity failures require correction, not a notice waiver')
    track=report.profile.mapping_type;profile=next(p for p in analysis.snapshot.response.profiles if p.track==track)
    raw=profile.notices[notice_index]
    if n['automatic_resolution']:raise ValueError('No additional human action is needed')
    if origin=='deliberate_decision_review':
        if not n['final_review_available']:raise ValueError('This concern requires focused investigation')
        prior.investigate(prior.start(analysis.snapshot),track,notice_index,rationale=rationale,
            source_field=source_field,quote=quote,human_investigation_confirmed=True,other_material_concern=False)
    elif origin=='focused_human_investigation':
        # A whole-response concern cannot be localized merely by citing one axis.
        # Existing independent findings and unknown/conflicted meanings cannot be waived.
        m=profile.by_axis().get(raw.axis)
        if not isinstance(m,Known) or m.provenance!='explicit' or raw.code=='global_integrity':raise ValueError('Provide corrected or additional source evidence first')
        if source_field!=m.evidence.source_field or quote!=m.evidence.text:raise ValueError('Reuse the independently validated evidence for this characteristic')
        if len(''.join(c for c in rationale if c.isalnum()))<12:raise ValueError('Explain why this complete concern is resolved by the cited source')
    else:raise ValueError('Invalid resolution origin')
    return Resolution(track,notice_index,n['resolution_binding'],source_field,quote,rationale,True,origin)


def check_resolutions(case,analysis,index,report,current,findings,notes):
    seen=set()
    for action in getattr(analysis,'resolutions',()):
        if action.track!=report.profile.mapping_type:continue
        if action.notice_index in seen:raise ValueError('Duplicate concern resolution')
        seen.add(action.notice_index)
        expected=resolve(case,analysis,index,report,current,findings,notes,action.notice_index,source_field=action.source_field,quote=action.quote,rationale=action.rationale,attested=action.actual_human_attested,origin=action.origin)
        if action!=expected:raise ValueError('Stale source/notice/comparison resolution')


def reviewable_notes(case,analysis,index,report,current,findings,notes):
    check_resolutions(case,analysis,index,report,current,findings,notes)
    by={a.notice_index:a for a in getattr(analysis,'resolutions',()) if a.track==report.profile.mapping_type}
    return [{**n,'approval_blocked':False,'human_resolution':asdict(by[n['notice_index']]),'resolution_state':'resolved_by_focused_human_review'} if n['notice_index'] in by else n for n in notes]


def decision_ready(findings,notes):
    return not any(f.get('blocking',True) for f in findings) and all(not n['approval_blocked'] or n['final_review_available'] for n in notes)


def decision_notes(case,analysis,index,report,current,findings,notes,*,code,attested):
    notes=reviewable_notes(case,analysis,index,report,current,findings,notes)
    selected=next((x for x in selected_items(report,current) if x.candidate.loinc_num==code),None)
    out=[]
    for n in notes:
        if n['approval_blocked'] and n['final_review_available'] and selected:
            raw=next(p for p in analysis.snapshot.response.profiles if p.track==report.profile.mapping_type).notices[n['notice_index']]
            if not comparison_proof(raw,selected):raise ValueError('Selected candidate does not satisfy the notice constraint')
            source=next(x for x in n['source_proof'] if x.get('source_field') and x.get('text'))
            action=resolve(case,analysis,index,report,current,findings,notes,n['notice_index'],source_field=source['source_field'],quote=source['text'],
                rationale='Deliberate final review of the full displayed comment: it restates the source-proven constraint; no additional material concern remains.',attested=attested,origin='deliberate_decision_review')
            n={**n,'approval_blocked':False,'human_resolution':asdict(action),'resolution_state':'resolved_at_deliberate_final_review'}
        out.append(n)
    return out
