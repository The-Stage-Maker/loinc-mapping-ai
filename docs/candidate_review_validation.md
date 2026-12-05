# Phase 2B-1 candidate-review verification

December 4, 2026. Offline software/development verification only; no live AI, independent evaluation, clinical validation or reviewer approval.

## Actual automated results

Baseline: 318 tests. After implementation: **350 passed in 6.91 seconds (final run)**. New coverage: 29 candidate-review tests and three Streamlit AppTests. Tests use clearly synthetic candidates and fake providers; existing official-database smoke checks are separate.

Checks include single/multiple candidates, actual-axis differences, fabricated/excluded codes, wrong/missing/existing-but-contradictory references, attempted score/prose/approval edits, unknown evidence, empty pools, hard conflicts, excessive context, prompt-injection-like terminology, detached provider mutation, wrong mode, separate tracks, stale results, cached success/failure, explicit-action-only generation and safe failure without fallback. Empty shortlists never invoke the provider. Mock labels and original deterministic scores are asserted. No repetitive owner browser testing is required for this increment.

## Local official-database examples

Run `scripts/candidate_review_smoke.py --output <new-report.json>` offline. The checked-in `candidate_review_smoke_results.json` contains six synthetic profiles, full bounded contexts, references and accepted structured outputs, with attribution and before/after database hashes. These are development demonstrations, not an evaluation dataset.

| Case | Outcome | Context bytes | Execution |
| --- | --- | ---: | --- |
| Glucose mass positive | Eligible for human review | 26,562 | Mock |
| Missing Property | Information required | 22,445 | Deterministic, no provider |
| Exact molar glucose against mass profile | No eligible candidate in pool | 9,439 | Deterministic, no provider |
| Empty lexical pool | No eligible candidate in pool | 3,048 | Deterministic, no provider |
| Separate glucose order profile | Eligible for human review | 26,474 | Mock |
| Potassium mass profile | Information required | 23,196 | Deterministic, no provider |

Positive glucose retains 2345-7, ACTIVE, 92/100 points and coverage 5/6, with absent Method UNKNOWN and supported non-distinguishing applicability. No code is assigned. Missing Property remains unknown and produces clarification rather than a submission workflow. Multiple-candidate pair differences are verified using isolated synthetic fixtures, not claimed as live model behavior.

## Potassium investigation

The prior sanitized potassium profile was rerun read-only against LOINC 2.83 using the recorded query `Potassium serum or plasma`. It retrieved 16 records (13 ACTIVE, three other status), with no limit truncation. The exact serum/plasma mass-concentration record **22760-3**, Potassium [Mass/volume] in Serum or Plasma, was already in the pool: MCnc, Pt, Ser/Plas, Qn, blank Method; ORDER_OBS Both; **DISCOURAGED**, 92/100 and 5/6. Existing ACTIVE-only shortlist eligibility withheld it. Its official STATUS_TEXT is: “No units are associated with this term - cannot verify validity”. STATUS_REASON is blank.

The ACTIVE molar record **2823-3**, Potassium [Moles/volume] in Serum or Plasma, has SCnc, Pt, Ser/Plas, Qn, blank Method and ORDER_OBS Both. Against the mass profile it scored 72/100, coverage 5/6, with PROP.MCNC_SCNC. This is a status/scoring exclusion finding, not a lexical miss, missing-term proof or permission to use a discouraged term. Other pool comparisons can still require clarification; the new bounded review correctly retains INFORMATION_REQUIRED. See `potassium_retrieval_investigation.json` for actual candidate comparisons and evidence. No retrieval/status/scoring policy changed.

## Limits

Strict references and claim enums establish consistency with the supplied report, not clinical entailment, semantic completeness or source authenticity. No live reviewer quality, free-prose quality, paid-request duplicate persistence or API schema acceptance was measured. The context byte ceiling is not a token ceiling. Only up to three excluded records are explained; the UI discloses omissions. Manual profiles remain assertions. Existing extraction interpretation/question-quality defects remain open. No new release-blocking software defect observed in these checks; untested model behavior remains unverified.

## Regression, integrity and security results

All 12 extraction, 19 retrieval and 11 scoring regression records were reproduced against their stored reports, excluding runtime measurements. Setup verification returned 19 PASS checks (Python 3.12.5, existing dependencies, FTS5, required files, validated import and scoring policy). SQLite integrity_check returned ok and foreign_key_check returned no violations. Dependency consistency: pip check found no broken requirements.

SHA-256 comparison confirmed ten protected artifacts unchanged: .env, persistent usage ledger, extraction prompt, historical live-results JSON, five original source artifacts and SQLite database. No source copying or writes occurred. Twenty-three representative sensitive/generated paths matched Git ignore rules, including .env, runtime diagnostics/ledger, SQLite sidecars, all official artifacts and generated output. .env, ledger and database remain untracked. API key presence was checked without returning its value; both live gates remain false. Dependency files, scoring/comparison code/config and retrieval code have no diff. No network request, spending, credential disclosure, installation, commit or push occurred.

## Phase 2B-2 — OpenAI grounded review, offline only (December 4, 2026)

Owner reviewed/committed Phase 2B-1. OpenAICandidateReviewProvider now reuses shared guarded Responses transport, accounting, diagnostics and failure handling while keeping the strict review schema/prompt/grounding callback separate from extraction. Model-selected claims/differences are validated and rendered through controlled wording; no unrestricted prose, score edits or assignments. Mock remains default; explicit per-track OpenAI actions require gates, context-bound consent and sizing. Both live gates remain false and the ten-attempt ledger is preserved.

See [review integration/preflight and proposed live plan](openai_candidate_review_integration.md), [offline verification and exclusion investigation](openai_candidate_review_validation.md), and [actual sizing records](candidate_review_preflight_results.json). Existing 8,000-input protection blocks every measured nonempty context. No token/count/budget limit was increased. Proposed three-request live batch requires separate staged authorization and review-specific configuration implementation; no live call occurred.
