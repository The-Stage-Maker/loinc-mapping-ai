"""Run from any directory: /path/to/.venv/bin/python /path/to/scripts/verify_setup.py."""
import sys
import argparse
import json
from pathlib import Path

# This script is invoked directly rather than installed as a package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError

from src.config import load_settings
from src.loinc_db import inspect_database
from src.setup_checks import check_setup


def main() -> int:
    parser = argparse.ArgumentParser(description='Read-only source/database setup verification')
    parser.add_argument('--verify-hashes', action='store_true',
                        help='Rehash each CSV against its import manifest, beyond size/mtime checks.')
    args = parser.parse_args()
    try:
        settings = load_settings()
        database = inspect_database(settings, verify_hashes=args.verify_hashes)
        checks = check_setup(settings, database_status=database)
    except (ValidationError, OSError):
        print('FAIL Configuration: check paths and LOINC_VERSION in .env; see .env.example.')
        return 1
    for check in checks:
        print(f'{"PASS" if check.ok else "FAIL"} {check.name}: {check.detail}')
    print('Database provenance and validation:')
    print(json.dumps(database, indent=2))
    print('Read-only checks; no data changes or API calls.')
    return 0 if all(check.ok for check in checks) else 1


if __name__ == '__main__':
    raise SystemExit(main())
