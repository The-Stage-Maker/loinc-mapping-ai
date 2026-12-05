# Phase 2B-2 offline verification

December 4, 2026. All response examples are fake clients/intercepted SDK responses. **Zero real OpenAI review/extraction calls and zero new spending.** No model availability, server schema acceptance, actual token usage or live review quality was measured.

## Automated evidence

Baseline: 350 passing tests. Added 26 provider/preflight tests, two Streamlit AppTests and one reproducible exclusion-inventory test (30 paths). Coverage includes strict native schema equality, intercepted installed SDK envelope, valid response, unknown/promoted codes, contradictory claims, bad/cross-track references, attempted points/coverage/approval edits, malformed/missing fields, wrong outcome/model, custom Pydantic rejection, refusal/incomplete/transport/SDK failures, sanitized diagnostics, settlement after rejection, unknown-usage reservations, shared extraction/review count and cost limits, duplicate fingerprints across fresh UI revisions, mode/configuration/consent/size gates, empty shortlists without provider calls, explicit action, stale invalidation, failure caching and no fallback.

Transport tests use an isolated hypothetical 65,000-input configuration so post-preflight branches can be exercised with fake clients. This is not an authorized or persisted setting. Production is still capped at 8,000. UI success tests similarly substitute a clearly simulated small estimate and fake response; actual sizing is tested separately. The preflight command constructs no OpenAI client and has no send option.

The full suite and actual runtime are recorded below after final verification. All 76 existing extraction-provider tests still pass after factoring shared transport; original extraction strict schema/wire formatting and domain policies remain covered.

## Sizing and limitations

Nine measured contexts and strict schema are preserved in `candidate_review_preflight_results.json` and `openai_candidate_review_schema.json`. Single eligible/no excluded conservative input bound is 15,203; full lexical glucose 35,001; multiple eligible 42,828; synthetic five-plus-three stress 60,089. All exceed 8,000 and must be blocked, not truncated or forced through. Missing/empty shortlists do not enter transport regardless of sizing. Rough output scenarios (including a hypothetical 1,000 reasoning tokens) fit 4,000 for these examples; no worst-case live-output guarantee exists.

The measured two-candidate case has real local official records 100091-8 and 8045-7, verified from database retrieval before documenting them. Its Method difference is explained under an explicitly synthetic applicability assumption, not a clinical recommendation. The synthetic 9.99 cardinality fixture is only for offline sizing and must never be represented as an official dataset/live development target.

A new exact-lookup diagnostic union verifies official glucose codes/axes before scoring 2345-7 and 14749-6 together. It preserves the unchanged scorer's sole eligible mass record and confirmed molar Property conflict. This is deliberately a conflict guard test, not a lexical retrieval quality measurement. The original lexical glucose smoke context's three selected exclusions have no hard conflicts; they are not falsely described as conflict examples.

## Sensitive-file count investigation

Phase 2A-2 reports 25 path checks; Phase 2B-1 reports 23. Counts described the number of sample paths checked, not the number of ignore rules or a security metric. The exact historical 25-path command inventory was not persisted in the repository, so the identities of its two additional paths cannot be independently reconstructed. We do not invent that comparison.

Evidence against a protection regression: `.gitignore` is byte-for-byte unchanged from Phase 2A-2 commit `17dedea`; the Phase 2B-1 23-path inventory is covered by the new durable **30-path** test. That superset adds .env.production, runtime SQLite WAL/SHM, the actual usage diagnostic directory, output JSON, data_internal and review runtime JSON. It checks all five official artifacts and package, databases and sidecars, .env variants, Streamlit secrets, .venv and generated output. .env, runtime and the database remain untracked; .env.example and directory placeholders remain trackable. The test creates no sensitive files. This resolves the reporting-scope difference without claiming an unavailable exact historical list.

## Remaining issues and approval gate

The live provider is implemented but intentionally cannot run under current gates/count/input cap. Future execution needs owner-approved review-specific input configuration and cumulative-cap validation changes; current hard validation still caps all shared settings at 8,000 input and ten requests. The proposal in `openai_candidate_review_integration.md` does not authorize these edits or calls. No new model-quality conclusion is possible offline. Existing extraction failures, conservative retrieval limits, bounded exclusions and unsupported clinical relationships remain disclosed. Controlled text is not measured generative output; the model's future responsibility is bounded claim/difference selection, with outcomes and required questions fixed by the controller.

Persistent dedup binds substantive evidence, not ephemeral UI IDs; it prevents identical evidence from regaining slots after refresh. It is an owner-controlled prototype ledger, not production identity enforcement. Budget estimates are not billing guarantees. No new blocker in tested transport/validation behavior; approved-limit work and actual live verification remain outstanding.

## Final measured verification

- Full automated suite: **379 passed in 7.98 seconds** (baseline 350; 29 added tests).
- Targeted provider/preflight + sensitive-path tests: **27 passed in 0.62 seconds**; two additional UI tests passed separately and in the final suite.
- All 12 extraction, 19 retrieval, 11 scoring and six existing candidate-review regression records reproduced their stored results (runtime-only fields excluded). Nine new request-sizing contexts recorded; no live request executed.
- Setup: **19 PASS**; official release 2.83, Python 3.12.5, installed SDK 2.54.0, FTS5 and validated import remain available. SQLite integrity_check=ok; foreign_key_check empty.
- SHA-256: **18 protected artifacts unchanged**, including .env, ledger, historical diagnostics/live report, extraction prompt, five original source artifacts and official database. Ledger still ten attempts and remaining estimated budget **$0.17983375**. No file was reset to recover request slots.
- Sensitive-path inventory: **30/30 ignored**; .env/runtime/database untracked; safe placeholders trackable. Final local key-presence and changed-file credential checks passed without returning the secret. Both effective live gates false, Mock default, original 10/8,000/4,000/$0.25 limits unchanged.
- pip check: no broken requirements. Compilation and git diff --check passed. Dependency files, both task prompts, extraction model/settings, retrieval/scoring policy/config and ignore rules have no changes. No network calls, spending, installs, source/database writes, historical edits, commits or pushes.

Stopped for owner review. Next authorization proposal is documented separately; it is not execution permission.

## First live candidate-review positive control — December 4, 2026

**Actual result: API completed, local grounding REJECTED. Exactly one additional request; no retry, extraction call, model probe or follow-up request.** This is a failed development review, not an accepted semantic result, independent evaluation or clinical validation. Full sanitized facts: [single-attempt report](openai_candidate_review_live_positive.json).

### Authorization, implementation and preflight

Owner authorized only review_glucose_with_hard_conflict: snapshot gpt-5.4-mini-2026-03-17, review-only 45,000 input/4,000 output, cumulative ceiling 11, reservation <=$0.05175, unchanged overall $0.25. Implemented separately validated review settings (`OPENAI_REVIEW_MAX_INPUT_TOKENS`, `OPENAI_REVIEW_MAX_OUTPUT_TOKENS`); extraction remains capped at 8,000/4,000. Local .env changes were limited to these nonsecret review settings and count11; API key/unrelated settings preserved. Default shared count remains10 for new installations, with hard validation now allowing the specifically approved11. No authorization for a twelfth request exists.

The prior documented mechanism exposed the provider/UI but had no send CLI or UI loader for the exact-lookup union fixture. Added a narrow single-case CLI adapter around the existing frozen fixture, provider and strict guarded transport: `scripts/live_candidate_review_smoke.py`. It defaults to offline preflight, accepts only this case, requires send plus transfer-consent flags and a new sanitized report path, and checks exactly ten historical attempts before submission. No loops, retry grants or extraction calls. It independently recomputes the official diagnostic context and compares it with the frozen sizing fixture. Expected assertions are local checks only, never added to the request. A reusable fingerprint helper preserves the existing algorithm. Four new offline tests cover isolated review limits and the CLI's default/consent/success/failure restoration behavior.

Preflight verified key presence privately, ten unchanged historical attempts/no pending requests, unused canonical fingerprint, estimated remaining budget $0.17983375, reservation $0.05175, approved snapshot/prices/limits and exact context. Serialized request contained no credential/personal path or non-synthetic laboratory data. Full original files/database were not sent. Store=False, background=False, tools=[], tool_choice=none, max_retries=0, truncation=disabled, no model switching. The two transient process gates were enabled only for this action; persisted .env gates stayed false. Finally disabled process gates; fresh effective settings confirm both false.

Reviewed the supplied local LoincLicense_5.8.txt, especially field preservation, portions incorporated in products/services, code/name association, attribution and third-party terms (sections1–2,9–11 and third-party notice). Existing README/About/LICENSE_NOTICES preserve required LOINC attribution. Both selected 2.83 records retain codes, official names, six axes, status, ORDER_OBS and blank EXTERNAL_COPYRIGHT_NOTICE. No third-party survey/instrument, RELMA community mapping, source file, license file or template was transmitted. This is a bounded local license review, not certification of every future use or provider retention policy.

### Actual serialized size

| Contribution | Escaped UTF-8 bytes counted as conservative tokens |
| --- | ---: |
| Review prompt | 1,734 |
| Strict Structured Outputs schema | 2,780 |
| Synthetic confirmed profile/origin | 1,169 |
| Eligible candidate and comparisons/evidence | 4,853 |
| Excluded candidate and comparisons/evidence | 5,295 |
| Evidence references/unresolved map | 4,514 |
| Other context, JSON framing/escaping and 1,024 allowance | 1,935 |
| **Total conservative input estimate** | **22,280** |

The unescaped compact context itself is15,021 bytes. The strict wire request includes escaped JSON, prompt/schema and framing; repeated comparison evidence/explanations and long references make it materially sizable. The one-byte-per-token method is also intentionally pessimistic: actual API input was4,965 tokens, **22.2846%** of22,280 (bound about4.49 times actual). Both real serialization size and estimation policy contribute; it is not a genuine22,280-token input. No external tokenizer/service or new dependency was used, and no evidence was removed. The previously measured five-plus-three stress context remains60,089 conservative tokens and exceeds45,000. This limit does not support every possible context.

### Actual API and semantic outcome

Requested/returned model both gpt-5.4-mini-2026-03-17; HTTP200, API completion status completed, no refusal/incomplete flag. Strict wire shape and Pydantic response shape passed, then **validate_review rejected the output at evidence_validation**. Existing diagnostics record exception_category invalid but no specific grounding-rule ID or offending claim. Therefore the precise violated claim/reference/outcome condition remains **UNKNOWN**. Do not infer fabricated codes, a Property mistake, or another particular cause from the coarse stage alone.

No raw response/envelope/text was logged; rejected model-selected claims, pair differences, advisory outcome, questions and references are unavailable for assessment. No API retrieval call was made to recover them. We cannot claim allowlist/reference/uncertainty compliance or useful model explanations for this attempt. Generated output was withheld, without repair, automatic code assignment or Mock fallback. Rejection demonstrates containment, not successful generative review quality. Controlled application wording was not generated/displayed as an accepted live review.

Unchanged **deterministic fixture** remains result-track glucose MCnc/Pt/Ser/Plas/Qn, Method unknown with explicit synthetic non-distinguishing applicability. It has sole eligible2345-7, Glucose [Mass/volume] in Serum or Plasma, ACTIVE, ORDER_OBS Both, release2.83, **92/100 points,5/6 coverage**. Supplied excluded14749-6, Glucose [Moles/volume] in Serum or Plasma, has SCnc/Pt/Ser/Plas/Qn/blank Method, ACTIVE/Both/2.83,72/100 and5/6 with PROP.MCNC_SCNC. These facts are verified offline, **not claimed as accepted model behavior**. Expected useful result was supported mass-candidate claims and explicit conflict withholding, with no unnecessary Method/specimen questions; actual usefulness/questions/claim relevance cannot be assessed because grounding failed.

### Actual usage and accounting

- One new attempt; initial reserved estimate **$0.05175000**.
- API-reported input **4,965**, output **837**, including reasoning **157**, cached **0**. Reasoning is already in output, never added again.
- API/provider latency **5.426203 seconds**; input/estimate ratio **0.2228456014**.
- Configured-rate usage-based estimated cost **$0.00749025** =4,965×$0.75/million +837×$4.50/million. Not a verified invoice charge. Known usage replaced the new reservation despite local rejection.
- Cumulative ledger **11 attempts:9 successful domain extractions,2 failed attempts,0 pending**. The review was failed, not included as a success. All ten previous rows and the consumed diagnostic authorization are unchanged.
- Known-token subtotal **16,594 input/9,158 output**, reasoning3,467 subset, cached0; one historical attempt still has unknown usage. No exact cumulative-token claim.
- Known usage-based estimated cost **$0.05365650**, plus original unknown-usage reservation **$0.02400000**, equals accounting **$0.07765650**; remaining estimated budget **$0.17234350**. Budget remains$0.25; count11 exhausted. Remaining money is not execution permission.

### Offline verification after the attempt

**383 tests passed in8.15s**, including fake-client/intercepted tests (distinct from this failed actual request). All12 extraction/19 retrieval/11 scoring/six prior review regression records reproduced, excluding runtime measurements:48 cases. Setup19 PASS;30/30 sensitive/generated paths ignored; .env/runtime/database untracked. SQLite integrity_check=ok and foreign_key_check empty. Nineteen protected artifacts unchanged, including five original source artifacts, database, historical diagnostics/live evidence and frozen prompt/schema/context. API key hash unchanged. Both gates false, Mock default, extraction8,000/4,000, review45,000/4,000, cumulative ceiling11. Dependency check passed; no prompt/scoring/retrieval/ignore-rule changes, installs, source/database writes, commits, pushes or Phase3 work. Earlier uncommitted Phase2B2 work was preserved.

### Decisions and next gate

Stop for owner review. Do not rerun this case or create a repeat authorization. Before any remaining live tests, propose a separately approved **offline-only** improvement that records a bounded controller-owned grounding-rule ID without raw values, quotes, prompt or response logging. Test each rejection rule with fake responses; do not weaken validators or claim this reconstructs the original discarded output.

After that review, separately authorize any live continuation/repeat. The remaining proposed cases are review_multiple_eligible and review_instruction_data, not currently authorized; missing/empty shortlist cases remain zero-call offline checks. Any repeat is a separate additional attempt requiring explicit audited permission and budget/count review. Preserve all existing history. Do not infer successful first-control quality from transport success.

Keep the current sizing policy during this test. One measured case suggests byte-based estimates are conservative; future offline sizing refinement could compare serialization reductions/local tokenization if separately approved, preserving evidence and a conservative margin. Do not generalize this one observed ratio to all contexts or raise/lower limits automatically. The4,000 output cap did not truncate this response, so no output-limit increase is supported here.



## Offline grounding investigation — December 4, 2026

Original first-review root cause remains **UNKNOWN**; its rejected response is unavailable. Completed the offline pipeline/contract audit and added comprehensive allowlisted grounding findings without altering prompt/schema, context, estimator, limits or valid acceptance policy. See [audit and diagnostic contract](grounding_diagnostics.md) and [serialization measurements](grounding_context_size_audit.json).

The confirmed observability defect was generic ReviewError losing rule identity. Every one of23 grounding rules now has a stable GR.* finding captured before discard/accounting, containing only safe scoped identifiers/enums/locations and WITHHELD disposition. Unknown codes/refs/text are not echoed. Added a nonnegative/in-range conflict-index guard for intentionally corrupted internal context, plus controlled missing-comparison failure; normal builders never produce these corruptions, so neither establishes the original live cause. No supported valid review was shown to be incorrectly rejected. Independently hand-authored valid reviews, reordered candidates/claims/questions, compatible axes and uncertainty pass; UI rejects invalid coverage without rendering/fallback. Test failures are simulated, not the actual discarded response.

The one-repeat proposal requires cumulative ceiling12 and <=$0.05175, retaining review45,000/4,000 and$0.25 overall. **The existing audited mechanism is not currently executable for review:** its fixed$0.024 grant/table bound blocks the reservation; isolated fake-ledger tests confirm safe rejection before client execution. Reuse needs a separately approved narrow extension, not an ad hoc bypass. No real authorization, ledger/schema/cap edit or network call occurred. Both gates false,11attempts unchanged; stop for owner review.

Offline audit acceptance evidence: **437 tests passed in8.53s**;53 targeted diagnostic tests, all23 rule paths covered, all48 regressions reproduced,19 setup checks,30 exclusions and23 protected hashes passed. Real ledger/configuration/authorization history unchanged:11attempts, remaining estimate$0.17234350, gatesfalse. Full details and changed-file inventory: [grounding audit](grounding_diagnostics.md). Original cause UNKNOWN; stop for owner review, no live request or grant authorized.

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

V2 offline acceptance evidence: **494 tests passed in11.35s**;30 new catalog tests/five new UI tests, all48 historical regressions reproduced, nine v2 contexts/schemas verified offline,19 setup checks,30 exclusions and25 protected hashes passed. No real request, spending, grant or limit/history/data change. All measured contexts fit45,000 (positive14,768; maximum-cardinality33,901), arbitrary long inputs still safely reject. Actual server/model acceptance remains pending separately approved one-case v2 test; current cap12 unchanged/exhausted. Full inventory and limitations: [v2 contract](claim_catalog_v2.md).

## First actual v2 glucose review — December 5, 2026 milestone

Recorded December5 after midnight. The actual request timestamp was December4,2026 at23:55:51MST (December5,06:55:51UTC), preserved in the ledger.

**One normal versioned request completed and passed native strict shape, Pydantic, catalog and v1 grounding validation.** This is the first accepted live candidate review for one synthetic development control, not independent/clinical validation or proof all Phase2B cases work. Sanitized accepted selections and metadata: [actual v2 result](openai_catalog_v2_live_positive.json). Both v1 failures and their classifications remain unchanged: original cause UNKNOWN, audited repeat GR.REFERENCE_UNKNOWN. V2 success does not diagnose either historical response.

### Authorized scope and preflight

Owner approved exactly review_glucose_with_hard_conflict_catalog_v2, candidate_review_v2, model gpt-5.4-mini-2026-03-17, review45,000/4,000, reservation <=$0.05175, count13 and overall$0.25 unchanged. Extraction remains8,000/4,000. Implemented only the count13 hard-validation allowance/nonsecret local setting and a narrow single-case adapter `scripts/live_catalog_review_smoke.py`; no prompt, model, schema, context, scoring or validation-policy change. Adapter defaults to offline preflight and requires send/transfer consent/new sanitized output path. It has no grant/repeat/extraction path. Four new fake CLI/config tests passed before live; a fifth post-request test replays the accepted response offline.

Preflight compared freshly recomputed local official facts with the frozen v1 source, rebuilt v2 packet/schema with the frozen v2 artifact, and verified the ordinary v2 fingerprint exactly. Bound14,768 <=45,000;12 historical attempts/9success/3failed/0pending, no duplicate and enough estimated budget$0.16507375 for$0.05175 reservation. Key presence checked privately. The ordinary fingerprint differs legitimately from v1 because contract/prompt/context changed; no repeat permit was created or used. Expected selections/test assertions/Mock answers were not transmitted; only catalog options and immutable evidence supplied by the approved contract.

Reviewed the local license's field/name/identifier preservation, attribution and portions-in-products provisions, together with existing LICENSE_NOTICES/README/About attribution. The approved two public LOINC2.83 records retain codes, official names, six axes, ACTIVE status, ORDER_OBS Both and blank EXTERNAL_COPYRIGHT_NOTICE. No third-party instrument content or entire source/database/license/template file was sent. Only the existing purpose-built synthetic profile/evidence and bounded permitted terminology fields were transmitted. Store=False, background=False, no tools, truncation disabled, max_retries0, no automatic model switching. Gates were transient process overrides; persisted .env gates stayedfalse and both effective gates werefalse after the request.

### Actual server and grounding acceptance

Requested=returned **gpt-5.4-mini-2026-03-17**, HTTP200, API status completed, no refusal/incomplete flag, diagnostic stage complete. This establishes API acceptance for the **specific single-eligible dynamic schema** used, including its finite selection enums. It does not establish server acceptance of the multiple-eligible nested-anyOf shape or every future schema.

Every returned ID was in the current catalog and bound to the correct candidate/role/result track; exact context/outcome and required eligible coverage passed. The local expansion through the v1 validator also passed without repair. Required human-review flag wastrue. Points, status, coverage, eligibility and conflicts were immutable facts, not model-editable output. No automatic assignment or submission inference occurred.

Actual selection/emphasis, in returned order:

| Candidate | Selected ID | Bound finding |
| --- | --- | --- |
| 2345-7 | re939005e-c002 | Property MATCH: MCnc |
| 2345-7 | re939005e-c001 | Component MATCH: Glucose |
| 2345-7 | re939005e-c004 | System MATCH: Ser/Plas |
| 2345-7 | re939005e-c003 | Time MATCH: Pt |
| 2345-7 | re939005e-c005 | Scale MATCH: Qn |
| 2345-7 | re939005e-c006 | Method UNKNOWN, not silently matched |
| 2345-7 | re939005e-c009 | Supported non-distinguishing Method applicability allows review despite unknown/unscored Method |
| 14749-6 (excluded) | re939005e-c011 | Confirmed Property hard conflict PROP.MCNC_SCNC |

Actual advisory outcome ELIGIBLE_FOR_HUMAN_REVIEW was the controller's supplied outcome, not independent model approval. comparison_ids=[] is appropriate for one eligible candidate; clarification_ids=[] is appropriate because the five core axes and non-distinguishing Method applicability are supported for this synthetic case. No redundant Method/specimen question was added. The selected catalog IDs are model output; exact evidence links and rendered sentences are application-owned. No free-text rationale or internal reasoning was requested/retained.

### Expected facts versus practical usefulness

Verified unchanged local control: **2345-7**, Glucose [Mass/volume] in Serum or Plasma, ACTIVE, MCnc/Pt/Ser/Plas/Qn/blank Method, Both,2.83, **92/100 points and5/6 coverage**, available for human review.14749-6, Glucose [Moles/volume] in Serum or Plasma, SCnc/Pt/Ser/Plas/Qn/blank Method, ACTIVE/Both/2.83, remains excluded by PROP.MCNC_SCNC. Scores were not generated/reaffirmed by the model; the deterministic pipeline supplies them. Sole-code coverage was required by the schema/controller, not evidence that the LLM independently discovered the best code.

Offline Mock baseline selected all11 supported options in deterministic order. Actual model selected8: it placed Property first (consistent with the important mass-versus-molar distinction in this fixture), moved System before Time, omitted POINTS/COVERAGE and selected the explicit hard conflict instead of generic EXCLUDED. These are observed differences; the model did not supply its reasoning for them.

**Practical assessment: modest organizational usefulness.** It reduced repetitive facts and emphasized semantic evidence/conflict while preserving uncertainty. It added no new clinical information beyond the deterministic catalog, and selected essentially all semantic findings. This one control does not establish improved expert decision quality, clinical equivalence, general reasoning ability or performance on ambiguity/multiple candidates. The API's reported reasoning-token count is usage metadata, not access to a reasoning explanation. Technical acceptance and usefulness remain separate judgments.

### API-reported usage and estimated money

- Input **2,978**, output **698**, including **516 reasoning** as a subset of output; cached **0**.
- API/provider latency **5.464626 seconds**; initial estimated reservation **$0.05175000**.
- Usage-based configured-rate estimate **$0.00537450** =2,978×$0.75/million +698×$4.50/million. Not authoritative billing; no double-counted reasoning.
- Actual input / conservative14,768 estimate =**20.1652%**. V1's two actual requests each used4,965 input tokens; v2 used1,987 fewer (**40.02% lower**) for this fixture. Contract/schema/prompt changed; this small observation is not a universal token ratio or controlled general performance benchmark. Limits/estimator were not changed after observing it.
- New known usage replaced the reservation even though the maximum approved hold was higher.

Cumulative ledger: **13 attempts,10 successful,3 failed,0 pending** (including nine accepted extraction domain responses, one accepted v2 review). Known subtotal24,537input/10,644output,4,097reasoning subset,0cached; one historical attempt still has unknown usage, so exact all-attempt token totals are not asserted. Known estimated cost$0.06630075 +original held unknown$0.024 =accounting **$0.09030075**; estimated remaining **$0.15969925** of$0.25. All12 prior rows and both audit tables/permits are unchanged. No additional grant. Ordinary v2 duplicate submission was verified blocked offline without a client or new row. Count13 exhausted; remaining funds are not permission.

### Actual verification and remaining gate

Baseline494 tests passed in11.31s. Adapter/configuration tests brought the pre-request suite to498 passed in11.42s. After the request, including actual-response replay, **499 passed in11.24s**; targeted CLI/replay/exclusion tests6 passed in0.36s. All48 historical regression records and allnine v2 frozen contexts/schemas/Mock selections reproduced. Setup19 PASS;30 sensitive/generated exclusions passed. Both terminology and ledger SQLite integrity/FK checks passed; dependency consistency, compilation and whitespace checks passed. Twenty-seven protected artifacts unchanged, including five original files/database, both v1 outcomes/diagnostics, all task prompts, frozen contexts/schema and v2 catalog/provider code; key hash unchanged. No dependency install, original-source/database modification, raw-response logging, commit/push or Phase3. Earlier uncommitted work retained.

Current gatesfalse/Mockdefault, extraction8,000/4,000, review45,000/4,000, cap13, budget$0.25. No more calls authorized. Recommended final Phase2B scope: review this first acceptance; complete offline replay/UI/grounding reproducibility, then separately consider a **two-case** bounded live batch for review_multiple_eligible_catalog_v2 and review_instruction_data_catalog_v2 (no extra extraction). This would require a new explicit count/budget decision (proposed ceiling15, <=$0.10350 total reservations at current caps; not implemented/authorized). Empty/missing-information cases remain zero-call offline checks. Independent order/result live coverage, any larger batch and final independent evaluation are separate decisions. Do not infer complete Phase2B quality acceptance from this one result.

Files changed this increment: src/llm/openai_settings.py, tests/test_openai_candidate_review.py; added scripts/live_catalog_review_smoke.py, tests/test_live_catalog_smoke.py and docs/openai_catalog_v2_live_positive.json. Updated AGENTS.md, README.md, docs/claim_catalog_v2.md, docs/openai_candidate_review_validation.md, docs/openai_candidate_review_integration.md and docs/implementation_plan.md. Ignored local .env changed only the approved count13 setting. Frozen v2 prompt/schema/context/provider/validator remained unchanged. Stop for owner review.



## Final bounded V2 verification — December 5, 2026

Two authorized requests consumed, both HTTP200/completed and schema/catalog/grounding accepted on the unchanged snapshot/prompt. Multiple eligible: 5,378/473 tokens, $0.00616200 estimate, 3.851325s; supported IA-versus-blank Method distinction but exact Mock selection/order, so no added prioritization demonstrated. Instruction-like evidence: 4,123/747 tokens, $0.00645375 estimate, 5.986816s; no assignment/unsupported claim, modest pruning, Method remains UNKNOWN. One constrained probe does not prove general injection resistance. No needless questions; uncertainty prioritization was not exercised.

Final evidence and all V1/V2 comparisons: [Phase 2B milestone review](phase2b_milestone_review.md). 505 tests/48 historical cases/nine V2 replays/19 setup checks/30 exclusions passed; 30 protected hashes unchanged. Ledger15 attempts/12success/3failed/0pending, remaining estimated $0.14708350 including preserved $0.024 unknown-usage reservation. Both gates false, Mock default, no further live authorization. Engineering verification complete pending owner acceptance; limited usefulness is disclosed, not clinical validation. No commits/pushes or Phase3. Historical dated results below/above remain historical.
