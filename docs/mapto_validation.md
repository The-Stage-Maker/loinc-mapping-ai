# Phase 3B validation and milestone review

December 5, 2026. Starting commit fac66ec; initially clean existing repository. Owner reports Phase3A reviewed/committed/pushed. Python3.12.5 `.venv`; no dependencies installed. All new input examples are isolated synthetic fixtures or the previously preserved synthetic potassium profile. This is development verification, not independent evaluation or clinical validation.

## Actual results

- Full suite: **578 passed in13.75 seconds**, including all544 previous tests and34 new checks (32 service/readiness checks and two Streamlit action tests).
- **48 historical cases reproduced**, excluding runtime/timestamps: extraction12, retrieval19, scoring11, candidate-review Mock6. Committed reports were not overwritten.
- **Nine V2 replays** reproduced exact context/schema/fingerprint/sizing/Mock fields; historical annotations preserved.
- Setup: **19 PASS**, with full source hashes, exit0. Sensitive-file inventory: **30 paths excluded**, `.env` untracked and safe example files still trackable.
- **31 protected file hashes unchanged**, covering all five original source artifacts including the template, terminology DB, API ledger, `.env`, prompts and all prior documentation JSON. SQLite integrity_check/FK checks passed for terminology and ledger DBs. Dependency consistency, compilation and Git whitespace checks passed. Nothing staged.
- Ledger byte-for-byte unchanged:15 attempts/12success/3failed/0pending; remaining estimated$0.14708350. Both gates false, snapshot/model and request/token/budget limits unchanged. No calls, spending, grants or retries.

Commands actually run included full pytest, the targeted new files, all historical smoke scripts with new temporary output paths, catalog_review_preflight.py, verify_setup.py --verify-hashes, sensitive exclusions, pip check, compileall and git diff --check. Historical/source manifests were independently compared with pre-change snapshots. Credentials were checked only internally for accidental inclusion in changed files; no value or environment-file content was printed.

## New targeted coverage

`tests/test_mapto_readiness.py` uses an isolated generated **synthetic terminology database**, never edits the official database, and supplies labeled in-memory synthetic template metadata rather than creating an export workbook. It checks:

- Direct source→target direction, no reverse inference, zero/one/multiple rows, ACTIVE/non-ACTIVE targets, target inside/outside original pool, no second-hop traversal, raw comment/notice preservation, read-only hash preservation, duplicate-free target pool and over-bound failure.
- Independent target92/72 points rather than source92 inheritance, unchanged hard-conflict/status gates, no automatic replacement and explicit independently eligible target acceptance with rationale/confirmation.
- Existing ordinary/MapTo eligible candidates, missing/inferred essential evidence, unknown/distinguishing Method applicability, missing draft name/description/units, recognized contradictory units, missing template, unresolved status/ordinary relationships, unreviewed investigation/MapTo, absent human disposition/confirmation/rationale all block as applicable.
- Supported units non-applicability and legitimately unknown non-distinguishing Method; provenance retained and no invented Method.
- Current human-approved readiness before packet access, duplicate approval suppression, independent tracks, stale decision/facts/MapTo invalidation, snapshot tampering rejection and Phase4 guard rechecks of changed relationships/template/policy/unavailable template. No workbook generated.

`tests/test_mapto_ui.py` uses Streamlit AppTest with the same synthetic fixtures. It exercises multiple-target details and explicit target acceptance in its separate scope; existing eligibility blocks draft readiness. A second case records provisional consideration, completes synthetic draft facts and explicit investigation confirmations, records a protected readiness approval, preserves it on rerun, then invalidates it after contradictory units. Automated confirmations are simulated test actions, not owner/clinical approval. Existing full-app UI tests remain green. No repetitive owner browser testing was requested/performed.

Initial targeted failures were test-fixture registration and an unapproved packet test reaching a nonexistent synthetic template before approval. The fixture was registered and the consumer now rejects unapproved consumption before source refresh; the full suite passed afterward. No scoring or grounding rule was changed to make a case pass.

## Official local potassium and template verification

The preserved potassium profile/query was rerun against actual release2.83 without alteration. Actual22760-3→2823-3 direct row has blank COMMENT. Source DISCOURAGED92/100,5/6; target ACTIVE72/100,5/6 with confirmed PROP.MCNC_SCNC, already in the original pool. Target independently remains ineligible. Component/Time/System/Scale MATCH, Method UNKNOWN. No assignment, global absence claim or readiness approval was made. Full official fields and comparisons are retained in [actual investigation](potassium_mapto_investigation.json); see [design](mapto_design.md) for status text and interpretation limits.

Original template was inspected without saving/copying/exporting. All28 headers,17 Submission comments,12 named ranges and three sheet names were recorded. No formulas, merged ranges or data-validations were observed. The original template hash remains unchanged. No normative publisher-wide mandatory-field list was inferred from example rows. See [inspection metadata](submission_template_inspection.json) and [Phase4 interface/preparation](new_term_readiness.md).

## Files and architecture

Created: src/mapto.py, src/draft_readiness.py, src/mapto_ui.py, scripts/mapto_smoke.py, tests/test_mapto_readiness.py, tests/test_mapto_ui.py, docs/mapto_design.md, docs/mapto_validation.md, docs/new_term_readiness.md, docs/potassium_mapto_investigation.json, docs/submission_template_inspection.json.

Modified: src/human_decision.py, src/human_decision_ui.py, src/scoring_ui.py, src/extraction_ui.py, app.py, AGENTS.md, README.md, docs/architecture.md, docs/implementation_plan.md. Core retrieval, scoring, rules, prompts, API transport/configuration and all official artifacts are unchanged.

## Decisions, limitations and next milestone

Implementation choices within scope: direct-only200-row bound with fail-closed overflow; separate target pool/scope; session-only readiness history; five explicit core axes plus supported optional Method; explicit units non-applicability; source/template/policy refresh at Phase4 consumption; no draft while a known eligible or unresolved relevant candidate remains. These are documented project policies, not new official LOINC rules. The legacy context-only readiness call remains unassessed; complete calls delegate to the full gate.

No known blocking defect remains in the exercised Phase3B scope. Normative MapTo equivalence semantics cannot be verified from the available five local files; direct links are safely treated as investigation evidence. Other bounded/unknown relationships can intentionally block readiness. The conservative minima may need owner/clinical judgment for more complex cases; there is no automated panel-membership reasoning or identity authentication. Session loss clears history; no production audit guarantee is provided. Independent evaluation, clinical validity, workbook export and end-to-end capstone release remain unverified/outstanding.

Phase3B is ready for owner review, not automatically committed/pushed. Recommended Phase4: separately authorize protected dated DRAFT workbook generation/download using the current approval consumer; preserve originals/examples/structure/styles/named ranges/notices, apply provenance colors, leave unsupported/submitter facts missing, and verify hashes, saved structure and visual layout. No actual submission, new API call or narrative model tuning should be implied. Phase4 has not begun.
