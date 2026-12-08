# Phase 5C-2A: guarded live evaluation preflight

December 6, 2026. **Offline preparation complete; no live execution authorized or performed.** Separate owner authorization is required before any request. No authentication probes, model-list calls, external network requests, spending, dependency installations, commits or pushes occurred.

## Baseline preservation

Initial clean local HEAD: 1df2e3284c1ea9383f25c9faac3300e2207fc9c9 (Phase 5C-1). Remote synchronization was not independently checked. The dataset remains bound to 4c7e944f0214f4a5d672527f9db4a0e4aede35a8, frozen manifest ID 3b9e15a13e8336e1a86aed0b824bfced5fcc213714c6a43b38870dbd8529264f.

The 24 scenarios, 27 tracks, 15 reference-bearing tracks, reference annotations/history, original 94 execution pins, initial B/C observations and 14 safety outcomes remain unchanged. New evaluation-only wiring is uncommitted and separately hash-pinned in evaluation/live/preparation.json, not attributed to historical commits. Initial results were not rerun or repaired.

## Source-only selection

Frozen evaluation/run_rules.json uses seed loinc-capstone-heldout-v1 and ascending hexadecimal SHA-256(seed concatenated with case ID), with case ID tie-breaker. Eligibility uses source stratum, track, reference presence and predeclared escalation annotations; selection has no B/C outcome input.

| Pair | Track | Source semantics | Hash |
| --- | --- | --- | --- |
| Explicit | EVAL-01/result | Urate mass concentration; Pt, Ser/Plas, Qn; explicitly non-distinguishing Method | b8cfbe64cf21c9ece6c189415b76f7860e2bdcee5595b3454ac01ace35f567ec |
| Distinction/uncertainty | EVAL-09/result | Ferritin; MCnc, Pt, Ser/Plas, Qn; unresolved Method/applicability | 0b32e9ac32380791b2716bcadef915f00e2d9853002f36607bbe045ea22e88ec |

Eligible order: explicit 01,03; distinction/uncertainty 09,12,05,06. Full ordering, exclusions and raw-input hashes are in evaluation/live/selection.json. Selection is unique under the frozen rules; no outcome-based tie resolution was needed.

Both-track scenarios are excluded by the original rule, not replaced after results. Production extraction can return both profiles in one call, but this A contract and its grants are single-track. Adding both tracks requires prospective contract, denominator and request-accounting approval; two tracks cannot silently become one paired observation.

**Optional E: EVAL-01/result**, selected by the same hash rule among selected non-escalation cases before any output. E remains disabled, has no authorization slot, and no new review provider was implemented.

## A: LLM-only generation and independent guard

The dedicated evaluation/live/prompts/baseline_a_v1.txt and versioned strict schema request up to five ordered code proposals, six axes with evidence, uncertainty, clarification and abstention. A receives the same serialized raw synthetic fields and result-track context as D. No analyte examples, expected codes, retrieved terminology or reference answers are supplied. Code strings are not restricted to a valid-code enumeration: invalid proposals remain measurable.

A reuses shared structured transport, diagnostics, budget accounting and persistent ledger architecture. It has no SQLite, retrieval, MapTo or reference access during generation. Strict wire/Pydantic/domain checks validate the profile and track; raw capture is separate from accepted parsed output.

After generation only, A-guarded checks exact code membership and official fields in local LOINC 2.83 using parameterized primary-key lookup. It audits invalid codes, inactive terms and confirmed hard conflicts. Filtering preserves model order and retains duplicates for audit; no retrieval, backfill, reranking, reference-based axis correction or automatic assignment occurs.

## D: production integration and simulated confirmation

D uses unchanged production extraction/prompt, source-evidence checks, review adapter, lexical retrieval and deterministic scoring. Confirmation checks the actual named field for quote anchors, bounded interpretation and consistency. Supported explicit values may receive **AUTOMATED SIMULATED** confirmation tokens. Inferences remain inferred; unknown/conflicted/unsupported values remain unresolved. Method applicability requires its own support; notices are not automatically acknowledged or overridden.

These are source-only test actions, not owner or clinical approval. The reused adapter's internal “Human-reviewed” wording does not establish actual human review; evaluation sidecars explicitly record simulated origin.

D uses exactly the frozen B/C query: raw component_hint, otherwise raw local_name. Extracted Component never substitutes; no corrective requery is performed. The intended difference is the extracted/reviewed comparison profile, not a changed lexical query. The four earlier retrieval misses remain unremediated. E stays disabled.

## Bounded audit and exports

Capture retains assistant output text only, maximum 65,536 UTF-8 bytes, under ignored runtime/evaluation_live_audit/. No reasoning text, full envelopes, request headers, credentials, unrelated environment values or unrestricted prompts are stored. Exact-key and credential-pattern redaction applies; credential-like output is rejected after available usage metadata is acquired. Exports are exclusive, path-bound and reject symlinks.

Missing/truncated/redacted/unrecoverable text means **unobserved/incomplete audit**, never zero violations. Raw proposals can be recovered even if profile parsing fails. Structured evidence auditing covers six axes and Method applicability. Anchors do not prove clinical truth; unstructured narrative claims require separate review and are not silently counted as fully audited.

Durable pipeline outcomes go under ignored runtime/evaluation_live_outcomes/; the 4 MiB JSON limit rejects oversize output without truncation. A completed outcome, not merely an API-success row, is required before the next slot. A post-processing failure can leave the unchanged shared ledger recording successful API usage while evaluation records failure; preserve both and stop later slots.

## Comparison metrics

Frozen ranking/condition applicability remains unchanged. Report code validity, semantic correctness of valid codes, discovery Top-1/Top-3, applicable eligible-shortlist outcomes, clarification/abstention, raw/guarded differences, model/application failures, latency, usage and estimated monetary cost. A has no retrieval pool: Recall@50 is N/A.

Frozen A extraction remains N/A. Its new structured profile enables a **prospective supplemental A/D axis/evidence audit**, separately labeled before outputs, without retroactively changing frozen metrics. This checks values/states, unknown/conflicted handling, grounding and coverage. References enter measurement only after output, never generation or simulated correction.

Keep the two pairs separate from the 27-track offline cohort, historical live smokes and Mock/intercepted tests. Do not pool accuracy or claim Hybrid superiority. Attempted failures retain applicable denominators. Slots withheld after a stop have zero attempts but remain visible as withheld observations; no reference fallback, replacement or LLM judge.

## Bounds and estimated cost

Snapshot: gpt-5.4-mini-2026-03-17. Input 8,000; output 4,000; reasoning low; store=False; background=False; no tools, model switching, truncation or automatic retries.

| Order | Task / track | Conservative input bound | Headroom | Reservation |
| --- | --- | ---: | ---: | ---: |
| 1 | A EVAL-01/result | 7,091 | 909 | $0.024 |
| 2 | D EVAL-01/result | 7,980 | 20 | $0.024 |
| 3 | A EVAL-09/result | 7,064 | 936 | $0.024 |
| 4 | D EVAL-09/result | 7,953 | 47 | $0.024 |

These use the unchanged UTF-8 visible-text/schema estimate plus 1,024 overhead, not endpoint-measured tokenization. All fit locally, but D has tight margins. SDK interception/serialization is not actual endpoint acceptance. No relevant evidence was truncated, prompt weakened or cap raised. Configured input/output rates $0.75/$4.50 per million yield $0.024 at full caps, or **$0.096 for four**. Costs are estimates, not billing guarantees.

Read-only actual ledger: **15 attempts; 12 success; 3 failed; 0 pending**. Known estimated cost **$0.07891650**, unknown-usage reservation **$0.024** held, remaining estimate **$0.14708350**. Records/counters were not changed.

Worst-case remaining after four reservations: $0.05108350, below E's $0.05175 reservation by $0.00066650. E needs settled incremental accounting at most $0.09533350, no intervening spending, and separate attempt allowance/owner consent. It must use existing V2 review with exact actual D context/ranking and pass its own size/safety checks. No D context exists yet; empty/invalid context cannot be substituted. E is not guaranteed.

## Inactive exact authorization and stops

authorization_proposed.json is **PROPOSED_NOT_APPROVED**, owner record null. Exactly two A and two D slots bind case, result track, raw hash, canonical prompt/schema/model fingerprint and previous-attempt counts 15,16,17,18. No authorization-ID salt circumvents duplicate protection.

The proposed ceiling 19 exists only in an evaluation-scoped settings type. It requires a separately approved grant/owner record, both actual gates, deliberate transfer consent, matching selection/preparation/code/prompt hashes and historical ledger digest. Global application ceiling stays **15**, both gates **false**, Mock default. This is not an activated allowance.

Shared atomic reservation enforces budget/count/duplicate limits. Each later slot requires successful preceding rows with approved returned model AND durable completed pipeline outcomes. Scope/preflight/budget/duplicate failure prevents sending. Network failure, refusal, incomplete output, schema/domain failure, wrong model, credential issue or pipeline failure stops later slots. Contract-valid semantic mistakes/invalid proposals are measured, not repaired/retried. No replacement case, diagnostic repeat, Mock fallback or automatic spending.

## Actual offline verification

- **764 tests passed in 17.62 seconds**, including 29 new tests; original 735-test implementation baseline preserved.
- New tests use development/toy inputs, blocked sockets and intercepted SDK transport. Selected final cases were serialized/sized only; no live or Mock provider processed them.
- Strict schema/SDK contract, isolation, exact grants, duplicates, missing usage, auditing, safe exports, caps, source-only review and failure stops passed.
- Historical 19 retrieval +11 scoring +12 Mock extraction +6 review: **48 PASS**. Nine preserved V2 replays: **PASS**, not new live data.
- Setup **19 PASS**, including source hashes; SQLite integrity/foreign-key checks **PASS**.
- **217 protected preexisting hashes unchanged**, including sources/template/database, actual .env/ledger, production policies/prompts, original evaluation/history and initial results.
- Original **94 execution pins** verified; **74 initial-run artifact hashes** and COMPLETE preserved; original 14 safety outcomes unchanged.
- Thirty sensitive-path checks plus new audit/outcome runtime paths ignored and sensitive files untracked.

Safe offline inspection: .venv/bin/python -m evaluation.live.preflight
Tests: .venv/bin/python -m pytest -q

The preflight has no send option. Do not rerun --prepare over existing write-once proposal artifacts.

## Files, decisions and owner gate

Created evaluation/live/: baseline, authorization, capture, providers, selection, pipeline, metrics, session and preflight modules; versioned baseline prompt/schema; selection, preparation and proposed-authorization JSON; package initializer. Added tests/test_live_evaluation.py. Updated AGENTS.md, README.md, docs/implementation_plan.md, docs/report_outline.md and this report. No production code/prompt/policy changed.

Implementation choices within approved scope: canonical unsalted fingerprints; ordered A/D slots per pair; 64 KiB assistant-only audit; 4 MiB outcome bound; completed-outcome gating; invalid strings permitted for audit; separate supplemental profile metrics; source-only confirmations that fail closed. These were not new owner-approved clinical policies.

Ready for **owner review of the inactive proposal**, especially the scoped 19-attempt extension, supplemental metrics and tight D input margins. Endpoint acceptance, real model quality and actual costs remain unmeasured. Small synthetic samples and project-owner annotations do not establish clinical validity. Native Excel remains NOT TESTED/overall PARTIAL under Phase4 conditional acceptance. No Phase5D remediation begun.

Next increment, only after explicit approval: authorize the exact four pinned A/D slots with the approved snapshot, unchanged token/budget limits, no retries/replacements, staged outcome inspection, persistent accounting and restoration of disabled gates. E requires separate later authorization.
