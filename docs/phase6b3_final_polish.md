# Phase 6B-3 — final usability polish and candidate classification

December 7, 2026, America/Denver. **Offline refinement complete; stopped for owner review.** The owner reported that the four-stage workspace was substantially more usable, and reproduced normal Zinc at92/100 with5/6 coverage in Existing Mapping Review. Those are owner-reported Mock usability observations, not clinical validation or new model measurements. No broad redesign was undertaken.

```bash
.venv/bin/streamlit run app_polished.py
```

`app_workspace.py` and every older version remain unchanged/reproducible. The new entry shares the existing source, review, navigation, decision, MapTo and protected-workbook controls. Its bounded stage presentation is versioned separately so prior execution bindings remain valid.

## Root cause: presentation error plus unrecognized System relationships

The five official records were resolved against the existing local LOINC2.83 database and reproduced using the unchanged normal Mock fixture, explicit **AUTOMATED TEST** source confirmations and two unresolved considerations. This is not a fabricated owner action log. Local System was explicitly supported and confirmed: `specimen` → literal `serum or plasma` → approved canonical `Ser/Plas`. Evidence propagated correctly.

| Code and official name | Status | Exact official System | Approved canonical System | System outcome / rule | Points; coverage | Backend eligible? | New display category |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5763-8 — Zinc [Mass/volume] in Serum or Plasma | ACTIVE | Ser/Plas | Ser/Plas | MATCH / AXIS.WHOLE_FIELD_ALIAS |92;5/6|Yes|Current mapping: strongly supported, considerations still block approval |
| 9487-0 — Zinc [Mass/volume] in Water | ACTIVE | Water | Unrecognized | UNKNOWN / REL.UNESTABLISHED |72;4/6|No|Essential compatibility unresolved |
| 17778-2 — Zinc [Mass/volume] in Leukocytes | ACTIVE | WBC | Unrecognized | UNKNOWN / REL.UNESTABLISHED |72;4/6|No|Essential compatibility unresolved |
| 5760-4 — Zinc [Mass/volume] in Dialysis fluid | ACTIVE | Dial fld | Unrecognized | UNKNOWN / REL.UNESTABLISHED |72;4/6|No|Essential compatibility unresolved |
| 5761-2 — Zinc [Mass/volume] in Red Blood Cells | ACTIVE | RBC | Unrecognized | UNKNOWN / REL.UNESTABLISHED |72;4/6|No|Essential compatibility unresolved |

“Unrecognized” means `canonical('system',raw)` returned None in the bounded semantic alias table; the official raw field remains populated and unchanged. It does not mean missing source evidence or absent official terminology.

For **all five** records: Component Zinc, Property MCnc, Time Pt, Scale Qn and official Method blank. Comparisons are Component MATCH/`AXIS.EXACT_FULL` (+30), Property MATCH/`AXIS.WHOLE_FIELD_ALIAS` (+20), Time MATCH/`AXIS.WHOLE_FIELD_ALIAS` (+10), Scale MATCH/`AXIS.WHOLE_FIELD_ALIAS` (+12), and Method UNKNOWN/`EV.LOCAL_MISSING` (+0). System contributes20 only for5763-8, otherwise0. Thus92 versus72 is arithmetically correct. Coverage counts non-UNKNOWN axes:5 versus4. Local Method is unknown, while explicit synthetic applicability evidence says it is not clinically distinguishing; the existing missing-name exemption permits the otherwise fully established5763-8, without awarding Method points.

None of these five has a **confirmed hard conflict under the current policy**. The four different Systems are not recognized by the approved alias/disjointness catalog, so the comparator conservatively returns UNKNOWN. They already fail the core-System eligibility condition; clearing considerations cannot make them eligible. The old UI nevertheless selected records with `not hard_conflicts`, then gave them a shared consideration-pending label. That incorrectly implied only consideration review remained.

Finding: **A + B** (presentation/categorization and an unrecognized relationship), with a bounded policy coverage gap that may warrant later expert review. **D is ruled out in this reproduction**: explicit confirmed System evidence was present. No score, coverage, eligibility or arithmetic correction was needed. The UI now uses existing eligibility—not points or absence of conflicts—to identify strongly supported candidates.

The [complete per-code audit](phase6b3_candidate_audit.json) retains official definitions/status/release/ORDER_OBS/copyright, raw/canonical System values, local evidence and confirmation state, every axis comparison/rule, score contributions, hard-conflict lists, eligibility reasons and before/after categories.

## Changes made

- Added six display categories: eligible human review; strongly supported discovery awaiting consideration review; essential compatibility unresolved; confirmed incompatible; unverified lexical; non-ACTIVE. Unresolved or conflicting records cannot enter the suitable-alternative list. No score cutoff was introduced.
- Excluded the current code from **displayed** alternatives and other candidate cards. It remains in the original pool, report, shortlist, evidence and historical data. For the observed search, no other fully supported alternative is displayed; the UI explicitly limits this statement to the retrieved pool and directs unresolved relationships to investigation. No padding or global absence claim.
- Current mapping has a prominent official record, supported points/coverage, category, blockers and next action, with a compact expandable six-axis comparison. Retention remains a valid deliberate human outcome.
- Input prominently exposes **Import from Test Directory** with the configured link, detail URL and visibly disabled import button, plus **Manual Entry**. No real retrieval is simulated. Synthetic HTML remains explicitly a demonstration. Current code sits near the objective. Package inserts/other evidence remain optional. Source attestations/notes appear only when evidence is available, with the same validation/rationale requirements.
- Review retains seven compact rows. Each confirmation is in that characteristic's native column row; full literal evidence is available per row without clipped table cells. Identical original/current values are not repeated. Actual corrections show the original meaning, and complete extraction/provenance remains accessible. Unknown, Conflicted, Inferred, Explicitly supported, Unreviewed and Human-reviewed remain distinct. Applicability reads Clinically distinguishing / Not clinically distinguishing / Applicability unknown, separately from Method identity.
- Consideration-specific titles, full explanation, verified citation reuse, meaningful rationale, deliberate attestation and source-bound receipts are preserved unchanged. No concern is automatically cleared; material contradictions and integrity failures still block approval.
- Review/Compare/Decision carry current test name, objective, scope, component if selected, current code, source/provider and workflow status. The summary is filled from current state **after** stage actions so analysis/reset/decision events do not leave a stale banner. Hashes stay advanced. Component changes clear old block/mapping selections and invalidate preparation.
- Plain labels include Laboratory test name, Try an Example, Evidence Review Notes, Confirm Test Information and Search LOINC by Test Name.

Files: `app_polished.py`, `src/workspace/polish.py`, `src/workspace/presentation.py`, two new test files, this report/audit/verification/binding; README, AGENTS.md, implementation plan and UI backlog updated. Existing bound files were not edited. The presentation module never rewrites comparison states, scores, pool limits, ordering or eligibility.

## Semantic-policy recommendation — separate owner approval required

No new aliases, disjoint pairs, weights, prompts or semantic rules were added. Current policy/source boundaries are documented in [scoring rules](scoring_rules.md) and `src/semantic_rules.json`. Previously reviewed official six-axis definitions distinguish System as part of term meaning; the local CSV verifies these exact fields. That does **not** itself supply an exhaustive clinical compatibility taxonomy. No external documentation was fetched in this increment.

If stronger automatic incompatibility findings are desired, separately review a bounded versioned proposal for explicit specimen/material relationships, including these unresolved System values, backed by reliable terminology/specimen evidence and owner adjudication. Review both recognition/aliases and directional/disjoint relationships. Do not equate every unequal string with incompatibility. Preserve local serum/plasma→Ser/Plas compatibility, reverse-narrowing uncertainty, generic blood uncertainty and genuinely unresolved relationships. Regression tests already preserve these cases plus an existing confirmed Urine/Ser/Plas conflict. Any approved policy change needs a new version/binding and separate reporting, without rewriting frozen references/results or tuning to exposed Zinc outcomes.

## Verification and preservation

**Final full suite:1,194 passed in177.91s**, preserving the1,172-test baseline plus22 new checks (13 shared/classification cases and9 actual Streamlit AppTest cases). The final run includes row-container assertions, immediate provider/decision context refresh and the polished-entry draft workflow.

Tests reproduce the five actual official definitions/axes and their categories, points, coverage and eligibility; ensure display filtering leaves reports/pools unchanged; preserve combined/broader specimen relationships; distinguish confirmed conflicts from unknown compatibility; verify native row/control association and full evidence, unknown/conflicted labels, optional insert/manual fallback, visible disabled import, component invalidation, current context/provider/decision status, pending-approval blocking and explicit retention/stale withdrawal. The polished entry also exercises the unchanged synthetic MapTo→readiness→verified DRAFT→download→stale-withdrawal path. Every test human action is AUTOMATED TEST, not owner/clinical approval.

Historical48development cases, nine preserved Candidate Review V2 replay executions, setup19PASS/source hashes, database integrity/foreign keys and dependency compatibility were rerun. Final exact results, old pins, protected-file accounting and sensitive exclusions are in [verification](phase6b3_verification.json) and [application binding](phase6b3_application_binding.json). Browser visual/accessibility certification was not performed; actual serverless Streamlit AppTests require no HTTP and were used.

Ledger unchanged:29attempts/23success/6failed/0pending; known estimated$0.14668875 plus historical unknown$0.024hold, remaining approved$5budget$4.82931125. Both AI gates false, Mock default, directory disabled, no real grant/claims. Sources/database/old apps/prompts/policies/evaluation artifacts and bindings preserved. No DNS/HTTP/API/spending/install/remaining-cohort/ConditionE/commit/push action. NativeExcel NOT TESTED / compatibility PARTIAL remains accepted; no spreadsheet retesting requested.

## Remaining limits, choices and next review

The four System relationships remain UNKNOWN, not confirmed incompatible. They are visibly ineligible investigation records. No clinical validation, model-accuracy or productivity improvement is claimed. Optional legacy advisory/MapTo/readiness panels remain verbose when opened; arbitrary-input Live AI and actual site compatibility remain unverified. Source identity/clinical truth still need human judgment.

Choices without detailed owner layout guidance: versioned entry point preserving Phase6B-2; two visible source headings rather than a new input wizard; row-local native controls/full-evidence expanders; suitable alternatives require the existing full eligibility gate; unresolved essential/method/panel requirements share a clearly labeled investigation bucket with detailed reasons. No new clinical equivalence was inferred.

**Minimal owner review:** optionally spot-check the familiar normal Existing Mapping Review case for visible import/manual options, row-local checks, full quotations, a single current mapping card and clearly separated unresolved records. No repeat technical regression, mandatory acceptance, concern clearance or workbook generation is needed. Owner subjective clarity judgment remains pending.

**Readiness:** ready for owner review of this bounded polish and a separately scoped website-policy review. Actual one-page feasibility still needs policy review and exact retrieval permission. Live AI integration remains separately scoped, with existing ledger holds/closed grants/resource ceilings preserved and new application bindings included in any future approval. Remaining funds do not authorize calls. Stop here; no next phase starts automatically.
