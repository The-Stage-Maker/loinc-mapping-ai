"""Eligibility guard independent of numeric scores and lexical retrieval."""
from src.scoring_models import HardConflict, SemanticAxisComparison
from src.semantic_comparison import HARD_RULES


def confirmed_conflicts(comparisons: list[SemanticAxisComparison]) -> list[HardConflict]:
    return [HardConflict(axis=item.axis, rule_id=item.rule_id, reason=item.explanation)
            for item in comparisons if item.state == 'CONFLICT'
            and item.local.provenance == 'explicit' and item.rule_id in HARD_RULES]
