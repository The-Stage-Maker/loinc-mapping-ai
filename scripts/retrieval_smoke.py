"""Development smoke searches, separate from the independent final evaluation.

Expected targets are verified against official fields before any search is run.
A missed target is recorded as a retrieval limitation, not silently adjusted.
"""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import APP_TITLE, ATTRIBUTION, load_settings
from src.loinc_db import inspect_database, sha256_file
from src.search import CANDIDATE_COLUMNS, search_candidates

# Added only after programmatic database verification during Phase 1B development.
# These are lexical retrieval targets, not approved mappings for underspecified queries.
TARGETS = {
    '2345-7': ('Glucose', 'MCnc', 'Pt', 'Ser/Plas', 'Qn', ''),
    '14749-6': ('Glucose', 'SCnc', 'Pt', 'Ser/Plas', 'Qn', ''),
    '2951-2': ('Sodium', 'SCnc', 'Pt', 'Ser/Plas', 'Qn', ''),
    '718-7': ('Hemoglobin', 'MCnc', 'Pt', 'Bld', 'Qn', ''),
}
CASES = [
    ('exact_code', '2345-7', 'code', '2345-7', False),
    ('common_analyte', 'glucose', 'text', '2345-7', False),
    ('multi_word', 'glucose serum plasma', 'text', '2345-7', False),
    ('specific_mass_query', 'glucose serum plasma mass volume', 'text', '2345-7', False),
    ('specific_molar_query', 'glucose serum plasma moles volume', 'text', '14749-6', False),
    ('sodium', 'sodium serum plasma', 'text', '2951-2', False),
    ('abbreviation', 'Na+ serum/plasma', 'text', '2951-2', False),
    ('hemoglobin', 'hemoglobin blood', 'text', '718-7', False),
    ('abbreviation_hgb', 'Hgb blood', 'text', '718-7', False),
    ('official_spelling_variant', 'Haemoglobin blood', 'text', '718-7', False),
    ('unlisted_synonym', 'dextrose serum plasma', 'text', '2345-7', False),
    ('punctuation', '"glucose" + serum/plasma', 'text', '2345-7', False),
    ('ambiguous', 'blood glucose', 'text', None, False),
    ('operator_words_as_data', 'NEAR(glucose, serum) OR *', 'text', None, False),
    ('empty', '', 'text', None, False),
    ('symbols_only', '%_*!()', 'text', None, False),
    ('no_results', 'zzznosuchsyntheticterm', 'text', None, False),
    ('fallback', 'glucose serum plasma mass volume', 'text', '2345-7', True),
    ('fallback_substring', 'lucos', 'text', None, True),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Optional JSON report path; no final-evaluation files are modified.')
    args = parser.parse_args()
    settings = load_settings()
    state = inspect_database(settings, verify_hashes=True)
    if not state['ok']:
        parser.error('Database/source verification failed; run verify_setup.py --verify-hashes.')
    before = sha256_file(settings.db_path)
    verified = {}
    with closing(sqlite3.connect(settings.db_path.resolve().as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        for code, expected_axes in TARGETS.items():
            row = db.execute('SELECT * FROM loinc WHERE LOINC_NUM=?', (code,)).fetchone()
            if row is None or tuple(row[field] for field in
                ('COMPONENT', 'PROPERTY', 'TIME_ASPCT', 'SYSTEM', 'SCALE_TYP', 'METHOD_TYP')) != expected_axes:
                parser.error('A development target is absent or its official axes changed. Review targets before proceeding.')
            verified[code] = {target: row[source] for target, source in CANDIDATE_COLUMNS.items()}
            verified[code]['loinc_version'] = settings.loinc_version
    reports = []
    for category, query, mode, expected, fallback in CASES:
        result = search_candidates(settings, query, 'result', mode=mode, force_fallback=fallback)
        identifiers = [candidate.loinc_num for candidate in result.candidates]
        reports.append({
            'category': category, 'query': query, 'mode': mode,
            'strategy': result.strategy, 'normalized_query': result.normalized_query,
            'expansions': list(result.expansions), 'mapping_type': result.mapping_type,
            'active_count': len(result.active), 'inactive_count': len(result.inactive),
            'candidate_count': len(result.candidates), 'limited': result.limited,
            'runtime_seconds': result.runtime_seconds,
            'expected_target': verified.get(expected),
            'expected_in_pool': expected in identifiers if expected else None,
            'expected_pool_rank': identifiers.index(expected) + 1 if expected in identifiers else None,
            'top_active': [c.model_dump() for c in result.active[:3]],
            'top_other_status': [c.model_dump() for c in result.inactive[:3]],
            'warnings': result.warnings,
        })
    after = sha256_file(settings.db_path)
    if before != after:
        parser.error('Database changed during read-only smoke searches.')
    report = {'application': APP_TITLE, 'purpose': 'Development smoke checks; NOT independent final evaluation',
              'attribution': ATTRIBUTION, 'run_at_utc': datetime.now(timezone.utc).isoformat(),
              'configured_release': settings.loinc_version,
              'database_sha256_before': before, 'database_sha256_after': after,
              'retrieval_limit': settings.retrieval_limit,
              'inactive_limit': settings.inactive_retrieval_limit,
              'runtime_scope': 'Per-call elapsed time including database validation and conversion; local warm-cache measurements.',
              'verified_targets': list(verified.values()), 'searches': reports}
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if args.output:
        if args.output.suffix != '.json' or args.output.exists():
            parser.error('Choose a new .json report path; existing files are never overwritten.')
        if args.output.resolve().is_relative_to(settings.source_dir.resolve()):
            parser.error('Do not write reports into the original source directory.')
        args.output.write_text(rendered, encoding='utf-8')
        print(f'Recorded {len(reports)} development searches. Database hash unchanged.')
    else:
        print(rendered, end='')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
