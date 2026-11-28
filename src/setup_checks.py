"""Shared, read-only diagnostics for the CLI and UI."""
import platform
import sqlite3
import sys
from typing import Any
from importlib.metadata import PackageNotFoundError, version

from pydantic import BaseModel

from src.config import Settings
from src.scoring import load_scoring_config
from src.loinc_db import inspect_database
from src.loinc_loader import CSVValidationError, REQUIRED_HEADERS, validate_csv_header

DEPENDENCIES = ('streamlit', 'pydantic', 'pandas', 'openpyxl', 'RapidFuzz',
                'pytest', 'python-dotenv', 'openai')


class CheckResult(BaseModel):
    name: str
    ok: bool
    detail: str


def check_setup(
    settings: Settings, *, database_status: dict[str, Any] | None = None,
) -> list[CheckResult]:
    results = [
        CheckResult(name='Python', ok=sys.version_info[:2] == (3, 12),
                    detail=f'{platform.python_version()} — {sys.executable}'),
        CheckResult(name='Virtual environment', ok=sys.prefix != sys.base_prefix,
                    detail=sys.prefix),
        CheckResult(name='LOINC release configuration', ok=bool(settings.loinc_version),
                    detail=settings.loinc_version or 'Set LOINC_VERSION in .env; see .env.example.'),
    ]
    for package in DEPENDENCIES:
        try:
            package_version = version(package)
            results.append(CheckResult(name=package, ok=True, detail=package_version))
        except PackageNotFoundError:
            results.append(CheckResult(name=package, ok=False,
                                       detail='Install requirements into .venv.'))
    try:
        with sqlite3.connect(':memory:') as connection:
            connection.execute('CREATE VIRTUAL TABLE probe USING fts5(content)')
        fts_detail = f'SQLite {sqlite3.sqlite_version}; FTS5 available.'
    except sqlite3.OperationalError:
        fts_detail = f'SQLite {sqlite3.sqlite_version}; FTS5 unavailable; Phase 1 needs fallback.'
    results.append(CheckResult(name='SQLite', ok=True, detail=fts_detail))
    for name, path in settings.required_files().items():
        if not path.is_file():
            results.append(CheckResult(name=name, ok=False,
                detail=f'Missing: {path}. Download official files and configure paths in .env; see README.'))
            continue
        try:
            if name in REQUIRED_HEADERS:
                header = validate_csv_header(path, REQUIRED_HEADERS[name])
                detail = f'{path} — {len(header)} columns; header valid (rows not checked).'
            else:
                with path.open('rb') as stream:
                    if not stream.read(1):
                        raise ValueError('File is empty.')
                detail = f'{path} — present and readable; content not yet validated.'
            results.append(CheckResult(name=name, ok=True, detail=detail))
        except (CSVValidationError, OSError, ValueError) as exc:
            results.append(CheckResult(name=name, ok=False, detail=str(exc)))
    database = database_status if database_status is not None else inspect_database(settings)
    detail = database['detail']
    if database['ok']:
        manifest = database['manifest']
        detail = (f"Release {manifest['configured_release']}; schema {manifest['schema_version']}; "
                  f"imported {manifest['imported_at_utc']}; "
                  f"counts {[source['rows'] for source in manifest['sources']]}; "
                  f"release check {manifest['release_comparison']['status']}; "
                  f"source check {database['source_check']}.")
    results.append(CheckResult(name='Local database', ok=database['ok'], detail=detail))
    try:
        policy = load_scoring_config(settings.scoring_config_path)
        results.append(CheckResult(name='Scoring policy', ok=True,
            detail=f'{policy.version}; six-axis weight total {sum(policy.weights.values()):g}; no approval threshold.'))
    except (OSError, ValueError):
        results.append(CheckResult(name='Scoring policy', ok=False,
            detail='Scoring policy missing or invalid. Check SCORING_CONFIG_PATH; see .env.example.'))
    return results
