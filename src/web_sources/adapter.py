"""Explicit human selection -> unchanged AssayInput; never executes an AI provider."""
from dataclasses import asdict
from hashlib import sha256
import json

from src.models import AssayInput
from src.evidence_validation import quote_exists
from .contracts import Citation, ImportPacket, SourceDocument, SourceError, VERSION
from .parser import mapping_like


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def adapt(selections: tuple[tuple[SourceDocument, tuple[str, ...]], ...], *,
          local_name: str, mapping_type: str, component: str | None = None,
          independent_evidence_confirmed: bool = False, scope_confirmed: bool = False,
          page_scope_confirmed: bool = False, rationale: str = '') -> ImportPacket:
    """All selections are whole prepared literal blocks. No axis prefill or labels.

    Attestations mean a human reviewed isolation/applicability, not that the parser
    or a published code established clinical truth. Receipt must accompany the
    input through future UI integration; edits must create a new binding.
    """
    if independent_evidence_confirmed is not True or scope_confirmed is not True or len(rationale.strip()) < 12:
        raise SourceError('Human independent-evidence and Order/Result scope review with rationale required.')
    if mapping_type not in ('order', 'result', 'both') or mapping_like(local_name):
        raise SourceError('Choose an explicit scope and independent local test name.')
    if not selections or len(selections) > 5:
        raise SourceError('Select one to five reviewed sources.')
    pieces, citations, documents = [], [], []
    offset = 0
    for doc, identifiers in selections:
        if doc.parser_version != VERSION or not identifiers or len(set(identifiers)) != len(identifiers):
            raise SourceError('Invalid or duplicate source selection.')
        if doc in documents:
            raise SourceError('Select a source only once.')
        documents.append(doc)
        components = {b.component for b in doc.blocks if b.component}
        if components and component not in components:
            raise SourceError('Select one established component before extraction.')
        for identifier in identifiers:
            matches = [b for b in doc.blocks if b.id == identifier]
            if len(matches) != 1:
                raise SourceError('Unknown source block.')
            b = matches[0]
            if not b.selectable or mapping_like(b.text) or mapping_like(b.heading):
                raise SourceError('Mapping-bearing or unsupported source cannot enter independent extraction.')
            if b.component is not None and b.component != component:
                raise SourceError('Do not merge different resultable components.')
            if components and b.component is None and page_scope_confirmed is not True:
                raise SourceError('Confirm page-wide evidence applicability to the selected component.')
            if pieces:
                offset += 2
            # Keep visible boundaries, but do not inject mapping/code-bearing headings.
            citations.append(Citation(doc.content_sha256, b.id, 0, len(b.text),
                                      'description', offset, offset + len(b.text)))
            pieces.append(b.text)
            offset += len(b.text)
    description = '\n\n'.join(pieces)
    if len(description.encode()) > 50_000:
        raise SourceError('Reviewed source input exceeds adapter limit; choose fewer sections.')
    # Do not infer facts from metadata, titles, published codes or official definitions.
    assay = AssayInput(local_name=local_name, mapping_type=mapping_type, description=description)
    data = {'input': assay.model_dump(mode='json'), 'citations': [asdict(c) for c in citations],
            'documents': [asdict(d) for d in documents], 'component': component,
            'scope_rationale': rationale, 'adapter': VERSION}
    return ImportPacket(assay.model_dump_json(), tuple(citations), tuple(documents), component, rationale, digest(data))


def trace_quote(packet: ImportPacket, source_field: str, quote: str) -> tuple[Citation, ...]:
    """Require one literal section anchor; never assemble quotes across sources."""
    assay = verify_packet(packet)
    if not quote_exists(assay, source_field, quote) or source_field != 'description':
        raise SourceError('Quotation is not anchored in imported evidence.')
    found = []
    for citation in packet.citations:
        passage = assay.description[citation.input_start:citation.input_end]
        if quote in passage:
            found.append(citation)
    if not found:
        raise SourceError('Quotation crosses section boundaries or is not literal.')
    return tuple(found)


def verify_packet(packet: ImportPacket) -> AssayInput:
    """Recheck receipt/content at future handoff; human attestations are not truth."""
    if packet.adapter_version != VERSION:
        raise SourceError('Unsupported source adapter version.')
    assay = AssayInput.model_validate_json(packet.input_json)
    documents = {d.content_sha256:d for d in packet.source_documents}
    for citation in packet.citations:
        doc = documents.get(citation.source_hash)
        blocks = [b for b in doc.blocks if b.id == citation.block_id] if doc else []
        if len(blocks) != 1 or not blocks[0].selectable or citation.input_field != 'description':
            raise SourceError('Source receipt is stale or invalid.')
        b = blocks[0]
        if (citation.source_start != 0 or citation.source_end != len(b.text)
                or assay.description[citation.input_start:citation.input_end] != b.text):
            raise SourceError('Source receipt text has changed.')
    data = {'input':assay.model_dump(mode='json'), 'citations':[asdict(c) for c in packet.citations],
            'documents':[asdict(d) for d in packet.source_documents], 'component':packet.component,
            'scope_rationale':packet.scope_rationale, 'adapter':VERSION}
    if digest(data) != packet.binding:
        raise SourceError('Source receipt binding has changed.')
    return assay
