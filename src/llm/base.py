"""Provider transport contract; validation/review live outside the provider."""
from dataclasses import dataclass
from typing import Protocol

from src.models import AssayInput


@dataclass(frozen=True)
class ProviderReply:
    content: str
    provider_name: str
    mode: str
    prompt_version: str = 'semantic_extraction_v1'
    metadata_json: str = '{}'


class LLMProvider(Protocol):
    def extract_semantics(self, assay_input: AssayInput) -> ProviderReply:
        """Return structured JSON content; the extraction boundary validates it."""
        ...


class UnsupportedMockInput(ValueError):
    pass
