"""Clearly synthetic terminology fixtures; no identifier is an official golden code."""
import csv
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.config import load_settings
from src.loinc_db import build_database, sha256_file
from src.loinc_loader import REQUIRED_HEADERS
from src.normalization import normalize_code, normalize_query
from src.search import SearchError, search_candidates


def _write(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=REQUIRED_HEADERS[path.name])
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def search_settings(tmp_path):
    source = tmp_path / 'synthetic_sources'
    source.mkdir()
    rows = []
    for number, (component, status) in enumerate([
        ('Glucose', 'ACTIVE'), ('Glucose', 'ACTIVE'), ('Glucose', 'DEPRECATED'),
        ('Sodium', 'ACTIVE'), ('Hemoglobin', 'ACTIVE'), ('Glucose', 'TRIAL'),
        ('Inactiveonly', 'DISCOURAGED'), ('Café β', 'ACTIVE'), ('  Glucose  ', 'ACTIVE'),
    ], start=1):
        row = {name: '' for name in REQUIRED_HEADERS['Loinc.csv']}
        row.update(LOINC_NUM=f'9000000{number:02d}-0', COMPONENT=component,
                   PROPERTY='Synthetic property', TIME_ASPCT='Synthetic time', SYSTEM='Synthetic system',
                   SCALE_TYP='Synthetic scale', CLASS='SYNTHETIC', CLASSTYPE='1', STATUS=status,
                   LONG_COMMON_NAME=f'Synthetic {component} in serum or plasma',
                   VersionFirstReleased='9.99', VersionLastChanged='9.99',
                   ORDER_OBS='Order' if number % 2 else 'Observation',
                   EXTERNAL_COPYRIGHT_NOTICE='  Synthetic copyright notice  ')
        rows.append(row)
    _write(source / 'Loinc.csv', rows)
    _write(source / 'MapTo.csv', [])
    _write(source / 'SourceOrganization.csv', [dict(ID='1', COPYRIGHT_ID='SYNTHETIC',
        NAME='Synthetic fixture organization', COPYRIGHT='Synthetic notice', TERMS_OF_USE='', URL='')])
    settings = load_settings(tmp_path, environ={'LOINC_VERSION': '9.99',
        'LOINC_SOURCE_DIR': str(source), 'LOINC_DB_PATH': 'generated/synthetic.sqlite3'})
    build_database(settings)
    return settings


def codes(result):
    return [c.loinc_num for c in result.candidates]


def test_query_normalization_and_transparent_expansions():
    query = normalize_query('  ＧＬＵＣＯＳＥ / serum, serum + HGB  ')
    assert query.normalized == 'glucose serum hgb'
    assert query.groups[-1] == ('hgb', 'hemoglobin')
    assert query.expansions == ('hgb → hemoglobin',)
    assert query.fts_expression == '("glucose") AND ("serum") AND ("hgb" OR "hemoglobin")'


@pytest.mark.parametrize('query', ['"OR"', 'NEAR(glucose,serum)', 'glucose:serum*',
    'glucose\'); DROP TABLE loinc; --', 'β+', 'a_b%?', '\\', '"""', '***', ''])
@pytest.mark.parametrize('fallback', [False, True])
def test_syntax_and_punctuation_are_data_not_sql(search_settings, query, fallback):
    result = search_candidates(search_settings, query, 'result', force_fallback=fallback)
    assert len(result.candidates) <= 50
    with closing(sqlite3.connect(search_settings.db_path)) as db:
        assert db.execute('SELECT COUNT(*) FROM loinc').fetchone()[0] == 9


@pytest.mark.parametrize('query', ['', '   ', '___%*[]!'])
def test_empty_query_does_not_open_database(search_settings, query):
    search_settings.db_path.unlink()
    result = search_candidates(search_settings, query, 'result')
    assert result.strategy == 'EMPTY_QUERY'
    assert not result.candidates
    assert result.warnings


@pytest.mark.parametrize('query', ['x' * 257, '\x00glucose', ' '.join(f't{i}' for i in range(13))])
def test_excessive_or_nul_input_rejected(search_settings, query):
    with pytest.raises(SearchError):
        search_candidates(search_settings, query, 'result')


def test_exact_lookup_preserves_all_source_values_and_inactive_status(search_settings):
    active = search_candidates(search_settings, ' 900000009–0 ', 'order', mode='code')
    assert active.strategy == 'EXACT_CODE'
    assert active.active[0].component == '  Glucose  '
    assert active.active[0].method == ''
    assert active.active[0].external_copyright_notice == '  Synthetic copyright notice  '
    assert active.active[0].loinc_version == '9.99'
    assert active.active[0].semantic_score is None and active.active[0].lexical_score is None
    inactive = search_candidates(search_settings, '900000003-0', 'result', mode='code')
    assert inactive.inactive[0].status == 'DEPRECATED'
    assert not inactive.active
    assert not search_candidates(search_settings, '900000099-0', 'result', mode='code').candidates


@pytest.mark.parametrize('query', ["' OR 1=1 --", '1234', '1234-56', '1234-5 1234-6'])
def test_invalid_exact_codes_fail_cleanly(search_settings, query):
    with pytest.raises(SearchError):
        search_candidates(search_settings, query, 'result', mode='code')


@pytest.mark.parametrize('field', ['COMPONENT','LONG_COMMON_NAME','DisplayName','SHORTNAME','RELATEDNAMES2'])
def test_each_official_search_field_is_searchable(search_settings, field):
    path = search_settings.source_dir / 'Loinc.csv'
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    rows[0][field] = 'uniqueneedle'
    _write(path, rows)
    build_database(search_settings)
    for fallback in [False, True]:
        result = search_candidates(search_settings, 'uniqueneedle', 'order', force_fallback=fallback)
        assert codes(result) == ['900000001-0']


def test_bounded_pool_separates_inactive_and_is_stable(search_settings):
    settings = search_settings.model_copy(update={'retrieval_limit': 3, 'inactive_retrieval_limit': 1})
    first = search_candidates(settings, 'glucose', 'result')
    second = search_candidates(settings, 'glucose', 'result')
    assert codes(first) == codes(second)
    assert len(first.candidates) == 3 and len(first.inactive) == 1
    assert all(c.status == 'ACTIVE' for c in first.active)
    assert len(codes(first)) == len(set(codes(first)))
    assert first.limited


def test_one_slot_still_prefers_active(search_settings):
    settings = search_settings.model_copy(update={'retrieval_limit': 1})
    result = search_candidates(settings, 'glucose', 'order')
    assert len(result.active) == 1 and not result.inactive


def test_order_obs_never_excludes_and_tracks_are_distinct(search_settings):
    order = search_candidates(search_settings, 'glucose', 'order')
    result = search_candidates(search_settings, 'glucose', 'result')
    assert codes(order) == codes(result)
    assert order.mapping_type == 'order' and result.mapping_type == 'result'
    assert {c.order_obs for c in order.active} == {'Order', 'Observation'}
    with pytest.raises(SearchError):
        search_candidates(search_settings, 'glucose', 'both')


def test_aliases_and_multiword_queries(search_settings):
    assert codes(search_candidates(search_settings, 'hgb blood', 'result')) == []
    assert codes(search_candidates(search_settings, 'HGB serum', 'result')) == ['900000005-0']
    assert codes(search_candidates(search_settings, 'Na plasma', 'result')) == ['900000004-0']
    assert search_candidates(search_settings, 'glucose serum plasma', 'result').candidates


def test_actual_missing_fts_index_uses_deterministic_fallback(search_settings, monkeypatch):
    import src.loinc_db as module
    monkeypatch.setattr(module, '_create_fts', lambda connection: False)
    build_database(search_settings)
    first = search_candidates(search_settings, 'glu serum', 'result')
    second = search_candidates(search_settings, 'glu serum', 'result')
    assert first.strategy == 'LIKE_FALLBACK'
    assert codes(first) == codes(second)
    assert first.warnings and first.candidates


def test_runtime_fts_capability_unavailable(search_settings, monkeypatch):
    import src.search as module
    monkeypatch.setattr(module, '_fts_available', lambda connection: False)
    result = search_candidates(search_settings, 'glucose', 'result')
    assert result.strategy == 'LIKE_FALLBACK'


def test_fallback_is_explicit_substring_not_identical_to_fts(search_settings):
    assert not search_candidates(search_settings, 'lucos', 'result').candidates
    fallback = search_candidates(search_settings, 'lucos', 'result', force_fallback=True)
    assert fallback.candidates and fallback.strategy == 'LIKE_FALLBACK'
    assert 'Substring' in fallback.warnings[0]


def test_no_results_and_relevant_inactive_only(search_settings):
    assert not search_candidates(search_settings, 'zzznosyntheticmatch', 'result').candidates
    result = search_candidates(search_settings, 'inactiveonly', 'order')
    assert not result.active and len(result.inactive) == 1
    assert not result.limited


def test_read_only_search_and_stale_database_error(search_settings):
    before = sha256_file(search_settings.db_path)
    search_candidates(search_settings, 'glucose', 'result')
    search_candidates(search_settings, 'glucose', 'result', force_fallback=True)
    assert sha256_file(search_settings.db_path) == before
    mismatched = search_settings.model_copy(update={'loinc_version':'9.98'})
    with pytest.raises(SearchError, match='unavailable, stale, or incompatible'):
        search_candidates(mismatched, 'glucose', 'result')


@pytest.mark.parametrize('configuration', [
    {'RETRIEVAL_LIMIT':'0'}, {'RETRIEVAL_LIMIT':'201'}, {'INACTIVE_RETRIEVAL_LIMIT':'-1'},
    {'RETRIEVAL_TIMEOUT_MS':'0'},
])
def test_configuration_bounds(tmp_path, configuration):
    with pytest.raises(ValidationError):
        load_settings(tmp_path, environ=configuration)


def test_ui_search_both_contexts_and_safe_path_display(search_settings, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('LOINC_VERSION', '9.99')
    monkeypatch.setenv('LOINC_SOURCE_DIR', str(search_settings.source_dir))
    monkeypatch.setenv('LOINC_DB_PATH', str(search_settings.db_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run(timeout=15)
    assert app.title[0].value == 'AI-Assisted LOINC Mapping System'
    app.selectbox[0].select('Both').run()
    app.text_input(key='order_query').input('sodium')
    app.text_input(key='result_query').input('glucose')
    app.button[0].click().run()
    assert not app.exception
    assert any('Order context' in item.value for item in app.subheader)
    assert any('Result context' in item.value for item in app.subheader)
    assert any('Strategy: FTS5_LEXICAL' in item.value for item in app.markdown)
    assert str(search_settings.source_dir) not in repr(app.table[0].value)
    app.selectbox[0].select('Result').run()
    assert not any('Order context' in item.value for item in app.subheader)


def test_sql_errors_do_not_expose_paths_and_are_not_silently_hidden(search_settings, monkeypatch):
    import src.search as module

    def corrupt(*args):
        raise sqlite3.OperationalError('Synthetic corrupt index at /private/sensitive-path.sqlite3')

    monkeypatch.setattr(module, '_fts_rows', corrupt)
    with pytest.raises(SearchError) as caught:
        search_candidates(search_settings, 'glucose', 'result')
    assert '/private/' not in str(caught.value)
    assert 'setup verification' in str(caught.value)


def test_query_progress_handler_interrupts_over_budget_work(search_settings, monkeypatch):
    import src.search as module
    path = search_settings.source_dir / 'Loinc.csv'
    with path.open(encoding='utf-8-sig', newline='') as stream:
        base = next(csv.DictReader(stream))
    rows = [base | {'LOINC_NUM': f'9001{index:05d}-0'} for index in range(300)]
    _write(path, rows)
    build_database(search_settings)
    # Controlled monotonic clock: started=0, deadline=100+budget, callback=200.
    clock = iter(range(0, 100000, 100))
    monkeypatch.setattr(module, 'perf_counter', lambda: next(clock))
    with pytest.raises(SearchError, match='SQL time budget'):
        search_candidates(search_settings, 'glucose', 'result')


def test_general_exact_component_lexical_preference(search_settings):
    path = search_settings.source_dir / 'Loinc.csv'
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    # An exact analyte name competes with a short text mentioning that name.
    rows[0]['LONG_COMMON_NAME'] = 'Synthetic glucose ' + 'serum ' * 15
    rows[1]['COMPONENT'] = 'Synthetic conjugated glucose component'
    rows[1]['LONG_COMMON_NAME'] = 'glucose serum'
    _write(path, rows)
    build_database(search_settings)
    for fallback in [False, True]:
        result = search_candidates(search_settings, 'glucose serum', 'result', force_fallback=fallback)
        selected = [c.loinc_num for c in result.active]
        assert selected.index('900000001-0') < selected.index('900000002-0')


def test_ui_exact_lookup_empty_and_no_result_wording(search_settings, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('LOINC_VERSION', '9.99')
    monkeypatch.setenv('LOINC_SOURCE_DIR', str(search_settings.source_dir))
    monkeypatch.setenv('LOINC_DB_PATH', str(search_settings.db_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run(timeout=15)
    assert any(c.value == 'Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation'
               for c in app.caption)
    app.selectbox[1].select('Exact code lookup').run()
    app.text_input[0].input('900000003-0')
    app.button[0].click().run()
    assert not app.exception
    assert any('Strategy: EXACT_CODE' in item.value for item in app.markdown)
    assert app.dataframe[0].value.iloc[0]['STATUS'] == 'DEPRECATED'
    app.text_input[0].input('900000099-0')
    app.button[0].click().run()
    assert any('No candidates were found by the current search.' in item.value for item in app.info)
    app.button[1].click().run()
    assert not app.exception and not app.dataframe
    app.button[0].click().run()
    assert any('no search was run' in item.value for item in app.info)


def test_manual_semantic_profile_scoring_ui_and_conflict_gate(search_settings, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('LOINC_VERSION','9.99')
    monkeypatch.setenv('LOINC_SOURCE_DIR',str(search_settings.source_dir))
    monkeypatch.setenv('LOINC_DB_PATH',str(search_settings.db_path))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py')).run(timeout=15)
    app.text_input(key='result_query').input('glucose')
    app.button[0].click().run()
    for axis,value in dict(component='Glucose',property='Synthetic property',time_aspect='Synthetic time',
                           system='Synthetic system',scale='Synthetic scale').items():
        app.text_input(key=f'semantic_result_{axis}').input(value)
    app.selectbox(key='method_context_result').select('no')
    app.text_input(key='method_context_support_result').input('Synthetic evidence: no distinguishing method')
    next(button for button in app.button if button.label=='Compare and score result candidates').click().run()
    assert not app.exception
    report=app.session_state['scoring_report_result'][1]
    assert report.shortlist and report.requires_human_review and report.recommended_loinc is None
    assert report.shortlist[0].weighted_score==92
    app.text_input(key='semantic_result_component').input('Sodium')
    next(button for button in app.button if button.label=='Compare and score result candidates').click().run()
    assert not app.exception
    report=app.session_state['scoring_report_result'][1]
    assert not report.shortlist and all(item.hard_conflicts for item in report.ranked_active)
    app.selectbox(key='provenance_result_component').select('inferred')
    next(button for button in app.button if button.label=='Compare and score result candidates').click().run()
    assert any('inferences need a rationale' in item.value for item in app.error)
