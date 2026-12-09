"""Prospective task-scoped limits. Historical/global settings are never widened."""
from typing import Literal
from pydantic import Field
from src.llm.openai_settings import OpenAISettings

VERSION='final-ui-live-v1'
MODEL='gpt-5.4-mini-2026-03-17'


class ScopedSettings(OpenAISettings):
    model: Literal['gpt-5.4-mini-2026-03-17'] = MODEL
    max_requests: Literal[31] = 31
    max_input_tokens: Literal[16000,45000]
    max_output_tokens: Literal[8000] = 8000
    budget_usd: Literal[5.0] = 5.0
    input_usd_per_million: Literal[0.75] = .75
    output_usd_per_million: Literal[4.5] = 4.5


def scoped(base: OpenAISettings, task: str) -> ScopedSettings:
    if task not in ('extraction','review'):raise ValueError('Unknown final application task')
    if base.model!=MODEL or base.input_usd_per_million!=.75 or base.output_usd_per_million!=4.5:
        raise ValueError('Prepared model or accounting assumptions changed')
    # This returns an inert task-local object; never updates .env or global settings.
    data=base.model_dump()
    data.update(max_requests=31,max_input_tokens=16000 if task=='extraction' else 45000,
                max_output_tokens=8000,budget_usd=5.)
    return ScopedSettings.model_validate(data)


def reservation(settings):
    return (settings.max_input_tokens*settings.input_usd_per_million+
            settings.max_output_tokens*settings.output_usd_per_million)/1_000_000
