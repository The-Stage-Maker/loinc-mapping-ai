"""Read-only, deterministic lexical retrieval. No semantic scoring or assignments."""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from time import perf_counter
from typing import Literal

from pydantic import ValidationError

from src.config import Settings
from src.loinc_db import SCHEMA_VERSION, ImportManifest, inspect_database
from src.models import Candidate, Track
from src.normalization import normalize_code, normalize_query

SEARCH_FIELDS = ('COMPONENT', 'LONG_COMMON_NAME', 'DisplayName', 'SHORTNAME', 'RELATEDNAMES2')
CANDIDATE_COLUMNS = {
    'loinc_num': 'LOINC_NUM', 'long_common_name': 'LONG_COMMON_NAME',
    'display_name': 'DisplayName', 'component': 'COMPONENT', 'property': 'PROPERTY',
    'time_aspect': 'TIME_ASPCT', 'system': 'SYSTEM', 'scale': 'SCALE_TYP',
    'method': 'METHOD_TYP', 'status': 'STATUS', 'order_obs': 'ORDER_OBS',
    'class_name': 'CLASS', 'short_name': 'SHORTNAME', 'related_names': 'RELATEDNAMES2',
    'example_units': 'EXAMPLE_UNITS', 'version_first_released': 'VersionFirstReleased',
    'version_last_changed': 'VersionLastChanged',
    'external_copyright_notice': 'EXTERNAL_COPYRIGHT_NOTICE',
}


class SearchError(ValueError):
    """Safe, user-facing retrieval error without local filesystem details."""


@dataclass
class SearchResult:
    original_query: str
    normalized_query: str
    mapping_type: Track
    strategy: str
    loinc_version: str
    limit: int
    inactive_limit: int
    active: list[Candidate] = field(default_factory=list)
    inactive: list[Candidate] = field(default_factory=list)
    expansions: tuple[str, ...] = ()
    warnings: list[str] = field(default_factory=list)
    limited: bool = False
    runtime_seconds: float = 0.0

    @property
    def candidates(self) -> list[Candidate]:
        return self.active + self.inactive


def _fts_available(connection: sqlite3.Connection) -> bool:
    module = connection.execute("SELECT 1 FROM pragma_module_list WHERE name=?", ('fts5',)).fetchone()
    table = connection.execute("SELECT 1 FROM sqlite_schema WHERE type='table' AND name=?",
                               ('loinc_fts',)).fetchone()
    return bool(module and table)


def _candidate(row: sqlite3.Row, release: str) -> Candidate:
    return Candidate(**{target: row[source] for target, source in CANDIDATE_COLUMNS.items()},
                     loinc_version=release)


def _fts_rows(connection: sqlite3.Connection, expression: str, normalized: str,
              tokens: tuple[str, ...], active: bool, limit: int) -> list[sqlite3.Row]:
    # Only the constant comparison operator is interpolated; user values bind to ?.
    comparison = '=' if active else '<>'
    placeholders = ','.join('?' for _ in tokens)
    return connection.execute(
        f'SELECT l.* FROM loinc_fts JOIN loinc l ON l.rowid=loinc_fts.rowid '
        f'WHERE loinc_fts MATCH ? AND l.STATUS {comparison} ? '
        'ORDER BY CASE WHEN lower(l.COMPONENT)=? THEN 0 '
        f'WHEN lower(l.COMPONENT) IN ({placeholders}) THEN 1 ELSE 2 END, '
        'bm25(loinc_fts), l.LOINC_NUM COLLATE BINARY LIMIT ?',
        (expression, 'ACTIVE', normalized, *tokens, limit)).fetchall()


def _fallback_rows(connection: sqlite3.Connection, groups: tuple[tuple[str, ...], ...],
                   normalized: str, active: bool, limit: int) -> list[sqlite3.Row]:
    # LIKE is substring-based (unlike FTS whole tokens). SQLite NOCASE/LIKE
    # folding is ASCII-only; this explicit fallback can produce a different pool.
    clauses: list[str] = []
    parameters: list[str | int] = []
    for group in groups:
        alternatives = []
        for token in group:
            escaped = token.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
            alternatives.extend(f'l."{column}" LIKE ? ESCAPE \'\\\'' for column in SEARCH_FIELDS)
            parameters.extend([f'%{escaped}%'] * len(SEARCH_FIELDS))
        clauses.append('(' + ' OR '.join(alternatives) + ')')
    comparison = '=' if active else '<>'
    tokens = tuple(dict.fromkeys(token for group in groups for token in group))
    placeholders = ','.join('?' for _ in tokens)
    parameters.extend(['ACTIVE', normalized, *tokens, limit])
    return connection.execute(
        'SELECT l.* FROM loinc l WHERE ' + ' AND '.join(clauses) +
        f' AND l.STATUS {comparison} ? '
        'ORDER BY CASE WHEN lower(l.COMPONENT)=? THEN 0 '
        f'WHEN lower(l.COMPONENT) IN ({placeholders}) THEN 1 ELSE 2 END, '
        'length(l.LONG_COMMON_NAME), l.LOINC_NUM COLLATE BINARY LIMIT ?',
        parameters).fetchall()


def search_candidates(settings: Settings, query: str, mapping_type: Track, *,
                      mode: Literal['text', 'code'] = 'text',
                      force_fallback: bool = False) -> SearchResult:
    """Return a bounded pool with active-first ordering and reserved inactive slots.

    Identical lexical searches in order/result contexts intentionally return the
    same pool: mapping_type is provenance, never an ORDER_OBS exclusion rule.
    Runtime includes read-only database validation and candidate conversion.
    """
    started = perf_counter()
    if mapping_type not in ('order', 'result'):
        raise SearchError('Choose one mapping context: order or result.')
    if mode not in ('text', 'code'):
        raise SearchError('Choose text search or exact code lookup.')
    try:
        normalized = normalize_query(query) if mode == 'text' else None
        normalized_text = normalized.normalized if normalized else normalize_code(query)
    except ValueError as exc:
        raise SearchError(str(exc)) from exc
    result = SearchResult(query, normalized_text, mapping_type, 'EMPTY_QUERY',
                          settings.loinc_version or '', settings.retrieval_limit,
                          settings.inactive_retrieval_limit,
                          expansions=normalized.expansions if normalized else ())
    if not normalized_text:
        result.warnings.append('Enter a code or searchable words; no search was run.')
        result.runtime_seconds = perf_counter() - started
        return result
    status = inspect_database(settings)
    if not status['ok']:
        raise SearchError('The local database is unavailable, stale, or incompatible. Check Setup diagnostics.')
    try:
        with closing(sqlite3.connect(settings.db_path.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
            connection.row_factory = sqlite3.Row
            connection.execute('PRAGMA query_only=ON')
            # Capture the manifest from this same read transaction, even if the
            # importer publishes another file between validation and connection.
            connection.execute('BEGIN')
            manifest = ImportManifest.model_validate_json(connection.execute(
                "SELECT value FROM import_metadata WHERE key='manifest'").fetchone()[0])
            if (manifest.status != 'COMPLETE' or manifest.schema_version != SCHEMA_VERSION
                    or manifest.configured_release != settings.loinc_version):
                raise SearchError('Database release/schema changed. Refresh Setup diagnostics.')
            deadline = perf_counter() + settings.retrieval_timeout_ms / 1000
            connection.set_progress_handler(lambda: int(perf_counter() > deadline), 1000)
            if mode == 'code':
                result.strategy = 'EXACT_CODE'
                rows = connection.execute('SELECT * FROM loinc WHERE LOINC_NUM=?',
                                          (normalized_text,)).fetchall()
                for row in rows:
                    target = result.active if row['STATUS'] == 'ACTIVE' else result.inactive
                    target.append(_candidate(row, manifest.configured_release))
            else:
                available = manifest.fts5_available and _fts_available(connection)
                result.strategy = 'LIKE_FALLBACK' if force_fallback or not available else 'FTS5_LEXICAL'
                if result.strategy == 'LIKE_FALLBACK':
                    result.warnings.append('Substring fallback used: ASCII case folding; results can differ from FTS5.')
                fetch_limit = settings.retrieval_limit + 1
                inactive_fetch = min(settings.inactive_retrieval_limit, settings.retrieval_limit) + 1
                if result.strategy == 'FTS5_LEXICAL':
                    tokens = tuple(dict.fromkeys(token for group in normalized.groups for token in group))
                    active = _fts_rows(connection, normalized.fts_expression, normalized_text, tokens, True, fetch_limit)
                    inactive = _fts_rows(connection, normalized.fts_expression, normalized_text, tokens, False, inactive_fetch)
                else:
                    active = _fallback_rows(connection, normalized.groups, normalized_text, True, fetch_limit)
                    inactive = _fallback_rows(connection, normalized.groups, normalized_text, False, inactive_fetch)
                inactive_budget = min(settings.inactive_retrieval_limit,
                                      max(0, settings.retrieval_limit - bool(active)))
                shown_inactive = inactive[:inactive_budget]
                shown_active = active[:settings.retrieval_limit - len(shown_inactive)]
                result.limited = len(shown_active) < len(active) or len(shown_inactive) < len(inactive)
                # Primary key + one FTS row per loinc row makes each result unique.
                result.active = [_candidate(row, manifest.configured_release) for row in shown_active]
                result.inactive = [_candidate(row, manifest.configured_release) for row in shown_inactive]
    except SearchError:
        raise
    except sqlite3.OperationalError as exc:
        if 'interrupted' in str(exc).lower():
            raise SearchError('Search exceeded its SQL time budget. Use a more specific query.') from exc
        raise SearchError('Search could not read the local index. Run setup verification.') from exc
    except (sqlite3.Error, OSError, ValueError, TypeError, IndexError, ValidationError) as exc:
        raise SearchError('Search could not read validated terminology. Run setup verification.') from exc
    result.runtime_seconds = perf_counter() - started
    return result
