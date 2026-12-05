"""Clearly synthetic terminology fixtures; no identifier is an official golden code."""
import csv
import json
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
    app.selectbox(key='manual_mapping_context').select('Both').run()
    app.text_input(key='order_query').input('sodium')
    app.text_input(key='result_query').input('glucose')
    app.button(key='manual_search_submit').click().run()
    assert not app.exception
    assert any('Order context' in item.value for item in app.subheader)
    assert any('Result context' in item.value for item in app.subheader)
    assert any('Strategy: FTS5_LEXICAL' in item.value for item in app.markdown)
    assert str(search_settings.source_dir) not in repr(app.table[0].value)
    app.selectbox(key='manual_mapping_context').select('Result').run()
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
    app.selectbox(key='manual_search_mode').select('Exact code lookup').run()
    app.text_input(key='result_query').input('900000003-0')
    app.button(key='manual_search_submit').click().run()
    assert not app.exception
    assert any('Strategy: EXACT_CODE' in item.value for item in app.markdown)
    assert app.dataframe[0].value.iloc[0]['STATUS'] == 'DEPRECATED'
    app.text_input(key='result_query').input('900000099-0')
    app.button(key='manual_search_submit').click().run()
    assert any('No candidates were found by the current search.' in item.value for item in app.info)
    app.button(key='manual_search_reset').click().run()
    assert not app.exception and not app.dataframe
    app.button(key='manual_search_submit').click().run()
    assert any('no search was run' in item.value for item in app.info)


def test_manual_semantic_profile_scoring_ui_and_conflict_gate(search_settings, monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('LOINC_VERSION','9.99')
    monkeypatch.setenv('LOINC_SOURCE_DIR',str(search_settings.source_dir))
    monkeypatch.setenv('LOINC_DB_PATH',str(search_settings.db_path))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py')).run(timeout=15)
    app.text_input(key='result_query').input('glucose')
    app.button(key='manual_search_submit').click().run()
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


def _mock_app(search_settings,monkeypatch,case_id='glucose_mass',review_contract='Evidence references v1 (historical)'):
    from streamlit.testing.v1 import AppTest
    # Modify temporary SYNTHETIC fixtures only, to exercise end-to-end adapter use.
    path=search_settings.source_dir/'Loinc.csv'
    with path.open(encoding='utf-8-sig',newline='') as stream:
        rows=list(csv.DictReader(stream))
    for row in rows:
        if row['COMPONENT'].strip()=='Glucose':
            row.update(PROPERTY='MCnc',TIME_ASPCT='Pt',SYSTEM='Ser/Plas',SCALE_TYP='Qn')
    _write(path,rows);build_database(search_settings)
    monkeypatch.setenv('LOINC_VERSION','9.99')
    monkeypatch.setenv('LOINC_SOURCE_DIR',str(search_settings.source_dir))
    monkeypatch.setenv('LOINC_DB_PATH',str(search_settings.db_path))
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py')).run(timeout=15)
    # Historical v1 integration cases explicitly exercise their original contract.
    if review_contract is not None:
        app.session_state['grounded_contract_result']=review_contract
        app.session_state['grounded_contract_order']=review_contract
    app.selectbox(key='mock_case').select(case_id).run()
    app.button(key='load_mock_demo').click().run()
    app.button(key='extract_profile').click().run()
    return app


def _review_mock_profile(app,track='result',acknowledge=False):
    from src.extraction import fingerprint
    snapshot=app.session_state['extraction_snapshot']
    prefix=f"ex_{app.session_state['extraction_generation']}_{fingerprint(snapshot.assay)[:12]}_{track}"
    for axis in ['component','property','time_aspect','system','scale']:
        app.checkbox(key=f'{prefix}_{axis}_confirmed').check().run()
    app.checkbox(key=prefix+'_method_applicability_confirmed').check().run()
    if acknowledge:
        app.checkbox(key=prefix+'_notices').check().run()
    app.button(key=prefix+'_confirm').click().run()
    return prefix


def test_mock_ui_visible_summary_confirmation_search_and_stale_state(search_settings,monkeypatch):
    app=_mock_app(search_settings,monkeypatch)
    assert not app.exception
    assert any('MOCK MODE' in item.value for item in app.warning)
    assert len([w for w in app.text_input if w.key and w.key.endswith('_value')])==6
    prefix=_review_mock_profile(app)
    assert not app.exception
    app.button(key=prefix+'_search').click().run()
    assert not app.exception
    report=app.session_state[prefix+'_results'][2]
    assert report.shortlist and report.recommended_loinc is None
    assert report.shortlist[0].weighted_score==92
    app.text_input(key=prefix+'_query').input('glucose').run()
    assert prefix+'_results' not in app.session_state
    assert prefix+'_review' in app.session_state
    app.button(key=prefix+'_search').click().run()
    app.text_input(key=prefix+'_component_value').input('Sodium').run()
    assert prefix+'_review' not in app.session_state and prefix+'_results' not in app.session_state
    assert app.text_area(key=prefix+'_component_quote').value==''
    assert app.selectbox(key=prefix+'_component_source').value==''
    assert not app.checkbox(key=prefix+'_component_confirmed').value
    assert app.session_state['extraction_snapshot'].response.profiles[0].component=='Glucose'
    app.text_input(key='lab_specimen').input('whole blood').run()
    assert 'extraction_snapshot' not in app.session_state
    assert any('Source input changed' in item.value for item in app.info)


def test_mock_ui_contradiction_is_withheld_not_official_hard_conflict(search_settings,monkeypatch):
    app=_mock_app(search_settings,monkeypatch,'property_contradiction')
    prefix=_review_mock_profile(app,acknowledge=True)
    app.checkbox(key=prefix+'_method_confirmed').check().run()
    app.button(key=prefix+'_confirm').click().run()
    assert len(app.session_state[prefix+'_review'].confirmations) == 7
    app.button(key=prefix+'_search').click().run()
    assert not app.exception
    report=app.session_state[prefix+'_results'][2]
    assert report.profile.property.value is None and not report.shortlist
    assert all(item.comparisons[1].state=='UNKNOWN' for item in report.ranked_active)
    assert not any(c.axis=='property' for item in report.ranked_active for c in item.hard_conflicts)
    assert any('Insufficient information' in item.value for item in app.info)
    assert not any('No defensible match' in item.value for item in app.caption)


def test_mock_ui_both_tracks_independent(search_settings,monkeypatch):
    app=_mock_app(search_settings,monkeypatch,'both_tracks')
    assert not app.exception
    assert len([w for w in app.text_input if w.key and w.key.endswith('_component_value')])==2
    prefix=_review_mock_profile(app,'result')
    assert prefix+'_review' in app.session_state
    order_prefix=prefix.removesuffix('_result')+'_order'
    assert order_prefix+'_review' not in app.session_state
    snapshot=app.session_state['extraction_snapshot']
    assert snapshot.response.profiles[0].property is None
    assert snapshot.response.profiles[1].property=='MCnc'


@pytest.mark.parametrize('case_id,expected_error',[('malformed','structured extraction contract'),('unsupported','exact synthetic fixtures')])
def test_mock_ui_fault_cases_not_presented_as_valid(search_settings,monkeypatch,case_id,expected_error):
    app=_mock_app(search_settings,monkeypatch,case_id)
    assert not app.exception and 'extraction_snapshot' not in app.session_state
    assert any(expected_error in item.value for item in app.error)


def test_manual_ui_phase1c_inconsistent_evidence_is_now_blocked(search_settings,monkeypatch):
    app=_mock_app(search_settings,monkeypatch)
    app.text_input(key='result_query').input('glucose')
    app.button(key='manual_search_submit').click().run()
    app.text_input(key='semantic_result_property').input('SCnc')
    app.text_input(key='support_result_property').input('Mass concentration in mg/dL')
    next(b for b in app.button if b.label=='Compare and score result candidates').click().run()
    assert not app.exception and 'scoring_report_result' not in app.session_state
    assert any('Clarification required' in i.value for i in app.info)


def test_mock_ui_missing_specimen_stays_unknown_after_all_confirmations(search_settings, monkeypatch):
    """Complete the partially manual blood-fraction scenario with synthetic UI data."""
    app = _mock_app(search_settings, monkeypatch, 'blood_unspecified')
    snapshot = app.session_state['extraction_snapshot']
    original = snapshot.response.profiles[0]
    assert original.system is None
    evidence = next(e for e in original.evidence if e.field_name == 'system')
    assert evidence.inference_type == 'unknown'
    assert evidence.supporting_text is None and evidence.inference_rationale is None
    assert any('whole blood, serum, or plasma?' in item.value for item in app.text)
    prefix = _review_mock_profile(app, acknowledge=True)
    # Checking even the two unknown axes must never manufacture evidence.
    app.checkbox(key=prefix+'_system_confirmed').check().run()
    app.checkbox(key=prefix+'_method_confirmed').check().run()
    app.button(key=prefix+'_confirm').click().run()
    # Use a query present in the synthetic catalog; query text is not axis evidence.
    app.text_input(key=prefix+'_query').input('glucose').run()
    app.button(key=prefix+'_search').click().run()
    assert not app.exception
    report = app.session_state[prefix+'_results'][2]
    assert report.profile.system.value is None and report.profile.system.provenance == 'unknown'
    assert report.profile.method.value is None and report.profile.method.provenance == 'unknown'
    assert report.ranked_active and not report.shortlist and report.recommended_loinc is None
    for item in report.ranked_active:
        system = next(c for c in item.comparisons if c.axis == 'system')
        assert system.state == 'UNKNOWN' and system.rule_id == 'EV.LOCAL_MISSING'
        assert not any(c.axis == 'system' for c in item.hard_conflicts)
    assert any('Insufficient information' in item.value for item in app.info)


@pytest.mark.parametrize('source_key', ['lab_specimen', 'lab_description'])
def test_mock_ui_source_edit_hides_existing_results_and_requires_fresh_review(search_settings, monkeypatch, source_key):
    app = _mock_app(search_settings, monkeypatch)
    prefix = _review_mock_profile(app)
    app.button(key=prefix+'_search').click().run()
    assert app.session_state[prefix+'_results'][2].shortlist
    widget = app.text_area if source_key == 'lab_description' else app.text_input
    old = widget(key=source_key).value
    widget(key=source_key).input(old+' synthetic edit').run()
    assert not app.exception and 'extraction_snapshot' not in app.session_state
    assert not any(b.key == prefix+'_search' for b in app.button)
    assert not app.dataframe  # Neither old retrieval nor scoring is rendered.
    # Returning to the original input cannot resurrect the old snapshot or results.
    widget = app.text_area if source_key == 'lab_description' else app.text_input
    widget(key=source_key).input(old).run()
    assert 'extraction_snapshot' not in app.session_state and not app.dataframe
    app.button(key='extract_profile').click().run()
    from src.extraction import fingerprint
    snapshot = app.session_state['extraction_snapshot']
    fresh = f"ex_{app.session_state['extraction_generation']}_{fingerprint(snapshot.assay)[:12]}_result"
    assert fresh != prefix and fresh+'_review' not in app.session_state
    assert not app.checkbox(key=fresh+'_component_confirmed').value
    assert not any(b.key == fresh+'_search' for b in app.button)


def test_mock_ui_fabricated_evidence_correction_restores_workflow(search_settings, monkeypatch):
    app = _mock_app(search_settings, monkeypatch, 'fabricated_evidence')
    original = app.session_state['extraction_snapshot'].response_json
    prefix = _review_mock_profile(app, acknowledge=True)
    app.checkbox(key=prefix+'_method_confirmed').check().run()
    app.button(key=prefix+'_confirm').click().run()
    app.button(key=prefix+'_search').click().run()
    report = app.session_state[prefix+'_results'][2]
    assert report.profile.component.value is None and not report.shortlist
    assert any('EVIDENCE.QUOTE' in item.value for item in app.text)
    app.text_input(key=prefix+'_component_value').input('Glucose').run()
    assert prefix+'_results' not in app.session_state and prefix+'_review' not in app.session_state
    assert app.text_area(key=prefix+'_component_quote').value == ''
    assert not app.checkbox(key=prefix+'_component_confirmed').value
    app.selectbox(key=prefix+'_component_provenance').select('explicit').run()
    app.selectbox(key=prefix+'_component_source').select('component_hint').run()
    app.text_area(key=prefix+'_component_quote').input('Glucose').run()
    app.checkbox(key=prefix+'_component_confirmed').check().run()
    app.button(key=prefix+'_confirm').click().run()
    app.button(key=prefix+'_search').click().run()
    assert not app.exception
    report = app.session_state[prefix+'_results'][2]
    assert report.profile.component.value == 'Glucose' and report.shortlist
    assert report.recommended_loinc is None
    assert app.session_state['extraction_snapshot'].response_json == original
    # Editing just the quote also invalidates confirmation/review/results.
    app.text_area(key=prefix+'_component_quote').input('fabricated again').run()
    assert not app.checkbox(key=prefix+'_component_confirmed').value
    assert prefix+'_review' not in app.session_state and prefix+'_results' not in app.session_state


def test_openai_live_ui_is_locked_by_default_and_switch_invalidates_mock(search_settings, monkeypatch):
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false')
    monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')
    import src.extraction_ui as ui
    def forbidden(*args, **kwargs):
        raise AssertionError('Live provider must never be constructed by reruns or locked buttons')
    monkeypatch.setattr(ui, 'OpenAIProvider', forbidden)
    app = _mock_app(search_settings, monkeypatch)
    assert app.selectbox(key='extraction_provider').value == 'Mock Mode'
    app.selectbox(key='extraction_provider').select('OpenAI Live Mode').run()
    assert not app.exception and 'extraction_snapshot' not in app.session_state
    assert app.button(key='extract_profile').disabled
    app.checkbox(key='live_transfer_consent').check().run()
    assert app.button(key='extract_profile').disabled
    assert any('EXTERNAL DATA TRANSFER' in item.value for item in app.warning)
    assert any('locked' in item.value for item in app.info)


def test_openai_live_ui_fake_provider_deliberate_action_review_stale_and_no_fallback(search_settings, monkeypatch):
    import src.extraction_ui as ui
    from src.llm.base import ProviderReply
    from src.llm.mock_provider import MockLLMProvider
    from src.llm.openai_provider import OpenAIProviderError
    monkeypatch.setenv('OPENAI_LIVE_ENABLED', 'true')
    monkeypatch.setenv('OPENAI_LIVE_APPROVED', 'true')
    calls=[]
    class FakeLiveProvider:
        fail=False
        def __init__(self, settings, root, *, consent):
            assert consent
        def extract_semantics(self, assay):
            calls.append(assay.model_dump_json())
            if self.fail: raise OpenAIProviderError('network')
            mock=MockLLMProvider('glucose_mass').extract_semantics(assay)
            return ProviderReply(mock.content,'OpenAI Responses API','live',metadata_json='{"returned_model":"gpt-synthetic-test"}')
    monkeypatch.setattr(ui,'OpenAIProvider',FakeLiveProvider)
    app=_mock_app(search_settings,monkeypatch)
    assert not calls
    app.selectbox(key='extraction_provider').select('OpenAI Live Mode').run()
    assert not calls and app.button(key='extract_profile').disabled
    app.checkbox(key='live_transfer_consent').check().run()
    assert not calls
    app.button(key='extract_profile').click().run()
    assert not app.exception and len(calls)==1
    assert app.session_state['extraction_snapshot'].mode=='live'
    app.run()
    assert len(calls)==1
    prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run()
    assert app.session_state[prefix+'_results'][2].shortlist
    app.text_input(key=prefix+'_component_value').input('Sodium').run()
    assert prefix+'_results' not in app.session_state and prefix+'_review' not in app.session_state
    assert app.session_state['extraction_snapshot'].response.profiles[0].component=='Glucose'
    FakeLiveProvider.fail=True
    app.checkbox(key='live_transfer_consent').check().run()
    app.button(key='extract_profile').click().run()
    assert 'extraction_snapshot' not in app.session_state
    assert any('connection failed' in item.value for item in app.error)
    assert not any('MOCK MODE' in item.value for item in app.warning)


def test_grounded_review_ui_explicit_action_duplicate_prevention_and_stale_state(search_settings,monkeypatch):
    import src.candidate_review_ui as ui
    from src.llm.mock_candidate_review import MockCandidateReviewProvider
    class Spy(MockCandidateReviewProvider):
        identity='spy_mock_review';calls=0
        def review_candidates(self,context):
            self.calls+=1
            return super().review_candidates(context)
    spy=Spy();monkeypatch.setattr(ui,'review_provider',lambda:spy)
    app=_mock_app(search_settings,monkeypatch);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run()
    assert not app.exception and spy.calls==0
    assert app.session_state['grounded_state_result']['display'] is None
    app.button(key='grounded_review_result').click().run()
    assert not app.exception and spy.calls==1
    assert any('Simulated structured review' in c.value for c in app.caption)
    app.run();app.button(key='grounded_review_result').click().run()
    assert spy.calls==1
    app.text_input(key=prefix+'_query').input('glucose').run()
    assert not any(b.key=='grounded_review_result' for b in app.button)
    app.button(key=prefix+'_search').click().run()
    assert app.session_state['grounded_state_result']['display'] is None and spy.calls==1
    app.button(key='grounded_review_result').click().run()
    assert spy.calls==2 and not app.exception


def test_grounded_review_ui_empty_shortlist_and_both_tracks(search_settings,monkeypatch):
    app=_mock_app(search_settings,monkeypatch,'both_tracks')
    result_prefix=_review_mock_profile(app,'result');order_prefix=_review_mock_profile(app,'order')
    app.button(key=result_prefix+'_search').click().run()
    app.button(key=order_prefix+'_search').click().run()
    assert not app.exception
    app.button(key='grounded_review_order').click().run()
    assert any('Additional information' in t.value for t in app.text)
    app.button(key='grounded_review_result').click().run()
    assert not app.exception
    assert app.session_state['grounded_state_order']['key']!=app.session_state['grounded_state_result']['key']
    assert any('deterministic' in c.value for c in app.caption)
    assert any('mock' in c.value for c in app.caption)


def test_grounded_review_ui_failure_is_cached_without_fallback(search_settings,monkeypatch):
    import src.candidate_review_ui as ui
    class Broken:
        identity='broken';calls=0
        def review_candidates(self,context):
            self.calls+=1;raise RuntimeError('Private text must not reach UI')
    broken=Broken();monkeypatch.setattr(ui,'review_provider',lambda:broken)
    app=_mock_app(search_settings,monkeypatch);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run();app.button(key='grounded_review_result').click().run()
    assert not app.exception and broken.calls==1
    assert any('failed validation' in i.value for i in app.info)
    assert not any('Private text' in i.value for i in app.info)
    app.button(key='grounded_review_result').click().run()
    assert broken.calls==1


def test_review_openai_ui_locked_without_calls(search_settings,monkeypatch):
    import src.candidate_review_ui as ui
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false');monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')
    class Inert:
        def __init__(self,*a,**k):pass
        def review_candidates(self,*a):raise AssertionError('Locked UI must not invoke provider')
    monkeypatch.setattr(ui,'OpenAICandidateReviewProvider',Inert)
    app=_mock_app(search_settings,monkeypatch);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run()
    assert app.selectbox(key='grounded_mode_result').value=='Mock Mode'
    app.selectbox(key='grounded_mode_result').select('OpenAI Live Mode').run()
    assert not app.exception and app.button(key='grounded_review_result').disabled
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('grounded_consent_result_'))
    app.checkbox(key=key).check().run()
    assert app.button(key='grounded_review_result').disabled


def test_review_live_ui_simulated_action_duplicate_stale_and_failure(search_settings,monkeypatch):
    import src.candidate_review_ui as ui
    from src.llm.mock_candidate_review import MockCandidateReviewProvider
    from src.llm.base import ProviderReply
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','true');monkeypatch.setenv('OPENAI_LIVE_APPROVED','true')
    calls=[]
    class SimulatedLive:
        identity='simulated_live_test';fail=False
        def __init__(self,settings,root,*,consent):self.consent=consent
        def review_candidates(self,context):
            assert self.consent;calls.append(context.context_id)
            if self.fail:raise ValueError('PRIVATE FAKE FAILURE')
            reply=MockCandidateReviewProvider().review_candidates(context)
            return ProviderReply(reply.content,'SIMULATED OpenAI test provider','live',reply.prompt_version,
                json.dumps({'returned_model':'gpt-synthetic','usage':{'input_tokens':100},'latency_seconds':.01}))
    # Simulated small request ONLY to exercise UI action gates; actual sizing separately tested.
    monkeypatch.setattr(ui,'review_payload',lambda *a:({},1000,'candidate_review_v1'))
    monkeypatch.setattr(ui,'OpenAICandidateReviewProvider',SimulatedLive)
    app=_mock_app(search_settings,monkeypatch);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run();app.selectbox(key='grounded_mode_result').select('OpenAI Live Mode').run()
    assert not calls and app.button(key='grounded_review_result').disabled
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('grounded_consent_result_'))
    app.checkbox(key=key).check().run();assert not calls
    app.button(key='grounded_review_result').click().run()
    assert not app.exception and len(calls)==1
    assert any('SIMULATED OpenAI' in c.value for c in app.caption)
    app.run();app.button(key='grounded_review_result').click().run();assert len(calls)==1
    app.selectbox(key='grounded_mode_result').select('Mock Mode').run()
    assert app.session_state['grounded_state_result']['display'] is None
    app.selectbox(key='grounded_mode_result').select('OpenAI Live Mode').run()
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('grounded_consent_result_'))
    app.checkbox(key=key).check().run()
    app.text_input(key=prefix+'_query').input('glucose').run();app.button(key=prefix+'_search').click().run()
    app.selectbox(key='grounded_mode_result').select('OpenAI Live Mode').run()
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('grounded_consent_result_'))
    app.checkbox(key=key).check().run();SimulatedLive.fail=True
    app.button(key='grounded_review_result').click().run()
    assert not app.exception and len(calls)==2
    assert any('failed validation' in c.value for c in app.info)
    app.button(key='grounded_review_result').click().run();assert len(calls)==2


def test_grounding_rejection_not_rendered_or_replaced_with_mock(search_settings,monkeypatch):
    import src.candidate_review_ui as ui
    from src.llm.base import ProviderReply
    class Invalid:
        identity='independent_invalid_review';calls=0
        def review_candidates(self,context):
            self.calls+=1
            # Independently authored, schema-shaped but missing eligible coverage.
            data={'context_id':context.context_id,'mapping_type':context.mapping_type,'outcome':context.outcome,
                'candidate_reviews':[],'excluded_discussions':[],'comparisons':[],'questions':[],
                'limitation_refs':[k for k,v in context.references.items() if v.kind=='retrieval'],'requires_human_review':True}
            return ProviderReply(json.dumps(data),'PRIVATE REJECTED PROVIDER','mock','candidate_review_v1')
    fake=Invalid();monkeypatch.setattr(ui,'review_provider',lambda:fake)
    app=_mock_app(search_settings,monkeypatch);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run();app.button(key='grounded_review_result').click().run()
    assert not app.exception and fake.calls==1
    assert any('failed validation' in x.value for x in app.info)
    assert not any('PRIVATE REJECTED PROVIDER' in x.value for x in app.caption)
    assert not any('Selected supported axes:' in x.value for x in app.text)
    app.button(key='grounded_review_result').click().run();assert fake.calls==1


def test_catalog_ui_defaults_explicit_action_priorities_duplicates_and_stale_state(search_settings,monkeypatch):
    import src.catalog_review_ui as ui
    from src.llm.catalog_review_provider import MockCatalogReviewProvider
    class Spy(MockCatalogReviewProvider):
        identity='spy_catalog';calls=0
        def select_claims(self,snapshot):self.calls+=1;return super().select_claims(snapshot)
    spy=Spy();monkeypatch.setattr(ui,'catalog_provider',lambda:spy)
    app=_mock_app(search_settings,monkeypatch,review_contract=None);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run()
    assert app.selectbox(key='grounded_contract_result').value=='Claim catalog v2'
    assert app.selectbox(key='catalog_mode_result').value=='Mock Mode' and spy.calls==0
    app.button(key='catalog_review_result').click().run()
    assert not app.exception and spy.calls==1
    assert any('Selected finding' in x.value for x in app.text)
    app.run();app.button(key='catalog_review_result').click().run();assert spy.calls==1
    app.text_input(key=prefix+'_query').input('glucose').run()
    assert not any(b.key=='catalog_review_result' for b in app.button)
    app.button(key=prefix+'_search').click().run()
    assert app.session_state['catalog_state_result']['display'] is None
    app.button(key='catalog_review_result').click().run();assert spy.calls==2


def test_catalog_ui_both_tracks_empty_and_invalid_withholding(search_settings,monkeypatch):
    import src.catalog_review_ui as ui
    from src.llm.base import ProviderReply
    app=_mock_app(search_settings,monkeypatch,'both_tracks',review_contract=None)
    result=_review_mock_profile(app,'result');order=_review_mock_profile(app,'order')
    app.button(key=result+'_search').click().run();app.button(key=order+'_search').click().run()
    app.button(key='catalog_review_order').click().run()
    assert any('Additional information required' in x.value for x in app.text)
    class Invalid:
        identity='invalid_catalog'
        def select_claims(self,snapshot):
            wire=snapshot.wire
            return ProviderReply(json.dumps({'context_id':wire['context_id'],'mapping_type':'result','outcome':wire['outcome'],
                'candidate_reviews':[{'candidate_code':snapshot.legacy.eligible[0].candidate.loinc_num,'claim_ids':['PRIVATE UNKNOWN']}],
                'excluded_discussions':[],'comparison_ids':[],'clarification_ids':[],'requires_human_review':True}),'PRIVATE FAIL','mock','candidate_review_v2')
    monkeypatch.setattr(ui,'catalog_provider',lambda:Invalid())
    app.button(key='catalog_review_result').click().run()
    assert not app.exception
    assert any('selection rejected' in x.value for x in app.info)
    assert not any('PRIVATE FAIL' in x.value for x in app.caption)
    assert app.session_state['catalog_state_result']['key']!=app.session_state['catalog_state_order']['key']


def test_catalog_contract_switch_and_cached_response_validation(search_settings,monkeypatch):
    from dataclasses import replace
    app=_mock_app(search_settings,monkeypatch,review_contract=None);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run();app.button(key='catalog_review_result').click().run()
    assert not app.exception
    app.selectbox(key='grounded_contract_result').select('Evidence references v1 (historical)').run()
    app.selectbox(key='grounded_contract_result').select('Claim catalog v2').run()
    assert app.session_state['catalog_state_result']['display'] is None
    app.button(key='catalog_review_result').click().run()
    state=app.session_state['catalog_state_result'];key=state['key'];result=state['attempts'][key]
    data=json.loads(result.selection_json);data['candidate_reviews'][0]['claim_ids']=['PRIVATE UNKNOWN']
    state['attempts'][key]=replace(result,selection_json=json.dumps(data))
    app.session_state['catalog_state_result']=state;app.run()
    assert not app.exception and any('Cached selection failed grounding validation' in x.value for x in app.info)
    assert not any('Selected finding' in x.value for x in app.text)


def test_catalog_live_ui_locked_gates_without_calls(search_settings,monkeypatch):
    import src.catalog_review_ui as ui
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','false');monkeypatch.setenv('OPENAI_LIVE_APPROVED','false')
    class Inert:
        def __init__(self,*a,**k):pass
        def select_claims(self,*a):raise AssertionError('Locked UI must not call provider')
    monkeypatch.setattr(ui,'OpenAICatalogReviewProvider',Inert)
    app=_mock_app(search_settings,monkeypatch,review_contract=None);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run();app.selectbox(key='catalog_mode_result').select('OpenAI Live Mode').run()
    assert not app.exception and app.button(key='catalog_review_result').disabled
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('catalog_consent_result_'))
    app.checkbox(key=key).check().run();assert app.button(key='catalog_review_result').disabled


def test_catalog_live_ui_simulated_explicit_success_and_failure(search_settings,monkeypatch):
    import src.catalog_review_ui as ui
    from src.llm.base import ProviderReply
    from test_claim_catalog import independent
    monkeypatch.setenv('OPENAI_LIVE_ENABLED','true');monkeypatch.setenv('OPENAI_LIVE_APPROVED','true')
    calls=[]
    class Simulated:
        mode='live';identity='simulated_catalog_live';fail=False
        def __init__(self,*a,consent,**k):self.consent=consent
        def select_claims(self,snapshot):
            assert self.consent;calls.append(1)
            if self.fail:raise RuntimeError('PRIVATE')
            return ProviderReply(json.dumps(independent(snapshot)),'SIMULATED OpenAI catalog test','live','candidate_review_v2',
                json.dumps({'returned_model':'gpt-synthetic','usage':{'input_tokens':100},'latency_seconds':.01}))
    monkeypatch.setattr(ui,'OpenAICatalogReviewProvider',Simulated)
    app=_mock_app(search_settings,monkeypatch,review_contract=None);prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run();app.selectbox(key='catalog_mode_result').select('OpenAI Live Mode').run()
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('catalog_consent_result_'))
    assert not calls
    app.checkbox(key=key).check().run();app.button(key='catalog_review_result').click().run()
    assert not app.exception and len(calls)==1 and any('SIMULATED OpenAI' in x.value for x in app.caption)
    app.run();app.button(key='catalog_review_result').click().run();assert len(calls)==1
    app.text_input(key=prefix+'_query').input('glucose').run();app.button(key=prefix+'_search').click().run()
    app.selectbox(key='catalog_mode_result').select('OpenAI Live Mode').run()
    key=next(c.key for c in app.checkbox if c.key and c.key.startswith('catalog_consent_result_'))
    app.checkbox(key=key).check().run();Simulated.fail=True
    app.button(key='catalog_review_result').click().run()
    assert not app.exception and len(calls)==2 and any('provider failed' in x.value for x in app.info)
    app.button(key='catalog_review_result').click().run();assert len(calls)==2


def test_human_acceptance_in_full_extraction_workflow_and_stale_evidence(search_settings,monkeypatch):
    """Synthetic integration: recorded human action is separate from profile confirmation."""
    app=_mock_app(search_settings,monkeypatch,review_contract=None)
    prefix=_review_mock_profile(app)
    app.button(key=prefix+'_search').click().run()
    assert not app.exception
    def widget(kind,suffix):
        return next(x for x in getattr(app,kind) if (x.key or '').startswith('human_extraction_review:result_') and x.key.endswith(suffix))
    store=app.session_state['human_decision_history'];assert not store.records
    code=app.session_state[prefix+'_results'][2].shortlist[0].candidate.loinc_num
    widget('selectbox','_outcome').select('ACCEPT_EXISTING_CANDIDATE')
    widget('selectbox','_candidate').select(code)
    widget('text_area','_rationale').input('Automated synthetic confirmation: supported core evidence agrees.')
    widget('checkbox','_confirmed').check();widget('button','_record').click().run()
    assert not app.exception
    store=app.session_state['human_decision_history'];assert len(store.records)==1 and store.records[0].state=='current'
    app.button(key=prefix+'_search').click().run()  # changed search latency is not a changed case
    assert not app.exception and app.session_state['human_decision_history'].records[0].state=='current'
    assert len(app.session_state['human_decision_history'].records)==1
    app.text_input(key=prefix+'_component_value').input('Sodium').run()
    assert not app.exception and app.session_state['human_decision_history'].records[0].state=='stale'
