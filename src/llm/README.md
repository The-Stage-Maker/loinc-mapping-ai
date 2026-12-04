# Extraction providers

MockLLMProvider is exact synthetic fixture playback and remains the default.
OpenAIProvider implements Responses API/Pydantic extraction only, with inert
construction, live configuration/consent gates, persistent request/cost reservations,
no retries and sanitized errors. No live calls were run in Phase 2A-2 implementation.
Both pass through the existing extraction/evidence/review boundaries. See
[architecture and controls](../../docs/openai_integration.md).
