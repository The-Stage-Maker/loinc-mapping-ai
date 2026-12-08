"""Inactive exact-scope admission on the existing ledger; no SDK/network entry point."""
import json
from pathlib import Path
from typing import Literal

from pydantic import Field
from evaluation.contracts import Contract
from evaluation.dataset import sha256
from evaluation.live.authorization import history_digest, readonly_rows
from evaluation.quality.design import MODEL, ProposedSettings, Scheduled
from src.llm.usage import BudgetError, UsageLedger


class Grant(Contract):
    status: Literal['PROPOSED_NOT_APPROVED', 'APPROVED'] = 'PROPOSED_NOT_APPROVED'
    owner_record: str | None = None
    stage: Literal['pilot', 'remaining', 'review']
    plan_sha256: str
    historical_digest: str
    base_attempts: int = Field(ge=15, le=69)
    cumulative_ceiling: int = Field(ge=19, le=75)
    slots: list[Scheduled]
    # Review needs a later exact context/payload binding. It cannot be preapproved
    # as a wildcard while the D context is unobserved.
    context_bindings: dict[str, str] = Field(default_factory=dict)


def validate_grant(grant, settings, plan_path, *, consent=False):
    if grant.status != 'APPROVED' or not grant.owner_record or not consent:
        raise BudgetError('Separate exact owner grant and transfer consent required')
    if not settings.enabled or not settings.live_approved:
        raise BudgetError('Both live gates required')
    plan = json.loads(Path(plan_path).read_text())
    if sha256(Path(plan_path)) != grant.plan_sha256:
        raise BudgetError('Prospective plan changed')
    for rel, expected in plan['code_hashes'].items():
        if sha256(Path(plan_path).resolve().parents[2] / rel) != expected:
            raise BudgetError('Prepared implementation changed')
    expected = plan['stages'][grant.stage]
    if grant.base_attempts != expected['base_attempts'] or grant.cumulative_ceiling != expected['ceiling']:
        raise BudgetError('Exact stage count required')
    if [x.model_dump(mode='json') for x in grant.slots] != expected['slots']:
        raise BudgetError('Exact ordered task/case/track/payload scope required')
    if grant.historical_digest != plan['historical_digest']:
        raise BudgetError('Historical ledger binding changed')
    if grant.stage == 'review':
        raise BudgetError('Review is context-unobserved: future exact D binding approval required')
    if (settings.model != MODEL or settings.max_input_tokens != 16000 or settings.max_output_tokens != 8000
            or settings.budget_usd != 5 or settings.max_requests != grant.cumulative_ceiling
            or settings.input_usd_per_million != .75 or settings.output_usd_per_million != 4.5):
        raise BudgetError('Resource/model scope differs')
    return plan


def continuation(rows, outcomes):
    """Model mistakes are observations. Missing/critical outcomes stop admission."""
    if any(r['status'] == 'pending' for r in rows):
        raise BudgetError('Pending accounting; stop')
    for row in rows[15:]:
        outcome = outcomes.get(row['request_key'])
        if not outcome or outcome.get('request_key') != row['request_key']:
            raise BudgetError('Missing durable outcome; stop')
        if outcome.get('kind') not in ('completed', 'experimental_failure'):
            raise BudgetError('Critical or unclassified outcome; stop')
        if row.get('returned_model') not in (None, MODEL):
            raise BudgetError('Model mismatch; stop')
        if row.get('estimated_cost_usd') is None:
            raise BudgetError('New unknown usage: inspect accounting before continuing')
        cap = 45000 if abs(row.get('reserved_usd', 0) - .06975) < 1e-10 else 16000
        if (row.get('input_tokens') is None or row.get('output_tokens') is None
                or not 0 <= row['input_tokens'] <= cap or not 0 <= row['output_tokens'] <= 8000
                or row['estimated_cost_usd'] < 0
                or row['estimated_cost_usd'] > row.get('reserved_usd', 0) + 1e-12):
            raise BudgetError('Unexpected usage or reservation overrun; inspect before continuation')
        if outcome['kind'] == 'experimental_failure' and outcome.get('code') not in ('invalid', 'refusal', 'incomplete', 'grounding'):
            raise BudgetError('Unclassified failure requires owner review')
        if row['status'] not in ('success', 'failed'):
            raise BudgetError('Invalid accounting state')


class QualityLedger(UsageLedger):
    """Shared reserve/settlement with connection-local atomic exact-slot guard.

    Used with isolated temporary ledgers in this increment. Future live construction
    must occur only AFTER validate_grant. No production settings are changed here.
    """
    def __init__(self, path, slot, grant, outcomes, *, plan_path, consent=False):
        super().__init__(path)
        self.slot, self.grant, self.outcomes = slot, grant, outcomes
        self.plan_path, self.consent = plan_path, consent

    def reserve(self, key, settings, estimated_input, prompt_version, **kwargs):
        validate_grant(self.grant, settings, self.plan_path, consent=self.consent)
        if not settings.enabled or not settings.live_approved:
            raise BudgetError('Live gates disabled')
        if self.slot not in self.grant.slots or key != self.slot.request_key:
            raise BudgetError('Exact task/case fingerprint required')
        expected_bound = 45000 if self.slot.task == 'E' else 16000
        if (estimated_input > expected_bound or estimated_input < 0
                or settings.max_input_tokens != expected_bound or settings.max_output_tokens != 8000
                or settings.max_requests != self.grant.cumulative_ceiling or settings.budget_usd != 5
                or settings.model != MODEL or settings.input_usd_per_million != .75
                or settings.output_usd_per_million != 4.5):
            raise BudgetError('Proposed resource bounds differ')
        if kwargs.get('diagnostic_authorization_id') is not None:
            raise BudgetError('No diagnostic repeats or salted duplicate bypass')
        rows = readonly_rows(self.path)
        if history_digest(rows) != self.grant.historical_digest:
            raise BudgetError('Historical accounting changed')
        continuation(rows, self.outcomes)
        try:
            return super().reserve(key, settings, estimated_input, prompt_version, **kwargs)
        except Exception as exc:
            # sqlite trigger errors are intentionally converted to an admission error.
            import sqlite3
            if isinstance(exc, sqlite3.IntegrityError):
                raise BudgetError('Atomic exact order/attempt guard rejected request') from None
            raise

    def _connect(self):
        db = super()._connect()
        # TEMP trigger belongs only to this connection. It runs inside shared
        # reserve's BEGIN IMMEDIATE, so a concurrent writer cannot skip slot order.
        if self.slot.expected_previous_attempts is None:
            db.close()
            raise BudgetError('Attempt slot unbound')
        expected = int(self.slot.expected_previous_attempts)
        db.execute(f"""CREATE TEMP TRIGGER exact_slot BEFORE INSERT ON main.requests
            WHEN (SELECT count(*) FROM main.requests) != {expected}
            BEGIN SELECT RAISE(ABORT, 'exact attempt order'); END""")
        return db
