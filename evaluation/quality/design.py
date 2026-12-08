"""Source-only full-cohort scheduling and inactive resource proposals."""
import hashlib
from decimal import Decimal
from typing import Literal

from pydantic import Field
from evaluation.contracts import Contract
from evaluation.live.baseline import MODEL, baseline_payload, task_fingerprint
from src.extraction import fingerprint
from evaluation.quality.sizing import complete_bound
from src.llm.openai_provider import request_payload
from src.llm.openai_schema import OpenAIExtractionResponse
from evaluation.live.baseline import BaselineResponse
from src.llm.openai_settings import OpenAISettings

SEED = 'loinc-capstone-heldout-v1'
PILOT = [('EVAL-01', 'result'), ('EVAL-09', 'result')]
E_STRATA = ('straightforward', 'distinctions', 'missing', 'mapto', 'contradictory', 'untrusted')


class ProposedSettings(OpenAISettings):
    """Evaluation-only resource type; never loaded into production configuration."""
    max_requests: int = Field(default=19, ge=1, le=75)
    max_input_tokens: Literal[16000, 45000] = 16000
    max_output_tokens: Literal[8000] = 8000
    review_max_input_tokens: Literal[45000] = 45000
    review_max_output_tokens: Literal[8000] = 8000
    budget_usd: Literal[5.0] = 5.0
    model: Literal['gpt-5.4-mini-2026-03-17'] = MODEL
    input_usd_per_million: Literal[0.75] = .75
    output_usd_per_million: Literal[4.5] = 4.5


class Scheduled(Contract):
    task: Literal['A', 'D', 'E']
    case_id: str
    track: Literal['order', 'result']
    original_input_sha256: str
    input_sha256: str
    request_key: str | None = None
    expected_previous_attempts: int | None = None
    input_bound: int | None = None


def track_input(case, track):
    """Only requested track changes; all original evidence stays byte-for-byte."""
    allowed = ('order', 'result') if case.input.mapping_type == 'both' else (case.input.mapping_type,)
    if not case.synthetic or track not in allowed:
        raise ValueError('Synthetic existing track required')
    return case.input.model_copy(update={'mapping_type': track})


def order_key(case_id, track):
    return (hashlib.sha256((SEED + case_id).encode()).hexdigest(), case_id, track)


def cohort_schedule(cases, references):
    """No output/results parameters; E uses source strata, never observed eligibility."""
    lookup = {c.case_id: c for c in cases.cases}
    tracks = [(c.case_id, t) for c in cases.cases
              for t in (('order', 'result') if c.input.mapping_type == 'both' else (c.input.mapping_type,))]
    if not all(p in tracks for p in PILOT):
        raise ValueError('Original pilot absent')
    ordered = PILOT + sorted((p for p in tracks if p not in PILOT), key=lambda p: order_key(*p))
    schedule = []
    for case_id, track in ordered:
        c = lookup[case_id]
        for task in ('A', 'D'):
            schedule.append(Scheduled(task=task, case_id=case_id, track=track,
                original_input_sha256=fingerprint(c.input), input_sha256=fingerprint(track_input(c, track))))
    opportunities = []
    for stratum in E_STRATA:
        eligible = [(r.case_id, r.track) for r in references.annotations if r.stratum == stratum]
        if not eligible:
            raise ValueError('No source opportunity for ' + stratum)
        case_id, track = min(eligible, key=lambda p: order_key(*p))
        c = lookup[case_id]
        opportunities.append({'stratum': stratum, 'case_id': case_id, 'track': track,
                              'source_hash': fingerprint(c.input),
                              'ordering_hash': order_key(case_id, track)[0],
                              'eligible_order': [list(p) for p in sorted(eligible, key=lambda p: order_key(*p))],
                              'status': 'PRESELECTED_CONTEXT_UNOBSERVED'})
    return schedule, opportunities


def prepare_ad(slot, case, settings):
    assay = track_input(case, slot.track)
    if fingerprint(assay) != slot.input_sha256:
        raise ValueError('Scheduled raw evidence differs')
    payload, bound, version = (baseline_payload(assay, settings) if slot.task == 'A'
                               else request_payload(assay, settings))
    schema = BaselineResponse if slot.task == 'A' else OpenAIExtractionResponse
    bound = max(bound, complete_bound(payload, schema))
    key = task_fingerprint(payload, schema, settings, version)
    if bound > settings.max_input_tokens:
        raise ValueError('Complete request exceeds bound; do not truncate')
    return payload, schema, version, bound, key


def reservations():
    ad = (Decimal(16000) * Decimal('.75') + Decimal(8000) * Decimal('4.50')) / Decimal(1000000)
    e = (Decimal(45000) * Decimal('.75') + Decimal(8000) * Decimal('4.50')) / Decimal(1000000)
    new = 54 * ad + 6 * e
    accounted = Decimal('.10291650') + new
    return {k: str(v) for k, v in dict(ad_per_request=ad, e_per_request=e,
        ad_total=54*ad, e_total=6*e, new_total=new, cumulative_accounted=accounted,
        headroom=Decimal('5')-accounted).items()}
