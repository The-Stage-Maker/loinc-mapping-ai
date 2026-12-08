"""Display-only classifications. Never changes evidence, eligibility or scoring."""
from src.scoring_models import AXES

VERSION='candidate-presentation-v1'
ELIGIBLE='Eligible for human review'
PENDING='Strongly supported discovery — consideration review needed'
UNRESOLVED='Essential compatibility unresolved'
INCOMPATIBLE='Confirmed incompatible'
UNVERIFIED='Unverified lexical record'
NON_ACTIVE='Non-ACTIVE — expert investigation'


def category(item, *, verified: bool, approval_blocked: bool) -> str:
    if item.candidate.status!='ACTIVE':return NON_ACTIVE
    if item.hard_conflicts:return INCOMPATIBLE
    if not verified:return UNVERIFIED
    # Absence of hard conflicts is insufficient. Reuse the existing full eligibility gate.
    if not item.eligible_for_shortlist:return UNRESOLVED
    return PENDING if approval_blocked else ELIGIBLE


def suitable(items, *, current_code=None, limit=5):
    """Display selection only: retain the underlying pool/ranking/shortlist unchanged."""
    return [x for x in items if x.candidate.loinc_num!=current_code and x.eligible_for_shortlist
            and not x.hard_conflicts and x.candidate.status=='ACTIVE'][:limit]


def meaning_text(meaning, axis):
    if meaning.state=='conflicted':return 'Conflicted'
    if meaning.state=='unknown':return 'Applicability unknown' if axis=='method_applicability' else 'Unknown'
    if axis=='method_applicability':
        return {'yes':'Clinically distinguishing','no':'Not clinically distinguishing'}.get(meaning.value,'Applicability unknown')
    return meaning.value


def evidence_status(meaning, *, checked=False, blocked=False):
    if meaning.state=='conflicted':return 'Conflicted — clarification required'
    if meaning.state=='unknown':return 'Unknown'
    if blocked:return 'Unsupported or inconsistent — clarification required'
    if meaning.provenance=='inferred':return 'Human-reviewed inference' if checked else 'Inferred — unreviewed'
    return 'Human-reviewed explicit evidence' if checked else 'Explicitly supported — unreviewed'
