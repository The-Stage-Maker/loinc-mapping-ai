"""Header-only synthetic CSV fixtures. Official terminology is never copied."""
import csv

import pytest

from src.loinc_loader import CSVValidationError, REQUIRED_LOINC_COLUMNS, validate_csv_header


def write_header(path, columns):
    with path.open('w', encoding='utf-8', newline='') as stream:
        csv.writer(stream).writerow(columns)


def test_header_bom_and_source_unchanged(synthetic_csv):
    before = synthetic_csv.read_bytes()
    assert validate_csv_header(synthetic_csv) == REQUIRED_LOINC_COLUMNS
    assert synthetic_csv.read_bytes() == before


def test_extra_official_columns_allowed(tmp_path):
    path = tmp_path / 'synthetic.csv'
    write_header(path, (*REQUIRED_LOINC_COLUMNS, 'SYNTHETIC_EXTRA_FIELD'))
    assert 'SYNTHETIC_EXTRA_FIELD' in validate_csv_header(path)


def test_missing_required_column(tmp_path):
    path = tmp_path / 'synthetic.csv'
    write_header(path, REQUIRED_LOINC_COLUMNS[1:])
    with pytest.raises(CSVValidationError, match='LOINC_NUM'):
        validate_csv_header(path)


@pytest.mark.parametrize('content', ['', 'a,a\n', ',a\n', '   ,a\n', '"unterminated'])
def test_empty_duplicate_blank_and_malformed_headers(tmp_path, content):
    path = tmp_path / 'synthetic.csv'
    path.write_text(content)
    with pytest.raises(CSVValidationError):
        validate_csv_header(path)


def test_missing_file_is_actionable(tmp_path):
    with pytest.raises(CSVValidationError, match='configured path'):
        validate_csv_header(tmp_path / 'missing.csv')


def test_invalid_utf8(tmp_path):
    path = tmp_path / 'synthetic.csv'
    path.write_bytes(b'\xff\xfe\x00')
    with pytest.raises(CSVValidationError, match='UTF-8'):
        validate_csv_header(path)


def test_header_is_case_sensitive(tmp_path):
    path = tmp_path / 'synthetic.csv'
    write_header(path, ('loinc_num', *REQUIRED_LOINC_COLUMNS[1:]))
    with pytest.raises(CSVValidationError, match='LOINC_NUM'):
        validate_csv_header(path)
