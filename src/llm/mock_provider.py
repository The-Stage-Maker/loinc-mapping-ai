"""Offline fixture playback, not a real language model or a general extractor."""
import json
from pathlib import Path

from src.extraction import fingerprint
from src.llm.base import ProviderReply, UnsupportedMockInput
from src.models import AssayInput

CASE_PATH=Path(__file__).resolve().parents[2]/'demo_data'/'extraction_cases.json'


def load_mock_cases() -> list[dict]:
    return json.loads(CASE_PATH.read_text(encoding='utf-8'))


class MockLLMProvider:
    def __init__(self, case_id: str | None = None):
        self.case_id=case_id

    def extract_semantics(self, assay_input: AssayInput) -> ProviderReply:
        matches=[case for case in load_mock_cases()
                 if (self.case_id is None or case['id']==self.case_id)
                 and fingerprint(AssayInput.model_validate(case['input']))==fingerprint(assay_input)]
        if len(matches)!=1 or matches[0].get('behavior')=='unsupported':
            raise UnsupportedMockInput('Mock Mode supports exact synthetic fixtures only. Load a supported demo or use manual fallback; edited inputs are not interpreted.')
        case=matches[0]
        content=case['response'] if isinstance(case['response'],str) else json.dumps(case['response'],ensure_ascii=False)
        return ProviderReply(content,'MockLLMProvider (synthetic fixture playback)','mock')
