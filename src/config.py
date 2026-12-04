"""Explicit configuration: process environment > local .env > safe defaults."""
from collections.abc import Mapping
from pathlib import Path

from src.llm.openai_settings import OpenAISettings, load_openai_settings
from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field

APP_TITLE = 'AI-Assisted LOINC Mapping System'
APP_SUBTITLE = 'Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation'

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DISCLAIMER = ('This tool provides decision support only. Final LOINC assignment '
              'requires qualified human review.')
ATTRIBUTION = '''This material contains content from LOINC (http://loinc.org).
LOINC is copyright © Regenstrief Institute, Inc. and the Logical
Observation Identifiers Names and Codes (LOINC) Committee and is
available at no cost under the license at http://loinc.org/license.
LOINC® is a registered United States trademark of Regenstrief
Institute, Inc.'''


class Settings(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid')
    project_root: Path
    loinc_version: str | None = Field(default=None, pattern=r'^\d+\.\d+$')
    source_dir: Path
    license_path: Path
    template_path: Path
    db_path: Path
    output_dir: Path
    scoring_config_path: Path
    release_reference_path: Path

    openai: OpenAISettings | None = None

    retrieval_limit: int = Field(default=50, ge=1, le=200)
    inactive_retrieval_limit: int = Field(default=10, ge=0, le=200)
    retrieval_timeout_ms: int = Field(default=3000, ge=1, le=10000)

    def required_files(self) -> dict[str, Path]:
        return {
            'Loinc.csv': self.source_dir / 'Loinc.csv',
            'MapTo.csv': self.source_dir / 'MapTo.csv',
            'SourceOrganization.csv': self.source_dir / 'SourceOrganization.csv',
            'LOINC license': self.license_path,
            'Submission template': self.template_path,
        }


def load_settings(
    root: Path = PROJECT_ROOT, environ: Mapping[str, str] | None = None,
) -> Settings:
    """Do not load API keys into diagnostic objects or mutate os.environ."""
    import os

    root = root.resolve()
    values = {**dotenv_values(root / '.env', interpolate=False),
              **(os.environ if environ is None else environ)}

    def configured_path(key: str, default: str) -> Path:
        path = Path(values.get(key) or default).expanduser()
        return (root / path).resolve() if not path.is_absolute() else path.resolve()

    source = configured_path('LOINC_SOURCE_DIR', '../loinc-source-files')
    return Settings(
        project_root=root,
        openai=load_openai_settings(root, environ),
        scoring_config_path=configured_path('SCORING_CONFIG_PATH', 'config/scoring.json'),
        retrieval_limit=values.get('RETRIEVAL_LIMIT', '50'),
        inactive_retrieval_limit=values.get('INACTIVE_RETRIEVAL_LIMIT', '10'),
        retrieval_timeout_ms=values.get('RETRIEVAL_TIMEOUT_MS', '3000'),
        loinc_version=values.get('LOINC_VERSION') or None,
        source_dir=source,
        license_path=configured_path('LOINC_LICENSE_PATH', str(source / 'LoincLicense_5.8.txt')),
        template_path=configured_path('LOINC_TEMPLATE_PATH', str(source / 'LoincLabSubmissionTemplate.xlsx')),
        db_path=configured_path('LOINC_DB_PATH', 'data/loinc/loinc.sqlite3'),
        output_dir=configured_path('OUTPUT_DIR', 'output'),
        release_reference_path=configured_path('LOINC_RELEASE_REFERENCE_PATH', 'docs/release_reference.json'),
    )
