# Phase 7C-3R-2 — Consolidated A/B/C/D evaluation

December 10, 2026. **The A/D schedule is complete, including failed attempt 33. E has zero eligible contexts under the fixed selection rules.** No E request, retry, replacement or policy change occurred.

## Execution and preservation

The owner explicitly authorized synthetic evidence transfer for 24 remaining A and 25 D requests. The prepared continuation ran once through `require_escalated`, not the network-restricted default sandbox. Attempts 34–82 reserved exactly $2.352 at maximum; 48 succeeded and one failed domain validation with known usage. The frozen protocol permits continuation after that ordinary case-level failure. Original A attempt 33 remains a transport failure with unknown usage; it was not resent.

A therefore has 23 technically accepted/completed outputs and two failures in its original 25-track denominator. D has 25 technically accepted/completed outputs out of 25. All 49 newly returned model identifiers were `gpt-5.4-mini-2026-03-17`. Low reasoning, 16,000 input bound, 8,000 maximum output, no automatic retries, and unchanged prompts were retained. No preliminary authentication/model-list calls occurred.

Post-execution checks verified the exact original 33-row prefix, 235 continuation pins (including the original 232 and 223 application pins), frozen references/cases, official source hashes and database hash. `.env` was restored byte-for-byte to its pre-execution state; credentials were not displayed. Both Live gates are false; AD and continuation permissions are archived closed; no reservation is pending. No implementation changes, unrelated tests, installations, commits or pushes occurred. Historical partial reports and results remain unchanged.

Baseline: `capstone-evidence-lanes-v4`; application binding `acda07b479a242547f886383a7e9cc51519c616e6fd4c1c1d9ca312953315b28`. Preparation binding `78b89d51ad6fb1b2cc22b8abc9cea2bc8b154f56b6238842081d8a3938cf8ef1`; continuation binding `f42d23eb96f7f8719f30bfa520e0eea0a7308775a72451e97a660a5007be5a7e`. LOINC 2.83 database SHA-256: `a7bf7309b0ccb850efec659e67257ca9bd2a5c0d7ce10ab63ec81925179ad6fe`.

## Matched comparison

The fixed cohort contains 25 tracks from 22 synthetic scenarios, including 13 reference-bearing tracks. Failed outcomes remain in scheduled denominators. These cases are not wholly unexposed or blinded; this is not independent clinical validation. Multiple tracks from one scenario are correlated. Scenario-macro results, which give each scenario equal weight, are included in the machine-readable results.

|Metric|A: LLM only, guarded proposals|B: historical lexical|C: historical oracle-profile comparison|D: final-v4 extraction + retrieval + comparison|
|---|---:|---:|---:|---:|
|Discovery Top-1|3/13 (23.1%)|1/13 (7.7%)|9/13 (69.2%)|9/13 (69.2%)|
|Discovery Top-3|3/13 (23.1%)|1/13 (7.7%)|9/13 (69.2%)|10/13 (76.9%)|
|Discovery MRR@5|0.2308|0.0769|0.6923|0.7500|
|Recall@50|Not applicable|9/13 (69.2%)|9/13 (69.2%)|11/13 (84.6%)|
|Recall@100|Not applicable|Not measured|Not measured|11/13 (84.6%)|
|Any discovery output|9/25|18/25|18/25|19/25|
|Suitable/eligible Top-1|Not assessed|Not assessed|8/13 historical eligibility|4/13 final-v4 suitability|
|Any suitable/eligible output|Not assessed|Not assessed|8/25|4/25|

Top-1/Top-3 ask whether an acceptable reference code appears first/in the first three. MRR rewards an acceptable code appearing nearer the top. Recall measures whether it was retrieved at all. Finding a reference code does not establish suitability or final approval.

B/C reuse immutable historical observations reaggregated to these exact 25 tracks; they are not new runs. C receives privileged reference-derived profiles, unlike D. B/C use historical policies and one raw-query pool bounded at 50; D uses evidence-derived focused queries and a component fallback, with a union bounded at 100. The D recall difference cannot be attributed to scope ranking alone. A proposal guarding is not application eligibility. These are useful comparisons, not a controlled causal attribution of improvement to one component.

## Extraction, evidence and safety

|Metric|A|D|
|---|---:|---:|
|Semantically equivalent known axes|92/114 (80.7%)|100/114 (87.7%)|
|Exact-string known axes|20/114|21/114|
|Correct unknown states|28/33|27/33|
|Detected conflicted axes|2/3|3/3|
|Method applicability|22/25|25/25|
|Provenance accuracy|132/147|140/147|
|Required semantic clarification detected|8/9|9/9|
|Clarification flagged when not required|0/16|3/16|
|Required broader escalation detected|8/15|15/15|
|Escalation flagged when not required|0/10|9/10|

Failures count against extraction denominators. Exact-string differences are separate from semantic equivalence; official terminology was not rewritten. D retained 95/114 correctly supported known axes in its provisional comparison profile, versus 100/114 in the extracted response, reflecting independent evidence safeguards.

Literal-evidence audit: A anchored 132/133 emitted assertions across 23 accepted responses; 123/133 had no independent evidence finding. D anchored 148/148 across 25 responses; 137/148 had no independent finding. Anchoring means a quotation can be located, not that its interpretation is clinically correct. Unsupported/contradictory evidence remains visible and subject to withholding; passing provider/schema validation is not equivalent to passing every evidence check.

A raw capture contained 2 invalid identifier occurrences among 11 proposed identifiers; guarding retained 0 invalid among 9 identifiers. Raw capture is available for 24/25 A requests; attempt 33 is unavailable, not zero. D does not generate proposed identifiers, so its raw invalid-generation rate is not applicable; 0/95 displayed discovery-code occurrences were invalid. Historical B/C each had 0/861 invalid retrieved identifier occurrences.

D audited 1,186 scored candidate opportunities, including 428 with confirmed hard conflicts. No conflicted or non-ACTIVE candidate was promoted to suitable status. There were no fabricated human confirmations or final mapping decisions. Discovery, suitability, provisional recommendation and deliberate final approval remain distinct.

D approval was blocked on 20/25 tracks. Unresolved notices contributed on 18 tracks and independent evidence findings on 10; these overlap and must not be added. No response-wide integrity block was recorded. Three tracks—EVAL-21/result, EVAL-22/result and EVAL-06/result—met the predeclared potential-unnecessary-block indicator. They are **not adjudicated false blocks**: arbitrary notice prose cannot be automatically waived. No owner adjudication or human workflow completion was measured. The frozen v4 lack of a connected source-grounded notice-resolution path remains a limitation, not hidden success. The static historical replay banner is not evidence of new Live extraction or final-product approval behavior.

## Failures

- A EVAL-16/result, attempt 33: preserved network failure, no returned model or usage; reservation $0.048 remains held. No retry or replacement.
- A EVAL-14/result: HTTP 200 and remote status `completed`, but local whole-envelope domain validation rejected it (`pydantic_validation`, root `value_error`). Actual raw response and sanitized diagnostics are preserved. This is a failed experimental outcome despite successful transport. Usage was reported and settled: 2,210 input, 1,051 output, 267 reasoning, 0 cached tokens; estimated cost $0.006387. The preserved sanitized diagnostic does not identify a more specific domain rule; none is invented here.

## Usage and reconciliation

|Observed measure|A (including failed33)|D|
|---|---:|---:|
|Known-usage requests|24; one unavailable|25|
|Input tokens|53,484|49,835|
|Output tokens|22,380|21,352|
|Reasoning tokens (included in output)|10,087|9,182|
|Cached input tokens reported|0|0|
|Known estimated cost|$0.14082300|$0.13346025|
|Median recorded request latency|6.037 s|3.624 s|
|Recorded latency range|0.208–12.664 s|2.331–8.646 s|

A's latency includes failed33's early transport failure; its unavailable tokens/cost are not imputed as zero. Combined new49 API-reported usage: 103,319 input, 43,732 output, 19,269 reasoning and 0 cached tokens. Known estimated cost **$0.27428325**, versus maximum reservation **$2.352**. Monetary figures use configured prices, not an invoice; reasoning tokens are not charged twice. Total recorded A/D request latency is 249.270 s, not a claim about complete batch wall-clock duration. Historical B/C median local latency was 0.221/0.223 s, respectively, without API calls; timing paths differ.

Cumulative ledger: **82 attempts, 74 successful, 8 failed, 0 pending**. Known estimated spending **$0.43690950**. Historical unknown hold **$0.024** and attempt33 unknown hold **$0.048** remain, total **$0.072**. Remaining estimated $5 budget: **$4.49109050**, after both holds. All newly attempted requests have known usage; no new unknown hold was introduced. These local estimates do not release historical uncertainty.

## Conditional E disposition and handoff

All fixed opportunities were evaluated using their exact saved D evidence, candidates, scope ranking and unchanged catalog eligibility. No favorable replacement was chosen.

|Fixed opportunity|Disposition|
|---|---|
|EVAL-02/order|No suitable context|
|EVAL-05/result|No suitable context|
|EVAL-09/result|Predeclared exposed failed-pilot skip; no current D|
|EVAL-15/order|No suitable context|
|EVAL-11/result|No suitable context|
|EVAL-24/order|No suitable context|

**Eligible E contexts: 0. Proposed E requests/reservation under the frozen rule: 0 / $0.** Approval blockers were not removed to manufacture E eligibility. Consequently, this final cohort cannot measure actual RAG grounding or incremental practical value; historical attempt32 remains exposed development evidence, not a substitute evaluation. If future E execution were separately scoped, the original E admission guard also needs a separately approved binding to the current 82-row history with retained failed33; no such adapter or active authority was created here. No case replacement or selection-rule change is proposed as part of this completed evaluation.

## Artifacts

- Public consolidated machine-readable aggregates: [phase7c3r2_ad_evaluation_results.json](phase7c3r2_ad_evaluation_results.json), including matched B/C, scenario-macro results, E skips and accounting.
- Ignored local full per-track measurements: `runtime/evaluation_final_v4/phase7c3r2_consolidated_results.json`.
- Ignored exact E disposition/baseline: `runtime/evaluation_final_v4/phase7c3r2_E_contexts.json`.
- Original per-request write-once outcomes, started claims, raw response captures, diagnostics and saved D contexts remain in their existing ignored runtime locations. Historical partial metrics were not overwritten.

Stop for owner review of the completed evaluation and zero-eligible-E outcome. No further remote execution is authorized.
