# Phase 6B-2 — source integration and final user-centered UI

December 7, 2026, America/Denver. **Offline implementation and automated verification complete; owner usability review pending.** Current entry:

```bash
.venv/bin/streamlit run app_workspace.py
```

This report consolidates the original Phase6B UI requirements with the later Phase6B-2 update. The latter supersedes the earlier prohibition on source-acquisition implementation: the accepted offline source and restricted transport services are reused, while **real retrieval remains unavailable and unauthorized**. Historical `app.py`, `app_v2_1.py`, `app_final.py`, prompts, policies, experiments and results are preserved unchanged.

## Files and launch

New application files are `app_workspace.py` and `src/workspace/{__init__,service,ui}.py`. Tests are `tests/test_workspace.py` and `tests/test_workspace_app.py`. New documentation is this report, its `phase6b_ui_refinement.md` pointer, verification JSON and application binding. README, AGENTS.md, implementation plan and UI backlog were updated; historical implementation files were not edited. The prior working tree already contained uncommitted work, which was preserved.

## User-facing changes and information hierarchy

The owner reported that the previous page made relevant information difficult to find. The new workspace renders **one stage at a time**, selected by four persistent navigation controls:

| Stage | Primary content | Next action |
| --- | --- | --- |
| Input | Equally visible New Test Mapping / Existing Mapping Review; named sources and optional preview | Review source selection/component/scope and use the sources |
| Review | Seven-row characteristic summary, evidence excerpts, explicit fact checks, one editor and meaningful consideration titles | Resolve or leave uncertainty; compare supported facts |
| Compare | Current mapping comparison when applicable, top semantic discovery candidates and eligibility blockers | Return for clarification or proceed to a human decision |
| Decision | Deliberate retain/accept, clarify, investigate or provisional new-term choice | Record an educational human decision; optional guarded follow-up |

Input forms, seven editors, raw50-record results and decision forms are not duplicated across nominal tabs. The Review stage has one compact summary and **one characteristic editor** selected as needed. Technical source/audit material and optional grounded review/MapTo/drafts are collapsed. The main comparison view shows supported semantic results before the full lexical records. An empty table is not the primary result: plain next-action messages explain missing facts, absent eligible candidates, unresolved considerations or unavailable setup.

Visible terminology includes Test Name, Mapping Type, Analyze Test Information, Review Test Characteristics, Search Keywords, Find LOINC Candidates and Mapping Considerations. Mode, release, source origin, uncertainty and approval status remain visible. Default Streamlit typography/contrast and labeled keyboard-operable native controls are retained; no reduced fonts, color-only status or custom frontend. No formal accessibility certification or measured usability score is claimed. Actual browser screenshots were not captured: this increment prohibited HTTP/network activity; serverless Streamlit AppTests verified the actual element tree/interactions instead.

## Input requirements and source combinations

Before this increment, `AssayInput` required nonblank `local_name` and `description`; supporting notes/structured details were optional, and the exact Mock fixtures required their original full field contents. That historical contract is unchanged. The new **source-workspace-v1** adapter requires a name, explicit Order/Result/Both selection and at least one usable nonblank evidence source. The directory description is not independently mandatory, nor is a package insert. Name-only lexical search remains available in Input and cannot approve a mapping.

Supported combinations are manual directory information alone; insert excerpt alone; additional technical evidence alone; combinations of those; synthetic prepared HTML plus selected sources; and optional structured details (also usable alone). Unknown characteristics stay unknown. No source parser or UI derives all six meanings from a name or requires the user to guess six axes before analysis. There is no PDF/document upload feature. Typical-answer statements can be supplied in technical evidence; the new compact advanced controls do not add a separate answer-list editor.

Each named manual source uses the accepted preparation service. Selected source blocks become the existing description field through the accepted adapter, with explicit boundaries and per-block citation offsets. Optional structured fields retain their original field identity and source records. Original names and source documents remain separate immutable records; unrelated documents are not silently treated as a single original source. The wrapper verifies that quotations resolve **inside one literal original block**, including known/conflicted readings and anchored uncertainty explanations; field-only presence across concatenated sources is insufficient. This additional lineage check is versioned for the imported-source input condition, with no historical validator/prompt rewrite.

Guided normal/missing/contradictory Zinc demos preserve the exact original Mock input fields, including description versus supporting-notes identity. Their source receipts are still attached. Changed or arbitrary inputs do not receive canned extraction. Analyze is disabled outside the exact guided fixtures, with a clear manual-review option. A provider failure is explicit and withdraws the previous displayed analysis; same-source manual recovery retains the original response and concerns. No live analysis or measured AI-quality improvement is claimed.

## Directory integration without retrieval activation

The Input stage reads the ignored local policy and provides **Open Test Directory**, a selected detail-URL field, scope validation without DNS, and a disabled import action labeled as unavailable pending website approval. Native directory search is retained through that link; automated search/results/crawling are absent. Missing local configuration does not prevent manual workflows.

The UI does not call the low-level transport or verification gate. It cannot create, activate or consume a real grant, even if a URL is pasted. The accepted restricted architecture is reused for local policy validation and the prospective import boundary; it is not rewritten or bypassed. Both original locked retrieval and one-use verification safeguards remain unchanged. Real site settings/URLs/identifiers remain only in ignored local configuration; no employer-specific values are embedded in new public code/docs/fixtures.

A separately labeled **synthetic HTML preview** loads the existing purpose-built fixtures locally. It has no requested/final remote URL and is never reported as a successful web import. Users choose independent sections and, where required, one resultable component. Mapping sections and unsupported text stay quarantined and visible separately. Page-wide applicability and explicit scope need review. A code from another component cannot be attached by guess. Optional insert/manual/additional sources remain available when real import is unavailable.

Website terms/automated-access/robots/copyright/request-identification review and an actual one-page feasibility attempt remain separate future approvals. No site-specific HTML structure was guessed. No real website compatibility is claimed.

## New mapping and existing mapping review

Both objectives appear at the same level in Input. Existing review accepts a manually supplied current code or an explicitly selected component-specific published mapping. A manually entered code is the subject when both are present; the published mapping remains separately preserved. Codes and answer-like published labels are quarantined from independent extraction; neither current nor alternative official definitions populate laboratory characteristics.

Compare shows three columns: **current code and official local definition | independently reviewed characteristics | alternative candidates**. A detailed six-axis comparison shows specific agreements, conflicts and unknowns. Official records retain name, status, release, axes, ORDER_OBS and external copyright notices. Findings distinguish supported agreement, confirmed semantic conflict, insufficient evidence/unresolved compatibility, non-ACTIVE status and unresolved local membership. ORDER_OBS is contextual, never a sole exclusion.

A questioned mapping is not presumed incorrect. Supported agreement can lead to **Retain current mapping**, requiring the unchanged ACTIVE eligibility, deliberate code selection, rationale and acceptance confirmation. No automatic replacement or production assignment occurs. Switching between current-code and alternative-candidate decision subjects withdraws the previous subject's acceptance; it does not leave two contradictory current decisions for one workflow/track or resurrect an old acceptance. Non-ACTIVE terms and official direct MapTo targets remain independent investigations, never automatic substitutions.

New-term readiness is offered only from the broader candidate-discovery context, not an exact-current-code report alone. A current-code review can retain, request clarification or investigate; lack of agreement with that single code cannot establish a new-term case. Existing readiness still blocks missing essentials, known eligible candidates, unresolved investigations, unavailable relationships/template and absent human approvals.

## Evidence review and considerations

The compact characteristic table shows initial/extracted value, current value, evidence excerpt and review state. Inferences remain labeled and inferred after checking; unknowns/conflicts remain distinct. Explicit checks are unchecked initially. Corrections require literal source support and revalidation; applying a correction clears prior fact/consideration confirmations. An unapplied correction immediately withdraws comparisons, decisions and downloads, including after stage navigation.

Consideration titles describe the actual issue, such as method identity not supplied or preserving serum/plasma scope. The entire original model explanation remains readable as untrusted text. Verified citation choices and genuine Method-absence observations are displayed in plain language. Users select an existing verified source, supply their **own full-explanation rationale**, choose a finding and explicitly attest that no other material concern remains. Defaults are unassessed/unchecked. More-information/unresolved choices cannot manufacture a resolution.

The preserved `caution_proof`, `investigate`, `comparison` and `for_downstream` services still establish every receipt and blocker. The UI does not classify arbitrary prose, promote a model severity, expand a vocabulary list or change points to clear a notice. Unlocalized/global integrity/scope/quotation failures remain blocked. Actual contradictory source assertions remain visible. Updating an already reviewed case requires a new literal authoritative quotation and explanation in Input, checked through the preserved `revise_source` guard; unresolved source contradictions reject reconciliation. Successful reconciliation retains the original response/source history and starts unknown values with fresh checks. A separate explicit Start a new mapping case action distinguishes a different test. Same-source manual recovery cannot delete old concerns. Prior source revisions and explanations remain readable in the source/audit expander.

**Measured interaction change for the normal exposed demo:** the former two consideration forms required two manually chosen source-field entries and two manually entered quote values. The new forms require **zero manually re-entered source fields or quotations**; they offer two verified citation/absence selections. Two full-text rationales, two explicit attestations and two save actions remain. Fact checks remain deliberate. No elapsed-time, productivity or clinical accuracy improvement was measured. The editor count visible at once changes from seven repeated editors to one selected editor plus a seven-row summary.

## Candidate presentation and decisions

The preserved retrieval/scoring services still determine pools, points, ordering, conflicts and shortlist eligibility. Supported discovery candidates are shown first, with clear categories for consideration-pending, eligible or clarification-needed. Confirmed conflicts, other statuses and full lexical records are expandable. No verified facts means lexical-only messaging without a misleading positive semantic ranking. Scores remain experimental weighted points, coverage counts compared axes (including conflicts), and neither is clinical confidence. A one-candidate shortlist is not padded.

Decision controls use the existing `DecisionHistory`, `DecisionInput`, `context_for` and recomputed eligibility. Candidate Review V2 remains an optional explicit grounded Mock explanation behind the same eligible-context/provider gates, not final authority. Human decisions in the compact workspace use verified deterministic evidence; advisory output does not silently become an acceptance or override a conflict. Technical contract/provider selectors remain in the optional explanation expander, not the main task.

Direct MapTo and protected draft preparation reuse the existing UI/services inside an optional follow-up expander. Original template inspection, relationship evidence, readiness, independent OOXML verification and stale-download checks are unchanged. No automatic submission or assignment. Native Microsoft Excel remains NOT TESTED and overall workbook compatibility PARTIAL, as previously accepted; no additional owner spreadsheet testing is requested.

## Binding and stale-state guarantees

The frozen Bundle binds selected-source receipts, source types, literal field sources, component, mapping track, objective and current mapping subject to the actual AssayInput. Its binding is included in the preserved review binding and subsequent confirmation/consideration tokens, comparison signatures and human decision evidence. Review checks source lineage again before comparison/downstream actions. Detached original source bundles are retained in **session-only** receipt history so stale decisions remain traceable to their earlier source, without automatically saving raw content to disk.

Material edits withdraw preparation/extraction and prior decisions; source checks reset. Fact/consideration edits withdraw comparison and downstream availability immediately. Search, release, database identity and scoring-configuration changes invalidate comparisons. Source-profile changes reset confirmation controls rather than silently checking new values. Both tracks remain independent. Stage navigation alone re-observes only recomputed current contexts; it does not stale valid acceptance merely because a panel is hidden. Changing the decision subject does stale it. Returning to old source values does not restore old acceptance.

The application explicitly brackets each rerun with the existing decision/readiness/draft synchronization, including navigation reruns. Session memory is not durable authenticated clinical auditing. Downloaded copies cannot be revoked outside the app. No identity/expertise authentication or production deployment is claimed.

## Actual automated verification

**Final full suite:1,172 passed in143.13s**, retaining the1,137-test starting baseline plus35 new checks (13 shared-service and22 actual AppTest cases). The final run includes the cross-block quotation guard, final retrieval metadata and authoritative source-reconciliation integration. No test/live outcome is claimed from an unexecuted check.

The new service tests and **22 actual Streamlit AppTest cases** cover both objectives, four-stage prerequisites/state retention, manual directory/insert/extra and combined/structured-only sources, Both tracks, synthetic component selection, published-code isolation, source lineage/binding, authoritative reconciliation/new-case separation, literal field edits, no fabricated confirmations, verified consideration citation reuse, pending consideration edits, explicit Mock failure/manual recovery, unknown/conflicting evidence, semantic-first presentation, current-code retention/conflict/insufficiency/non-ACTIVE investigation, decision-subject changes, Mock Candidate Review V2, actual synthetic MapTo/readiness→verified DRAFT→download and stale withdrawal. All test human actions are labeled AUTOMATED TEST, not owner or clinical approval. Writable terminology/templates are isolated synthetic fixtures.

The unchanged normal Zinc demo still retrieves official ACTIVE5763-8 at92/100 and5/6 compared axes. It remains visible for discovery while considerations are unresolved; approval stays blocked. After explicit automated-test consideration investigations, it is eligible for human review. Missing System/applicability stays insufficient; contradictory Property remains withheld. The existing-code Property-conflict smoke case uses the independently verified local14749-6 definition (SCnc), against explicit MCnc evidence, preserving `PROP.MCNC_SCNC`. These are development/workflow checks, not independent final evaluation or new model results.

Historical19retrieval+11scoring+12Mockextraction+6CandidateReview smoke cases, nine preserved Candidate Review V2 replay executions, setup19PASS/source hashes, SQLite integrity/foreign keys and dependency compatibility are checked separately. See [verification record](phase6b2_verification.json) and [versioned application binding](phase6b2_application_binding.json) for exact final results/preservation accounting.

## Preservation, limitations and remaining requirements

No old application, source preparation/transport/parser, prompt, scoring/retrieval/eligibility, Candidate Review, human decision, MapTo, readiness or workbook policy was modified. Frozen references/results and prior execution bindings remain preserved. Ledger remains29attempts/23success/6failed/0pending, known estimated$0.14668875 plus historical unknown$0.024hold, remaining approved$5budget$4.82931125. Both AI Live gates remain false; Mock remains default. Local directory settings remain disabled, with no real grant or claims. No DNS/HTTP/API/spending/install/remaining-cohort/ConditionE/commit/push action.

Unimplemented/unverified requirements are real directory retrieval, policy permission, real page/parser compatibility, arbitrary-input Live AI, future guarded live final-UI routing, real browser visual/accessibility inspection, authenticated/durable audit and clinical validation. They are disclosed rather than simulated. Input/source adapters are a new versioned application condition; historical live/evaluation results do not establish their model performance. No frozen-condition amendment or evaluation execution was performed.

The optional legacy MapTo/readiness and explanation panels remain verbose when expanded; they retain their detailed safeguard controls rather than an unauthorized rewrite. Field-by-field manual review may require more work for arbitrary evidence without AI. Source relevance/answer-label isolation and clinical truth still require qualified human judgment. Conflicting input is reconciled through changed authoritative evidence, a literal quotation and update rationale, not by a one-click waiver. These extra fields appear only when updating a previously reviewed case; they preserve a genuine safety requirement. The current schema still uses existing fields, with external receipt metadata; no new model prompt/schema or model experiment was introduced.

Implementation choices made without detailed owner layout guidance: new `app_workspace.py` preserves historical apps; horizontal one-stage radio navigation rather than rendering all tabs; one shared field editor; separate receipt-bound source adapter over existing contracts; explicit citation selection instead of retyping; deterministic human decisions with optional advisory explanations; one current decision subject per workflow/track; current-code-only reports cannot start new-term readiness; source receipts remain session-only. These are bounded UI/input-binding choices, not new clinical mapping rules.

## Minimal essential owner usability check

No repeated technical regression or spreadsheet testing is required. Launch the command above and judge one short flow:

1. In Input, confirm both objectives are easy to find. Load the normal guided demo, inspect the source controls, record your own source/scope review and continue.
2. Analyze the demo, inspect the compact characteristic table/evidence and a consideration. Judge whether it is clear what you must check, why approval may be blocked, and how existing citations are reused. Leave any concern unresolved if you cannot support a conclusion.
3. Compare supported facts and judge whether the relevant candidate and next action are easy to locate. Optionally switch to Existing Mapping Review with the known synthetic current code to inspect the side-by-side view.

Report only your actual usability judgment/actions. You need not approve a code, clear a concern or generate another workbook for this review. Automated tests already exercise technical branches; they do not substitute for your subjective clarity judgment. Stop after owner review; real website policy/feasibility and Live AI still require separate authorization.
