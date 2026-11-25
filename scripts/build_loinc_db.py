"""Build the configured local database; never change original CSV files."""
import json
import argparse
import sqlite3
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError

from src.config import load_settings
from src.loinc_db import build_database


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Build a validated local LOINC SQLite database from configured source files.',
        epilog='Configure LOINC_SOURCE_DIR, LOINC_DB_PATH, and LOINC_VERSION via environment or .env.')
    parser.parse_args()
    started = perf_counter()
    try:
        settings = load_settings()
        manifest = build_database(settings)
    except (OSError, ValueError, sqlite3.Error, ValidationError) as exc:
        print(f'BUILD FAILED: {exc}\nPrevious database was not replaced.', file=sys.stderr)
        return 1
    print(json.dumps({'database': str(settings.db_path),
                      'size_bytes': settings.db_path.stat().st_size,
                      'total_runtime_seconds': round(perf_counter() - started, 4),
                      'manifest': manifest.model_dump()}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
