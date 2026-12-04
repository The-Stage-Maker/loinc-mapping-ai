"""Structured extraction boundary, reusing the existing semantic/evidence models."""
import hashlib
import json
import re
from dataclasses import dataclass

from pydantic import model_validator

from src.models import AssayInput, SemanticProfiles
from src.llm.base import LLMProvider
from src.scoring_models import AXES


class ExtractionResponse(SemanticProfiles):
    """Provider content only; trust/provenance metadata comes from the controller."""
    @model_validator(mode='after')
    def full_evidence_contract(self):
        for profile in self.profiles:
            if len(profile.evidence) != 6 or {e.field_name for e in profile.evidence} != set(AXES):
                raise ValueError('Provide exactly one evidence record for each axis, including unknown axes.')
            for item in profile.evidence:
                if getattr(profile, item.field_name) != item.extracted_value:
                    raise ValueError('Axis value and evidence extracted_value must agree.')
                if item.inference_type == 'unknown':
                    if any([item.source_field, item.supporting_text, item.inference_rationale]):
                        raise ValueError('Unknown values must not fabricate evidence.')
                elif not all(str(v or '').strip() for v in [item.extracted_value, item.source_field, item.supporting_text]):
                    raise ValueError('Known values require evidence.')
                if item.inference_type == 'inferred' and not (item.inference_rationale or '').strip():
                    raise ValueError('Inferred evidence requires a rationale.')
                if item.extracted_value is not None and item.extracted_value.strip().casefold() in {'unknown','unspecified','not known','n/a','?','-','xxx'}:
                    raise ValueError('Unknown semantic values must be null, not placeholder text.')
                if item.extracted_value and re.search(r'(?<!\w)[0-9]{3,8}-[0-9](?!\w)', item.extracted_value):
                    raise ValueError('LOINC-like codes are not semantic axis values.')
            method = profile.method_applicability
            if method.distinguishing == 'unknown':
                if method.inference_type != 'unknown' or any([method.source_field, method.supporting_text, method.inference_rationale]):
                    raise ValueError('Unknown applicability must not assert evidence.')
            elif method.inference_type == 'unknown' or not all(str(v or '').strip() for v in [method.source_field,method.supporting_text]):
                raise ValueError('Known applicability requires provenance and quoted evidence.')
            elif method.inference_type == 'inferred' and not (method.inference_rationale or '').strip():
                raise ValueError('Inferred applicability requires a rationale.')
        if re.search(r'(?<!\w)[0-9]{3,8}-[0-9](?!\w)', self.model_dump_json()):
            raise ValueError('Code-like identifiers are not allowed in extraction responses.')
        return self


def fingerprint(value) -> str:
    payload=value.model_dump(mode='json') if hasattr(value,'model_dump') else value
    return hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()


@dataclass(frozen=True)
class ExtractionSnapshot:
    # Immutable serialized copies keep original provider content separate from edits.
    input_json: str
    response_json: str
    provider_name: str
    mode: str
    prompt_version: str
    metadata_json: str = '{}'

    @property
    def assay(self) -> AssayInput:
        return AssayInput.model_validate_json(self.input_json)

    @property
    def response(self) -> ExtractionResponse:
        return ExtractionResponse.model_validate_json(self.response_json)


class ExtractionError(ValueError):
    pass


def extract_semantics(provider: LLMProvider, assay: AssayInput) -> ExtractionSnapshot:
    reply=provider.extract_semantics(assay)
    try:
        response=ExtractionResponse.model_validate_json(reply.content)
        if response.mapping_type != assay.mapping_type:
            raise ValueError('Mapping tracks differ.')
    except ValueError as exc:
        raise ExtractionError('Provider response failed the structured extraction contract. Nothing is confirmed or scored.') from exc
    return ExtractionSnapshot(assay.model_dump_json(),response.model_dump_json(),reply.provider_name,
                              reply.mode,reply.prompt_version,reply.metadata_json)
