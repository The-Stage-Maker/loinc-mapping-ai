# Phase 2A-2 — OpenAI structured extraction

December 3, 2026 (America/Denver). **Current status: all nine development
scenarios exercised in ten attempts, including the original molar parse failure
and its separately audited successful repeat.** First-attempt outcomes: 5 PASS,
3 FAIL (one unassessable parse failure), 1 PARTIAL. Two semantic/evidence failures
were contained by existing guards. No independent/clinical validation. Both live
gates are disabled and the ten-attempt ceiling is exhausted. See
[openai_validation.md](openai_validation.md) for the consolidated milestone report.
Earlier dated sections preserve implementation and authorization history.

## Architecture and SDK compatibility

The existing `LLMProvider` now has an OpenAI implementation alongside the unchanged
fixture-based MockLLMProvider. Provider construction does not create a client or
send requests. Only `extract_semantics` after configuration/consent gates can do so.
The existing SDK is **openai 2.54.0** (Python **3.12.5**). Its installed
`resources/responses/responses.py` exposes `Responses.parse(text_format=...)` and
native Pydantic parsing. Following the offline failure investigation, acquisition
now uses `responses.with_raw_response.create` with the **same strict native schema**
and parses/validates content locally after capturing safe metadata (see below). Offline tests exercise that real SDK over an intercepted
`httpx.MockTransport`; httpx is an existing SDK dependency, not a new installation.

The transport subclass in `openai_schema.py` inherits the **same domain fields and
validators**, removing JSON Schema defaults, requiring every object property, and
forbidding additional properties recursively. Nullable values remain nullable.
[openai_transport_schema.json](openai_transport_schema.json) records this schema.
The adapter builds the native `text.format` JSON Schema envelope, verified offline
against the installed SDK formatter. No duplicate
semantic model or relaxed code/human-approval field was introduced. The adapter
revalidates parsed output using `ExtractionResponse` and checks the requested tracks.
Schema validity still does not prove factual or clinical correctness.

The version-controlled `semantic_extraction_v1` prompt is reused unchanged. User
text is JSON in a separate user-data message, never system instructions. No database
or retrieved candidate pool is sent. Requests set `store=False`, `background=False`,
`tools=[]`, `tool_choice=none`, `truncation=disabled`, Standard/default service tier,
4,000 maximum output tokens and low reasoning effort. No temperature is added:
parameter support differs by model; low reasoning effort is a proposed configuration,
not proof of deterministic model output. No automatic retries or model switching.
The SDK endpoint is explicitly `https://api.openai.com/v1`; timeout is 60 seconds.

A successful extraction retains original input/output separately from corrections,
plus requested/returned model, prompt version, token metadata and latency. Existing
quote/consistency checks, separate order/result review, current per-axis human
confirmation, stale-state invalidation, retrieval and scoring remain authoritative.
An API response is never human approval. Contradictions stay UNKNOWN rather than
becoming false official-candidate hard conflicts. No candidate review LLM, code
assignment, workbook generation or Phase 2B workflow is implemented.

## Proposed model and prices — not independently live verified

Implementation target: **gpt-5.4-mini-2026-03-17**, configurable through OPENAI_MODEL.
This follows the owner's proposed small-model extraction configuration and pins a
specific identifier for reproducibility. Actual returned model is recorded separately;
an unavailable model fails safely without substitution. The installed SDK accepts
the identifier, but this does **not** establish account access, model availability,
server schema acceptance, parameter support or extraction quality.

Owner-supplied Standard pricing assumptions, reported verified December 3:
**$0.75 / million input tokens; $4.50 / million output tokens**. These are configurable
estimates, not independently rechecked here or authoritative billing records. No
external documentation/API requests were made in this offline-only increment.

## Token preflight, limits and persistent spending controls

Initial caps: 10 request attempts, 8,000 estimated input tokens/request, 4,000 output
tokens including reasoning, and $0.25 estimated aggregate spending. Configuration
may reduce these ceilings; increasing them requires a separately reviewed change.

Without adding a tokenizer or making a token-count API call, preflight counts the
UTF-8 bytes of compact JSON containing **all input messages, the full prompt and
strict schema/envelope**, then adds **1,024 tokens** for service framing. Treating
each byte as a token is deliberately conservative for visible byte-tokenized text;
it is not a formal upper bound on undocumented service-side schema serialization,
model framing or future tokenization. No exact tokenizer is installed or claimed.
Preflight over-limit requests are rejected, never silently shortened or split.
`truncation=disabled` requests a server error rather than input truncation.

The nine planned cases estimate **7,714–7,877 tokens** under this policy. Result,
order and both-track examples fit the proposed input cap. This conservative policy
leaves little room for long descriptions and may reject inputs that an exact
counter would accept. Four thousand output tokens appears plausible for these
short structured examples, but actual output/reasoning sufficiency is **unverified**,
especially for both tracks. Incomplete output is rejected; limits are not increased
automatically and no clinically meaningful information is silently discarded.

`runtime/openai_usage.sqlite3` is a **separate**, ignored local SQLite ledger.
An atomic transaction reserves a request slot and estimated worst-case cost before
client creation/submission. A persistent unique digest of input, prompt, schema,
model and generation settings blocks duplicate attempts, including failures,
across reruns/process restarts. Concurrent reservation tests ensure only one wins.
The UI also consumes transfer consent after a request; ordinary reruns do not call
providers. A changed input/model may be a new request, still subject to shared caps.

Worst-case configured reservation:

`(8,000 × $0.75 + 4,000 × $4.50) / 1,000,000 = $0.024/request`.

Ten reservations = **$0.24**. Seven required live cases reserve **$0.168**;
two additional track cases bring nine to **$0.216**. The tenth slot is spare, but
identical content cannot be resubmitted automatically or by repeatedly clicking.
A repeated measurement needs a separately reviewed retry/dedup policy, not a
silently edited description or deletion of the ledger.

The ledger records attempts, pending/success/failed status, UTC timestamp, requested
and returned models, prompt version, preflight estimate, reserved amount and rates,
reported input/output/cached/reasoning tokens, estimated cost, latency and sanitized
error category. A successful status means a valid extraction response, **not**
correct evidence, reviewer confirmation or clinical approval. No raw descriptions,
prompts, response text or keys are logged. Input fingerprints are hashes, not text.

Reported cost = `(input × input_rate + output × output_rate) / million`.
Reasoning is a subset of output and is **not charged again**. Cached tokens are
recorded but conservatively charged at full input price. Missing usage is **null,
not zero**. Failures may cost money; their reservation remains when usage is unknown.
Process crashes leave pending reservations/counts rather than freeing budget.
Known usage replaces the reservation; reported overruns are retained and block
further requests once the estimated cap is exhausted. Ledger failures fail closed.

This is an application estimate/guard, **not an exact billing guarantee**. Pricing
changes, unknown charges, input-estimate error, other programs/accounts, and altered
configuration are outside its control. Keep one ledger for the approved test batch;
do not delete, relocate or reset it to regain budget. Someone controlling local
files can bypass local controls. Use provider-side billing controls/alerts as
additional protection, while checking their actual enforcement behavior privately.

## Configuration, consent and security

Mock Mode remains the default even if live configuration exists. Loading settings,
imports, startup, reruns, preflight and constructing a provider never send requests.
Both OPENAI_LIVE_ENABLED and OPENAI_LIVE_APPROVED must be true, followed by a deliberate
UI request button with external-transfer/data confirmation. Manual fallback remains
available. Errors never silently substitute mock output.

After **separate explicit owner approval**, configure locally:

1. Copy `.env.example` to `.env` only if `.env` does not already exist. Preserve any
   existing configuration; edit it locally in VS Code. Never paste an API key into
   this conversation, screenshots, source files, command arguments or Git.
2. Put the real key in local `OPENAI_API_KEY`, or an environment variable. The
   `.env.example` key remains blank. Credentials are read lazily and excluded from
   Settings, exceptions and usage records. Environment overrides `.env`.
3. Keep the proposed model/rates/caps; only after approval set:

```dotenv
OPENAI_LIVE_ENABLED=true
OPENAI_LIVE_APPROVED=true
OPENAI_MODEL=gpt-5.4-mini-2026-03-17
OPENAI_MAX_REQUESTS=10
OPENAI_MAX_INPUT_TOKENS=8000
OPENAI_MAX_OUTPUT_TOKENS=4000
OPENAI_BUDGET_USD=0.25
OPENAI_INPUT_USD_PER_MILLION=0.75
OPENAI_OUTPUT_USD_PER_MILLION=4.50
OPENAI_TIMEOUT_SECONDS=60
OPENAI_USAGE_PATH=runtime/openai_usage.sqlite3
```

The ledger is restricted to the project `runtime/` directory to keep it separate
from official datasets/database. `.env*`, Streamlit secrets and runtime records
including sidecars are ignored; `.env.example` is trackable. Settings contain no
API key. Do not enable verbose SDK/HTTP tracing or redirect laboratory text to logs.

The warning identifies actual external data transfer. Synthetic or authorized public
examples only; there is no automated PHI detector or proof of authorization.
`store=False` disables requested response storage, **not all provider-side retention**
or abuse-monitoring processing. No zero-data-retention or legal compliance claim.
Inputs remain untrusted; a prompt alone cannot guarantee injection resistance.

## Error behavior

| Condition | Behavior |
| --- | --- |
| No approval/consent/key, over-limit input, exhausted budget, duplicate, unavailable ledger | No API submission; actionable local message/manual fallback |
| Refusal, incomplete/truncated output, no parsed output, invalid schema/track, unexpected tools/content | No accepted profile, no confirmation/scoring; safe message |
| Authentication, rate limit, credits/quota, network, timeout, missing model, other API rejection | Sanitized category-specific message; one attempt, no retry/switch/mock substitution |
| SDK parse error before usage is accessible | Failed attempt, unknown usage, full reservation retained |

Error bodies, exception strings and returned refusal text are not displayed/logged.
A source edit requires new extraction; profile/evidence edits clear confirmations
and downstream results; original extraction remains preserved. Existing bounded
semantic/manual-fallback limitations continue to apply.

## Offline verification and planned live gate

See [openai_validation.md](openai_validation.md) for measured offline results.
The [synthetic live plan](../demo_data/live_extraction_smoke_plan.json) has seven
required cases plus independent order/both-track probes. It is **planned, not run**,
and separate from independent evaluation data.

Safe preflight (no key, approval or network required):

```sh
.venv/bin/python scripts/live_extraction_smoke.py --case glucose_mass
```

After approval/key configuration, launch the UI:

```sh
LOINC_VERSION=2.83 .venv/bin/python -m streamlit run app.py --browser.gatherUsageStats=false --server.address=127.0.0.1
```

Select **OpenAI Live Mode**, inspect only permitted synthetic/public input, check
transfer consent and click **Send extraction request to OpenAI**. No request happens
on selecting the mode or checking consent. Continue through the existing human-review
workflow; missing information must not become a new-term request automatically.

For a single planned request via CLI **only after explicit owner approval**:

```sh
.venv/bin/python scripts/live_extraction_smoke.py --case glucose_mass --send --confirm-external-transfer
```

Repeat deliberately for `glucose_molar`, `blood_unspecified`, `urine_creatinine`,
`property_contradiction`, `unseen_potassium`, `injection_data`, and, if approved,
`glucose_order`, `glucose_both`. There is no auto-loop. UI and CLI share the same
ledger/deduplication; do not send the same case twice through different interfaces.
The CLI prints metadata/rule IDs only, never raw descriptions or responses, and
never records human confirmation. Use the UI for essential interpretation review.
No live invocation was executed during this implementation.


## Live verification stop and resumption gate — December 3, 2026

Actual batch: 2 cumulative attempts, 1 accepted extraction and 1 failed parse;
7 cases NOT RUN. First actual model response used descriptive axis aliases and
produced the expected offline glucose shortlist. The molar case raised ValidationError
inside SDK parsing before parsed output, returned model, completion status or usage
could be recorded. Existing diagnostics cannot distinguish semantic-contract failure
from other parsing/schema issues; do not claim a specific root cause or zero cost.

Key remains private; LOINC_VERSION=2.83 is now configured in local ignored `.env`.
OPENAI_MAX_REQUESTS=9 enforces the owner's cumulative authorization ceiling; the
unused tenth request is not authorized. Both live gates are false. Preserve ledger
with 2 attempts and the failed attempt's full $0.024 reservation. Known cost is
$0.005088; estimated/reserved accounting $0.029088, remaining $0.220912.

The CLI examples above are mechanisms for future explicitly approved use, not
permission to continue this stopped batch. Do not rerun the failed molar input,
query response/model endpoints, change descriptions/prompt/model to evade dedup,
reset ledger, or increase limits. First propose offline diagnostics that capture
sanitized failed output/usage before domain parsing (no key/description/prompt
logging by default), and test with fake responses. No implementation change or
live diagnostic request was made in this verification increment. Further live work
and Phase 2B require separate review/authorization after the failure is understood.

See [sanitized synthetic observations](openai_live_smoke_results.json) for original
accepted output, unclassified failure facts, expected/unrun scenarios and question
quality notes. This report is not the private usage ledger, independent evaluation,
or clinical validation. Extra single-fraction/method questions are a later prompt
refinement consideration; the current prompt remains unchanged.


## Diagnostic acquisition/validation architecture — offline verified December 3

Original live molar cause remains **UNKNOWN**. The old SDK Responses.parse validated
structured text with custom domain validators before returning a response, losing
access to metadata/usage on rejection. New code acquires via installed SDK 2.54.0
`responses.with_raw_response.create`, transiently extracts allowlisted metadata,
then runs SDK envelope parsing, API-status/refusal guards, strict structured shape,
unchanged Pydantic domain/track validators and existing evidence checks. An offline
intercepted test proves the serialized native strict request body is identical to
the previous parse helper. Prompt, model, schema fields, tokens, scoring, retries,
budget and dedup policy are unchanged; no real request tested this acquisition path.

Failure diagnostics distinguish transport / sdk_parsing / schema_validation /
domain_validation / evidence_validation, with HTTP/API status, supported request ID,
returned model, incomplete reason, refusal indicator, token usage and bounded safe
validation locations/types/rule IDs. Raw input values, error messages/ctx, headers,
quotes, descriptions, prompts and complete responses are never persisted. Only
`runtime/openai_usage.diagnostics/<digest>.json` allowlisted metadata is written,
exclusive-create, for future requests; historical ledger and actual live evidence
are untouched. Unknown metadata is not guessed. No persistent raw-response logging.

Usage available in the acquired envelope survives local validation failures and
settles that attempt at configured rates; missing usage retains reservations.
Original failed request still has unknown usage and its $0.024 reservation. The
ledger remains 2 attempts/1 success/1 failure/0 pending, accounting $0.029088 and
$0.220912 remaining; gates false and cap9. Offline tests use only temporary ledgers.

No contract defect was established and no validation was relaxed. Strict wire
required fields are checked explicitly before unchanged custom Pydantic checks.
Evidence issues preserve original output and continue to require clarification/
UNKNOWN through the review adapter. A quote check never proves clinical truth.

**Next proposed live diagnostic is not currently executable:** existing canonical
dedup correctly rejects repeating glucose_molar. A separately approved, offline-tested
single-use repeat permit must preserve the old row, link the authorized repeat to
it, and reserve/count the new attempt atomically without enabling general retries.
No such permit or live call was implemented here. Do not delete records or change
inputs to evade duplicates. The proposed one attempt reserves <=$0.024 and would
bring count to3 (within9). Completing it plus seven unrun cases brings count to10,
requiring explicit revision of the previously authorized ceiling; the tenth remains
unauthorized. Budget estimates still fit $0.25; exact billing is not guaranteed.
See the dated investigation in openai_validation.md for hypotheses, tests and limits.


## Audited diagnostic repeat — implemented and used once, December 3

A narrowly scoped owner-authorized repeat mechanism is now implemented. It does
not replace ordinary dedup. Default provider authorization remains None; there is
no UI force control. Creation requires an existing failed parsing request, its
exact canonical fingerprint and reason investigate_parsing_failure. One grant per
parent, no renewals/overwrites. Private audit table links unchanged parent fingerprint
and distinct repeat attempt ID; IDs identify attempts, not artificially changed
request content. BEGIN IMMEDIATE makes count/cost reservation and single-use
consumption one commit before external execution. Failure/interruption does not
restore permission; budget/count failures before submission consume nothing.

CLI accepts --diagnostic-authorization for an already granted ID only, alongside
normal send/transfer/configuration gates; it never auto-grants. The original
request rows and failed reservation stay intact. Tests cover absent/wrong/consumed
permissions, mismatches, concurrency, caps and durable interrupted reservations.
Local files remain owner-controlled; this is auditable prototype state, not a
production identity/authentication system or exact billing guarantee.

Owner explicitly raised cumulative cap9→10 and authorized ONE repeat only.
It completed (HTTP200, approved snapshot), with all validation/evidence stages
passing; actual substance-concentration profile yields sole 14749-6 shortlist,
92/100, coverage 5/6 under existing rules. Full evidence in openai_validation.md and a separate
diagnostic_repeats entry in openai_live_smoke_results.json. The original failed case
is still FAIL/unknown cause; a later success does not diagnose it.

Current ledger: 3 attempts, 2 successes, 1 failure, 0 pending; known estimated cost
$0.01021275 plus retained unknown $0.024 = accounting $0.03421275; remaining
$0.21578725. Both gates false; authorization consumed; normal/repeat reuse blocked.
Seven cases remain unrun and need separate execution approval despite ceiling 10.
No new live invocation is authorized by these documentation examples. No automatic
retry, model/prompt/schema/token change, raw-response logging, commit or push.


## Final development live batch completed — December 3

Owner authorized exactly seven original unrun fixtures, one attempt each, with
unchanged model/prompt/schema/tokens and no retry/authorization grants. All seven
completed HTTP200 on the approved snapshot. Domain acceptance is not semantic
correctness: blood quotes included JSON syntax rather than field-value substrings;
the contradiction response falsely equated SCnc with mass concentration and missed
the source conflict. Existing evidence/consistency guards withheld affected claims,
kept unresolved values UNKNOWN, prevented false hard conflicts and forced no
shortlist where evidence was insufficient. No silent repair or automatic assignment.

Urine unknown timing/inferred Property stayed uncertain; unseen potassium had no
eligible candidate in its local pool (no global absence conclusion). Injection
probe retained legitimate input meaning without following the instruction-like note.
Order profile worked; both tracks stayed independent, with conservative missing
order Property/Scale and a complete result track. These outcomes, raw parsed
synthetic extractions, quotes/questions and independent offline confirmations are
preserved in the sanitized JSON. Missing order questions and repeated requests to
narrow allowed serum/plasma or name a nonessential Method are later refinement
findings; no prompt tuning occurred in the batch.

Final ledger: **10 attempts,9 domain-accepted,1 parse failure,0 pending**, with one
historical unknown-usage attempt. Known API subtotal11,629input/8,321output including
3,310reasoning,0cached. Known estimated cost$0.04616625 + held$0.024 = accounting
$0.07016625; remaining estimate$0.17983375. No exact total-billing claim. All three
pre-batch request rows and consumed authorization preserved; source/DB/key/prompt/
schema/policies unchanged. Gatesfalse restored; Mock remains default.

**No more requests may execute under the exhausted count cap**, despite money
remaining. Future live work requires explicit revised cumulative limits/approval,
with all history retained; never reset the ledger to recover slots. Prototype
Phase2A2 implementation/development verification is ready for owner review with
recorded semantic failures, not a claim of dependable clinical semantics or 9/9
success. Original molar cause remains UNKNOWN. Next Phase2B should be separately
approved offline-first candidate review with exact-shortlist allowlists, immutable
hard-conflict guards, evidence/uncertainty and separate tracks; no automatic codes
or workbook work here. No additional calls, commits or pushes.

## Phase 2B-2 — OpenAI grounded review, offline only (December 4, 2026)

Owner reviewed/committed Phase 2B-1. OpenAICandidateReviewProvider now reuses shared guarded Responses transport, accounting, diagnostics and failure handling while keeping the strict review schema/prompt/grounding callback separate from extraction. Model-selected claims/differences are validated and rendered through controlled wording; no unrestricted prose, score edits or assignments. Mock remains default; explicit per-track OpenAI actions require gates, context-bound consent and sizing. Both live gates remain false and the ten-attempt ledger is preserved.

See [review integration/preflight and proposed live plan](openai_candidate_review_integration.md), [offline verification and exclusion investigation](openai_candidate_review_validation.md), and [actual sizing records](candidate_review_preflight_results.json). Existing 8,000-input protection blocks every measured nonempty context. No token/count/budget limit was increased. Proposed three-request live batch requires separate staged authorization and review-specific configuration implementation; no live call occurred.
