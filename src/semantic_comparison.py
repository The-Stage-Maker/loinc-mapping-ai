"""Conservative axis comparison, without lexical similarity or score weights."""
import json
import re
from pathlib import Path

from src.models import Axis, Candidate
from src.scoring_models import ComparisonProfile, SemanticAxisComparison, State

RULES = json.loads(Path(__file__).with_name('semantic_rules.json').read_text(encoding='utf-8'))
RULES_VERSION: str = RULES['version']
SOURCES = RULES['sources']
AXIS_SOURCE = {'component': 'structure', 'property': 'property', 'time_aspect': 'time',
               'system': 'structure', 'scale': 'structure', 'method': 'mapping'}
HARD_RULES = {'COMP.KNOWN_DIFFERENT', 'PROP.MCNC_SCNC', 'TIME.DISTINCT_CODED',
              'SYS.DISJOINT', 'SCALE.DISJOINT', 'METHOD.REQUIRES_SPECIFIC',
              'METHOD.DISTINGUISHING_PAIR'}


def canonical(axis: Axis, value: str) -> str | None:
    """Whole-field aliases only; punctuation/modifiers are never removed."""
    result = RULES['aliases'][axis].get(value.strip().casefold())
    if result is None and axis == 'time_aspect' and re.fullmatch(r'[1-9][0-9]*[SMHW]', value.strip()):
        result = value.strip()
    return result


def _listed_pair(key: str, left: str | None, right: str | None) -> bool:
    return any({left, right} == set(pair) for pair in RULES[key])


def compare_axis(profile: ComparisonProfile, candidate: Candidate, axis: Axis) -> SemanticAxisComparison:
    local = getattr(profile, axis)
    official = getattr(candidate, axis)
    url = SOURCES[AXIS_SOURCE[axis]]

    def result(state: State, rule: str, explanation: str) -> SemanticAxisComparison:
        if state == 'CONFLICT' and local.provenance != 'explicit':
            state = 'UNKNOWN'
            explanation = 'Inferred evidence suggests an incompatibility but cannot confirm it. ' + explanation
            rule = 'INFERRED.UNCONFIRMED.' + rule
        return SemanticAxisComparison(
            axis=axis, local=local, candidate_value=official, state=state,
            rule_id=rule, explanation=explanation, rule_sources=[url],
            rule_basis='Provisional project decision policy grounded in cited terminology definitions.',
            candidate_source=f'Official local LOINC {candidate.loinc_version}, {candidate.loinc_num}, axis {axis}',
            context_evidence=profile.method_context_evidence if axis == 'method' else '',
        )

    if local.provenance == 'unknown' or local.value is None:
        return result('UNKNOWN', 'EV.LOCAL_MISSING', 'Local axis is not established; no default value is assumed.')
    value = local.value.strip()
    other = (official or '').strip()
    if value.casefold() in {'-', 'xxx', '?', 'unknown', 'unspecified', 'not known', 'n/a'} or (axis != 'method' and other in {'', '-', 'XXX', '?'}):
        return result('UNKNOWN', 'EV.PLACEHOLDER', 'A placeholder is not evidence of an axis match or a wildcard.')
    if axis == 'system' and (value.casefold() == 'blood' or other.casefold() == 'blood'):
        return result('UNKNOWN', 'SYS.UNSPECIFIED_BLOOD', 'Generic blood does not establish whole blood, serum, or plasma.')
    left, right = canonical(axis, value), canonical(axis, other)
    if axis == 'method' and not other:
        if profile.method_distinguishing == 'no' and left is not None:
            return result('COMPATIBLE', 'METHOD.METHODLESS_COMPATIBLE',
                          'Official term is methodless; explicit applicability evidence says the local method does not distinguish reportable meaning.')
        if profile.method_distinguishing == 'yes' and left is not None and left != '__METHODLESS__':
            return result('CONFLICT', 'METHOD.REQUIRES_SPECIFIC',
                          'Explicit evidence requires a clinically distinguishing specific method; the official methodless term does not express it.')
        return result('UNKNOWN', 'METHOD.METHODLESS_UNRESOLVED',
                      'A methodless official term is not a missing source value; local method applicability must be established.')
    if value == other:
        return result('MATCH', 'AXIS.EXACT_FULL', 'Complete axis values are identical; all modifiers are retained.')
    if left is not None and left == right:
        return result('MATCH', 'AXIS.WHOLE_FIELD_ALIAS', 'Complete values resolve through the documented whole-field alias table.')
    if axis == 'component' and left is not None and right is not None:
        return result('CONFLICT', 'COMP.KNOWN_DIFFERENT', 'The bounded catalog identifies different confirmed simple components.')
    if axis == 'property' and _listed_pair('property_conflicts', left, right):
        return result('CONFLICT', 'PROP.MCNC_SCNC', 'Mass concentration and substance concentration are distinct properties; units were not used to infer either.')
    if axis == 'time_aspect' and left and right and left != right:
        if (left == 'Pt' or re.fullmatch(r'[1-9][0-9]*[SMHW]', left)) and (right == 'Pt' or re.fullmatch(r'[1-9][0-9]*[SMHW]', right)):
            return result('CONFLICT', 'TIME.DISTINCT_CODED', 'Explicit semantic time codes distinguish point/interval or different coded intervals; actual collection durations are not recoded.')
    if axis == 'system':
        if left in {'Ser', 'Plas'} and right == 'Ser/Plas':
            return result('COMPATIBLE', 'SYS.SER_PLAS', 'A specified serum/plasma fraction is within the official combined system; reverse narrowing is not assumed.')
        if _listed_pair('system_conflicts', left, right):
            return result('CONFLICT', 'SYS.DISJOINT', 'The bounded specimen table establishes incompatible systems, retaining whole blood/fraction distinctions.')
    if axis == 'scale' and _listed_pair('scale_conflicts', left, right):
        return result('CONFLICT', 'SCALE.DISJOINT', 'Confirmed quantitative, ordinal, or nominal meanings differ according to the bounded scale conflict table.')
    if axis == 'method' and profile.method_distinguishing == 'yes' and _listed_pair('method_conflicts', left, right):
        return result('CONFLICT', 'METHOD.DISTINGUISHING_PAIR',
                      'A documented distinct-method pair and explicit clinical-significance evidence establish a method conflict.')
    return result('UNKNOWN', 'REL.UNESTABLISHED',
                  'No safe equivalence or incompatibility rule is available; unequal strings and lexical similarity are insufficient.')
