"""Nonsecret provider configuration; credentials read separately only for a deliberate request."""
import os
from pathlib import Path
from collections.abc import Mapping
from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field


class OpenAISettings(BaseModel):
    model_config = ConfigDict(frozen=True, extra='forbid', allow_inf_nan=False)
    enabled: bool = False
    live_approved: bool = False
    model: str = Field(default='gpt-5.4-mini-2026-03-17', pattern=r'^gpt-[A-Za-z0-9.\-]{1,100}$')
    max_requests: int = Field(default=10, ge=1, le=15)
    max_input_tokens: int = Field(default=8000, ge=1, le=8000)
    max_output_tokens: int = Field(default=4000, ge=1, le=4000)
    review_max_input_tokens: int = Field(default=8000, ge=1, le=45000)
    review_max_output_tokens: int = Field(default=4000, ge=1, le=4000)
    budget_usd: float = Field(default=0.25, gt=0, le=0.25)
    input_usd_per_million: float = Field(default=0.75, gt=0)
    output_usd_per_million: float = Field(default=4.50, gt=0)
    timeout_seconds: float = Field(default=60, gt=0, le=120)
    ledger_path: Path


class OpenAIReviewSettings(OpenAISettings):
    """Transport settings for review only; extraction settings retain their 8,000 cap."""
    max_input_tokens: int = Field(default=8000, ge=1, le=45000)


def review_settings(settings: OpenAISettings) -> OpenAIReviewSettings:
    data=settings.model_dump()
    data.update(max_input_tokens=settings.review_max_input_tokens,
                max_output_tokens=settings.review_max_output_tokens)
    return OpenAIReviewSettings.model_validate(data)


def load_openai_settings(root: Path, environ: Mapping[str, str] | None = None) -> OpenAISettings:
    values = {**dotenv_values(root/'.env', interpolate=False), **(os.environ if environ is None else environ)}
    keys = {'enabled':'OPENAI_LIVE_ENABLED', 'live_approved':'OPENAI_LIVE_APPROVED',
            'model':'OPENAI_MODEL', 'max_requests':'OPENAI_MAX_REQUESTS', 'max_input_tokens':'OPENAI_MAX_INPUT_TOKENS',
            'max_output_tokens':'OPENAI_MAX_OUTPUT_TOKENS', 'budget_usd':'OPENAI_BUDGET_USD',
            'input_usd_per_million':'OPENAI_INPUT_USD_PER_MILLION', 'output_usd_per_million':'OPENAI_OUTPUT_USD_PER_MILLION',
            'timeout_seconds':'OPENAI_TIMEOUT_SECONDS',
            'review_max_input_tokens':'OPENAI_REVIEW_MAX_INPUT_TOKENS',
            'review_max_output_tokens':'OPENAI_REVIEW_MAX_OUTPUT_TOKENS'}
    data = {field:values[key] for field,key in keys.items() if values.get(key) not in (None,'')}
    path = Path(values.get('OPENAI_USAGE_PATH') or 'runtime/openai_usage.sqlite3').expanduser()
    data['ledger_path'] = (root/path).resolve() if not path.is_absolute() else path.resolve()
    if not data['ledger_path'].is_relative_to((root/'runtime').resolve()):
        raise ValueError('Usage records must remain under the project runtime directory, separate from official data.')
    return OpenAISettings(**data)


def read_api_key(root: Path) -> str:
    values = {**dotenv_values(root/'.env', interpolate=False), **os.environ}
    key = values.get('OPENAI_API_KEY') or ''
    if not key.strip():
        raise ValueError('OpenAI key is not configured. Set OPENAI_API_KEY locally; never paste it into chat.')
    return key
