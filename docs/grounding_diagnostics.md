# Offline grounding audit and diagnostic contract

December 4, 2026, America/Denver. **Original live failure root cause: UNKNOWN.**
This increment used synthetic responses, fake clients and intercepted SDK HTTP only. No API/network request, spending or real repeat authorization. Prior uncommitted work and historical evidence were preserved.

## What was established

The actual first review reached evidence_validation after HTTP200/completed, strict wire and Pydantic shape checks. Its rejected content was deliberately not retained. The old provider recorded a generic invalid category and no rule metadata because ReviewError was not a Pydantic ValidationError; safe_errors therefore returned an empty list. That observability defect is confirmed. The discarded response cannot be reconstructed, and simulated failures below do not reproduce it.

The audit followed context building, reference generation, prompt, native strict schema, domain shape, validation, renderer, provider and diagnostics. Frozen serialization roundtrips preserve context/reference identity. The recomputed canonical request fingerprint still exactly matches the original ledger attempt. The provider validates against its detached original context, not a provider-mutated copy. Independent hand-authored reviews of both synthetic fixtures and the frozen official glucose context pass without Mock generation. Candidate/claim order, pair orientation with matching references and clarification ordering are not constrained to Mock output.

The valid frozen example retains2345-7 at92 points/5-of-6 with five matching core axes, Method UNKNOWN and supported non-distinguishing applicability; it discusses the verified14749-6 Property conflict separately. This is an independently written **hypothetical** response, not recovered model output, owner approval or clinical validation.

No valid-review rejection defect was demonstrated. One defensive defect was demonstrated in an intentionally corrupted internal context: Python index -1 selected the last conflict and could pass the old equality check. Added explicit nonnegative/in-range checking. The normal builder emits only enumerate-derived nonnegative indexes; the original frozen context has index0. This is not an explanation of the live failure. A missing comparison now produces a bounded context-integrity rule instead of StopIteration. No valid acceptance condition was relaxed.

## Contract audit and remaining hypotheses

- Strict schema/domain types intentionally allow combinations whose semantics are checked later: arbitrary strings can fit reference fields; axis is nullable for all claim kinds; cross-field eligibility/outcome cannot be established by JSON shape alone. Shape-valid is not grounded.
- METHOD_OPTIONAL uses the context-wide method reference and null axis. POINTS/COVERAGE likewise require null axis; axis-state claims use the exact candidate/axis reference. The prompt's general exact-candidate/axis wording does not enumerate every conditional combination. This is a verified clarity limitation, not proof the model violated policy or that an accepted interpretation was rejected. A future explicit claim/source/null-axis table could be proposed separately; **prompt/schema unchanged here**.
- Existing valid-reference-but-wrong-candidate/axis/kind cases, copied/wrong-track/unknown reference IDs, an unsupported state, missing eligible coverage, incorrect outcome or redundant clarification could each explain a generic old grounding failure. Tests demonstrate these possibilities independently, not their occurrence in the actual response. No likelihood ranking or specific model-error claim is supported.
- Excluded discussion accepts verified EXCLUDED/HARD_CONFLICT and conflict-axis claims; it never accepts supported-axis/score promotion. No missing allowance was demonstrated. The prompt's concise exclusion wording and application details could be documented more explicitly in a later approved refinement, without weakening guards.
- Questions have **references only**, not generated wording. Any ordering of the exact unresolved reference set is accepted; controller wording changes do not invalidate correct references. Free-text question generation is outside the current contract. Unknown comparison claims remain UNKNOWN; a checkbox, score or provider cannot override conflicts.
- Context identity/outcome are controller-owned, not independent model decisions. A model can still produce a shape-valid but invalid alternative; this remains a reject condition.

## Sanitized diagnostics

GroundingError carries only a controller-authored finding and a safe rule-ID message. The provider captures it before rejected content is discarded and before the existing failed-attempt accounting/persistence. Diagnostics are re-sanitized before persistence and retain available API token usage. Raw content, complete responses, input descriptions, supporting quotes, error messages/ctx and credentials are never added. Historical diagnostics are not rewritten.

Each finding contains fixed stage evidence_validation, stable GR.* rule ID, known claim enum when applicable, safe supplied candidate ID, track enum, safe **known context** reference ID, bounded allowlisted field/index location, expected/observed controlled enums when useful, and disposition WITHHELD. Unapproved candidate strings and unknown reference strings are omitted, not echoed. Unknown locations/values are redacted or null. Identifier syntax is bounded as well as context membership. Only the first violation per response is captured (fail fast); tests cover every rejection rule.

| Stable rule | Condition withheld |
| --- | --- |
| GR.CONTEXT_ID | Different context identity |
| GR.TRACK | Wrong mapping track |
| GR.OUTCOME | Alternative to controller outcome |
| GR.REFERENCE_UNKNOWN | Reference absent from this context |
| GR.REFERENCE_TRACK | Known reference carries wrong track |
| GR.REFERENCE_KIND | Wrong source/fact type |
| GR.REFERENCE_CANDIDATE | Source belongs to a different candidate |
| GR.REFERENCE_AXIS | Source belongs to a different axis |
| GR.CANDIDATE_DUPLICATE | Candidate discussed twice in a role |
| GR.CANDIDATE_ALLOWLIST | Code outside that eligible/excluded role |
| GR.ELIGIBLE_COVERAGE | Eligible candidate omitted |
| GR.CLAIM_DUPLICATE | Repeated identical claim |
| GR.EXCLUDED_AXIS | Excluded candidate promoted by non-conflict axis claim |
| GR.COMPARISON_STATE | Claimed state contradicts deterministic comparison |
| GR.EXCLUDED_SCORE | Points/coverage used to promote excluded code |
| GR.UNEXPECTED_AXIS | Axis attached to non-axis points/coverage claim |
| GR.METHOD_OPTIONAL | Unsupported Method exemption/field combination |
| GR.EXCLUSION | Unsupported exclusion claim/field combination |
| GR.HARD_CONFLICT | Conflict index/axis/applicability unsupported |
| GR.PAIR_ALLOWLIST | Pair outside eligible set or same code twice |
| GR.PAIR_DIFFERENCE | Claimed official difference does not exist |
| GR.QUESTION_SET | Missing, duplicate or unapproved clarification topic |
| GR.CONTEXT_AXIS | Required internal comparison absent |

Schema/Pydantic, transport, model-snapshot and authorization failures keep their existing earlier-stage diagnostics; they are not falsely labeled as grounding failures. Context-build preconditions remain local preflight errors. Registry IDs are intended to be stable; future additions need allowlist and coverage updates. The new module has no role in prompt/schema generation or clinical scoring.

## Context-size investigation

See `grounding_context_size_audit.json`. The original compact context is15,021 UTF-8 bytes, with26 references. Full explicitly constructed request JSON is21,458 bytes before SDK defaults; the existing estimate is22,280 including its framing allowance. There are12 repeated local SemanticValue evidence records in two candidates' comparisons (1,512 serialized bytes before outer escaping) and12 repeated rule-source URL occurrences. Candidate official values also appear in the candidate record and per-axis comparisons; long reference prefixes repeat report identity/track/candidate/axis information.

JSON serialization of a context into a message string and escaping that string inside the HTTP JSON envelope are expected layers, **not a demonstrated double-encoding defect**. The API decodes the envelope; the conservative estimator counts its escaped bytes as token-like units rather than using a tokenizer. The one measured actual input was4,965 tokens/22,280 estimate (22.2846%); it does not establish a universal ratio. Both repeated content and estimation pessimism are verified contributors. No external tokenizer or package was used.

Possible future compaction: store local evidence once and reference it from comparisons; centralize repeated source URLs/rule descriptions; use short handles under one context/track identity; avoid transmitting duplicate derived explanations when a bound rule identifier suffices. Such changes require a versioned context/prompt review, roundtrip and cross-track tests, copyright/official-value preservation and fingerprint accounting review. Removing evidence or scope metadata carelessly could destroy traceability or permit leakage. No estimator, context, prompt, schema or limit changed here. The existing five-plus-three stress estimate60,089 still exceeds45,000 and must remain blocked.

## Proposed next diagnostic — not authorized or executable

Propose **exactly one** repeat of review_glucose_with_hard_conflict, unchanged frozen context/prompt/schema/model, review45,000/4,000, no new extraction. It would require separately approved cumulative ceiling **12**, <=**$0.05175** reservation, overall cap unchanged$0.25. From current remaining estimate$0.17234350, a full unknown-usage reservation would leave$0.12059350. These are estimates, not billed costs or permission.

Offline compatibility finding: the existing provider accepts the audited single-use authorization argument and the canonical fingerprint still matches. However, the legacy grant creation/table CHECK restrict max_reservation_usd to$0.024; it also uses reason investigate_parsing_failure. An isolated synthetic ledger test proves a bound legacy grant cannot send the review repeat: reserve rejects$0.05175 before client execution, grant unconsumed, parent unchanged. No project grant or migration was created. Current count11 is also exhausted.

Therefore **do not use the mechanism unchanged or lower the approved limits to fit it**. First obtain separate approval for a narrowly scoped extension of the existing audited mechanism for grounding diagnostics: one failed invalid candidate_review_v1 parent, exact fingerprint/model/prompt binding, fixed permitted reason and <=$0.05175, one use, same atomic budget/count consumption, no renewals, and unchanged historical extraction grants. This is a proposal only; UsageLedger and its schema/limits were not modified in this increment. No general duplicate bypass, force flag, altered case fingerprint or new authorization exists.

Only after that separately reviewed support and owner execution authorization could one repeat run. Capture the new sanitized rule if it fails; never claim a later success/failure diagnoses the discarded original. Stop after that one attempt, retain accounting and restore both gates false. Remaining multiple/instruction cases are outside this one-repeat proposal. No live request occurred during this audit.

## Final measured verification and files

- Baseline383 tests; final **437 passed in8.53s**. New53 diagnostic/audit tests plus one UI rejection test. Targeted diagnostic module **53 passed in0.59s**; direct and fake-provider cases cover all23 registered rules. One additional intercepted installed-SDK test uses httpx.MockTransport. Valid reviews are independently authored rather than taken only from Mock output.
- Read-only isolated comparison with the committed validator confirmed its acceptance of the deliberately corrupted -1 conflict index, and the new range guard's rejection. No normal context field was modified to demonstrate this; original live cause remains UNKNOWN.
- All48 existing regression records reproduced:12 extraction,19 retrieval,11 scoring,six review. Setup19 PASS;30/30 sensitive/generated paths ignored and secrets/database/runtime untracked. SQLite integrity_check=ok, foreign_key_check empty. Dependency consistency, compilation and whitespace checks passed.
- **23 protected artifacts retained identical SHA-256 hashes**, including .env, full real ledger (therefore all11 request rows and existing authorization), actual live results/diagnostics, both prompts, frozen review schema/context, five original source artifacts and official database. Computed strict schema also equals its frozen snapshot. Credential-presence/changed-file checks passed without disclosure. Both live gates remainfalse; Mock default; cap11, extraction8,000/4,000, review45,000/4,000 and$0.25 unchanged; remaining estimated budget$0.17234350.
- No actual API/network call, spending, new real grant, dependency install, source/database write, historical evidence edit, commit or push occurred. No Phase3 work. All temporary grants/accounting in tests were isolated synthetic fixtures, never project authorization.

Files added: src/grounding_diagnostics.py, tests/test_grounding_diagnostics.py, docs/grounding_diagnostics.md, docs/grounding_context_size_audit.json. Files modified this increment: src/candidate_review.py, src/llm/openai_provider.py, src/llm/diagnostics.py, tests/test_search.py, AGENTS.md, docs/openai_candidate_review_integration.md, docs/openai_candidate_review_validation.md and docs/implementation_plan.md. Earlier uncommitted work remains in place.

Stop for owner review. Next scope is a separately approved, narrowly audited review-repeat capability and then exactly one separately authorized diagnostic request; current code/ceiling/grant bounds prevent it. No permission is inferred from these proposals.

## Audited grounding diagnostic repeat — December 4, 2026 (America/Denver)

**Exactly one owner-authorized repeat executed; local grounding REJECTED at GR.REFERENCE_UNKNOWN. No further request/retry. Original historical failure cause remains UNKNOWN.** Sanitized evidence: [repeat result](openai_candidate_review_diagnostic_repeat.json). The request occurred at2026-12-05T06:10:41Z (December4,23:10MST); use the local date for this milestone.

### Scoped permit implementation

Owner explicitly approved ceiling11→12, one exact original glucose review repeat, fixed snapshot gpt-5.4-mini-2026-03-17, review45,000/4,000, reservation <=$0.05175 and unchanged$0.25 budget. Extraction remains8,000/4,000. Only the nonsecret local OPENAI_MAX_REQUESTS changed to12; .env key/unrelated settings preserved. Safe default count10 remains; hard validation now permits12 only, not an unbounded ceiling.

Extended the existing UsageLedger infrastructure with a **review_diagnostic_authorizations** table. No extraction-table migration or old-record edit was needed. Existing diagnostic_authorizations retains its reason and$0.024 CHECK; its rows are unchanged. New review grants fix task=candidate_review, prompt_version=candidate_review_v1, approved snapshot, reason=investigate_grounding_failure and maximum$0.05175, with one unique parent and no renewal. A grant requires a failed invalid review parent and exact canonical fingerprint. Binding also stores SHA-256 fingerprints of prompt, strict schema, full context and explicitly supplied request payload, plus model/task/version. These are canonical-JSON hashes using the existing fingerprint utility, not raw text or publisher checksums.

Shared reserve uses BEGIN IMMEDIATE to validate the binding, count/cost limits and unconsumed grant, insert a distinct repeat-attempt ID and consume the grant in one transaction before the client can run. The parent canonical fingerprint is unchanged; the new random attempt ID distinguishes accounting entries, not manipulated request content. Extraction or unrelated review cannot use the permit; a new UI revision with the same canonical fingerprint but different full context also fails its content hash. Budget/count/reservation failures do not consume permission. Failure/interruption after reservation leaves permission consumed and known usage settled or unknown reservation retained. There is no force control, generic retry loop or auto-grant on reruns.

The existing single-case smoke CLI gained an explicit --grounding-diagnostic-repeat action. Default preflight does not create a grant or provider. Sending still requires --send, --confirm-external-transfer, both gates, a new sanitized output path, exactly11 real historical attempts, the frozen original context, matching failed parent and no preexisting review permit. Only after these checks does the explicit action issue the one grant and call the guarded provider once. It cannot silently re-grant an unused/consumed permit. Tests/approval completed before real permit issuance. No extraction was executed.

### Before execution and actual result

Preflight:11 historical rows/9success/2failed/0pending; estimate$0.17234350 remaining; conservative input22,280 <=45,000; reservation$0.05175. Original schema/prompt/context/official-source hashes and canonical request fingerprint matched. Same frozen synthetic result profile and permitted two-record LOINC2.83 exact-lookup diagnostic pool; no full files, PHI, proprietary data, credential or expected-answer assertions sent. No prompt/schema/context optimization. Existing attribution/copyright and third-party checks remain satisfied for these unchanged records. Both selected records have blank EXTERNAL_COPYRIGHT_NOTICE; code/name/status/release/axes remain linked.

The API returned HTTP200/completed on the requested snapshot. Strict wire and Pydantic shape checks passed. First captured grounding rejection:

| Diagnostic field | Actual safe value |
| --- | --- |
| Rule | GR.REFERENCE_UNKNOWN |
| Stage | evidence_validation |
| Claim type | AXIS_MATCH |
| Supplied candidate | 2345-7 |
| Track | result |
| Reference identifier | null: unknown/unapproved string deliberately omitted |
| Field location | candidate_reviews[0].claims[0].evidence_refs[0] |
| Expected / observed | present / absent |
| Disposition | WITHHELD |

Demonstrated condition: that claim cited an identifier absent from the supplied context catalog. The output therefore did not satisfy the exact-reference contract. It does **not** establish that the underlying glucose axis assertion was semantically wrong. The unknown string/axis are not available from these bounded diagnostics; do not invent them or assume typo/fabrication/cross-track origin. Valid provided references passed the independent offline audit; no implementation defect causing this rejection is demonstrated. Why the identifier was absent, including possible misunderstanding of reference formatting, remains unverified. This new diagnosed rejection does not prove the discarded original had the same cause.

No accepted review, generated controlled-language explanation or automatic code assignment occurred. Rejected content was withheld without repair or Mock fallback. No raw response, arbitrary prose or laboratory description was logged. Later claims, differences/questions and overall review usefulness cannot be assessed from a fail-fast finding. It would be misleading to report a useful accepted review or semantic test success.

Unchanged **offline deterministic control** remains2345-7, Glucose [Mass/volume] in Serum or Plasma, ACTIVE, MCnc/Pt/Ser/Plas/Qn/blank Method, ORDER_OBS Both, release2.83,92/100 points, coverage5/6, human-review eligible. Excluded14749-6, Glucose [Moles/volume] in Serum or Plasma, has SCnc/Pt/Ser/Plas/Qn/blank Method, ACTIVE/Both/2.83,72points/5-of-6 and PROP.MCNC_SCNC. These facts are not claims that the rejected model output preserved every fact; they are verified scorer/context facts. The diagnostic's2345-7 identifier is in the supplied eligible set.

### Actual usage/accounting and safety restoration

Requested=returned gpt-5.4-mini-2026-03-17, API completed. API-reported **4,965 input/788 output**, including **114 reasoning** as a subset of output, cached0. Latency **6.119903 seconds**. Estimate22,280; actual/estimate22.2846%, not a universal ratio. Initial reservation **$0.05175000**; configured-rate usage-based estimate **$0.00726975** (not verified billing). Reasoning is never charged twice. Known usage settled the attempt despite rejection.

Cumulative ledger **12 attempts:9 successful domain extractions,3 failures,0 pending**. Known subtotals21,559input/9,946output including3,581reasoning,0cached; one historical attempt still has unknown usage, so do not claim exact cumulative token totals. Known usage-based estimate$0.06092625 plus old$0.024 unknown reservation = accounting **$0.08492625**, leaving **$0.16507375** of unchanged$0.25. The two review attempts together account for$0.01476000 estimated known usage; both were rejected. No other extraction/review/authentication/model-list request occurred.

Exactly one new real review grant exists, consumed and linked to the distinct twelfth row. All eleven prior request rows and existing extraction audit rows remain identical. The original failure outcome and old diagnostics were not rewritten. Offline guard checks confirmed consumed authorization reuse and ordinary duplicate submission are blocked without a client call or new row. No new authorization was created during reuse verification. Existing extraction audit CHECK remains$0.024. Both effective gates are false again (persisted .env gates stayed false; request gates were transient process overrides), Mock remains default, key hash unchanged. Count12 is exhausted; remaining money is not permission.

### Actual automated verification and next gate

Before live: **459 tests passed in8.92s**, including22 new isolated repeat tests, unchanged extraction safeguards, all23 grounding rules and intercepted SDK requests. After live: **459 passed in8.84s**. Targeted repeat/exclusion checks23 passed in0.67s. All48 regression records reproduced (12extraction/19retrieval/11scoring/sixreview),19setup checks and30/30 sensitive/generated path checks passed. SQLite integrity_check=ok/foreign_key_check empty. Twenty-one protected artifacts unchanged, including original five sources/database, historical actual results/diagnostics, both prompts, frozen schema/context. Prior real rows/legacy grants additionally compared exactly. Dependency check, compilation and whitespace checks passed. Earlier uncommitted work preserved. No installation, source/database modification, commit/push or Phase3 work.

The increment's audit/diagnostic objective is complete; live review acceptance is **not** established. Original failure remains UNKNOWN; this repeat is specifically diagnosed as an unknown evidence reference. Stop for owner review. Recommended next action is an offline proposal/testing increment for reference-catalog/prompt clarity (and any carefully versioned reference-format change), preserving exact allowlists, scope, hard conflicts and immutable scores. No root-cause assumption, prompt/contract optimization or follow-up call was made here. Any future change or additional live case requires separate approval. Do not automatically correct the reference or rerun the consumed permit.

Files changed this increment: src/llm/usage.py, src/llm/openai_provider.py, src/llm/openai_candidate_review.py, src/llm/openai_settings.py, scripts/live_candidate_review_smoke.py, tests/test_openai_candidate_review.py; added tests/test_review_repeat.py and docs/openai_candidate_review_diagnostic_repeat.json. Updated AGENTS.md, README.md, docs/grounding_diagnostics.md, docs/openai_candidate_review_validation.md, docs/openai_candidate_review_integration.md and docs/implementation_plan.md. Local ignored .env changed only the approved cumulative ceiling. All prior uncommitted files remain in place.

## Claim catalog v2 — offline improvement (December 4, 2026)

Implemented a versioned pre-bound claim catalog instead of model-authored evidence references. Context claim_catalog_v2, dynamic strict schema OpenAIClaimSelectionV2, prompt candidate_review_v2. Existing v1 models/prompt/schema, tests, live failures and audit records remain historical artifacts. Active UI defaults to v2 Mock, with v1 explicitly selectable. No live request or spending; both gates false and count12 unchanged.

See [v2 design, constraints and next live proposal](claim_catalog_v2.md) and [measured contexts/schemas](catalog_review_v2_preflight_results.json). Model responsibilities are selection/prioritization and eligible comparisons; fixed evidence, points, status, conflicts, eligibility and wording remain application-controlled. Context-specific enums constrain candidate/option combinations in the installed SDK; local checks and the unchanged v1 grounding validator validate again. SDK/intercepted HTTP compatibility is verified offline, not actual server/model acceptance.

Positive-control bound22,280→14,768; measured five-plus-three stress60,089→33,901. All nine measured contexts fit the unchanged45,000 limit; arbitrary long-text inputs can still exceed it and are safely rejected without truncation/client/reservation. No actual usage is extrapolated from prior samples. The new version would require one separately authorized normal request, case review_glucose_with_hard_conflict_catalog_v2, proposed cumulative ceiling13 and <=$0.05175 reservation; no v1 repeat permit applies or was created. Original cause UNKNOWN and repeat GR.REFERENCE_UNKNOWN remain unchanged. Stop for owner review.
