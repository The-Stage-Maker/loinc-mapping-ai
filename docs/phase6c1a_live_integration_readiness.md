# Phase 6C-1A — final Live AI integration readiness

December 8, 2026 (America/Denver). **Offline implementation complete; owner review pending. No Live execution is authorized by this document.** Launch the new condition with:

```sh
.venv/bin/streamlit run app_live_ready.py
```

## What changed

The four-stage Input → Review → Compare → Decision workspace now has explicit Demo and Live modes. Demo remains the default. Arbitrary independent manual directory information, optional insert excerpts, other technical evidence, structured details and reviewed synthetic previews can reach the prepared V2.1 Live boundary. They can still be reviewed manually while Live is unavailable. New Test Mapping and Existing Mapping Review remain equally visible; keeping an appropriate current code is a valid deliberate decision.

`app_live_ready.py` and `src/final_live/` form the new **final-ui-live-v1** condition. Historical entry points, including `app_polished.py`, are unchanged. The small versioned UI copies the necessary stage wiring to preserve historical hash bindings; it reuses existing controls, source preparation, literal-quotation lineage, semantic review, retrieval, scoring, human decisions, MapTo, readiness and protected workbook services. It does not introduce another model architecture or source-acquisition framework.

## Reused AI and validation

Extraction uses the existing `OpenAIProviderV21`, V2.1 prompt, strict Structured Outputs schema and whole-envelope domain/evidence validation. Candidate Review uses the existing V2 catalog, prompt, dynamic allowed-selection schema, claim expansion and grounded validators. Both reuse the existing shared OpenAI request transport, persistent reservation accounting and diagnostics. No prompts, semantic weights, System compatibility rules, rankings or eligibility policies changed.

Legacy review settings reconstruct a historical settings object and reject the prospective output limit. A narrow adapter bypasses only that settings downcast while retaining the existing transport and grounded validation. Existing global settings and `.env` remain byte-for-byte unchanged.

Before extraction, current source receipts, selected component, independent input and scope must validate. Published/manual current codes remain separate metadata, outside extraction inputs. All returned profiles must validate; an invalid envelope is rejected as a whole. Literal source-block lineage is checked again before the profile enters review. No automatic confirmations or assignments occur. Same-source manual recovery retains concerns; edited evidence still requires the existing reconciliation rules.

Candidate Review requires a current source-bound successful Live extraction receipt and a separately authorized eligible, human-reviewed catalog. Empty, conflicted, stale or unconfirmed contexts cannot invoke it. Alternative candidates are not substituted to obtain a response. Model selections are revalidated against the current catalog, including excluded-candidate protections. An accepted explanation is advisory, separate from the deliberate mapping decision.

## Prospective resource policy and exact authority

These are inert task-local limits, not globally activated settings or billing guarantees:

| Setting | Extraction | Candidate Review |
| --- | --- | --- |
| Model | gpt-5.4-mini-2026-03-17 | same pinned snapshot |
| Reasoning | low, existing configuration | low, existing configuration |
| Conservative input bound | 16,000 | 45,000 |
| Maximum output tokens | 8,000 | 8,000 |
| Maximum estimated reservation | $0.048 | $0.06975 |

Reservations use the existing accounting assumptions, $0.75/million input and $4.50/million output: `(input_bound × .75 + output_max × 4.50) / 1,000,000`. Combined maximum is **$0.11775**. Actual token usage is API-reported; dollar amounts remain calculated estimates. The retained historical unknown hold is not released. Prospective cumulative request ceiling is 31 and total local budget cap is $5.

No real grant was created. Later execution requires all of:

1. Separate explicit owner approval for that one task, both Live gates enabled under that later approval, and unchecked-by-default evidence-transfer consent in the UI.
2. An operator-prepared, expiring, exact single-use local permission under ignored `runtime/final_live/`: `extraction_grant.json` or `review_grant.json`. There is no grant writer or activation control in the application. Users do not configure internal identifiers or limits in the normal workflow.
3. Exact hashes binding current sources/component/input, native schema, model, prompt, output/reasoning settings, application code and resource configuration. A hash is a reproducible fingerprint used to reject changed inputs; it is not evidence of clinical correctness.
4. The same persistent ledger, an unchanged first-29-row history, no pending calls and no duplicate canonical request. Extraction requires exactly 29 previous attempts. Review requires exactly 30 and a matching successful, known-usage parent extraction within its bounds. A failed extraction cannot authorize review.
5. For review, a newly prepared plan for the actual reviewed profile, chosen mapping track and exact eligible candidate catalog. Its permission must name the parent extraction. The extraction permission does not authorize review.

Atomic reservation guards enforce the exact 30th/31st slots even under concurrent clicks; canonical keys preserve historical duplicate detection rather than inventing a new namespace to repeat a paid request. Session guards prevent repeated button/rerun attempts. A failed call consumes its slot; there is no retry, automatic model change or Live-to-Demo substitution. Existing transport keeps `store=False`, no tools/background execution, no automatic retries and disabled truncation. Interruption may leave a pending reservation, which blocks further execution pending separately approved reconciliation.

## User-facing behavior

Plain-language copy now includes **Test Page Link**, **Paste the link to the test page here**, **Import Test Information**, **Try a Sample Test (Demo)** and **Reagent Package Insert (Optional)**. Instructions read “Search for your test, open its detail page, and copy the link below.” The disabled import explains “Online import is currently unavailable. Please use Manual Entry below.” Internal identifiers, comparison-rule details and operational errors are disclosed under Advanced Diagnostics; actionable laboratory review remains visible.

Live analysis and review buttons explain unavailable approval states without exposing secrets or raw transport errors. Consent is separate for each transfer. Changing source evidence, component, input, AI mode or relevant reviewed context invalidates results/permissions; navigation alone makes no request. Valid accepted advisory results remain visible after their permission has been consumed, only while their context remains current.

## Actual offline verification

See [machine-readable verification](phase6c1a_verification.json) and [new application binding](phase6c1a_application_binding.json). Thirty new tests passed, including five actual Streamlit AppTests. Tests use temporary synthetic ledgers and synthetic permissions, intercepted clients and a native SDK request intercepted by `httpx.MockTransport`; socket/DNS calls are blocked in these tests. They cover source combinations, existing-code isolation, scope separation, exact limits, consent/disabled/missing/expired/changed permissions, request construction, oversize rejection, concurrent reservation, malformed/wrong-model/incomplete/transport failure, whole-envelope rejection, manual recovery, eligible catalog validation, invented claims, retention decisions, stale-state invalidation and no rerun duplicates.

The final routing tests conspicuously label their injected responses **INTERCEPTED OFFLINE TEST**. They exercise Live-branch integration with synthetic evidence confirmations, not real owner or clinical approval. They are neither successful remote API observations nor new model-accuracy measurements.

**Full suite: 1,224 passed in 202.30 seconds**, preserving the 1,194-test starting baseline. Historical checks: 19 retrieval + 11 scoring + 12 extraction + 6 Candidate Review development cases (48 total); nine archived Candidate Review replay executions; 19 setup checks PASS; SQLite integrity `ok`, zero foreign-key violations; dependency check PASS (pip emitted only a non-writable cache warning). All historical pin sets were verified (94/134/125/18/7/165/170). Of 549 pre-existing protected files, 545 are unchanged; the four intentional status updates are README, AGENTS, implementation plan and UI backlog. All five official inputs, the database, `.env` and real ledger retain their original hashes. Nineteen sensitive ignore probes and all 175 existing runtime files are ignored/untracked. New application evidence binds 177 runtime files plus the two new test files (179 total). No private site configuration or credential value appears in the scanned public source/tests/docs/config. Historical failures, raw captures and evaluation outcomes are preserved, not relabeled as successful.

Reproduction commands (offline):

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest tests/test_final_live.py tests/test_final_live_app.py -q
.venv/bin/python scripts/verify_setup.py --verify-hashes
```

Created: `app_live_ready.py`; `src/final_live/{__init__,policy,execution,providers,service,ui}.py`; `tests/test_final_live.py`; `tests/test_final_live_app.py`; this report, verification JSON and application-binding JSON. Updated only README, AGENTS, implementation plan and UI backlog among pre-existing files. No historical implementation files changed.

## Preserved evidence and limitations

The real ledger remains **29 attempts / 23 successful transport-domain outcomes / 6 failures / 0 pending**. Known estimated cost **$0.14668875**, historical unknown reservation **$0.024**, total accounted **$0.17068875**, remaining under approved $5 **$4.82931125**. Both real Live gates are false; Mock remains default. API-key presence was checked without disclosure; `.env` is ignored and untracked. No ledger writes, resource activation or credential changes occurred.

Official five source files, generated database, historical execution bindings, frozen datasets, prompts, contracts and captures are unchanged. Database integrity and foreign-key checks pass. Sensitive local files, SQLite sidecars, generated outputs and future permission paths remain excluded from Git. Native Excel compatibility remains NOT TESTED, overall workbook compatibility PARTIAL, as previously accepted; no additional spreadsheet testing is required here.

No actual AI, DNS or HTTP request occurred. Website retrieval stays disabled; no retrieval grant exists. Site policy, transport feasibility and real parser compatibility remain unverified. Manual evidence works independently of these unresolved website questions. No frozen remaining cohort or Condition E was executed. Existing V2.1 notice/interpretation utility limitations remain; local schema/quote validation does not establish semantic or clinical correctness. Browser visual/accessibility judgment and actual remote operation of this new condition remain untested. Session review history is not a production audit system; losing the session after a paid extraction is a stop, not permission to repeat it.

## Decisions made in this increment

Without further owner selection, the implementation uses a new `app_live_ready.py` entry point and version `final-ui-live-v1`, rather than modifying pinned historical applications; fixed low reasoning and existing accounting assumptions; expiring separate local single-request permissions; a successful known-usage parent prerequisite for review; and a strict 29→30→31 demonstration sequence. These are conservative limits within the requested scope. Future additional demonstrations require a new explicit bounded authorization design, not a reset of the ledger or these limits. The app has no built-in permission issuer; operator preparation after approval remains necessary.

## Exact proposed next Live verification scope — not authorized

First review this increment offline. Then propose **one extraction request only** using this fresh, synthetic manual case:

- Workflow: Existing Mapping Review; current code **2345-7** entered only in the separate mapping field; no component ambiguity.
- Test name: `Synthetic glucose final workspace verification`.
- Track: Result.
- Manual Laboratory Test Directory Information: `Synthetic development test. Component is Glucose. Property is mass concentration. Timing is point in time. Specimen is serum or plasma. Scale is quantitative. Units are mg/dL. Method is unspecified. For this synthetic case, Method is explicitly not clinically distinguishing.`
- Optional insert, extra evidence and structured details: blank.
- Source review note: `Purpose-built synthetic positive control; the current mapping is a review subject, not reference evidence for extraction.`

The current code was independently checked read-only against local LOINC 2.83: **2345-7, Glucose [Mass/volume] in Serum or Plasma, ACTIVE; Glucose / MCnc / Pt / Ser/Plas / Qn / blank Method; ORDER_OBS Both**. Proposed expected characteristics are these five explicit supported axes, unspecified Method and supported non-distinguishing applicability, subject to independent validation. Units alone must not establish Property. Do not force the model response to this expectation.

Prepare this exact case in the actual UI, inspect its source receipt, and capture the resulting plan and canonical duplicate check before a later one-use approval. Source receipts include preparation-time identity, so **no executable case permission or final request hash is approved or instantiated in this report**. A prior paid canonical match would stop preparation; do not salt keys or change a paid input merely to evade deduplication. Owner approves the resulting exact plan, not an open-ended text family.

For that later extraction: maximum one attempt, $0.048 reservation, the above pinned model, low reasoning, 16k/8k limits and no retry. Inspect returned model/status, reported usage, complete structured/domain/quote validation, all axes, uncertainties, notice handling and method applicability. Preserve the actual output and report differences. Human review is still required; automated confirmations cannot be called owner approval. If it fails, stop with the ledger intact and disable both gates.

Only after inspecting a successful extraction and actual supported human reviews, prepare a **second, separately owner-approved** one-attempt Candidate Review plan for the exact current eligible catalog. Maximum reservation $0.06975, same model/low reasoning, 45k/8k limits, no retry. Acceptance requires a valid bounded selection with only allowed claims/codes, unchanged deterministic scores and no automatic decision. Expected 2345-7 eligibility/92 points/5-of-6 coverage is conditional on actual supported evidence and the existing rules; disagreement is reported, not repaired. Retention is an explicit optional human outcome. No eligible context means zero review requests. Combined at most two attempts/$0.11775; restore both gates false after each approved increment, preserve all counters/holds.

## Evaluation handoff and minimal owner actions

Minimal offline owner check: launch the new entry, verify Demo default and disabled import/Live actions, enter independent manual evidence, review readable characteristics and both workflow choices. No spreadsheet retest or real website access is needed.

Next approvals must be separate: (1) accept this offline integration; (2) approve an exact one-request extraction demonstration plan, including temporary gate activation and operator-created local permission; (3) inspect its actual result and separately approve any exact conditional review; (4) separately approve remaining automated A/D evaluation requests and Condition E protocol/resources/execution bindings, if pursued. The remaining 25-case A/D plan (50 requests) and human-assisted Condition E are not authorized here. This final application condition is distinct from historical evaluated conditions. Human-assisted corrections/decisions must be reported separately from automated extraction accuracy and actual owner observations separately from test confirmations.

No new dependencies, installation, commit or push. Stop for owner review.
