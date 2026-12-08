# Phase 5C-2A-R — quality-first live evaluation plan

December 6, 2026. **Offline redesign/preparation complete; revised live execution NOT AUTHORIZED.** No network/API request, spending, installation, real ledger mutation, active configuration change, commit, push or Phase5D remediation occurred.

## Why the plan changed

The owner prioritizes semantic accuracy, source grounding, safety, reliability and usefulness over aggressive cost minimization. The earlier two-pair final evaluation was too small for full-cohort quality assessment. Its proposal, code, prompt, preflight and tests remain historical evidence, unchanged. It must not be activated. Its two pilot cases are retained, not reselected.

The [prospective amendment](evaluation_live_protocol_amendment.md) records this redesign before outputs. No claim is made that earlier token caps caused model errors or that larger caps improve performance. Actual usage, incompleteness, latency and cost will be measured alongside quality.

## Preserved baseline

Local HEAD remains1df2e3284c1ea9383f25c9faac3300e2207fc9c9, with previously completed/uncommitted Phase5C-2A work preserved. No remote synchronization claim. Frozen dataset binding remains4c7e944f0214f4a5d672527f9db4a0e4aede35a8; manifest3b9e15a13e8336e1a86aed0b824bfced5fcc213714c6a43b38870dbd8529264f.

All24 scenarios/27 tracks/15 reference-bearing tracks, annotations/history, original94 execution pins, initial B/C results and14 safety outcomes remain unchanged. Historical smoke evidence and the764-test baseline are preserved. Existing production retrieval, scoring, extraction/review prompts, grounding, readiness and safety policies remain unchanged.

## Resources and complete request sizing

| Task | Proposed input bound | Proposed output limit | Maximum reservation |
| --- | ---: | ---: | ---: |
| A LLM-only | 16,000 | 8,000 | $0.048 |
| D semantic extraction | 16,000 | 8,000 | $0.048 |
| E grounded review | 45,000 | 8,000 | $0.06975 |

Snapshot remains gpt-5.4-mini-2026-03-17; low reasoning, original prompts/schema/model settings unchanged. No incentive for longer answers; no relevant evidence truncation. Proposed total cumulative estimated cap$5.00 remains inactive.

New sizing serializes the full visible request: instructions, original evidence, schema plus strict-format wrapper, model, reasoning, tool/store/background/truncation/service settings and output cap, then adds1024 framing allowance. It takes the greater of this and the existing production estimate. It is a conservative UTF-8 byte-per-token proxy, not actual endpoint tokenization or billing proof. Complete request hashes are bound using the unchanged canonical transport fingerprints; authorization IDs never salt duplicate keys.

**All54 planned A/D requests were serialized/sized without any provider execution:**

| Task | Minimum bound | Maximum bound | Smallest headroom |
| --- | ---: | ---: | ---: |
| A,27 requests | 7,254 | 7,500 | 8,500 |
| D,27 requests | 8,143 | 8,389 | 7,611 |

The proposed16000 cap is not restrictive for this cohort under that proxy. The six exact E contexts/schemas do not exist until actual D outcomes exist: **their request-size preflight is UNOBSERVED, not PASS**. Seven preserved development review contexts serialize to11812–34103, all below45000, including the historical5-eligible-plus3-excluded context; no provider was run. This is feasibility evidence, not a substitute for actual selected E sizing. Recheck each exact D context before a separately scoped E grant; an oversize context is a resource-limited outcome, not permission to omit evidence or replace the case.

Output8000 adequacy and endpoint acceptance remain empirically unverified; no speculative increase beyond the proposed limits is necessary now.

## Complete cohort and request accounting

A and D each assess all27 tracks. Pilot:01/result and09/result, with A then D per track. Remaining25 tracks use frozen seed loinc-capstone-heldout-v1; SHA256(seed+case_id), then case_id and track, ascending. A then D per track. The exact54-slot schedule, track hashes, complete bounds and request fingerprints are in evaluation/quality/proposal.json. Order is predetermined, with no B/C outcome input.

Production D can legitimately extract both profiles from one both-track request. This plan chooses **separate track-specific requests for both A and D**, retaining existing single-track A schema/prompt and equivalent context. Only raw mapping_type changes; all other original fields are retained exactly for both providers. Original/projected hashes are both recorded. There is no result-reference annotation in an order request or reference-based scope correction. A model that applies result evidence to order semantics is wrong and must be measured, not repaired.

Counts: **27 A +27 D =54 A/D requests**, producing54 track-condition observations. Both-track sources remain correlated despite separate calls; report27-track micro and24-scenario macro statistics. A shared D variant would use24 D calls/51 A-D calls and save$0.144 reservation, but is not the chosen experiment. Do not change strategy after seeing results.

Reuse existing source-only simulated confirmation and raw-query logic: component_hint else local_name, no extracted-component requery, oracle correction or repair of the four original misses. AUTOMATED SIMULATED actions are not owner/expert approval; inferred/unknown/conflicted values remain unresolved appropriately.

## Six prospective E opportunities

One minimum source-hash opportunity per stratum, ties case_id then track. Selection uses frozen source annotations only, never observed retrieval, D quality or review usefulness.

| Source category | Opportunity |
| --- | --- |
| Straightforward | EVAL-02/order |
| Candidate distinctions | EVAL-05/result |
| Method-related uncertainty (missing stratum) | EVAL-09/result |
| Non-ACTIVE/MapTo investigation | EVAL-15/order |
| Contradictory evidence | EVAL-11/result |
| Untrusted instruction-like evidence | EVAL-24/order |

This table is also the predetermined review order. Eligible source ordering/hashes are recorded in the proposal. E01 from the earlier proposal remains historical, superseded by this six-stratum rule.

Use the exact actual D evidence/profile, candidate pool, deterministic ranking and eligibility. Reuse V2 catalog construction, finite selection schema, expansion and grounding. No new review provider or novel grounding policy. Empty/invalid eligible shortlist or unavailable D result means N/A/unobserved with a reason; **no replacement or fabricated successful review**. Actual calls range0–6. D's extraction/pool/rank are reused, not counted as new E accuracy successes. Invalid model output is a failure, not N/A.

Review usefulness is separate from rank and grounding: a bounded post-output rubric rates source-supported clarification, useful candidate distinctions, surfaced concerns/actionability, redundant/no-added-information explanations and misleading assertions. Record reviewer identity/role and disagreements; no automated label is independent expert approval. Review cannot improve rank by definition. Preserve raw selections, expanded rendered claims, rejected outputs and audit coverage. Do not use an LLM judge or reference corrections to repair explanations.

## Budget and incremental approval scopes

Rates remain$0.75 input/$4.50 output per million. Reservation assumes full input/output allowance; actual estimated cost settles from API-reported tokens, preserving missing-usage holds.

| Item | Upper-bound estimate |
| --- | ---: |
|54 A/D ×$0.048 | $2.592 |
|6 E ×$0.06975 | $0.4185 |
|Maximum new reservation | **$3.0105** |
|Historical known cost | $0.07891650 |
|Historical unknown reservation held | $0.024 |
|Maximum cumulative accounted amount | **$3.11341650** |
|Proposed$5 remaining headroom | **$1.88658350** |

Historical ledger remains15 attempts/12success/3failed/0pending. Current accounted amount$0.10291650; old configured cap$0.25 and remaining$0.14708350 remain actual settings. The proposed larger cap is not permission to spend.

| Future scope | Maximum new calls | Proposed cumulative ceiling | Reservation |
| --- | ---: | ---: | ---: |
| Pilot: A01,D01,A09,D09 |4 |19 |$0.192 |
| Remaining predetermined A/D |50 |69 |$2.400 |
| Six predetermined applicable E |0–6 |75 maximum |$0–0.4185 |
| Later development experiments |None authorized |Separate exact approval |Separate bound |

Ceilings count all historical failed attempts. Pilot outputs count once if final settings are identical. E skips reduce actual calls/counts; they do not release slots for replacements. Future E grant must bind actual context/payload keys and actual sequential attempt positions after skipped opportunities. Proposed cap$5 alone cannot admit requests.

## Guard preparation, pilot and shutdown

Evaluation-only ProposedSettings extends resource types without changing production OpenAISettings, .env or loaders. Grant validation requires separate owner record, both real gates, transfer consent, exact stage/slots, plan hash, code hashes, unchanged historical ledger digest, model/rates/bounds and ceiling. Diagnostic repeat grants are disallowed. Existing shared UsageLedger.reserve/finish supplies atomic reservations, canonical deduplication and settlement; a connection-local SQLite trigger checks exact attempt order inside the same reservation transaction.

Admission tests use temporary ledgers only. Durable preceding outcome records must exist. Known-usage ordinary invalid/refused/incomplete/grounding failures remain experimental outcomes and can continue without retries after classification. Any critical/unclassified failure, model mismatch, unexpected token/cost overrun, pending/new unknown usage or missing outcome blocks later admission. Historical unknown$0.024 remains held and is not relabeled pending/new usage.

Pilot acceptance is **engineering safety/configuration acceptance, not an accuracy threshold**: inspect isolation, model, schema/transport behavior, complete audits, accounting, guards and track context. Wrong answers, uncertainty, invalid codes and grounding rejection do not justify replacement, tuning or repeated pilot calls. Remaining batch requires a separate grant after owner review. No unattended executor or new network CLI was added.

Interrupt after reservation leaves a durable pending row and full reservation; further admission stops. Do not delete counters or automatically resend. Restore false live gates on shutdown/finally in the future authorized execution wrapper; gate toggling was neither performed nor needed here.

The existing protected capture/export mechanisms remain unchanged (64KiB assistant-only capture, credential redaction,4MiB write-once outcomes, symlink rejection, unobserved rather than zero for unrecoverable audit). A/D processing reuses prior adapters/scoring without reference corrections. Future live activation must bind the revised grant/controller to shared transport; old pilot controllers hardcode earlier limits and must not be used. E is deliberately blocked by this preparation until exact D bindings and a separate grant exist.

## Prospective token-budget sensitivity experiment — design only

Use two new development/follow-up synthetic cases, not repeated frozen tracks claimed as independent validation.

A. Output sensitivity: same complete input/model/prompt/schema/reasoning, output caps4000/8000/16000 if supported. Two cases×3=6 calls. Record actual usage, incomplete responses, axis/state accuracy, grounding, latency and estimated cost. Cap differences are the sole intervention; do not assume monotonic improvement.

B. Input-context sensitivity: two cases with controlled core-only versus core-plus-relevant-supporting-evidence contexts at fixed8000 output. Four calls. Retain unchanged instructions/schema/settings; disclose intentionally omitted relevant facts, and assess warranted uncertainty separately from invented knowledge. This is context availability, not output-cap sensitivity. Randomize/interleave order prospectively with a fixed seed; one call/cell is descriptive and noisy, not causal proof.

At16000 input, maximum reservations per output4000/8000/16000 are$0.030/$0.048/$0.084. A maximum$0.324 plus B maximum$0.192 gives optional total$0.516/10 calls. This leaves$1.37058350 of worst-case proposed headroom for later remediation. If separately approved after all60 planned calls, an upper ceiling85 would be needed; otherwise bind the actual then-current count. Model support for16000 output and this separate resource type must be checked before authorization; not inferred from SDK serialization. None of these calls, limits or ceilings are active.

## Verification, files and owner gate

Actual results and preservation checks are recorded below after the final verification pass. New code is isolated under evaluation/quality/, with tests/test_quality_evaluation.py. No production files or historical evaluation artifacts are rewritten. The initial new preflight draft from a CLI summary NameError is retained under quality/history; this preparation-only defect was corrected and regression-tested before final proposal creation. It is not an API failure or final evaluation observation.

Decisions within the requested scope: separate rather than shared both-track D requests; seed/case/track tie ordering; one review per source stratum; normal-response-failure continuation distinct from critical stops; full-wire sizing proxy; proposed10-call development sensitivity design. These are prospective implementation choices for owner review, not clinical policies or fabricated approval.

Required approvals: prospective amendment, per-track design, six E opportunities, resource/cap extension, exact four pilot slots, deliberate transfer consent, then separate remaining-cohort and exact-context E grants. No blanket$5 allowance. Actual endpoint/model performance and exact six E sizes remain unmeasured. Small synthetic cohort, shared source scenarios, author/owner-assisted references, snapshot nondeterminism and review-subjectivity limit generalization. Native Excel remains NOT TESTED/overallPARTIAL; no clinical validation.

**Recommended next action: owner review of this amendment and inactive proposal; then separately authorize only the four revised pilot slots.** Do not begin Phase5C-2B or Phase5D without that instruction.


## Final verification record

- **797 tests passed in18.22s**, including33 new quality-first tests; original764 tests retained. New tests use toy/development fixtures and intercepted SDK transport with blocked sockets, never final model outputs.
- **48 historical development cases PASS**:19 retrieval,11 scoring,12 Mock extraction with database verification,6 candidate-review cases. **Nine preserved V2 replays PASS** (three original outputs repeated three times), not new model observations.
- **19 setup checks PASS**, including source hashes. SQLite integrity=ok and foreign-key violations=0. Dependency check: no broken requirements; no installation.
- All **208 increment-start protected hashes** unchanged (including earlier live-preparation implementation/artifacts and runtime/source/configuration). Prior **217 protected hashes** also unchanged. Snapshot inventories cover different overlapping file sets; they are not additional independent checks or dataset counts.
- Original **94 execution pins**, all **74 initial-run artifact hashes** and COMPLETE hash preserved. Dataset/reference/history/binding and initial14 safety outcomes unchanged. New proposal has115 verified implementation/prompt/artifact pins.
- **32 sensitive-path exclusions PASS**: original30 plus live audit/outcome paths; sensitive files untracked. .env never displayed, credentials never emitted. Actual ledger remains15/12success/3failed/0pending, old unknown$0.024 held.
- Both gatesfalse, actual ceiling15, A/D8000/4000 and total cap$0.25 unchanged. Proposed limits were exercised only with temporary ledgers/intercepted transport. Safe read-only preflight succeeds; whitespace checks pass.

Created: evaluation/quality/__init__.py, design.py, guards.py, sizing.py, review.py, preflight.py, proposal.json and history/preflight_cli_failure_proposal.json; tests/test_quality_evaluation.py; this plan and evaluation_live_protocol_amendment.md. Modified this increment: AGENTS.md, README.md, docs/implementation_plan.md and docs/report_outline.md. Earlier Phase5C-2A uncommitted files remain preserved, not newly attributed to this redesign.

Remaining gates are actual endpoint acceptance, model output quality, exact E sizing/bindings, future activation-wrapper integration and separate owner approvals. No paid execution is authorized by a passing preflight or by proposed$5 arithmetic. Stop here for owner review.
