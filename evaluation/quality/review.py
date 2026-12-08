"""Pure sizing for future actual D contexts using unchanged V2 catalog architecture."""
from src.llm.openai_settings import OpenAISettings
from src.llm.catalog_review_provider import catalog_payload
from src.claim_catalog import PROMPT_VERSION
from src.extraction import fingerprint
from evaluation.quality.sizing import complete_bound


def review_payload(snapshot, proposed):
    if not snapshot.legacy.eligible:
        raise ValueError('NOT_APPLICABLE: actual D shortlist empty; no replacement')
    # Existing catalog helper validates legacy settings. Its messages, schema,
    # catalog and reasoning are reused exactly; only the output cap is prospective.
    data = proposed.model_dump()
    data.update(max_requests=15, max_input_tokens=8000, max_output_tokens=4000,
                review_max_output_tokens=4000, budget_usd=.25)
    payload, bound, model, schema = catalog_payload(snapshot, OpenAISettings(**data))
    payload['max_output_tokens'] = proposed.max_output_tokens
    bound = max(bound, complete_bound(payload, model))
    if bound > proposed.review_max_input_tokens:
        raise ValueError('Complete D context/schema exceeds scope; no truncation')
    canonical = snapshot.wire
    canonical.pop('context_id')
    key = fingerprint(['candidate_review', PROMPT_VERSION, canonical, payload['input'][0],
                       schema, proposed.model, proposed.max_output_tokens, payload['reasoning']])
    return payload, bound, model, schema, key
