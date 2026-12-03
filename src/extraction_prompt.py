"""Offline prompt/schema assembly; no client creation or external call."""
from pathlib import Path

from src.extraction import ExtractionResponse
from src.models import AssayInput

PROMPT_PATH=Path(__file__).resolve().parents[1]/'prompts'/'semantic_extraction_v1.txt'


def extraction_request(assay: AssayInput) -> dict:
    return {'prompt_version':'semantic_extraction_v1',
            'messages':[{'role':'system','content':PROMPT_PATH.read_text(encoding='utf-8')},
                        {'role':'user','content':assay.model_dump_json()}],
            'response_schema':ExtractionResponse.model_json_schema()}
