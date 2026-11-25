"""Streaming, read-only-source imports with atomic publication of a validated DB.

No candidate retrieval, ranking, or clinical interpretation is performed here.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src.config import Settings
from src.loinc_loader import REQUIRED_HEADERS, validate_csv_header

SCHEMA_VERSION = 1
BATCH_SIZE = 1000
TABLES = {'Loinc.csv': 'loinc', 'MapTo.csv': 'mapto',
          'SourceOrganization.csv': 'source_organization'}
REQUIRED_VALUES = {
    'Loinc.csv': ('LOINC_NUM', 'COMPONENT', 'PROPERTY', 'TIME_ASPCT', 'SYSTEM',
                  'SCALE_TYP', 'CLASS', 'CLASSTYPE', 'STATUS', 'LONG_COMMON_NAME',
                  'VersionFirstReleased', 'VersionLastChanged'),
    'MapTo.csv': ('LOINC', 'MAP_TO'),
    'SourceOrganization.csv': ('ID', 'COPYRIGHT_ID', 'NAME', 'COPYRIGHT'),
}
PRIMARY_KEYS = {'Loinc.csv': ('LOINC_NUM',), 'MapTo.csv': ('LOINC', 'MAP_TO'),
                'SourceOrganization.csv': ('ID',)}
FTS_COLUMNS = ('COMPONENT', 'LONG_COMMON_NAME', 'DisplayName', 'SHORTNAME', 'RELATEDNAMES2')


class ImportValidationError(ValueError):
    """Import failed validation; the published database has not been replaced."""


class SourceRecord(BaseModel):
    model_config = ConfigDict(extra='forbid')
    filename: str
    sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    size_bytes: int
    mtime_ns: int
    rows: int
    columns: list[str]


class ReleaseReference(BaseModel):
    model_config = ConfigDict(extra='forbid')
    release_date: str
    package: str
    source_url: str
    counts_url: str
    checked_on: str
    total: int = Field(gt=0)
    by_class_type: dict[str, int]
    by_status: dict[str, int]
    evidence_note: str


class ImportManifest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    schema_version: int
    status: str
    configured_release: str
    imported_at_utc: str
    runtime_seconds: float
    fts5_available: bool
    sources: list[SourceRecord]
    validation: dict[str, Any]
    release_comparison: dict[str, Any]
    provenance_note: str


def sha256_file(path: Path) -> str:
    """Hash in bounded memory, without copying or changing the source."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _create_and_import(connection: sqlite3.Connection, path: Path) -> SourceRecord:
    name = path.name
    header = validate_csv_header(path, REQUIRED_HEADERS[name])
    # SQLite column names are case-insensitive, even when quoted.
    if len({column.casefold() for column in header}) != len(header):
        raise ImportValidationError(f'{name}: case-insensitive duplicate column names.')
    if any(column.casefold() in {'rowid', '_rowid_', 'oid'} for column in header):
        raise ImportValidationError(f'{name}: source column shadows SQLite rowid; review schema.')
    keys = PRIMARY_KEYS[name]
    definitions = [f'{quote_identifier(column)} TEXT NOT NULL' for column in header]
    definitions.append('PRIMARY KEY (' + ', '.join(map(quote_identifier, keys)) + ')')
    if name == 'MapTo.csv':
        definitions.extend([
            'FOREIGN KEY ("LOINC") REFERENCES loinc("LOINC_NUM")',
            'FOREIGN KEY ("MAP_TO") REFERENCES loinc("LOINC_NUM")',
        ])
    table = quote_identifier(TABLES[name])
    connection.execute(f'CREATE TABLE {table} ({", ".join(definitions)})')
    sql = f'INSERT INTO {table} VALUES ({", ".join("?" for _ in header)})'
    required_indices = [(column, header.index(column)) for column in REQUIRED_VALUES[name]]
    id_indices = [(column, header.index(column)) for column in keys]
    before = sha256_file(path)
    start_stat = path.stat()
    count = 0
    batch: list[list[str]] = []
    try:
        with path.open('r', encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            if tuple(next(reader)) != header:
                raise ImportValidationError(f'{name}: header changed during import.')
            for row in reader:
                count += 1
                location = f'{name}: CSV record {count + 1}, ending at line {reader.line_num}'
                if len(row) != len(header):
                    raise ImportValidationError(f'{location}: malformed row; expected '
                                                f'{len(header)} values, received {len(row)}.')
                if any('\x00' in value for value in row):
                    raise ImportValidationError(f'{location}: NUL character in row.')
                for column, index in required_indices:
                    if not row[index].strip():
                        raise ImportValidationError(f'{location}: missing required value {column}.')
                for column, index in id_indices:
                    pattern = r'[0-9]+' if column == 'ID' else r'[0-9]+-[0-9]'
                    if not re.fullmatch(pattern, row[index]):
                        raise ImportValidationError(f'{location}: malformed identifier {column}.')
                batch.append(row)
                if len(batch) >= BATCH_SIZE:
                    connection.executemany(sql, batch)
                    batch.clear()
            if batch:
                connection.executemany(sql, batch)
    except (csv.Error, UnicodeError) as exc:
        raise ImportValidationError(f'{name}: malformed CSV or invalid UTF-8 near record {count + 1}.') from exc
    except sqlite3.IntegrityError as exc:
        raise ImportValidationError(
            f'{name}: duplicate identifier/relationship or invalid MapTo reference '
            f'in batch ending at record {count + 1}: {exc}'
        ) from exc
    if name == 'Loinc.csv' and count == 0:
        raise ImportValidationError('Loinc.csv: no terminology rows found.')
    if sha256_file(path) != before or path.stat().st_mtime_ns != start_stat.st_mtime_ns:
        raise ImportValidationError(f'{name}: source changed during import.')
    imported = connection.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    if count != imported:
        raise ImportValidationError(f'{name}: CSV/database row count mismatch.')
    return SourceRecord(filename=name, sha256=before, size_bytes=start_stat.st_size,
                        mtime_ns=start_stat.st_mtime_ns, rows=count, columns=list(header))


def _create_fts(connection: sqlite3.Connection) -> bool:
    try:
        connection.execute('CREATE VIRTUAL TABLE loinc_fts USING fts5('
                           '"COMPONENT", "LONG_COMMON_NAME", "DisplayName", '
                           '"SHORTNAME", "RELATEDNAMES2", '
                           'content=loinc, content_rowid=rowid)')
    except sqlite3.OperationalError as exc:
        if 'no such module: fts5' not in str(exc).lower():
            raise
        return False
    connection.execute("INSERT INTO loinc_fts(loinc_fts) VALUES ('rebuild')")
    # rank=1 also compares the index against its external content table.
    connection.execute("INSERT INTO loinc_fts(loinc_fts, rank) VALUES ('integrity-check', 1)")
    return True


def _counts(connection: sqlite3.Connection, field: str) -> dict[str, int]:
    return dict(connection.execute(
        f'SELECT {quote_identifier(field)}, COUNT(*) FROM loinc GROUP BY {quote_identifier(field)}'))


def _compare_release(settings: Settings, observed: dict[str, Any]) -> dict[str, Any]:
    """Use reviewed external reference data, never infer release from a term."""
    if not settings.release_reference_path.is_file():
        return {'status': 'NOT_INDEPENDENTLY_VERIFIED',
                'reason': 'Release reference file is missing.', 'observed': observed}
    try:
        catalog = json.loads(settings.release_reference_path.read_text(encoding='utf-8'))
        entry = catalog.get(settings.loinc_version)
        if entry is None:
            return {'status': 'NOT_INDEPENDENTLY_VERIFIED',
                    'reason': 'No reviewed reference for configured release.', 'observed': observed}
        reference = ReleaseReference.model_validate(entry)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ImportValidationError('Invalid release reference JSON; inspect configured reference file.') from exc
    expected = {'total': reference.total, 'by_class_type': reference.by_class_type,
                'by_status': reference.by_status}
    if observed != expected:
        raise ImportValidationError('Official release count discrepancy. '
                                    f'Expected {expected}; observed {observed}. '
                                    'Investigate source release/subsets; previous database preserved.')
    return {'status': 'DOCUMENTED_COUNTS_MATCH', 'reference': reference.model_dump(),
            'observed': observed,
            'archive_authenticity': 'NOT_VERIFIED: original ZIP/checksum not available locally.'}


def _validate_relationships(connection: sqlite3.Connection) -> dict[str, Any]:
    if connection.execute('PRAGMA foreign_key_check').fetchone():
        raise ImportValidationError('MapTo source or target does not exist in loinc.')
    self_links = connection.execute('SELECT COUNT(*) FROM mapto WHERE LOINC=MAP_TO').fetchone()[0]
    if self_links:
        raise ImportValidationError(f'MapTo contains {self_links} self-links.')
    return {
        'orphan_sources': 0, 'orphan_targets': 0, 'self_links': 0,
        'multi_target_sources': connection.execute(
            'SELECT COUNT(*) FROM (SELECT LOINC FROM mapto GROUP BY LOINC HAVING COUNT(*)>1)'
        ).fetchone()[0],
        'source_status_counts': dict(connection.execute(
            'SELECT l.STATUS,COUNT(*) FROM mapto m JOIN loinc l ON m.LOINC=l.LOINC_NUM GROUP BY l.STATUS')),
        'target_status_counts': dict(connection.execute(
            'SELECT l.STATUS,COUNT(*) FROM mapto m JOIN loinc l ON m.MAP_TO=l.LOINC_NUM GROUP BY l.STATUS')),
        'note': 'Targets retained regardless of status; relationships do not approve replacements.',
    }


def build_database(settings: Settings) -> ImportManifest:
    """Build beside the destination, validate, close, then atomically replace it."""
    if not settings.loinc_version:
        raise ImportValidationError('Set LOINC_VERSION before building the database.')
    destination = settings.db_path.resolve()
    if destination.suffix not in {'.sqlite3', '.sqlite', '.db'}:
        raise ImportValidationError('Database path must end in .sqlite3, .sqlite, or .db.')
    if (destination.is_relative_to(settings.source_dir.resolve())
            or destination in {settings.license_path.resolve(), settings.template_path.resolve(),
                               settings.release_reference_path.resolve()}):
        raise ImportValidationError('Database destination must not overwrite or reside among source artifacts.')
    destination.parent.mkdir(parents=True, exist_ok=True)
    lock = Path(str(destination) + '-build.lock')
    try:
        lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ImportValidationError('A build lock exists. Check for a running build before removing a stale lock.') from exc
    os.close(lock_fd)
    temporary: Path | None = None
    previous_limit = csv.field_size_limit()
    started = perf_counter()
    try:
        for suffix in ('-wal', '-shm', '-journal'):
            if Path(str(destination) + suffix).exists():
                raise ImportValidationError('Destination has SQLite sidecars; close writers and recover/check it before rebuild.')
        descriptor, name = tempfile.mkstemp(prefix=destination.stem + '-build-',
                                           suffix='.sqlite3', dir=destination.parent)
        os.close(descriptor)
        temporary = Path(name)
        csv.field_size_limit(10 * 1024 * 1024)
        with closing(sqlite3.connect(temporary)) as connection:
            connection.execute('PRAGMA foreign_keys=ON')
            connection.execute('PRAGMA journal_mode=DELETE')
            connection.execute('PRAGMA synchronous=FULL')
            connection.execute('BEGIN')
            sources = [_create_and_import(connection, settings.source_dir / filename)
                       for filename in TABLES]
            for column in ('STATUS', 'ORDER_OBS', 'COMPONENT', 'CLASS', 'CLASSTYPE'):
                connection.execute(f'CREATE INDEX idx_loinc_{column.lower()} ON loinc({quote_identifier(column)})')
            connection.execute('CREATE INDEX idx_loinc_axes ON loinc('
                               '"COMPONENT","PROPERTY","TIME_ASPCT","SYSTEM","SCALE_TYP","METHOD_TYP")')
            connection.execute('CREATE INDEX idx_mapto_target ON mapto("MAP_TO")')
            connection.execute('CREATE INDEX idx_source_copyright ON source_organization("COPYRIGHT_ID")')
            relationships = _validate_relationships(connection)
            observed = {'total': sources[0].rows, 'by_class_type': _counts(connection, 'CLASSTYPE'),
                        'by_status': _counts(connection, 'STATUS')}
            comparison = _compare_release(settings, observed)
            fts = _create_fts(connection)
            if connection.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise ImportValidationError('SQLite integrity check failed.')
            # Recheck all sources immediately before publication, not just after each import.
            for source in sources:
                if sha256_file(settings.source_dir / source.filename) != source.sha256:
                    raise ImportValidationError(f'{source.filename}: source changed before publication.')
            manifest = ImportManifest(
                schema_version=SCHEMA_VERSION, status='COMPLETE',
                configured_release=settings.loinc_version,
                imported_at_utc=datetime.now(timezone.utc).isoformat(),
                runtime_seconds=round(perf_counter() - started, 4), fts5_available=fts,
                sources=sources, release_comparison=comparison,
                validation={'csv_database_counts_match': True, 'required_values': 'PASS',
                            'identifier_format': 'PASS (syntax only; no check-digit algorithm)',
                            'duplicate_identifiers_or_pairs': 0, 'malformed_rows': 0,
                            'sqlite_integrity': 'ok', 'foreign_keys': 'PASS',
                            'source_hashes_unchanged': True,
                            'fts_integrity': 'PASS' if fts else 'UNAVAILABLE',
                            'mapto': relationships},
                provenance_note='Release is configured by the owner. Documented counts '
                    'are compared separately; local hashes identify files but are not publisher authentication.',
            )
            connection.execute('CREATE TABLE import_metadata (key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)')
            connection.execute('INSERT INTO import_metadata VALUES (?,?)', ('manifest', manifest.model_dump_json()))
            connection.execute(f'PRAGMA user_version={SCHEMA_VERSION}')
            connection.commit()
        with temporary.open('rb') as stream:
            os.fsync(stream.fileno())
        for suffix in ('-wal', '-shm', '-journal'):
            if Path(str(destination) + suffix).exists():
                raise ImportValidationError('Destination acquired SQLite sidecars during build; close writers and retry.')
        os.replace(temporary, destination)
        return manifest
    finally:
        csv.field_size_limit(previous_limit)
        if temporary is not None:
            for candidate in [temporary, Path(str(temporary) + '-journal')]:
                candidate.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def inspect_database(settings: Settings, *, verify_hashes: bool = False) -> dict[str, Any]:
    """Read-only status; normal UI uses size/mtime, CLI can rehash every source."""
    if not settings.db_path.is_file():
        return {'ok': False, 'status': 'MISSING',
                'detail': 'Build with .venv/bin/python scripts/build_loinc_db.py.'}
    try:
        with closing(sqlite3.connect(settings.db_path.resolve().as_uri() + '?mode=ro', uri=True)) as connection:
            record = connection.execute("SELECT value FROM import_metadata WHERE key='manifest'").fetchone()
            if not record:
                raise ValueError('Missing manifest.')
            manifest = ImportManifest.model_validate_json(record[0])
            if (manifest.status != 'COMPLETE' or manifest.schema_version != SCHEMA_VERSION
                    or connection.execute('PRAGMA user_version').fetchone()[0] != SCHEMA_VERSION):
                raise ValueError('Incomplete import or unsupported schema.')
            if manifest.configured_release != settings.loinc_version:
                raise ValueError('Configured release differs from database; rebuild after checking configuration.')
            if [source.filename for source in manifest.sources] != list(TABLES):
                raise ValueError('Incomplete source manifest.')
            if connection.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise ValueError('Database quick_check failed.')
            for source in manifest.sources:
                actual = connection.execute(f'SELECT COUNT(*) FROM {TABLES[source.filename]}').fetchone()[0]
                if actual != source.rows:
                    raise ValueError('Database row count differs from import manifest.')
                path = settings.source_dir / source.filename
                stat = path.stat()
                if stat.st_size != source.size_bytes or stat.st_mtime_ns != source.mtime_ns:
                    raise ValueError(f'{source.filename}: source size/mtime changed; rebuild to validate.')
                if verify_hashes and sha256_file(path) != source.sha256:
                    raise ValueError(f'{source.filename}: source hash changed; rebuild to validate.')
            fts_runtime_available = bool(connection.execute(
                "SELECT 1 FROM pragma_module_list WHERE name='fts5'").fetchone())
            if manifest.fts5_available and fts_runtime_available:
                connection.execute('SELECT * FROM loinc_fts LIMIT 0')
        return {'ok': True, 'status': 'COMPLETE', 'detail': 'Validated import available.',
                'size_bytes': settings.db_path.stat().st_size,
                'source_check': 'SHA-256' if verify_hashes else 'size/mtime only',
                'fts_runtime_available': manifest.fts5_available and fts_runtime_available,
                'manifest': manifest.model_dump()}
    except (sqlite3.Error, OSError, ValueError, ValidationError, KeyError, TypeError) as exc:
        return {'ok': False, 'status': 'INVALID_OR_STALE', 'detail': str(exc)}
