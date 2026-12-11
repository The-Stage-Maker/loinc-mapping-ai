# Phase 8A — Evidence-based workflow usability correction

December 10, 2026. **Offline implementation complete; owner review pending.** New condition: **capstone-source-resolution-v5**, entry **app_capstone_resolution.py**, notice-resolution policy **source-grounded-resolution-v1**. Frozen final-v4, its evaluation and all historical results remain unchanged. This is a usability correction supported by development regressions, not a new independent evaluation or a measured productivity improvement over manual professional mapping.

## Finding and systemic correction

Final-v4 kept validated facts available but treated every nonempty notice explanation as an approval blocker, even for source-proven constraints. Its optional interpretation editor retained the notices, and the earlier human investigation service was not connected to the final decision. Therefore, an otherwise supported mapping could not be completed in-session. The evaluated 20/25 approval blocks and nine unnecessary broader escalations among ten non-escalation references remain historical results; this increment does not recalculate or improve those figures retrospectively.

The new version reuses the existing evidence validators, source receipts, official-code checks, retrieval, scorer, scope ranking, finite claim catalog, human decision history, MapTo and protected workbook services. The frozen orchestration/rendering modules have a separately bound version fork so they are not edited in place. A small resolution layer adds four distinctions:

- **Proven satisfied constraint:** original literal source/track validation, the existing controlled caution proof and exact suitable official comparisons must all establish the constraint. Complete notice text must be absent or be a whole, source-anchored field/value assertion supported by the existing whole-value semantic relationships. Additional clauses do not qualify merely because they contain a valid value or appear in a quotation. Such closure needs no user task and is not human approval.
- **Proven caution with additional unverified prose:** retain the entire comment and existing source quotations for the professional's actual final review. Reuse the earlier source-backed `investigate` checks when the person deliberately attests that the full comments restate the demonstrated constraints and contain no additional unresolved concern. This is **human notice disposition**, not automatic prose clearance. It is included in the existing final decision confirmation, with no second form, quotation transcription or routine essay. A person who cannot make that judgment must continue investigation rather than accept.
- **Other material concerns:** no automatic dismissal, even if the severity is informational or the scores are high. A local concern about an independently validated explicit characteristic can use a focused investigation: the current source quotation is reused, the person explains its relevance to the full concern, and deliberately records the finding. It is bound to the exact source, response, notice, track and comparison. Unknown/conflicted characteristics or whole-source uncertainty instead require corrected/additional evidence; an unrelated quotation is not accepted as a substitute.
- **Independent evidence or response integrity failure:** notice review cannot waive source/quote/scope/interpretation findings, contradictions or genuine response-wide integrity failures. Existing localized withholding and whole-response fail-closed behavior remain. Scores and eligibility are unchanged.

Automatic checks use a generic whole-field assertion grammar and existing semantic relationships, not a notice phrase allowlist, model confidence or absence of errors. Arbitrary prose is never automatically understood or declared harmless. Source quotes establish what was supplied; they are not proof of clinical truth.

## Practical workflow and safeguards

Normal supported cases use information entry → recommendation/difference review → deliberate final decision. The final confirmation and Record my decision are two controls within that last step. No per-axis confirmations or routine written rationale are introduced. Existing-code retention is a successful outcome when supported, with current codes still isolated from extraction evidence. No code is assigned automatically.

Material blockers prevent acceptance and new-term disposition, but no longer prevent recording a legitimate need for information or further investigation. Exceptional decisions retain a meaningful rationale. Missing information alone does not establish new-term readiness. The substantive MapTo, investigation, template and protected download requirements remain unchanged.

Resolution records preserve the complete original notice, source/comparison proof and actual human-action origin separately from machine validation. A final decision receipt carries the resolution audit. Source/interpretation/notice/comparison changes reject stale resolutions and withdraw decisions/downloads. Order and Result scopes remain independent; no shared-code shortcut is introduced. Candidate Review remains advisory and cannot clear a notice or change scores/eligibility; unresolved catalog claims are retained rather than erased by the UI.

The replay banner now states only what is true: saved extraction evidence is being replayed, with no new Live extraction; current review/decision status appears separately. It no longer makes fixed claims about approval blocking or whether a later review was authorized.

## Predeclared fresh development checks and interaction burden

[Six fresh synthetic cases](phase8a_development_cases.json) were declared before testing: Potassium straightforward mapping; Urea nitrogen existing-code retention; missing specimen; contradictory Property; an already-satisfied source assertion; and unresolved specimen-processing uncertainty. Full synthetic inputs, notices and expected workflow outcomes are recorded there. Expected official codes were checked read-only before the expected-code tests: 2823-3 (Potassium/SCnc/Pt/Ser/Plas/Qn/blank Method) and 3094-0 (Urea nitrogen/MCnc/Pt/Ser/Plas/Qn/blank Method), both ACTIVE, intended use Both, local release 2.83.

The paired runs entered the same evidence and exact intercepted fixture responses through actual Streamlit AppTests in both versions. They did not invoke OpenAI. [Action-level records](phase8a_workflow_burden.json) distinguish text entry, selections, buttons and simulated test confirmations.

|Fresh case|Final-v4 observation|New version observation|
|---|---|---|
|UX8-01: supported, typed caution without extra text|Completed in 5 control actions|Completed in 5; no additional work|
|UX8-02: supported current-code retention with comment prose|Blocked after 5 actions; no legitimate completion path|Completed in 7 total actions; last two are final review confirmation and recording|
|UX8-03: missing specimen|No acceptance; decision controls unavailable|Acceptance remains unavailable; can record clarification/investigation|
|UX8-04: genuine contradiction|No acceptance; decision controls unavailable|Acceptance remains unavailable; can record clarification/investigation|
|UX8-05: already-satisfied whole source assertion|Blocked after 3 actions|Automatic proof closure; completed in 5 total actions|
|UX8-06: unresolved material concern|No acceptance; decision controls unavailable|Still no acceptance; focused additional evidence/investigation remains necessary|

New supported mapping: two text entries, Analyze, final review confirmation, Record = **5 actions**. Existing mapping adds workflow selection and current-code entry = **7 actions**. Evidence is entered once; repeated evidence entries, per-axis confirmations, separate routine notice forms and routine written rationales are **zero**. Default choices and reading effort are not counted as control actions. An incomplete old path is not described as a faster completed workflow. These observations establish removal of a dead end, not fewer minutes than manual mapping or general professional productivity gains. Actual owner clinical approval and completion time were not measured.

## Archived response regressions and safety

Clearly labeled offline development replays used the unchanged actual attempt31 response and four earlier V2.1 development outputs, never frozen final-evaluation outputs:

- Attempt31: ACTIVE 2345-7, unchanged 92 experimental points and 5/6 coverage, with an available grounded review context. Both comments still require actual full-text human judgment in the final decision; neither was silently auto-cleared. No new Live success or owner approval is claimed.
- Two earlier normal Zinc outputs: unchanged suitable 5763-8 / 92 points; two source-proven caution reviews can be included in the final decision.
- Earlier missing-information and contradictory outputs: no suitable candidate; additional evidence remains necessary. The contradiction still produces independent Property findings.

**85 distinct targeted/affected automated checks passed across focused runs.** The 63-check affected run initially had 62 passes and one missing fixture-import error in the new protected-draft test. That import was corrected; a 21-check follow-up passed the corrected test plus 20 existing notice safety regressions. Two additional binding/no-policy-change checks passed, and two affected UI checks passed after final copy changes. No full suite or independent evaluation rerun was performed. [Verification details](phase8a_verification.json).

Checks cover full source-text versus extra-prose proof, missing/contradictory/unsupported evidence, localized quote failures, unclassified/global concerns, human-action requirements, stale/forged resolution rejection, Both scope isolation, existing mapping retention, professional presentation, actual Demo load→Analyze→decision, input invalidation, full MapTo/protected TEMP workbook generation and stale download rejection. All six fresh cases retain the **exact final-v4 typed scoring/current-code reports and retrieval queries**; no scoring, retrieval, model, prompt, reference or eligibility changes occurred. Test decisions are explicitly automated synthetic confirmations, never owner or clinical approvals.

Actual Chrome opened a separate local tab at port 8510, preserving existing tabs. **Browser interaction verification could not be completed**: the CUA browser host/native-window interface was unavailable, Chrome disallowed Apple Events JavaScript, and macOS denied assistive access. Browser security settings were not changed. AppTests are not reported as browser verification; no browser mapping decision or fabricated consent occurred.

## Binding, preservation and limitations

[Application binding](phase8a_application_binding.json): **badce24c22c2498fa3aacb67931350035898c7348951e1dfcd54eb4ad8f22365**, 234 pinned files including all 223 frozen parent pins. Final-v4 runtime binding remains `acda07b479a242547f886383a7e9cc51519c616e6fd4c1c1d9ca312953315b28`.

All **530 pre-existing captured historical/runtime/evaluation/data/environment files** remain hash-identical; official source files/database and frozen references/results are preserved. Ledger is unchanged at **82 attempts / 74 successful / 8 failed / 0 pending**. Unknown holds remain **$0.072**, both Live gates remain false, and no active execution permissions were created. No APIs, external requests, spending, new dependencies, commits or pushes occurred.

Important limits: this is not general natural-language entailment or clinical validation. Automatic closure is intentionally narrow; arbitrary additional prose still needs real professional judgment. Global integrity and unknown/contradictory evidence cannot be resolved by a checkbox. Source correction may require separately approved future analysis. New-version Live execution deliberately rejects historical permissions and remains unavailable until separately bound integration/authorization; Demo supports only its exact labeled sample, with no canned substitution for arbitrary manual input. New catalog contexts were verified offline, not Live. No comprehensive panels, native Excel compatibility or real-world productivity study is added. Native Excel remains NOT TESTED / compatibility PARTIAL.

Implementation choices without further owner selection: additive version fork; generic complete-assertion proof rather than free-text interpretation; reuse existing source-backed investigation checks inside actual final review; focused exceptional rationale only; preserve unknown/global fail-closed limits; keep new Live execution unavailable. These are disclosed, not claimed as owner clinical adjudication.

## Owner review and launch

```sh
.venv/bin/streamlit run app_capstone_resolution.py --server.address 127.0.0.1 --server.port 8510 --browser.gatherUsageStats false
```

A local review instance is already running on port 8510. The minimal owner product assessment is whether the displayed recommendation, relevant differences and single final review decision are useful and less burdensome for a supported case. No repeated technical debugging, spreadsheet retest, manual fingerprints or additional paid request is requested. Stop for owner review; frozen final-v4 evaluation remains the reported evaluation baseline.
