# Phase6D — Final scope-aware candidate prioritization

December 8, 2026. Offline implementation complete; owner review pending.

The current entry point is `app_capstone_scope.py`, condition **capstone-scope-workflow-v2**, ranking policy **scope-suitable-tiebreak-v1**. `app_capstone.py` and its historical bindings remain unchanged. This condition has not undergone independent evaluation or Live verification. Historical evaluation results describe their original conditions, not this ranking revision.

## What the professional user sees

Among sufficiently supported candidates with equal comparison points and equal compared-characteristic coverage, the application presents intended use aligned with the requested mapping scope first:

| Requested scope | Preferred official ORDER_OBS |
| --- | --- |
| Order | Order or Both, equally preferred |
| Component/Result | Observation or Both, equally preferred |

Semantic suitability comes first. A scope-aligned code cannot displace a suitable code with higher semantic points or rescue an unsuitable candidate. Unknown characteristics, confirmed conflicts, non-ACTIVE status, Method applicability and panel restrictions retain their existing effects. Other intended-use values, including blank, Subset and unfamiliar values, remain unchanged and are not interpreted as alignment. Differing intended use alone does not exclude a code or prohibit retention of an otherwise supported current mapping.

Results retain the requested scope, official intended use, accurate alignment explanation, six-characteristic comparison, official title/status/release and applicable copyright notice. The compact results show up to five suitable alternatives; additional suitable candidates remain accessible in **Other suitable candidates in this search** and in the mapping selection control. The current mapping remains separately assessed and is omitted only from the alternatives display.

No new search is performed by this refinement. It cannot recover a code missing from the bounded search, and no improvement in retrieval coverage, clinical accuracy or model performance is claimed.

## Ranking and decision safeguards

The complete ordering is: existing full suitability safeguards; descending experimental weighted points; descending compared-axis count; aligned intended use before other values; original lexical retrieval rank; code. Order and Both are not ranked differently within the aligned group; Observation and Both are likewise tied. Other values retain their prior relative order when points and coverage tie. Stable ordering is deterministic.

The unchanged historical scorer and decision validator require original report ordering. `src/capstone_scope/ranking.py` therefore computes a separate proposal order over the already-retrieved suitable ACTIVE candidates. Raw reports, original lexical ranks, query receipts, semantic values, points, compatibility states and eligibility remain unchanged. The preference is applied before choosing the leading five proposals, not after truncating the historical shortlist.

For a user's acceptance of an alternative, the service first validates the entire current analysis against the source and official local database, then verifies membership in the fully suitable proposal pool. It creates a fresh exact-selected-candidate comparison with unchanged clinical rules and passes that comparison through the existing human-decision service. Its explicit strategy is `EXACT_SELECTED_FROM_SCOPE_RANKED_BOUNDED_POOL`; rank 1 in this verification is **not** an original lexical rank. The decision receipt binds the complete original analysis, proposal order, ranking policy, source and selected track. This allows a sixth equally suitable candidate to be prioritized without falsifying the historical report or weakening clinical suitability checks. No per-axis human confirmations are invented.

Current-code retention uses its independent exact-code assessment. Non-acceptance/new-term investigation uses the **full original bounded report**, including inactive terms and official direct MapTo evidence; a selected-code-only report is never substituted for a new-term investigation. The existing substantive readiness checks, fresh approval, protected OOXML generation and download invalidation are reused. No automatic code assignment, replacement or submission occurs.

## Both-scope correction

Existing Mapping Review with Both now requires **Current Order Code** and **Current Component Code (Result)** separately. The same code may be entered deliberately in both fields. A legacy shared code is never silently applied to both tracks. Both current-code subjects are included in the case/permission binding and kept out of independent extraction evidence.

Each code is looked up and compared against its own extracted profile. Both decisions are stored by track and shown together in a compact decision summary. Editing one decision withdraws that track's current decision, attestation and draft, while retaining the other current decision. Source, scope, component or interpretation changes conservatively withdraw downstream decisions/downloads as before. Final acceptance still requires the user's actual decision-level review; automated test confirmations are synthetic and are not owner approval.

These are two mapping tracks for a selected component, not comprehensive multi-component panel processing. Both name-only discovery remains Result-only and is explicitly labeled; it cannot establish or accept either track's mapping without independent semantic analysis. Comprehensive panel/component support is deferred beyond this capstone.

## Actual verification

**100 targeted and affected regression tests passed in 57.36 seconds**: 21 new tests and 79 existing affected tests. The full suite was not rerun, as requested. See [machine-readable verification](phase6d_scope_prioritization_verification.json).

Coverage includes:

- Contrasting Order-only, Observation-only and Both metadata, blank/Subset/unfamiliar values, preserved candidates and stable ordering.
- A higher-point suitable candidate ahead of a lower-point aligned candidate; missing core evidence and confirmed conflicts cannot be promoted. Coverage remains ahead of intended use in the ordering key; the unchanged suitability policy ordinarily yields the same compared-axis count among eligible candidates for a given profile.
- Six synthetic equally suitable candidates: an aligned sixth candidate moves into the leading five, all six remain available/selectable, and actual guarded acceptance succeeds without changing the historical report.
- Official local records 103633-4 (Order), 10-9 (Observation), 2345-7 (Both), with their actual differing semantics preserved. These are development checks, not independent reference labels.
- Separate Both inputs, current-code isolation, independent Glucose/2345-7 and Sodium/2951-2 comparisons and decisions, both summaries, track-local decision changes and whole-source stale-state invalidation.
- Professional recommendations, retention/disagreement, unchanged historical presentation and interaction regressions.
- Full-report/MapTo new-term investigation, protected generation and withdrawal of stale download authority, using a TEMP synthetic database/template only.
- New-condition consent/disabled-gate/missing/old-grant/source-change rejection and intercepted one-use SDK execution using a TEMP ledger only. No real authority was created or consumed.

**Actual native Chrome verification**, against the new local application on port 8503: loading the synthetic sample visibly populated the test name and evidence; immediate analysis displayed ACTIVE 2345-7, 92/100 experimental points, 5/6 coverage, readable characteristic comparison and intended-use alignment. Final attestation remained unchecked and Record my decision disabled. Both displayed separate current-code fields. The contrasting metadata ordering and combined Both decisions were verified by automated tests, not represented as browser-observed results. No mapping decision was performed in the browser.

All 194 parent application pins, historical/frozen bindings, original source files, terminology database, runtime evidence, actual ledger and environment configuration were checked unchanged. Both Live gates remain false; no active AI or retrieval grants. The real ledger remains **30 attempts, 24 successes, 6 failures, 0 pending**, known estimated cost **$0.15110625**, historical unknown reservation **$0.024**, and remaining estimated budget **$4.82489375**. No API, directory retrieval, new evaluation, spending, dependencies, commits or pushes.

## Binding, decisions and remaining limits

[Application binding](phase6d_scope_prioritization_binding.json) preserves 194 parent pins and adds six new implementation files and two test files (202 pins; 200 runtime pins). Shared source preparation, retrieval, clinical rules, presentation helpers, MapTo, decisions and protected writer remain the existing services. The versioned UI/orchestration is additive so historical applications remain reproducible. This narrow choice avoids changing shared scoring or historical validators.

The future extraction adapter is bound to this new condition and an ignored condition-specific permission path. It preserves the existing prospective attempt-31, 16,000-input/8,000-output/$0.048 limits and canonical duplicate check. Those are limits, **not authorization**; no grant, gate or ledger was changed, and historical closed grants cannot activate the new condition. Candidate Review remains unavailable without a separately approved implementation/execution scope.

Implementation choices not separately specified by the owner: retain lexical rank/code as the final stable tie-break; treat equally aligned Order/Both and Observation/Both identically; expose suitable candidates beyond five through progressive disclosure; use fresh exact verification for a selected alternative while binding the full original analysis; require explicit per-track codes for Both rather than copying a shared value. No new clinical relationship or weighting decision was made.

Remaining limitations: bounded retrieval and existing semantic relationship coverage; Demo supports only its explicit sample; other evidence requires separately approved Live analysis; no comprehensive panel support, real directory import or independent performance claim. Native Microsoft Excel compatibility remains NOT TESTED, overall workbook compatibility PARTIAL. No further manual spreadsheet or technical debugging tests are requested. Owner review is for product usefulness and acceptance of this bounded ranking condition.

Launch the new application without disturbing historical sessions:

```bash
.venv/bin/streamlit run app_capstone_scope.py --server.port 8503
```
