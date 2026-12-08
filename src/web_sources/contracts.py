"""Versioned immutable source records, separate from semantic profiles."""
from dataclasses import dataclass
from typing import Literal

VERSION = 'web-source-v1'


class SourceError(ValueError):
    """Safe errors: do not include raw URLs, server bodies or local paths."""


@dataclass(frozen=True)
class Block:
    id: str
    heading: str
    text: str
    location: str
    component: str | None = None
    selectable: bool = True
    reason: str = ''


@dataclass(frozen=True)
class PublishedMapping:
    code: str
    label: str
    component: str | None
    location: str
    original_text: str
    # A syntactically recognizable identifier is not official membership or truth.
    authoritative: Literal[False] = False


@dataclass(frozen=True)
class SourceDocument:
    requested_url: str | None
    final_url: str | None
    retrieved_at: str
    source_type: str
    title: str
    blocks: tuple[Block, ...]
    mappings: tuple[PublishedMapping, ...]
    content_sha256: str
    limitations: tuple[str, ...]
    parser_version: str = VERSION


@dataclass(frozen=True)
class Citation:
    source_hash: str
    block_id: str
    source_start: int
    source_end: int
    input_field: str
    input_start: int
    input_end: int


@dataclass(frozen=True)
class ImportPacket:
    # Serialized input prevents mutation after binding; no execution authority.
    input_json: str
    citations: tuple[Citation, ...]
    source_documents: tuple[SourceDocument, ...]
    component: str | None
    scope_rationale: str
    binding: str
    adapter_version: str = VERSION
