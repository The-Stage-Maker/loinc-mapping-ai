"""Bounded assertion checks, not general natural-language contradiction detection."""
import re
from dataclasses import dataclass

from src.models import AssayInput
from src.scoring_models import AXES, ComparisonProfile
from src.semantic_comparison import RULES, canonical


@dataclass(frozen=True)
class Observation:
    axis: str
    value: str
    source_field: str
    text: str
    possible: bool = False


@dataclass(frozen=True)
class ValidationIssue:
    axis: str
    severity: str
    rule_id: str
    message: str
    evidence: tuple[Observation, ...] = ()


PATTERNS = {
    'property': [('MCnc',r'\b(?:mass concentration|MCnc)\b'),('SCnc',r'\b(?:substance concentration|molar concentration|SCnc)\b')],
    'scale': [('Qn',r'\b(?:quantitative|Qn)\b'),('Ord',r'\b(?:ordinal|Ord)\b')],
    'time_aspect': [('Pt',r'\b(?:point[- ]in[- ]time|Pt)\b'),('24H',r'\b(?:24[- ]?hours?|24\s*H)\b')],
    'system': [('Bld',r'\bwhole blood\b|\bBld\b'),('Ser/Plas',r'\bserum\s*(?:or|/)\s*plasma\b|\bSer/Plas\b'),
               ('Ser',r'\bserum\b|\bSer\b'),('Plas',r'\bplasma\b|\bPlas\b'),('Urine',r'\burine\b'),('CSF',r'\b(?:cerebrospinal fluid|CSF)\b')],
    'method_applicability': [('no',r'\bmethod (?:is |is explicitly )?not clinically distinguishing\b'),
                             ('yes',r'\bmethod (?:is |is explicitly )?clinically distinguishing\b')],
}


def observations(axis: str, text: str, field: str) -> list[Observation]:
    result=[]
    for value,pattern in PATTERNS.get(axis,[]):
        for match in re.finditer(pattern,text,re.IGNORECASE):
            if axis=='system' and value in {'Ser','Plas'} and re.search(r'serum\s*(?:or|/)\s*plasma|Ser/Plas',text,re.IGNORECASE):
                continue
            prefix=re.split(r'[.;\n]',text[:match.start()])[-1][-35:]
            possible=bool(re.search(r'\b(?:not|no|non|maybe|possibly|unknown|uncertain|unspecified)\b',prefix,re.IGNORECASE))
            result.append(Observation(axis,value,field,text,possible))
    if axis=='scale' and re.search(r'\bnumeric\b',text,re.IGNORECASE) and not any(o.value=='Qn' for o in result):
        result.append(Observation(axis,'Qn',field,text,True))
    return result


def incompatible(axis: str, left: str, right: str) -> bool:
    if left==right:
        return False
    if axis=='system':
        return any({left,right}==set(pair) for pair in RULES['system_conflicts'])
    return axis in {'property','scale','time_aspect','method_applicability'}


def assertion_issues(axis: str, claimed: str | None, provenance: str,
                     items: list[Observation]) -> list[ValidationIssue]:
    if not claimed:
        return []
    normalized=canonical(axis,claimed) if axis in AXES else claimed
    if normalized is None:
        return []
    result=[]
    for item in items:
        if incompatible(axis,normalized,item.value):
            severity='confirmed_contradiction' if provenance=='explicit' and not item.possible else 'possible_inconsistency'
            result.append(ValidationIssue(axis,severity,'CONSISTENCY.ASSERTION',
                f'{axis}: {claimed!r} disagrees with the cited assertion {item.value!r}; clarify instead of confirming.',(item,)))
    return result


def input_observations(assay: AssayInput, axis: str) -> list[Observation]:
    result=[]
    for field,raw in assay.model_dump().items():
        values=raw if isinstance(raw,list) else [raw]
        for value in values:
            if isinstance(value,str) and field!='mapping_type':
                result.extend(observations(axis,value,field))
    return result


def global_input_issues(assay: AssayInput) -> list[ValidationIssue]:
    issues=[]
    for axis in PATTERNS:
        items=input_observations(assay,axis)
        for index,first in enumerate(items):
            for second in items[index+1:]:
                if incompatible(axis,first.value,second.value):
                    severity='possible_inconsistency' if first.possible or second.possible or assay.mapping_type=='both' else 'confirmed_contradiction'
                    issues.append(ValidationIssue(axis,severity,'CONSISTENCY.INPUT',
                        f'{axis}: conflicting recognizable input assertions require clarification.',(first,second)))
                    break
            if any(i.axis==axis for i in issues):
                break
    return issues


def unit_hint_issues(property_value: str | None, units: str | None) -> list[ValidationIssue]:
    code=canonical('property',property_value or '')
    hint={'mg/dl':'MCnc','mg/l':'MCnc','mmol/l':'SCnc','mol/l':'SCnc'}.get((units or '').strip().casefold())
    if code and hint and code!=hint:
        return [ValidationIssue('property','possible_inconsistency','CONSISTENCY.UNIT_CLUE',
            'Units suggest a different Property, but do not prove it; clarify the intended quantity.',
            (Observation('property',hint,'units',units or '',True),))]
    return []


def manual_consistency_issues(profile: ComparisonProfile) -> list[ValidationIssue]:
    """Relevant guard for existing manual fallback, without changing score rules."""
    issues=[]
    for axis in AXES:
        evidence=getattr(profile,axis)
        signals=observations(axis,evidence.supporting_text,evidence.source)
        issues.extend(assertion_issues(axis,evidence.value,evidence.provenance,signals))
        if any(signal.possible for signal in signals):
            issues.append(ValidationIssue(axis,'possible_inconsistency','CONSISTENCY.QUALIFIED_EVIDENCE',
                'Qualified or nondefinitive supporting evidence needs clarification.',tuple(signals)))
        if axis=='property':
            units=re.search(r'\b(?:mg/dL|mg/L|mmol/L|mol/L)\b',evidence.supporting_text,re.IGNORECASE)
            if units:
                issues.extend(unit_hint_issues(evidence.value,units.group()))
    if profile.method_distinguishing!='unknown':
        issues.extend(assertion_issues('method_applicability',profile.method_distinguishing,'explicit',
            observations('method_applicability',profile.method_context_evidence,'Manual method applicability evidence')))
    return issues
