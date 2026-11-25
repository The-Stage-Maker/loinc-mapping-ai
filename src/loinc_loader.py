"""Read-only header validation shared by diagnostics and the streaming importer."""
import csv
from pathlib import Path

REQUIRED_LOINC_COLUMNS = (
    'LOINC_NUM', 'COMPONENT', 'PROPERTY', 'TIME_ASPCT', 'SYSTEM', 'SCALE_TYP',
    'METHOD_TYP', 'CLASS', 'CLASSTYPE', 'VersionLastChanged', 'STATUS', 'RELATEDNAMES2',
    'SHORTNAME', 'ORDER_OBS', 'EXAMPLE_UNITS', 'LONG_COMMON_NAME',
    'EXAMPLE_UCUM_UNITS', 'STATUS_REASON', 'STATUS_TEXT', 'COMMON_TEST_RANK',
    'COMMON_ORDER_RANK', 'VersionFirstReleased', 'DisplayName',
    'EXTERNAL_COPYRIGHT_NOTICE',
)
REQUIRED_HEADERS = {
    'Loinc.csv': REQUIRED_LOINC_COLUMNS,
    'MapTo.csv': ('LOINC', 'MAP_TO', 'COMMENT'),
    'SourceOrganization.csv': ('ID', 'COPYRIGHT_ID', 'NAME', 'COPYRIGHT', 'TERMS_OF_USE', 'URL'),
}


class CSVValidationError(ValueError):
    """Official file is unreadable or its header is incompatible."""


def validate_csv_header(
    path: Path, required_columns: tuple[str, ...] = REQUIRED_LOINC_COLUMNS,
) -> tuple[str, ...]:
    """Read only the first CSV record, preserving exact field names and order."""
    try:
        with path.open('r', encoding='utf-8-sig', newline='') as stream:
            header = next(csv.reader(stream, strict=True), None)
    except (OSError, UnicodeError, csv.Error) as exc:
        raise CSVValidationError(
            f'Cannot read CSV header at {path}. Check the configured path, '
            'read permissions, and official UTF-8 CSV download.'
        ) from exc
    if not header or any(not name.strip() for name in header):
        raise CSVValidationError(f'{path.name}: empty file or blank column name.')
    if len(header) != len(set(header)):
        raise CSVValidationError(f'{path.name}: duplicate column names.')
    missing = sorted(set(required_columns) - set(header))
    if missing:
        raise CSVValidationError(f'{path.name}: missing required columns: {", ".join(missing)}')
    return tuple(header)
