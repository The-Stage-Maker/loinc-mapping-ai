# Phase6D — terminology display and mapping-scope verification

December8,2026. Bounded presentation refinements and functional verification; no retrieval/ranking or clinical-policy change.

## Corrections and official terminology evidence

The shared presentation layer now shows reviewed descriptions followed by complete official notation: **Mean over a study period (Stdy^mean)**, **Point in time (Pt)**, **Mass concentration (MCnc)**, **Substance concentration (SCnc)**, **Serum or plasma (Ser/Plas)** and **Quantitative (Qn)**. Whole-value matching preserves modifiers/delimiters; unfamiliar values, including unreviewed composites, remain unchanged with the official term link. The same formatter serves recommended/current/alternative/unsuitable terms, comparisons, evidence explanations, name-only discovery, MapTo evidence and draft previews. Draft previews link official axis guidance.

[Reviewed display references](phase6d_display_reference.json) record eight official local records and source provenance. The official CSV term18505-8 is titled “R-R interval (Mean value during study) by EKG” with TIME_ASPCT `Stdy^mean`;93791-2 has the same Time notation and official glucose-mean name. All eight referenced rows were cross-checked directly against the unchanged source CSV, not just the SQLite copy. Existing common glosses use the owner's supplied examples/pre-existing reviewed vocabulary, with official raw values checked locally. No unfamiliar abbreviation was guessed. The downloaded five-file package is not a complete abbreviation dictionary; official guide links are supplied but were **not fetched or represented as newly reviewed web documentation** under the no-network constraint. This is local official terminology evidence, not publisher-authenticity verification or a latest-release claim.

## Missing evidence versus a comparison limitation

The display now distinguishes:

- Not established from laboratory evidence: identify the characteristic and explain when clarification matters.
- Contradictory source evidence: show the conflicting meanings and source passages; do not ask the user to simply re-enter them. Redundant missing-field prompts are suppressed for withheld/conflicted readings already explained above.
- Confirmed incompatibility: identify the supplied/official difference and preserve the acceptance prohibition.
- Both values available but relationship UNKNOWN: show both meanings, state that the system has not established compatibility, request no additional test information for that limitation, and retain the candidate outside the suitable set.

For93791-2, the actual local comparison remains **UNKNOWN for Time**,82experimental points/4compared axes, not eligible, and no new Time hard conflict. The UI now contrasts a single-point measurement with a mean over a study period. No semantic rule was added. Unknown official values and blank official Method are also distinguished from missing laboratory information. Meaning expansion is display-only; underlying values, source quotations, scores and classifications are preserved.

## Actual scope trace

| Stage | Actual influence of selected scope |
| --- | --- |
| Input/source preparation | One existing selector; raw `order/result/both` enters AssayInput, source receipt and case binding. Professional labels are Order Code / Component Code (Result) / Both — Order and Component. Multi-component selection is conditional on explicit multiple component headings. |
| Extraction | The existing V2.1 request includes scope. Whole-envelope validation requires exactly the requested track(s). Both uses independent profiles and existing quotation/scope checks; unlabeled shared evidence is not automatically assigned to both. |
| Keyword generation | Per-track Component/System/Property can produce different queries. The selected scope is **not itself a keyword or intended-use preference**. |
| Official retrieval | Separate result objects retain each track. For identical queries, SQL/FTS ordering and candidate pools are identical. `ORDER_OBS` is read, never used as a filter or preference. |
| Comparison/ranking | Per-track semantic evidence can change scores/eligibility. Unchanged ordering is points, coverage, lexical retrieval rank, code. **No ORDER_OBS ranking preference exists.** |
| Suitability | Existing six-axis/Method/status/panel/conflict rules apply. Intended-use agreement neither grants eligibility nor excludes an otherwise relevant term. |
| Existing mapping | One separately stored current code is looked up and compared independently against each requested profile; its definition never enters extraction. |
| Human decisions | Context/receipt/report/history are track-bound. Tests recorded separate Order/Result decisions; changing scope staled both. No automated human confirmation. |
| New-term draft | Context, readiness packet, profile-axis fields, workbook companion and generation cache retain the selected track. The draft preview prominently names it. |

Thus **separate profiles do not establish scope-aware retrieval/ranking**. Metadata changes alone leave scores/order/eligibility unchanged. Direct tests of actual Order/Result searches for Glucose, Chlamydia trachomatis and Amdinocillin confirmed identical pools for the same query. Synthetic metadata perturbations separately verified causality without modifying official records.

## Requested scope and intended use

Recommended/current/alternative records now prominently state the requested track, official intended use and alignment assessment. For2345-7: Component Code (Result), official Order and Result, consistent with requested result use—explicitly separate from six-axis suitability. Order versus Observation discrepancies remain visible without a metadata-only exclusion. `Subset`, blank and unfamiliar values retain their official value or absence; no intended use is invented. Original ORDER_OBS remains in technical records.

Actual local records used for contrasting checks:103633-4(Order),10-9(Observation),2345-7(Both),100197-3(Subset),102108-8(blank). These are metadata examples, not clinical correct-answer labels or frozen evaluation cases. Local counts are recorded in the display-reference artifact. The Order/Observation/Both presentation follows the owner-specified intended-use meanings; broader current official policy text was not newly reviewed online.

## Both-scope findings and bounded correction

A synthetic tagged source with distinct Order/Result components and quantities verified independent Glucose/MCnc and Sodium/SCnc profiles, different queries, separate comparisons, current-code agreement versus conflict, separate decisions and stale-state invalidation. It is a development test, not an official workflow reference or clinical validation.

Verification found draft units could previously be prefilled from the first units passage in the combined source. The small correction reuses the **existing** scope validator to prefill only literal units from the selected track; multiple conflicting candidates remain blank. A protected generation test verified a Result packet/companion with Sodium, substance concentration and mmol/L rather than Order-track values. No unit conversion, clinical rule or readiness exception was introduced. A one-time keyed-widget synchronization preserves the selected raw scope when the professional radio labels refresh; no selector was added.

Functional limitations remain:

- Both accepts **one shared current-code entry**, reviewed against each track; different pre-existing Order and Result codes cannot yet be entered separately. Do not claim full support for that input pattern.
- Decision history retains both records, but the UI's stored summary displays the **last recorded decision** rather than a pair of persistent track summaries.
- Name-only discovery under Both remains explicitly Result-only limited discovery, not two semantic analyses.
- Explicit multi-component input currently requires selecting one component even for Order-only analysis. Whole-panel/order source assembly and membership are not implemented; this is not a general panel-mapping engine.
- Incomplete comparison-rule coverage can still block acceptance or substantive new-term readiness. Re-entering already known information cannot remedy that limitation, and the existing safeguards were not weakened.

## Minimal next functional correction — proposed, NOT implemented

With separate owner approval, add a narrowly versioned **soft intended-use tie-break before shortlist truncation**, only among equally semantically supported candidates with equal points/coverage. Prefer Order/Both for Order or Observation/Both for Result; preserve all other candidates and their existing relative order. Do not change clinical weights, turn metadata into a hard gate, or assign interpretations to Subset/unknown values. This would alter candidate order/top-k at ties, not recover terms missing from the bounded retrieval pool. Scope-aware pool expansion would be a separate larger change, not implied here.

Such a change creates a new execution condition and requires new regression/binding evidence; preserve historical scoring/retrieval and frozen references. Do not compare historical ranked metrics as if that new policy were already evaluated. Per-track current-code input/decision-summary improvements would also need a small separately scoped input/binding extension, not another scope selector.

## Verification, browser observations and preservation

See [verification record](phase6d_scope_verification.json) and [current presentation binding](phase6d_scope_binding.json). **79 targeted/affected tests passed in45.38seconds**, including33new terminology/scope cases. Targeted tests cover official intended-use variants, disagreement, unknown metadata, identical retrieval behavior, metadata-invariant scores/eligibility, independent Both tracks/decisions/draft scope, modifiers, missing-versus-UNKNOWN distinctions, exact Time display, scope changes, and the corrected Demo loader. Only targeted/affected regressions were run; no full suite or frozen evaluation execution.

**Actual browser verification was available through native Chrome**, although the browser connector remained unavailable. On the existing local Demo application, loaded the synthetic sample, observed populated fields and selected Component Code (Result), clicked Analyze, and observed2345-7/92points with expanded axis values, intended use and scope assessment. Expanded closest terms and observed93791-2/82points with the single-point/study-mean limitation and no missing-information request. Final decision checkbox remained unchecked and Record disabled. No human mapping decision was performed. During the initial label refresh, Streamlit briefly lost the existing radio selection; the explicit refresh synchronization and client-update regression address that transition. The final scope-key refresh guard and draft changes are automated-test evidence, not additional browser-tested outcomes. Browser observations cover this Demo path, not all Order/Both/Excel scenarios or Live performance.

Core services, semantic rules, scoring weights, retrieval logic, prompts/models, historical apps/bindings, source files/database, frozen evaluation and attempt30 evidence are unchanged. The real ledger remains30attempts/24success/6failed/0pending; the$0.024historical hold is preserved. Both Live gatesfalse; no grants, API calls, external website requests, spending, dependencies, commits or pushes. Native browser actions contacted only the existing local app; no official-definition or Test Directory link was opened.

## Decisions and handoff

Without another owner selection: used exact whole-notation glosses with a conservative linked fallback; kept metadata alignment display-only; left unknown time relationships UNKNOWN; limited draft-unit prefill to existing scope-validated literal passages; and preserved current scope state when its display labels refresh. Permanent AGENTS/PROJECT_SPEC requirements now explicitly cover abbreviations, intended use, genuine missing evidence versus system limitations, and decision-relevant clarification only. No new ranking policy was implemented. Stop for owner review; no further owner debugging or repetitive technical tests requested.
