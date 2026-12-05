# Phase 3A validation — December 5, 2026

Synthetic development verification only, not independent evaluation, clinical approval or model-performance measurement. Owner reports Phase 2B reviewed/committed/pushed; starting commit `df52a8c`, initially clean working tree. Existing Python 3.12.5 `.venv`, no dependency changes. No browser verification requested of owner.

## Targeted checks

`tests/test_human_decision.py`, `tests/test_human_decision_ui.py` and the additional synthetic end-to-end case in `tests/test_search.py` cover:

- Eligible ACTIVE acceptance only after deliberate selection, meaningful rationale and explicit confirmation; initial display never records acceptance.
- Missing confirmation/code/rationale, trivial punctuation, unlisted code, confirmed hard conflict, DISCOURAGED/DEPRECATED/TRIAL status, forged score/eligibility rejected independently of UI.
- Manual review, failed advisory provider without Mock fallback, validated Mock provenance, simulated live metadata (no network) and cross-track advisory rejection.
- Pending/clarification/investigation/provisional new-term outcomes, explicit clarification need, empty pool, unavailable submission readiness.
- Duplicate suppression, revised/superseded links, stale history, downstream stale/tampered-candidate rejection, original-context return without resurrection, order/result separation and new-session empty history.
- Profile, evidence, query, candidate pool, config, release, workflow origin, input/confirmation binding and advisory changes invalidate decisions. Identical reruns and stable advisory facts with different ephemeral reference prefixes do not.
- Streamlit rendering/actions, deliberate acceptance, duplicate action, removed comparison, clarification/history/new-term warning, and full extraction→confirmation→retrieval→human acceptance→identical search→evidence edit lifecycle.

Representative labeled synthetic example: SYNTHETIC-A Glucose/MCnc/Pt/Ser/Plas/Qn/(blank Method), ACTIVE, synthetic release9.99, 92 points and5/6; eligible with explicit supported optional applicability. It remains pending until automated test actions simulate human acceptance. SYNTHETIC-X changes Property to SCnc and is refused despite being in the pool. No owner or clinician approval is inferred from these automated confirmations. Empty pool permits investigation/clarification/provisional consideration, never submission readiness.

The UI tests found an initial dataclass/Pydantic integration error and a new test's un-restored fake-provider override. Both were corrected without changing scoring or prompts; affected UI tests and the complete suite were rerun. No runtime defect was accepted silently.

## Final automated results

Final full suite: **544 passed in 12.67 seconds** (505 existing plus39 new checks). The two new dedicated test files contain38 passing checks; the additional end-to-end test is in test_search.py. No historical assertion was removed.

- 48 historical cases reproduced exactly excluding elapsed-time/timestamp fields: 12 extraction, 19 retrieval, 11 scoring, six candidate-review Mock cases.
- Nine V2 contexts, schemas, fingerprints, sizing bounds and deterministic replays reproduced; stored historical annotations preserved.
- `scripts/verify_setup.py --verify-hashes`: 19 PASS, exit0.
- All30 sensitive paths remain ignored and examples remain trackable; `.env` untracked, no secrets in changed/new files, nothing staged.
- All16 protected hashes unchanged: five original source artifacts, official SQLite database, API ledger, `.env`, prompts and historical live artifacts in the snapshot. No historical result JSON changed. SQLite integrity_check/FK checks passed for terminology and usage databases.
- Persistent ledger byte-for-byte unchanged:15 attempts,12successful,3failed,0pending; remaining estimated$0.14708350 including historical unknown-usage reservation. Both gates false, request/token/budget limits unchanged, Mock default. No new requests, spending, grants or retries.
- Compilation, dependency consistency and Git whitespace checks passed. No packages installed, official source copies/changes, terminology DB writes, commits or pushes.

Offline reproduction commands:

```sh
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest -q tests/test_human_decision.py tests/test_human_decision_ui.py
.venv/bin/python scripts/verify_setup.py --verify-hashes
.venv/bin/streamlit run app.py
```

Historical smoke scripts and `scripts/catalog_review_preflight.py` were run with new temporary output paths; committed reports were not overwritten. No safe-preflight or live runner was needed to verify human decisions.

## Limits and next gate

History is session-only and intentionally not durable/authenticated. Rationale length is a form check, not expert review. Manual-source evidence remains user assertions; finite consistency rules are not clinical validation. Browser-only edits inside forms apply on submission. No MapTo relationship traversal, replacement selection, readiness determination, workbook/export or external integration was implemented. No known release-blocking defect remains in the exercised Phase 3A scope; independent evaluation and clinical correctness remain unestablished.

See [design](human_decision_design.md) for specification reconciliation and choices. Phase 3A awaits owner review. Recommended Phase 3B: read-only official MapTo one/many relationship display, independently re-evaluate targets against the confirmed per-track profile, preserve status/conflicts and explicitly assess provisional new-term readiness. Do not automatically replace/assign codes or generate workbooks without the appropriate next authorization.
