"""Run from any directory: /path/to/.venv/bin/python /path/to/scripts/verify_setup.py."""
import sys
from pathlib import Path

# This script is invoked directly rather than installed as a package.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pydantic import ValidationError

from src.config import load_settings
from src.setup_checks import check_setup


def main() -> int:
    try:
        checks = check_setup(load_settings())
    except (ValidationError, OSError):
        print('FAIL Configuration: check paths and LOINC_VERSION in .env; see .env.example.')
        return 1
    for check in checks:
        print(f'{"PASS" if check.ok else "FAIL"} {check.name}: {check.detail}')
    print('Phase 0 checks only: no data imported, no row counts verified, no API calls.')
    return 0 if all(check.ok for check in checks) else 1


if __name__ == '__main__':
    raise SystemExit(main())
