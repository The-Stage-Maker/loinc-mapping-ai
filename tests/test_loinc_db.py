"""Synthetic importer fixtures only; identifiers are NOT verified official codes.

These rows test database plumbing, not the validity of any LOINC mapping.
"""
import csv
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from src.config import load_settings
from src.loinc_db import (ImportValidationError, build_database, inspect_database,
                          sha256_file)
from src.loinc_loader import REQUIRED_HEADERS

SYNTHETIC_IDS = ['900000001-0', '900000002-0', '900000003-0']


def write_rows(path, rows, columns=None):
    columns = list(columns or REQUIRED_HEADERS[path.name])
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def synthetic_settings(tmp_path):
    """All source files below are newly generated synthetic test fixtures."""
    source = tmp_path / 'synthetic_sources'
    source.mkdir()
    rows = []
    for number, identifier in enumerate(SYNTHETIC_IDS):
        row = {column: '' for column in REQUIRED_HEADERS['Loinc.csv']}
        row.update(LOINC_NUM=identifier, COMPONENT='Synthetic component', PROPERTY='Synthetic property',
                   TIME_ASPCT='Synthetic time', SYSTEM='Synthetic specimen', SCALE_TYP='Synthetic scale',
                   CLASS='SYNTHETIC', CLASSTYPE='1', STATUS='DEPRECATED' if number == 0 else 'ACTIVE',
                   LONG_COMMON_NAME='Synthetic, Unicode μ\nsecond line', METHOD_TYP='', ORDER_OBS='Both',
                   VersionFirstReleased='9.98', VersionLastChanged='9.99',
                   EXTERNAL_COPYRIGHT_NOTICE='  Synthetic notice; not official content  ')
        rows.append(row)
    write_rows(source / 'Loinc.csv', rows)
    write_rows(source / 'MapTo.csv', [
        {'LOINC': SYNTHETIC_IDS[0], 'MAP_TO': identifier, 'COMMENT': 'Synthetic replacement only'}
        for identifier in SYNTHETIC_IDS[1:]])
    write_rows(source / 'SourceOrganization.csv', [dict(
        ID='1', COPYRIGHT_ID='SYNTHETIC', NAME='Synthetic organization',
        COPYRIGHT='Synthetic test notice', TERMS_OF_USE='', URL='')])
    return load_settings(tmp_path, environ={
        'LOINC_VERSION': '9.99', 'LOINC_SOURCE_DIR': str(source),
        'LOINC_DB_PATH': 'generated/synthetic.sqlite3'})


def read_rows(settings, filename):
    with (settings.source_dir / filename).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def test_streaming_import_exact_values_provenance_and_fts(synthetic_settings):
    settings = synthetic_settings
    hashes = {filename: sha256_file(settings.source_dir / filename) for filename in REQUIRED_HEADERS}
    manifest = build_database(settings)
    assert [source.rows for source in manifest.sources] == [3, 2, 1]
    assert manifest.release_comparison['status'] == 'NOT_INDEPENDENTLY_VERIFIED'
    assert manifest.validation['mapto']['multi_target_sources'] == 1
    for source in manifest.sources:
        assert source.sha256 == hashes[source.filename] == sha256_file(settings.source_dir / source.filename)
    with closing(sqlite3.connect(settings.db_path)) as db:
        for filename, table in [('Loinc.csv', 'loinc'), ('MapTo.csv', 'mapto'),
                                 ('SourceOrganization.csv', 'source_organization')]:
            expected = read_rows(settings, filename)
            columns = [row[1] for row in db.execute(f'PRAGMA table_info({table})')]
            actual = [dict(zip(columns, row)) for row in db.execute(f'SELECT * FROM {table}')]
            assert actual == expected
        assert db.execute('SELECT METHOD_TYP FROM loinc LIMIT 1').fetchone() == ('',)
        assert db.execute('PRAGMA foreign_key_check').fetchall() == []
        assert db.execute('PRAGMA integrity_check').fetchone() == ('ok',)
        if manifest.fts5_available:
            assert db.execute("SELECT COUNT(*) FROM loinc_fts WHERE loinc_fts MATCH 'Synthetic'").fetchone()[0] == 3
        assert any(row[1] == 'idx_loinc_axes' for row in db.execute('PRAGMA index_list(loinc)'))
    assert inspect_database(settings, verify_hashes=True)['ok']


@pytest.mark.parametrize('failure', [
    'duplicate_loinc', 'blank_id', 'bad_id', 'missing_component', 'short_row', 'long_row',
    'malformed_quote', 'invalid_utf8', 'empty_loinc', 'missing_column', 'blank_line',
    'nul_value', 'duplicate_map', 'orphan_source', 'orphan_target', 'self_link',
    'duplicate_organization', 'missing_organization_name',
])
def test_failed_import_preserves_previous_valid_database(synthetic_settings, failure):
    settings = synthetic_settings
    build_database(settings)
    before = sha256_file(settings.db_path)
    loinc = read_rows(settings, 'Loinc.csv')
    maps = read_rows(settings, 'MapTo.csv')
    organizations = read_rows(settings, 'SourceOrganization.csv')
    path = settings.source_dir / 'Loinc.csv'
    if failure == 'duplicate_loinc':
        write_rows(path, loinc + [loinc[0]])
    elif failure in {'blank_id', 'bad_id', 'missing_component', 'nul_value'}:
        column, value = {'blank_id': ('LOINC_NUM', ''), 'bad_id': ('LOINC_NUM', 'not-a-code'),
                         'missing_component': ('COMPONENT', '   '),
                         'nul_value': ('RELATEDNAMES2', '\x00')}[failure]
        loinc[0][column] = value
        write_rows(path, loinc)
    elif failure in {'short_row', 'long_row', 'malformed_quote', 'blank_line'}:
        with path.open('a') as stream:
            stream.write({'short_row': 'too,few\n', 'long_row': ','.join(['x'] * 100) + '\n',
                          'malformed_quote': '"unterminated', 'blank_line': '\n'}[failure])
    elif failure == 'invalid_utf8':
        with path.open('ab') as stream:
            stream.write(b'\xff')
    elif failure == 'empty_loinc':
        write_rows(path, [])
    elif failure == 'missing_column':
        path.write_text('SYNTHETIC_MISSING_HEADER\n')
    elif failure in {'duplicate_map', 'orphan_source', 'orphan_target', 'self_link'}:
        if failure == 'duplicate_map':
            maps.append(maps[0])
        else:
            column = 'LOINC' if failure == 'orphan_source' else 'MAP_TO'
            maps[0][column] = SYNTHETIC_IDS[0] if failure == 'self_link' else '900000099-0'
        write_rows(settings.source_dir / 'MapTo.csv', maps)
    elif failure == 'duplicate_organization':
        write_rows(settings.source_dir / 'SourceOrganization.csv', organizations + organizations)
    else:
        organizations[0]['NAME'] = ''
        write_rows(settings.source_dir / 'SourceOrganization.csv', organizations)
    with pytest.raises(ValueError):
        build_database(settings)
    assert sha256_file(settings.db_path) == before
    assert not list(settings.db_path.parent.glob('*-build-*'))
    assert not Path(str(settings.db_path) + '-build.lock').exists()


def test_failed_first_build_does_not_publish_partial_db(synthetic_settings):
    (synthetic_settings.source_dir / 'MapTo.csv').unlink()
    with pytest.raises(ValueError):
        build_database(synthetic_settings)
    assert not synthetic_settings.db_path.exists()
    assert not list(synthetic_settings.db_path.parent.iterdir())


def test_repeat_build_is_safe(synthetic_settings):
    first = build_database(synthetic_settings)
    second = build_database(synthetic_settings)
    assert first.sources == second.sources
    assert second.imported_at_utc >= first.imported_at_utc
    assert inspect_database(synthetic_settings)['ok']


def test_count_discrepancy_blocks_rebuild(synthetic_settings):
    build_database(synthetic_settings)
    before = sha256_file(synthetic_settings.db_path)
    reference = {'9.99': dict(release_date='2099-01-01', package='SYNTHETIC.zip',
        source_url='https://example.invalid', counts_url='https://example.invalid',
        checked_on='2099-01-01', total=999, by_class_type={'1': 3},
        by_status={'ACTIVE': 2, 'DEPRECATED': 1}, evidence_note='Synthetic fixture only')}
    path = synthetic_settings.release_reference_path
    path.parent.mkdir()
    path.write_text(json.dumps(reference))
    with pytest.raises(ImportValidationError, match='count discrepancy'):
        build_database(synthetic_settings)
    assert sha256_file(synthetic_settings.db_path) == before
    reference['9.99']['total'] = 3
    path.write_text(json.dumps(reference))
    assert build_database(synthetic_settings).release_comparison['status'] == 'DOCUMENTED_COUNTS_MATCH'


def test_source_mutation_detected_before_publication(synthetic_settings, monkeypatch):
    import src.loinc_db as module
    actual_hash = module.sha256_file
    calls = 0

    def changed_hash(path):
        nonlocal calls
        calls += 1
        return '0' * 64 if calls == 7 else actual_hash(path)

    monkeypatch.setattr(module, 'sha256_file', changed_hash)
    with pytest.raises(ImportValidationError, match='source changed before publication'):
        build_database(synthetic_settings)
    assert not synthetic_settings.db_path.exists()


def test_fts_failure_preserves_previous_database(synthetic_settings, monkeypatch):
    import src.loinc_db as module
    build_database(synthetic_settings)
    before = sha256_file(synthetic_settings.db_path)

    def broken_index(connection):
        raise sqlite3.OperationalError('Synthetic FTS build failure')

    monkeypatch.setattr(module, '_create_fts', broken_index)
    with pytest.raises(sqlite3.OperationalError):
        build_database(synthetic_settings)
    assert sha256_file(synthetic_settings.db_path) == before


def test_fts_unavailable_still_builds_database(synthetic_settings, monkeypatch):
    import src.loinc_db as module
    monkeypatch.setattr(module, '_create_fts', lambda connection: False)
    manifest = build_database(synthetic_settings)
    assert not manifest.fts5_available
    assert manifest.validation['fts_integrity'] == 'UNAVAILABLE'
    assert inspect_database(synthetic_settings)['ok']


def test_lock_and_active_sidecars_block_rebuild(synthetic_settings):
    build_database(synthetic_settings)
    before = sha256_file(synthetic_settings.db_path)
    lock = Path(str(synthetic_settings.db_path) + '-build.lock')
    lock.touch()
    with pytest.raises(ImportValidationError, match='build lock'):
        build_database(synthetic_settings)
    lock.unlink()
    sidecar = Path(str(synthetic_settings.db_path) + '-wal')
    sidecar.touch()
    with pytest.raises(ImportValidationError, match='sidecars'):
        build_database(synthetic_settings)
    assert sha256_file(synthetic_settings.db_path) == before


def test_cannot_publish_over_source_directory(synthetic_settings):
    unsafe = synthetic_settings.model_copy(update={
        'db_path': synthetic_settings.source_dir / 'accidental.sqlite3'})
    with pytest.raises(ImportValidationError, match='source artifacts'):
        build_database(unsafe)


def test_status_missing_corrupt_stale_version_and_hash(synthetic_settings):
    settings = synthetic_settings
    assert inspect_database(settings)['status'] == 'MISSING'
    build_database(settings)
    wrong_release = settings.model_copy(update={'loinc_version': '9.98'})
    assert not inspect_database(wrong_release)['ok']
    with (settings.source_dir / 'Loinc.csv').open('a') as stream:
        stream.write('\n')
    assert inspect_database(settings)['status'] == 'INVALID_OR_STALE'
    settings.db_path.write_text('Synthetic corrupt database')
    assert inspect_database(settings)['status'] == 'INVALID_OR_STALE'


def test_hash_check_detects_same_size_mtime_mutation(synthetic_settings):
    import os
    settings = synthetic_settings
    build_database(settings)
    path = settings.source_dir / 'SourceOrganization.csv'
    stat = path.stat()
    path.write_bytes(path.read_bytes().replace(b'Synthetic organization', b'Synthetic organizatioN'))
    os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
    assert inspect_database(settings)['ok']  # Explicitly cheap UI check only.
    assert not inspect_database(settings, verify_hashes=True)['ok']


def test_extra_columns_preserved_without_core_schema_edits(synthetic_settings):
    path = synthetic_settings.source_dir / 'Loinc.csv'
    rows = read_rows(synthetic_settings, 'Loinc.csv')
    for row in rows:
        row['SYNTHETIC_FUTURE_COLUMN'] = '  preserve whitespace, μ and comma  '
    write_rows(path, rows, columns=[*REQUIRED_HEADERS['Loinc.csv'], 'SYNTHETIC_FUTURE_COLUMN'])
    build_database(synthetic_settings)
    with closing(sqlite3.connect(synthetic_settings.db_path)) as db:
        assert db.execute('SELECT SYNTHETIC_FUTURE_COLUMN FROM loinc LIMIT 1').fetchone()[0] == '  preserve whitespace, μ and comma  '


def test_atomic_publish_failure_preserves_previous_database(synthetic_settings, monkeypatch):
    import src.loinc_db as module
    build_database(synthetic_settings)
    previous = sha256_file(synthetic_settings.db_path)

    def cannot_replace(source, destination):
        raise PermissionError('Synthetic publication failure')

    monkeypatch.setattr(module.os, 'replace', cannot_replace)
    with pytest.raises(PermissionError):
        build_database(synthetic_settings)
    assert sha256_file(synthetic_settings.db_path) == previous
    assert inspect_database(synthetic_settings)['ok']


def test_manifest_missing_or_incomplete_does_not_look_valid(synthetic_settings):
    build_database(synthetic_settings)
    with closing(sqlite3.connect(synthetic_settings.db_path)) as db:
        value = json.loads(db.execute("SELECT value FROM import_metadata WHERE key='manifest'").fetchone()[0])
        value['status'] = 'BUILDING'
        db.execute("UPDATE import_metadata SET value=? WHERE key='manifest'", (json.dumps(value),))
        db.commit()
    assert not inspect_database(synthetic_settings)['ok']


def test_cli_build_and_hash_verifier_from_other_directory(synthetic_settings, tmp_path):
    import os
    import subprocess
    import sys
    root = Path(__file__).resolve().parents[1]
    environment = os.environ | {
        'LOINC_SOURCE_DIR': str(synthetic_settings.source_dir),
        'LOINC_DB_PATH': str(synthetic_settings.db_path), 'LOINC_VERSION': '9.99',
        'LOINC_LICENSE_PATH': str(tmp_path / 'synthetic-license.txt'),
        'LOINC_TEMPLATE_PATH': str(tmp_path / 'synthetic-template.xlsx')}
    # Presence checks only; do not claim this marker is an official workbook.
    (tmp_path / 'synthetic-license.txt').write_text('Synthetic test marker')
    (tmp_path / 'synthetic-template.xlsx').write_text('Synthetic test marker, not an official workbook')
    build = subprocess.run([sys.executable, str(root / 'scripts/build_loinc_db.py')],
                           cwd=tmp_path, env=environment, capture_output=True, text=True)
    assert build.returncode == 0, build.stderr
    assert json.loads(build.stdout)['manifest']['configured_release'] == '9.99'
    verify = subprocess.run([sys.executable, str(root / 'scripts/verify_setup.py'), '--verify-hashes'],
                            cwd=tmp_path, env=environment, capture_output=True, text=True)
    assert verify.returncode == 0, verify.stdout + verify.stderr
    assert 'NOT_INDEPENDENTLY_VERIFIED' in verify.stdout
    assert 'SHA-256' in verify.stdout


def test_ingestion_screen_shows_metadata_and_validation(synthetic_settings, monkeypatch):
    from streamlit.testing.v1 import AppTest
    build_database(synthetic_settings)
    monkeypatch.setenv('LOINC_VERSION', '9.99')
    monkeypatch.setenv('LOINC_SOURCE_DIR', str(synthetic_settings.source_dir))
    monkeypatch.setenv('LOINC_DB_PATH', str(synthetic_settings.db_path))
    root = Path(__file__).resolve().parents[1]
    app = AppTest.from_file(str(root / 'app.py')).run(timeout=15)
    assert not app.exception
    assert any('Import status: COMPLETE' in item.value for item in app.markdown)
    assert any('NOT_INDEPENDENTLY_VERIFIED' in item.value for item in app.markdown)
    assert len(app.json) == 1


def test_missing_version_value_rejected(synthetic_settings):
    rows = read_rows(synthetic_settings, 'Loinc.csv')
    rows[0]['VersionFirstReleased'] = ''
    write_rows(synthetic_settings.source_dir / 'Loinc.csv', rows)
    with pytest.raises(ImportValidationError, match='VersionFirstReleased'):
        build_database(synthetic_settings)


def test_actual_fts_missing_module_branch():
    from src.loinc_db import _create_fts

    class UnsupportedSQLite:
        def execute(self, sql):
            raise sqlite3.OperationalError('no such module: fts5')

    assert _create_fts(UnsupportedSQLite()) is False
