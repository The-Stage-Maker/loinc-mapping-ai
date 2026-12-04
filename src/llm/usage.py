"""Private local SQLite ledger: atomic reservation, durable deduplication, no text/key logs."""
import sqlite3
import re
import secrets
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


class BudgetError(ValueError):
    pass


class UsageLedger:
    def __init__(self, path: Path):
        self.path = path

    def _connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('''CREATE TABLE IF NOT EXISTS requests (
            request_key TEXT PRIMARY KEY, attempted_at TEXT NOT NULL,
            status TEXT NOT NULL, requested_model TEXT NOT NULL, returned_model TEXT,
            prompt_version TEXT NOT NULL, estimated_input_tokens INTEGER NOT NULL,
            reserved_usd REAL NOT NULL, input_rate REAL NOT NULL, output_rate REAL NOT NULL,
            input_tokens INTEGER, output_tokens INTEGER, reasoning_tokens INTEGER,
            cached_tokens INTEGER, estimated_cost_usd REAL, latency_seconds REAL,
            error_code TEXT)''')
        return db

    def authorize_diagnostic_repeat(self, parent_key: str, request_fingerprint: str, *, reason: str) -> str:
        """Explicit local owner action only; no network, no automatic grants or re-grants."""
        if (not re.fullmatch('[0-9a-f]{64}',parent_key) or request_fingerprint!=parent_key
                or reason!='investigate_parsing_failure'):
            raise BudgetError('Diagnostic authorization must identify the exact failed fingerprint and approved reason.')
        authorization_id='diag_'+uuid.uuid4().hex
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            parent=db.execute('SELECT status,error_code FROM requests WHERE request_key=?',(parent_key,)).fetchone()
            if parent is None or parent['status']!='failed' or parent['error_code']!='invalid':
                raise BudgetError('Only a recorded failed parsing request can receive this diagnostic authorization.')
            db.execute('''CREATE TABLE IF NOT EXISTS diagnostic_authorizations (
                authorization_id TEXT PRIMARY KEY, parent_request_key TEXT NOT NULL UNIQUE,
                request_fingerprint TEXT NOT NULL CHECK(request_fingerprint=parent_request_key),
                reason TEXT NOT NULL CHECK(reason='investigate_parsing_failure'),
                created_at TEXT NOT NULL, consumed_at TEXT, repeat_request_key TEXT UNIQUE,
                max_reservation_usd REAL NOT NULL CHECK(max_reservation_usd>0 AND max_reservation_usd<=0.024),
                CHECK((consumed_at IS NULL AND repeat_request_key IS NULL) OR (consumed_at IS NOT NULL AND repeat_request_key IS NOT NULL)),
                FOREIGN KEY(parent_request_key) REFERENCES requests(request_key),
                FOREIGN KEY(repeat_request_key) REFERENCES requests(request_key))''')
            if db.execute('SELECT 1 FROM diagnostic_authorizations WHERE parent_request_key=?',(parent_key,)).fetchone():
                raise BudgetError('An authorization already exists for that parent; it cannot be renewed or overwritten.')
            db.execute('INSERT INTO diagnostic_authorizations VALUES (?,?,?,?,?,?,?,?)',
                (authorization_id,parent_key,request_fingerprint,reason,datetime.now(timezone.utc).isoformat(),None,None,.024))
        return authorization_id

    def authorization_status(self, authorization_id: str):
        if not self.path.exists():return None
        with closing(self._connect()) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='diagnostic_authorizations'").fetchone():return None
            row=db.execute('SELECT * FROM diagnostic_authorizations WHERE authorization_id=?',(authorization_id,)).fetchone()
        return dict(row) if row else None

    def reserve(self, key, settings, estimated_input, prompt_version, *, diagnostic_authorization_id=None):
        reserve = (settings.max_input_tokens * settings.input_usd_per_million +
                   settings.max_output_tokens * settings.output_usd_per_million) / 1_000_000
        with closing(self._connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            authorization=None
            attempt_key=key  # ordinary requests remain deduplicated by canonical fingerprint
            if diagnostic_authorization_id is None:
                if db.execute('SELECT 1 FROM requests WHERE request_key=?', (key,)).fetchone():
                    raise BudgetError('Duplicate request blocked. A previous attempt already exists; inspect local usage or use manual fallback.')
            else:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='diagnostic_authorizations'").fetchone():
                    raise BudgetError('No diagnostic authorization exists.')
                authorization=db.execute('SELECT * FROM diagnostic_authorizations WHERE authorization_id=?',(diagnostic_authorization_id,)).fetchone()
                if (authorization is None or authorization['consumed_at'] is not None or authorization['parent_request_key']!=key
                        or authorization['request_fingerprint']!=key or authorization['reason']!='investigate_parsing_failure'):
                    raise BudgetError('Diagnostic authorization is absent, consumed or does not match this request.')
                parent=db.execute('SELECT * FROM requests WHERE request_key=?',(key,)).fetchone()
                if (parent is None or parent['status']!='failed' or parent['error_code']!='invalid'
                        or parent['requested_model']!=settings.model or parent['prompt_version']!=prompt_version
                        or reserve>authorization['max_reservation_usd']+1e-12):
                    raise BudgetError('Diagnostic authorization does not match the failed request or reservation limit.')
                # A distinct attempt identifier, NOT an altered request fingerprint.
                # The canonical fingerprint and parent relationship remain in the audit table.
                attempt_key=secrets.token_hex(32)
            count, spent = db.execute('SELECT count(*), coalesce(sum(coalesce(estimated_cost_usd,reserved_usd)),0) FROM requests').fetchone()
            if count >= settings.max_requests or spent + reserve > settings.budget_usd + 1e-12:
                raise BudgetError('Local request or estimated spending limit reached. No request sent; use Mock Mode or manual fallback.')
            db.execute('INSERT INTO requests (request_key,attempted_at,status,requested_model,prompt_version,estimated_input_tokens,reserved_usd,input_rate,output_rate) VALUES (?,?,?,?,?,?,?,?,?)',
                       (attempt_key, datetime.now(timezone.utc).isoformat(), 'pending', settings.model,
                        prompt_version, estimated_input, reserve, settings.input_usd_per_million,
                        settings.output_usd_per_million))
            if authorization is not None:
                changed=db.execute('UPDATE diagnostic_authorizations SET consumed_at=?,repeat_request_key=? WHERE authorization_id=? AND consumed_at IS NULL',
                    (datetime.now(timezone.utc).isoformat(),attempt_key,diagnostic_authorization_id)).rowcount
                if changed!=1:raise BudgetError('Authorization consumption failed; no request may be sent.')
        return attempt_key

    def finish(self, key, *, status, returned_model=None, usage=None, latency=0, error_code=None):
        usage = usage or {}
        with closing(self._connect()) as db, db:
            row = db.execute('SELECT * FROM requests WHERE request_key=?', (key,)).fetchone()
            if row is None or row['status'] != 'pending':
                raise BudgetError('Usage record is not pending. Do not resubmit automatically.')
            cost = None
            if usage.get('input_tokens') is not None and usage.get('output_tokens') is not None:
                # Output already includes reasoning. Cache receives no discount in this conservative estimate.
                cost = (usage['input_tokens'] * row['input_rate'] + usage['output_tokens'] * row['output_rate']) / 1_000_000
            db.execute('''UPDATE requests SET status=?, returned_model=?, input_tokens=?, output_tokens=?,
                       reasoning_tokens=?, cached_tokens=?, estimated_cost_usd=?, latency_seconds=?, error_code=?
                       WHERE request_key=?''', (status, returned_model, usage.get('input_tokens'),
                       usage.get('output_tokens'), usage.get('reasoning_tokens'), usage.get('cached_tokens'),
                       cost, latency, error_code, key))

    def summary(self):
        if not self.path.exists():
            return {'attempts': 0, 'successful': 0, 'failed': 0, 'pending': 0,
                    'unknown_usage': 0, 'estimated_or_reserved_usd': 0.0}
        with closing(self._connect()) as db:
            rows = db.execute('SELECT status, estimated_cost_usd, reserved_usd FROM requests').fetchall()
        return {'attempts': len(rows), 'successful': sum(r['status']=='success' for r in rows),
                'failed': sum(r['status']=='failed' for r in rows), 'pending': sum(r['status']=='pending' for r in rows),
                'unknown_usage': sum(r['estimated_cost_usd'] is None for r in rows),
                'estimated_or_reserved_usd': sum(r['estimated_cost_usd'] if r['estimated_cost_usd'] is not None else r['reserved_usd'] for r in rows)}
