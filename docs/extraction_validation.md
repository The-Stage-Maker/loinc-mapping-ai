# Phase 2A-1 extraction validation

AI-Assisted LOINC Mapping System — November 27, 2026 (America/Denver).
Starting commit `0008101`; initial working tree clean. The owner reported Phase 1C
manual verification/documentation committed and pushed. Baseline: **179 tests
passed in 2.40s** using the existing Python 3.12.5 environment.

## Scope of evidence

All extraction responses are deterministic **Mock Mode synthetic fixtures**, not
actual AI output. Tests validate software contracts and review safeguards, not
clinical accuracy, real model performance, or final independent evaluation.
The smoke script simulates reviewer confirmations to exercise the adapter;
those scripted actions are explicitly labeled and are not actual human review.
The original November 27 handoff awaited browser review. The owner's December 2 observations and automated completion of the remaining checks are recorded below.

## Actual offline examples

`demo_data/extraction_cases.json` contains 12 clearly labeled development cases.
`scoring_smoke_results.json` and the independent evaluation data remain separate.
The following recorded extraction run used local read-only retrieval/scoring too:

```sh
LOINC_VERSION=2.83 .venv/bin/python scripts/extraction_smoke.py --with-database
```

| Case / track | Shape/provider result | Withheld axes from validation | Adapted facts and local comparison outcome |
| --- | --- | --- | --- |
| glucose_mass / result | STRUCTURED_RESPONSE | None | Property=MCnc (explicit); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 1 |
| glucose_molar / result | STRUCTURED_RESPONSE | None | Property=SCnc (explicit); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 1 |
| blood_unspecified / result | STRUCTURED_RESPONSE | None | Property=MCnc (explicit); System=None; Time=Pt; method applicability=no; shortlist 0 |
| urine_creatinine / result | STRUCTURED_RESPONSE | None | Property=MCnc (inferred); System=Urine; Time=None; method applicability=unknown; shortlist 0 |
| antibody_incomplete / result | STRUCTURED_RESPONSE | None | Property=None (unknown); System=None; Time=None; method applicability=unknown; shortlist 0 |
| property_contradiction / result | STRUCTURED_RESPONSE | property | Property=None (unknown); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 0 |
| method_unknown / result | STRUCTURED_RESPONSE | None | Property=MCnc (explicit); System=Ser/Plas; Time=Pt; method applicability=unknown; shortlist 0 |
| both_tracks / order | STRUCTURED_RESPONSE | None | Property=None (unknown); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 0 |
| both_tracks / result | STRUCTURED_RESPONSE | None | Property=MCnc (explicit); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 1 |
| malformed | ExtractionError | — | No validated profile / no scoring |
| unsupported | UnsupportedMockInput | — | No validated profile / no scoring |
| fabricated_evidence / result | STRUCTURED_RESPONSE | component | Property=MCnc (explicit); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 0 |
| injection_data / result | STRUCTURED_RESPONSE | None | Property=MCnc (explicit); System=Ser/Plas; Time=Pt; method applicability=no; shortlist 1 |

Full original inputs, original extraction, issues and source text, adapted profiles,
real local candidate shortlist records, prompt version, release, run time and
before/after database hashes are in
[extraction_smoke_results.json](extraction_smoke_results.json).
No automatic recommendation was emitted. Known/inferred/missing evidence is
shown separately; unsuccessful cases are not counted as successful AI extraction.

The two fully supported glucose fixtures each produced one human-review shortlist
entry after simulated confirmations. Generic blood stayed unknown rather than
becoming serum/plasma. Urine creatinine retained inferred Property and unknown
Time. The contradictory Property fixture was withheld as UNKNOWN instead of
creating an official-candidate Property hard conflict. Fabricated evidence was
flagged despite a structurally valid response. Malformed and unsupported cases
produced clear errors with no accepted profile. Both-track results remain separate.
Instruction-like notes were treated as fixture data; this is not proof of real-model
prompt-injection resistance.

## Safeguards tested

- Exact six-axis evidence contract, tracks, rationale requirements, null unknowns,
  extra fields/code-like output rejection and inability to self-assert human approval.
- Provider reproducibility and exact supported-input binding without network access.
- Original input/quote preservation; documented normalized quote comparison and no
  cross-field/list-item quote assembly; quote presence versus interpretation.
- Existing/wrong source fields, fabricated quotes, bounded qualifier context,
  inappropriate instrument-field authority, modifiers and source-role restrictions.
- Property/scale/specimen/time/method-applicability contradictions, unit-only clues
  as possible rather than definitive contradictions, and manual Phase 1C regression.
- Independent human confirmation, corrections, stale input/response/value/evidence
  tokens, unchanged original extraction, reviewed inference and notice/disposition checks.
- Visible UI summary, demo load/extract/review/search/compare, independent tracks,
  explicit mock labels, malformed/unsupported handling, stale state and manual fallback.
- Unconfirmed/contradictory values cannot pass into scoring as confirmed facts or
  manufacture candidate hard conflicts. Inferences remain inferred after review.

## Known limits and follow-up

See [extraction_design.md](extraction_design.md) for bounded vocabulary/phrases,
quote normalization, inference limits and the Phase 1C usability-status table.
These checks are not general language contradiction detection, proof of factual
correctness, complete modifier analysis, authenticated clinical sign-off, or real
LLM security testing. A quoted assertion may still be clinically wrong. Human
review is mandatory and all downstream code assignment remains manual/out of scope.
The legacy manual fallback has no independent original source artifact for quote
occurrence checks; its shared consistency checks address only recognizable claims.
Mock custom-input refusal is intentional; use supported demos or manual fallback.
Code-like output rejection may conservatively reject unrelated numeric identifiers.

Broader candidate classification, complete no-match/submission decision policy,
weighted evidence coverage and warning consolidation remain future milestones.
Only the minimal safe missing-information display was added for integration; no
submission workflow or automatic approval threshold was introduced.

## Final verification

- Final automated suite: **236 passed in 2.66s** (`.venv/bin/python -m pytest -q`).
- Existing retrieval smoke: all **19 cases** reproduced prior deterministic results.
- Existing scoring smoke: all **11 cases** reproduced prior case dictionaries.
- Extraction smoke: **12 synthetic cases**, including separate order/result tracks;
  full results recorded in `extraction_smoke_results.json` with simulated confirmations.
- `scripts/verify_setup.py --verify-hashes`: **19 PASS** checks.
- `pip check`: no broken requirements. No dependencies installed.
- SHA-256: all **five original files and the database unchanged** against pre-work
  hashes; SQLite `integrity_check` returned `ok`, foreign-key check returned no rows.
- Git ignore: **13 representative paths** passed, including database sidecars,
  official datasets/template/license, local environment files and generated output.
- Protected retrieval/scoring/rule/dependency files unchanged; nothing staged.
- `git diff --check` passed. No external API calls, commits or pushes.

At the November 27 handoff, automated Streamlit tests had exercised the workflow; no manual browser review was claimed then. See the dated December 2 verification below for the current gate.


## Consolidated verification — December 2, 2026 (America/Denver)

The owner requested automated completion rather than repetitive manual testing.
Existing uncommitted Phase 2A-1 work was preserved. Only tests, this document,
`implementation_plan.md` and `AGENTS.md` changed in this verification increment.
**No application-code changes were needed; no release-blocking defect was found
in the exercised Phase 2A-1 scope.** These are synthetic development checks, not
independent clinical validation, final evaluation or live LLM measurements.

### Owner-performed browser observations (reported, not rerun manually by Codex)

1. **Positive control — PASS.** Mock extraction populated all six axes, displayed
   evidence/provenance, and recorded seven human-review confirmations. Unknown
   Method remained unknown. Proposed query: `Glucose serum or plasma.` Retrieval
   returned **50 candidates (40 ACTIVE, 10 other statuses)** in **0.2301 seconds**.
   The mass-concentration glucose reference **2345-7** ranked first in the
   human-review shortlist, **92/100 points, 5/6 coverage**. No automatic assignment.
2. **Contradictory evidence — PASS.** Mock SCnc contradicted supporting text
   `mass concentration`. Findings included `EVIDENCE.INTERPRETATION`,
   `CONSISTENCY.ASSERTION`, and `CONSISTENCY.UNIT_CLUE`. All seven checkboxes were
   intentionally selected. Property was still withheld as **None / unknown**;
   valid other axes/evidence remained. Both **2345-7 and 14749-6** received
   **72/100, 4/6**, Property UNKNOWN with `EV.LOCAL_MISSING`, no false Property hard
   conflict, and no shortlist eligibility. The UI distinguished insufficient
   information from grounds for a new-term request.
3. **Missing information — partially manually verified.** The unspecified-blood
   fixture showed System=None, unknown provenance and no fabricated quotation or
   inference rationale. The owner did not manually perform the remaining checks.
4. **Stale-result invalidation — not manually performed.** Automated evidence below.
5. **Fabricated evidence — not manually performed.** Automated evidence below.

Official names, six axes, status, ORDER_OBS, release and notice context for the two
reference codes are preserved in the [scoring validation reference table](scoring_validation.md#owner-reported-manual-browser-verification--november-27-2026)
and full local-database smoke records. They are test references, not assignments.
The owner's 0.2301-second observation is distinct from this automated rerun's
machine-dependent timings.

### Automated scenario status

| Scenario | Unit/service evidence | Automated UI/integration evidence | Status |
| --- | --- | --- | --- |
| 1. Positive control | Model explicit is not confirmation; reviewed adapter tested | Existing mock UI confirmation → retrieval → shortlist test; actual local extraction smoke | PASS; owner also manually passed |
| 2. Contradictory evidence | Contradiction becomes UNKNOWN at scoring boundary; valid correction; units not proof | Existing contradiction AppTest strengthened to select all seven confirmations; no Property hard conflict | PASS; owner also manually passed |
| 3. Missing information | Unknown/inferred distinction; unknown evidence contract; existing unspecified-blood comparison tests | New AppTest checks clarification question, all seven confirmations, System/Method None + unknown, `EV.LOCAL_MISSING`, no shortlist or false System conflict | PASS automatically; owner manual status remains partial |
| 4. Stale results | Changed input/extraction/value/quote invalidate review; original snapshot preserved | Existing value/query test plus two new source-edit cases with active results; reverting input cannot resurrect results; re-extraction starts unconfirmed | PASS automatically; not manually performed |
| 5. Fabricated evidence | Fabricated/wrong-field quotes withheld despite confirmation | New AppTest confirms faulty evidence is withheld, corrects Component/value/source/quote, restores shortlist, preserves original extraction and invalidates again on quote edit | PASS automatically; not manually performed |

The missing-specimen UI test changes the query to `glucose` to retrieve the clearly
synthetic test catalog. Query wording supplies **no** System evidence; candidate
Ser/Plas values do not fill the unknown local System. This is a controlled test,
not a claim that arbitrary missing-data queries retrieve relevant terms.

### Coverage of all twelve requested safeguards

| Requirement | Automated evidence (existing unless marked new) |
| --- | --- |
| Missing specimen and clarification | `test_mock_ui_missing_specimen_stays_unknown_after_all_confirmations` (new) checks the fixture's whole-blood/serum/plasma question |
| UNKNOWN through review/scoring | Same new UI test; `test_unknowns_and_inferences_stay_distinct`; existing scoring UNKNOWN tests |
| No assumed blood fraction | New UI test plus existing `SYS.UNSPECIFIED_BLOOD` cases; no manufactured quote/rationale |
| Source edit invalidates downstream workflow | `test_mock_ui_source_edit_hides_existing_results_and_requires_fresh_review` (new; description and specimen); changed-input adapter rejection |
| Profile edit clears evidence/confirmation | Existing visible-summary stale-state test and new correction test, including quote-only edit |
| Original extraction immutable through edits | Existing snapshot/correction tests; new correction AppTest compares serialized original response |
| Fabricated evidence withheld | Existing quote validation/unit test and new correction AppTest |
| Confirmation cannot bypass validation | Existing fabricated/contradictory adapter tests; seven-confirmation contradiction UI test |
| Unsupported/malformed safe failure | Existing provider and parameterized AppTest fault cases; both smoke cases fail without accepted profiles |
| Independent order/result tracks | Existing token cross-track rejection and independent UI review; both-track local smoke |
| Valid correction restores workflow | Existing service correction test; new UI correction → retrieval → shortlist test |
| Relevant manual-fallback guards | Existing manual semantic UI tests and `test_manual_ui_phase1c_inconsistent_evidence_is_now_blocked`, shared manual Property consistency test; no claim of arbitrary quote authentication |

### Actual rerun results and integrity

- **Full automated suite: 240 passed in 4.19s** on the existing Python 3.12.5
  `.venv`. Four new parameterized UI cases supplement the prior 236 tests;
  the contradiction UI case was strengthened. Streamlit AppTest is automated
  UI testing, not an owner browser session.
- **Extraction integration: 12 synthetic cases** completed against the actual
  read-only local database; malformed and unsupported responses failed as expected.
  Review actions in this smoke script are simulated, never actual human approval.
- **Retrieval regression: 19/19** case records equal the prior report after excluding
  elapsed time only; target metadata also equal. Strategies, counts, ordering,
  caps and recorded misses remain unchanged.
- **Scoring regression: 11/11** complete case dictionaries equal the prior report,
  including points, coverage, rankings, exclusions and null recommendation.
- **Setup: 19 PASS**, exit 0, using `--verify-hashes`.
- **All five originals and database SHA-256 unchanged** from this increment's
  pre-check hashes. Source CSV hashes also matched the import manifest. SQLite
  `integrity_check=ok`; `foreign_key_check` returned no violations. Counts:
  **112,405 LOINC / 4,667 MapTo / 150 organizations**.
- **19 protected-path Git-ignore checks passed**: source filenames/package,
  database/sidecars, local environments/secrets, internal-data/output examples.
  None of the tested protected paths is tracked; `.env.example` remains trackable.
  Nothing staged. A bounded scan of intended text files found no OpenAI-key,
  AWS-access-key or private-key patterns; this is not an exhaustive secret audit.
- `pip check`: no broken requirements; no installation. `git diff --check` passed.
  No live APIs, source copying, database rebuild, commit or push.

Commands actually run (reports saved to fresh temporary paths, preserving existing
version-controlled smoke reports):

```sh
.venv/bin/python -m pytest -q
LOINC_VERSION=2.83 .venv/bin/python scripts/extraction_smoke.py --with-database --output <new-temp-path>/extraction.json
LOINC_VERSION=2.83 .venv/bin/python scripts/retrieval_smoke.py --output <new-temp-path>/retrieval.json
LOINC_VERSION=2.83 .venv/bin/python scripts/scoring_smoke.py --output <new-temp-path>/scoring.json
LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes
.venv/bin/python -m pip check
git diff --check
```

A separate read-only Python check compared SHA-256 before/after, ran SQLite
integrity/foreign-key queries, compared regression JSON, and checked ignore rules
with `git check-ignore`. Temporary reports are rerun evidence, not new evaluation
artifacts. The earlier committed-development report timestamps remain historical.

### Non-blocking usability backlog and limits

Record for a separately authorized UI increment; **no redesign here**:

- Six-axis editing requires excessive vertical scrolling.
- Clarification questions need a more visible location.
- Diagnostic JSON and validation details are difficult to navigate.
- Consolidate duplicate contradiction warnings without hiding safety findings.
- Replace misleading `User-entered semantic profile` for provider-extracted,
  human-reviewed profiles with accurate origin/review wording.
- Present key findings, missing information and next actions in a concise visible summary.
- Avoid repetitive owner manual testing; Codex owns feasible automated verification.

No required automated check remains failed or uncompleted. Initial new-test harness
errors (synthetic query matching, refreshed AppTest widget selection, and comparison
field naming) and an ad hoc integrity-query table-name typo were corrected; the
final suite and corrected integrity checks passed. No product defect fix was needed.
Owner manual scenarios 3–5 remain partial/unperformed as stated; automation supplies
functional verification without relabeling them as manual passes. Native-browser
visual layout/accessibility, general-language evidence understanding, clinical
correctness, publisher ZIP authentication and live-model behavior remain unverified.

**Phase 2A-1 is ready for the owner's commit/push decision**, with the documented
non-blocking usability backlog. Readiness does not constitute approval to commit
or push, clinical clearance, or authorization to start Phase 2A-2.
