"""Independent source checks. No repair, reference answers or positive unknown evidence."""
import re
from dataclasses import dataclass,replace
from src.consistency import global_input_issues, assertion_issues, input_observations, observations, unit_hint_issues, incompatible, PATTERNS
from src.evidence_validation import quote_exists, EXPLICIT_SOURCES, _interpretation_supported
from src.semantic_comparison import canonical
from .contracts import Known,Unknown,Conflicted,Absence,Uncertainty,AXES

VERSION='semantic-evidence-v2.1'
ROLES={**EXPLICIT_SOURCES,'method_applicability':{'description','supporting_notes','method'}}


@dataclass(frozen=True)
class Finding:
    axis: str
    rule: str
    stage: str = 'evidence'
    blocking: bool = True


def scope_ok(assay,track,source,text):
    if assay.mapping_type!='both':
        if assay.mapping_type!=track:return False
        raw=getattr(assay,source,None)
        if not isinstance(raw,str) or not re.search(r'\[(?:order|result|shared)\]|\b(?:order request|result details)\s*:',raw,re.I):
            return True
    # Combined inputs require explicit local section/sentence scope. Unknown scope
    # is withheld; model-declared track alone is not proof. No reference labels used.
    raw=getattr(assay,source,None)
    if not isinstance(raw,str):
        return False
    other='result' if track=='order' else 'order'
    for block in re.finditer(r'\[(order|result|shared)\](.*?)\[/\1\]',raw,re.I|re.S):
        if text in block[2] and block[1].lower() in (track,'shared'):
            return True
    # Bounded labeled prose: a section runs until the next other-track label.
    labels=list(re.finditer(r'\b(order request|result details)\s*:',raw,re.I))
    for i,label in enumerate(labels):
        kind='order' if label[1].lower().startswith('order') else 'result'
        section=raw[label.end():labels[i+1].start() if i+1<len(labels) else len(raw)]
        if kind==track and text in section:
            return True
    # Unlabeled or mixed sentences/other structured fields remain unverified.
    return False


def quote_check(assay,track,axis,q,*,explicit=True):
    findings=[]
    if q.track!=track:findings.append(Finding(axis,'TRACK.QUOTE'))
    if explicit and q.source_field not in ROLES[axis]:findings.append(Finding(axis,'SOURCE.ROLE'))
    raw=getattr(assay,q.source_field,None)
    if isinstance(raw,list):
        anchor=q.item_index is not None and q.item_index<len(raw) and isinstance(raw[q.item_index],str) and q.text in raw[q.item_index]
    else:
        anchor=q.item_index is None and quote_exists(assay,q.source_field,q.text)
    if not anchor:findings.append(Finding(axis,'QUOTE.ANCHOR'))
    if not scope_ok(assay,track,q.source_field,q.text):findings.append(Finding(axis,'TRACK.UNVERIFIED_SCOPE'))
    return findings


def scoped_observations(assay,axis,track):
    if assay.mapping_type!='both':
        return input_observations(assay,axis)
    result=[]
    for field,raw in assay.model_dump().items():
        parts=raw if isinstance(raw,list) else [raw]
        if field=='mapping_type':continue
        for text in parts:
            if not isinstance(text,str):continue
            tagged=list(re.finditer(r'\[(order|result|shared)\](.*?)\[/\1\]',text,re.I|re.S))
            labels=list(re.finditer(r'\b(order request|result details)\s*:',text,re.I))
            segments=[]
            if tagged:
                for tag in tagged:
                    if tag[1].lower() in (track,'shared'):segments.append((tag[2],False))
                # Text outside scoped tags remains ambiguous, never silently shared.
                remainder=re.sub(r'\[(order|result|shared)\].*?\[/\1\]','',text,flags=re.I|re.S)
                if remainder.strip():segments.append((remainder,True))
            elif labels:
                if text[:labels[0].start()].strip():segments.append((text[:labels[0].start()],True))
                for i,label in enumerate(labels):
                    kind='order' if label[1].lower().startswith('order') else 'result'
                    if kind==track:segments.append((text[label.end():labels[i+1].start() if i+1<len(labels) else len(text)],False))
            else:segments=[(text,True)]
            for segment,unscoped in segments:
                result.extend(replace(o,possible=True) if unscoped else o for o in observations(axis,segment,field))
    return result


def input_findings(assay,track):
    if assay.mapping_type!='both':
        return [Finding(i.axis,i.rule_id) for i in global_input_issues(assay)]
    findings=[]
    for axis in PATTERNS:
        items=scoped_observations(assay,axis,track)
        if any(incompatible(axis,a.value,b.value) for a in items for b in items):
            findings.append(Finding(axis,'CONSISTENCY.INPUT'))
    return findings


def known_check(assay,track,axis,m):
    findings=quote_check(assay,track,axis,m.evidence,explicit=m.provenance=='explicit')
    q=m.evidence
    if m.provenance=='explicit':
        supported=(any(o.value==m.value and not o.possible for o in observations(axis,q.text,q.source_field))
                   if axis=='method_applicability' else _interpretation_supported(axis,m.value,q.text))
        if not supported:findings.append(Finding(axis,'VALUE.INTERPRETATION'))
    # Reuse bounded negation, modifier, qualification and consistency safeguards.
    if re.search(r'\b(?:not|no|unknown|maybe|possibly)\b[^.;\n]{0,30}'+re.escape(q.text),str(getattr(assay,q.source_field,'')),re.I):
        findings.append(Finding(axis,'QUOTE.NEGATION_CONTEXT'))
    if axis=='component' and re.search(re.escape(q.text)+r'[\^/.\-][\w]',str(getattr(assay,q.source_field,'')),re.I):
        findings.append(Finding(axis,'QUOTE.MODIFIER_CONTEXT'))
    signals=observations(axis,q.text,q.source_field)
    if any(o.possible for o in signals):findings.append(Finding(axis,'VALUE.QUALIFIED'))
    # Mixed both-track global signals cannot be used as definitive track evidence;
    # they still block affected fields conservatively, never create a hard conflict.
    for issue in assertion_issues(axis,m.value,m.provenance,signals+scoped_observations(assay,axis,track)):
        findings.append(Finding(axis,issue.rule_id))
    if axis=='property':
        findings += [Finding(axis,i.rule_id) for i in unit_hint_issues(m.value,assay.units)]
    return findings


def validate_profile(assay,profile):
    findings=input_findings(assay,profile.track)
    for axis,m in profile.by_axis().items():
        if isinstance(m,Known):
            findings+=known_check(assay,profile.track,axis,m)
        elif isinstance(m,Unknown) and isinstance(m.explanation,Absence):
            e=m.explanation
            if e.source_field not in ROLES[axis] or getattr(assay,e.source_field,None) not in (None,'',[]):
                findings.append(Finding(axis,'ABSENCE.NOT_OBSERVED'))
            if assay.mapping_type=='both':
                findings.append(Finding(axis,'TRACK.ABSENCE_SCOPE'))
        elif isinstance(m,Unknown) and isinstance(m.explanation,Uncertainty):
            q=m.explanation.evidence
            findings+=quote_check(assay,profile.track,axis,q)
            cues={'component':r'component|analyte','property':r'property|quantity','time_aspect':r'tim|duration',
                  'system':r'specimen|system|matrix','scale':r'scale|format','method':r'method',
                  'method_applicability':r'method'}
            if not re.search(cues[axis],q.text,re.I) or not re.search(r'\b(?:unspecified|unknown|not specified|not provided|not known|does not specify|uncertain)\b',q.text,re.I):
                findings.append(Finding(axis,'UNCERTAINTY.MEANING'))
        elif isinstance(m,Conflicted):
            for a in m.assertions:findings+=known_check(assay,profile.track,axis,a)
            values=[a.value if axis=='method_applicability' else canonical(axis,a.value) for a in m.assertions]
            if not any(a is not None and b is not None and incompatible(axis,a,b) for a in values for b in values):
                findings.append(Finding(axis,'CONFLICT.UNESTABLISHED'))
            findings.append(Finding(axis,'CONFLICT.UNRESOLVED'))
    return list(dict.fromkeys(findings))


def specificity_findings(assay,profile):
    """Bounded category guards; never replace a model value with an answer."""
    result=[]
    for axis,m in profile.by_axis().items():
        if not isinstance(m,Known):continue
        if axis=='component' and re.search(r'\b(?:mass concentration|substance concentration|molar concentration|point in time|quantitative)\b',m.value,re.I):
            result.append(Finding(axis,'AXIS.COMPONENT_CATEGORY'))
        if axis=='property' and m.value.casefold().strip() in {'concentration','quantity','amount','level','measurement'}:
            result.append(Finding(axis,'AXIS.PROPERTY_UNDERSPECIFIED'))
    return result


_legacy_validate_profile=validate_profile

def validate_profile(assay,profile):
    return list(dict.fromkeys(_legacy_validate_profile(assay,profile)+specificity_findings(assay,profile)))


def conflict_evidence(assay,profile):
    """Independent opposing observations, explicitly not model-extracted assertions."""
    result=[]
    for axis in PATTERNS:
        items=scoped_observations(assay,axis,profile.track)
        opposed=[o for o in items if any(incompatible(axis,o.value,x.value) for x in items)]
        if opposed:
            result.append({'axis':axis,'origin':'independently detected; not model extraction',
                'model_state':profile.by_axis()[axis].state,
                'assertions':[{'value':o.value,'source_field':o.source_field,'quote':o.text,'possible':o.possible} for o in opposed]})
    return result
