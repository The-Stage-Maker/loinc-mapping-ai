# Phase 8C — Final user-centered information design

Status: offline implementation and essential verification complete; awaiting owner review. Date: December 10, 2026 (America/Denver). This is post-evaluation product development, not a new independent evaluation or clinical validation.

## Application and preservation

New entry: `app_capstone_information.py`; condition: `capstone-information-design-v6`; presentation: `professional-information-design-v1`. Clinical services remain `capstone-source-resolution-v5`. The 255-file binding is in `phase8c_application_binding.json`:

`d11f2778eca50610d065db53b32082b4859de267e16d1dedeb6f096384ec16c1`

The complete prior v5 binding remains valid: `2ece0cfb39a8dd0e4758ed3166558b8b10fd897d1db7fcaf5aa7cc1a6676d2a1`. No historical application, extraction/evidence policy, score, retrieval algorithm, model or prompt changed. Existing partial files were inspected and completed rather than restarting the increment.

## User-facing changes

- One **Analyze & Find LOINC Codes** entry. Name-only information takes the existing restricted local terminology-search route; it never invokes extraction, establishes suitability or enables a mapping decision. Both-scope name-only discovery explicitly identifies its Result-only limitation.
- Recommendation, official definition and concise explanation first; the six-characteristic comparison immediately follows. Method applicability and meaningful uncertainty remain visible. Redundant requested/showing text, ranking explanations and execution metadata are in diagnostics.
- One collapsed **Evidence and review notes** section groups identical original quotations and retains complete original comments. Repeated AI-selected axis explanations, scores and coverage are represented by the existing comparison instead of repeated paragraphs; grounded cross-candidate differences remain available. Full selections and audit records remain in diagnostics.
- Material concerns and independent evidence failures appear under **Action required**. They are not hidden, automatically resolved or waived. Source-proven comments still require complete human review within the final decision. The primary flow tells the reviewer when this review is necessary.
- **Other candidates** summarizes meaningful differences with full comparisons expandable. Unknown compatibility remains distinct from confirmed conflict. Current-code disagreement is shown before the final decision; retaining a supported current code is a valid outcome.
- **Accept recommendation** or **Retain current mapping** uses the displayed code without a redundant code selector. Choosing a different supported code is an explicit alternative action. The final attestation and Record action remain required; no code is assigned automatically.
- Original information and correction controls are collapsed. All correction guidance is inside the correction section and distinguishes local comparison updates from separately approved new Live analysis. Pending corrections still withdraw decisions and downloads.
- Order and Result retain independent codes, decisions and summaries. New-term investigation retains rationale, MapTo, readiness and protected-generation checks. Already supplied draft units are shown instead of requiring repeated entry. Native Excel compatibility remains untested/partial.

## Measured burden

`phase8c_usability_measurements.json` defines the measurements and records matched AppTest comparisons. Primary word counts include the comparison table and section labels, and exclude collapsed contents and diagnostics. These are interface measurements, not measured reading time or workplace productivity.

| Development case | Before words | After words |
|---|---:|---:|
| Supported new mapping | 343 | 229 |
| Existing-code retention | 464 | 264 |
| Contradictory evidence | 322 | 151 |
| Unresolved material concern | 510 | 253 |
| Chloride observation reconstruction | 446 | 263 |
| Existing Demo | 479 | 263 |

The Demo's matching-fact paragraphs repeating table information decrease from 3 to 0 in primary content. Exact repeated text blocks were 0 before and after; differently worded repetition was the larger problem. Redundant mapping-code selectors decrease from 1 to 0 for supported recommendations. Required axis confirmations, repeated evidence entry and routine acceptance rationales remain zero.

For a supported case after information is supplied, the normal actions remain Analyze, open/review evidence, final attestation, Record: four controls, excluding reading and scrolling. The old evidence expander also required opening; this increment reduces reading and unnecessary choices rather than claiming fewer required approval actions. Choosing alternatives, resolving material concerns and protected new-term investigation legitimately require more work.

## Verification

- Targeted command: `.venv/bin/python -m pytest -q tests/test_information_design.py tests/test_workflow_resolution.py tests/test_scope_priority.py --disable-warnings --maxfail=1` — **55 passed in 63.65 seconds**.
- Added analysis-failure presentation regression afterward and ran it alone — **1 passed in 0.70 seconds**. Total distinct affected checks: **56 passing**. No unrelated full-suite run.
- Tests cover exact sample loading and analysis, deliberate test-only decision and edit invalidation, name-only Demo/Live routing without provider calls, retention and disagreement, missing evidence, contradictions, unresolved material concerns, full comments, quotation grouping, independent Both decisions, new-term restrictions, protected writer regressions and unsupported Demo failure without substitution. Test decisions are synthetic automated checks, never owner or clinical approvals.
- Actual native Chrome verification on a separate localhost port 8511: sample visibly populated name/evidence; one Analyze produced 2345-7, 92/100, 5/6; recommendation/comparison appeared first; full notes and evidence expanded without repeated comparison prose; alternatives showed meaningful differences; final checkbox remained unchecked and Record disabled. No browser mapping approval or consent was fabricated. The existing owner port 8510 server/session was not restarted or edited. Only the new verification server was restarted to load completed presentation modules.
- A development hot reload invalidated the earlier Demo context; the existing stale-context guard rejected it. A fresh Demo on the completed build then passed. This was not a Live execution or a policy exception.
- **542 protected files unchanged**, including original source files, local database, frozen evaluations, historical applications/bindings, attempt83 records, configuration and ledger. All prior v5 pins validate. Ledger unchanged: **83 attempts, 75 successful, 8 failed, 0 pending**; historical unknown holds **$0.072**. Both Live gates remain false. No API calls, external retrieval, spending, installations, commits or pushes.
- Machine-readable verification: `phase8c_verification.json`. Git ignore checks confirm `.env`, runtime ledger and generated SQLite remain ignored.

## Evidence and remaining limitations

The saved attempt83 artifact contains audited UI observations, not a complete exported raw response. Chloride presentation testing therefore uses an explicitly labeled reconstruction of those observations, with synthetic notice annotations; it is **not** a raw-response replay, a new Live success or a reconstruction of unavailable metadata. It reproduces 2075-0 / 92 points / 5 of 6 using unchanged services. The actual attempt83 evidence remains untouched. Chrome verified the existing Demo; it did not re-execute Chloride or verify a newly authorized Live request.

The new presentation has no remote execution authority. Historical attempt83 is closed; Live analysis remains unavailable pending a separately approved binding/permission. Name-only local search and Demo work offline. Online Test Directory import remains unavailable. No new multi-component, mobile/browser matrix or clinical validation is claimed. Only a few unsuitable close terms are displayed, as before; all suitable pool candidates remain available. Detailed comparisons can intentionally repeat a fact when individually expanded; the primary workflow avoids the repeated narrative.

No owner request was dropped from the information-design scope. Decisions made locally: use an additive presentation entry to preserve historical pins; place optional directory controls and analysis settings in expanders; retain one combined final attestation; keep all suitable alternatives available; avoid reusing consumed Live authority.

## Owner handoff

The revised Demo is running at `http://127.0.0.1:8511`. Minimal review: inspect the recommendation, optionally expand Evidence and review notes / Other candidates, and judge whether the relevant information is easy to find. No additional technical debugging, Live call or mapping approval is requested.

Launch later with:

```sh
.venv/bin/python -m streamlit run app_capstone_information.py --server.port 8511 --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Stop here for owner review.
