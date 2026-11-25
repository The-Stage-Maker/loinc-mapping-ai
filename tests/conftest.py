"""Synthetic fixtures only. No official codes or rows are fabricated."""
import csv

import pytest

from src.loinc_loader import REQUIRED_LOINC_COLUMNS


@pytest.fixture
def synthetic_csv(tmp_path):
    path = tmp_path / 'synthetic_header_only.csv'
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream).writerow(REQUIRED_LOINC_COLUMNS)
    return path
