"""Quoted evidence integrity and bounded consistency; quotation is not proof."""
import re
import unicodedata

from src.consistency import (PATTERNS, ValidationIssue, assertion_issues, global_input_issues,
                             input_observations, observations, unit_hint_issues)
from src.models import AssayInput, AssaySemanticProfile
from src.scoring_models import AXES
from src.semantic_comparison import canonical


def normalized_quote(text: str) -> str:
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())


def quote_exists(assay: AssayInput, source: str | None, quote: str | None) -> bool:
    if source not in AssayInput.model_fields or not quote or not quote.strip():
        return False
    raw=getattr(assay,source)
    parts=raw if isinstance(raw,list) else [raw]
    return any(isinstance(part,str) and normalized_quote(quote) in normalized_quote(part) for part in parts)


def _interpretation_supported(axis: str, value: str, quote: str) -> bool:
    if re.search(r'(?<!\w)'+re.escape(normalized_quote(value))+r'(?!\w)',normalized_quote(quote)):
        return True
    expected=canonical(axis,value)
    return expected is not None and (canonical(axis,quote)==expected or
        any(item.value==expected for item in observations(axis,quote,'quoted evidence') if not item.possible))


EXPLICIT_SOURCES={
    'component': {'component_hint','local_name','description','supporting_notes'},
    'property': {'description','supporting_notes'},
    'time_aspect': {'collection_timing','description','supporting_notes'},
    'system': {'specimen','description','supporting_notes'},
    'scale': {'result_format','description','supporting_notes','typical_answers'},
    'method': {'method','description','supporting_notes'},
}


def validate_evidence(assay: AssayInput, profile: AssaySemanticProfile) -> list[ValidationIssue]:
    issues=global_input_issues(assay)
    evidence={item.field_name:item for item in profile.evidence}
    for axis in AXES:
        item=evidence.get(axis)
        value=getattr(profile,axis)
        if item is None or item.extracted_value!=value:
            issues.append(ValidationIssue(axis,'unsupported_evidence','EVIDENCE.INCOMPLETE','Missing or inconsistent axis evidence.'))
            continue
        if item.inference_type=='unknown':
            if value is not None or any([item.source_field,item.supporting_text,item.inference_rationale]):
                issues.append(ValidationIssue(axis,'unsupported_evidence','EVIDENCE.UNKNOWN','Unknown axes must not assert evidence.'))
            continue
        if not quote_exists(assay,item.source_field,item.supporting_text):
            issues.append(ValidationIssue(axis,'unsupported_evidence','EVIDENCE.QUOTE',
                f'{axis}: source field is absent or quoted text does not occur in that input field.'))
        if item.inference_type=='inferred' and not (item.inference_rationale or '').strip():
            issues.append(ValidationIssue(axis,'unsupported_evidence','EVIDENCE.RATIONALE','Inference requires a rationale.'))
        if item.inference_type=='explicit' and item.source_field not in EXPLICIT_SOURCES[axis]:
            issues.append(ValidationIssue(axis,'unsupported_evidence','EVIDENCE.FIELD_ROLE',
                'This source field cannot independently establish the claimed explicit axis; provide appropriate evidence or a justified inference.'))
        raw_source=getattr(assay,item.source_field,None) if item.source_field in AssayInput.model_fields else None
        source_parts=raw_source if isinstance(raw_source,list) else [raw_source]
        if item.supporting_text and any(isinstance(text,str) and re.search(r'\b(?:not|no|unknown|maybe|possibly)\b[^.;\n]{0,30}'+re.escape(normalized_quote(item.supporting_text)),normalized_quote(text)) for text in source_parts):
            issues.append(ValidationIssue(axis,'possible_inconsistency','EVIDENCE.QUOTE_CONTEXT',
                'A quoted substring may omit a preceding qualifier or negation; clarify the full source context.'))
        if axis=='component' and item.supporting_text and any(isinstance(text,str) and re.search(re.escape(item.supporting_text)+r'[\^/.\-][\w]',text,re.IGNORECASE) for text in source_parts):
            issues.append(ValidationIssue(axis,'possible_inconsistency','EVIDENCE.MODIFIER_CONTEXT',
                'The quote may omit a meaningful adjacent component modifier; review the complete component.'))
        if value and item.inference_type=='explicit' and not _interpretation_supported(axis,value,item.supporting_text or ''):
            issues.append(ValidationIssue(axis,'unsupported_evidence','EVIDENCE.INTERPRETATION',
                f'{axis}: the bounded validator cannot establish this explicit interpretation; clarify or mark a justified inference.'))
        if value:
            signals=observations(axis,item.supporting_text or '',item.source_field or '')
            if any(o.possible for o in signals) or re.search(r'\b(?:not|no|unknown|maybe|possibly)\b.{0,20}'+re.escape(value),item.supporting_text or '',re.IGNORECASE):
                issues.append(ValidationIssue(axis,'possible_inconsistency','EVIDENCE.QUALIFIED_ASSERTION',
                    'Quoted evidence contains a qualifier/negation or a nondefinitive clue; clarify the interpretation.'))
        issues.extend(assertion_issues(axis,value,item.inference_type,
            observations(axis,item.supporting_text or '',item.source_field or '')+input_observations(assay,axis)))
        if axis=='component' and assay.component_hint and item.source_field=='component_hint' and value:
            left,right=canonical(axis,value),canonical(axis,assay.component_hint)
            if normalized_quote(value)!=normalized_quote(assay.component_hint) and not (left and left==right):
                issues.append(ValidationIssue(axis,'possible_inconsistency','CONSISTENCY.COMPONENT_DETAIL',
                    'Component hint differs from the full extracted value; preserve modifiers and clarify.'))
    issues.extend(unit_hint_issues(profile.property,assay.units))
    method=profile.method_applicability
    if method.distinguishing!='unknown':
        if method.inference_type=='explicit' and method.source_field not in {'description','supporting_notes','method'}:
            issues.append(ValidationIssue('method_applicability','unsupported_evidence','EVIDENCE.METHOD_FIELD_ROLE',
                'Instrument/reagent names and unrelated fields do not establish explicit clinical method applicability.'))
        if not quote_exists(assay,method.source_field,method.supporting_text):
            issues.append(ValidationIssue('method_applicability','unsupported_evidence','EVIDENCE.METHOD_QUOTE',
                'Method applicability quote must occur in its referenced original input field.'))
        signals=observations('method_applicability',method.supporting_text or '',method.source_field or '')
        if method.inference_type=='explicit' and not any(o.value==method.distinguishing and not o.possible for o in signals):
            issues.append(ValidationIssue('method_applicability','unsupported_evidence','EVIDENCE.METHOD_MEANING',
                'No bounded explicit method-applicability statement recognized; clarification is required.'))
        issues.extend(assertion_issues('method_applicability',method.distinguishing,method.inference_type,
            signals+input_observations(assay,'method_applicability')))
    # Stable de-duplication keeps repeated quote/global checks readable.
    return list(dict.fromkeys(issues))
