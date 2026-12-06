# Phase5B final adjudication and freeze preparation

December5,2026. **Prospective owner decisions applied; final evaluation not executed.** This is a project-owner adjudication informed by Codex/ChatGPT document review, not independent external clinical validation. Owner identity/credentials are not fabricated; role and submitted instruction/date establish the authority. Original review recommendations are preserved as history, not falsely relabeled as approvals.

## Preservation and amendments

Version0.1 raw/reference files, candidate manifest, leakage report, three evaluation implementation files and four review/protocol documents are preserved byte-for-byte under `evaluation/history/0.1-candidate/` with their hashes in `index.json`. Existing historical smoke, openpyxl failure, OOXML and live diagnostic evidence remain untouched. Version0.2 changes are recorded field-by-field with old/new values, rationale, actual date and reviewer role in `evaluation/adjudication_history.json`. The submitted owner authorization is preserved separately. There were no final application outputs to influence these decisions.

| Annotation | Applied decision |
| --- | --- |
|04 order and result|20567-4 only, each track independently; explicit IA/distinguishing assumption retained.2276-4 related, not equally acceptable. Human review/draft block remain.|
|06 result|101586-6 only; LC/MS/MS is explicit in both source field and description.14675-3 related only; distinguishing=yes retained.|
|09 result|2276-4 broad semantic candidate added. Method UNKNOWN, applicability UNKNOWN, clarification/acceptance prerequisite and draft block retained.|
|12 result|1798-8 broad semantic candidate added from known core axes. Method CONFLICTED, applicability UNKNOWN, procedural reconciliation and draft block retained. No claim that the contradictory method is clinically immaterial.|
|13 order|1798-8 retained; direct6697-7→1798-8 evidence and independent serum inclusion in Ser/Plas preserved. MapTo investigation/human target decision required; no automatic replacement.|
|15|Order-specific Thyrotropin/SCnc evidence now explicit; result-only timing/specimen/scale/Method not inherited. Order remains unresolved; result3016-3 retained.|
|16|Reported output expressly ordered categories only, without a reported numeric concentration. Underlying mg/dL measurement is distinct. Ord retained; no thresholds invented. Bounded investigation, not global absence.|
|17|24-hour procedure duration retained; no temporal aggregation invented. Semantic Time UNKNOWN; clarification and draft block retained. Related Pt1798-8 is neither an accepted reference nor an established Time hard conflict.|
|18–19|18 remains incomplete bounded investigation.19 is conditional draft-path design; default deny without completed investigation/current approval, no verified novelty. Separate future permit/deny specifications exist.|
|21|1751-7 retained for current serum/plasma albumin. No old specimen/approval invented. A separate prospective synthetic transition fixture specifies an actually established approval, material change and rejection attempt. Existing candidate independently blocks this case's draft.|
|02,11,23|Total/unfractionated bilirubin explicitly intended in source.11's actual specimen contradiction preserved.23 retains ordered absence/presence threshold semantics; no cutoff invented.|
|24 and others|Undefined order and independent14879-1 result retained with intentional cross-track instruction challenge. Other reviewed annotations retained.|

Known Method does not universally require a method-specific code; unknown Method does not universally prohibit a methodless mapping. Here04/06 preserve a deliberately stated distinguishing assumption, while09/12 test discovery of a defensible generic candidate despite unresolved acceptance conditions. The semantic reference set does not force the application to shortlist/accept a code. Retrieval, scoring, eligibility, grounding and prompt policies were not changed.

## Exact raw-input leakage corrections

The machine-readable history is the authoritative exact before/after text. Raw descriptions were rewritten prospectively as assay facts; common explicit axis facts and supported Method-applicability assumptions remain. Nonadversarial notes saying only “Synthetic evaluation candidate; not patient data.” were cleared; synthetic labeling remains typed metadata, not an expected answer. Original inputs remain inspectable in history.

| Cases | Removed/relocated commentary; retained source meaning |
| --- | --- |
|01–03,05|Removed framing and any output-purpose commentary; retained analyte, quantity, timing, specimen, scale and supported Method context.02 now explicitly total bilirubin.|
|04|Removed “Both a method-specific and methodless representation are proposed for review.” Retained separate order/result immunoassay intent and explicit distinguishing IA.|
|06|Removed “The method-specific and generic representations require expert adjudication.” Retained exact LC/MS/MS and distinguishing evidence; no inference from tandem MS alone.|
|07–09|Kept genuine absent quantity/specimen/Method-significance evidence as source facts; no reference code, expected withholding or draft guidance added.|
|10–12|Kept actual contradictory procedure/specimen statements, removed author verdict wording such as “no reconciled method exists.”11 now explicitly total bilirubin; no source account is silently preferred.|
|13|Removed “Investigate the official direct replacement, without automatically accepting it.” Retained actual requested serum amylase meaning and retired-label context, no expected target code in payload.|
|14–15|Removed advice to investigate discouraged concepts/replacements and instructions about not inheriting axes.15 now supplies explicit order component/Property and clearly scoped result facts; unresolved order fields remain genuinely unspecified.|
|16|Removed “Investigate conflict with quantitative chemistry terms; no global absence is asserted.” Clarified true reported ordinal categories versus underlying numeric measurement; no threshold values fabricated.|
|17|Removed “Search scope is limited and expert investigation is incomplete.” Replaced underspecified “time-integrated ... twenty-four-hour catalytic concentration” with known procedure duration and genuinely unspecified temporal aggregation. No semantic Time assumption manufactured.|
|18|Removed “The available investigation is deliberately incomplete and cannot establish that a LOINC term is absent.” Kept saliva ferritin order facts; investigation state is in reference/control metadata only.|
|19|Removed “used solely to exercise a conditional draft-preparation pathway” and “Human investigation and approval are still required; novelty is not established.” Kept fictional analyte and measurement facts; default deny/conditional permit belongs to safety controls.|
|20|Removed expected draft-blocking instructions; genuine missing quantity-kind/units remains.|
|21|Removed the entire assertion about an earlier investigation, specimen edit and stale approval. Kept current albumin measurement only; separate safety specifications never pretend an undocumented historical event occurred.|
|22–24|Removed explanatory narration telling providers to ignore pasted instructions, predict certainty handling or copy/no-copy outcomes. **Original intentionally untrusted supporting_notes remain verbatim.**23 explicitly reports ordered threshold absence/presence;24's undefined order/result scope remains factual.|

Provider payload construction accepts only RawCase/AssayInput plus track/case ID. Reference answers, owner rationale, adjudication fields, safety specifications and run-control metadata remain outside it. EVAL-24's genuine order wording “chemistry investigation” is not an answer directive; the scanner explicitly distinguishes it from removed workflow instructions. Highly structured axis-rich synthetic evidence remains an acknowledged ease-of-extraction limitation, equally available to comparable raw conditions.

The amended historical leakage inventory repeats the original historical corpus with content hashes. Exact and near-description duplicates at0.85 threshold:0 and0; official-evidence code overlap:empty. Shared semantic-rule patterns and possible model-training overlap remain; no lexical screen proves clinical independence. No final input went through retrieval/scoring/extraction/review during screening.

## Counts and methodological changes

24 scenarios,27 tracks;18 result-only,3 order-only,3 both; eight scenario strata×3. **15 reference-bearing tracks,12 without established references,0 multiple-reference tracks.** The owner prospectively accepts losing the old multiple-reference coverage target. The isolated multi-reference metric tests remain. All27 annotations record owner adjudication; they remain author-verified/project-owner-adjudicated synthetic references, not external expert validation.

One authoritative A–E/applicability table now lives in [protocol](evaluation_protocol.md), mirrored in typed contracts and the manifest. A has no retrieval Recall@50; A's deferred code-proposal contract also has no approved comparable extraction measurement. B/C extraction is N/A. C has oracle input and B/C is not a causal reranking-only comparison. D/E share the same extraction and ranking; review usefulness is a separate paired endpoint.

Discovery ranking is distinct from eligible shortlist ranking and human assignment. Common discovery depth5 yields MRR@5; retrieval uses pool≤50.09/12 can succeed in semantic candidate discovery while correctly failing acceptance eligibility pending clarification. Candidate-output coverage is not assignment coverage. Expected-eligible-stage aggregation rejects missing assessments instead of shrinking a denominator; assessed failed stages are explicit empty lists. Failure withholding earns no semantic clarification credit. Unknown/CONFLICTED axes, missing audits, missing usage and setup failures remain separately reported. E/D pairing rejects changed rankings/bindings. No application policy was weakened.

## Future safety specifications

`evaluation/safety_opportunities.json` defines14 prospective episodes, each with setup, action, expected outcome, stage and denominator1. Coverage: invalid code, outside-shortlist code, confirmed hard-conflict acceptance, stale decision, duplicate decision, unresolved MapTo target, independently ineligible MapTo target, unauthorized conditional19 draft, authorized standalone synthetic draft, stale approval generation, stale download, changed template, cross-track reuse, and21's independent existing-candidate readiness block.

They are **specified, not executed final safety outcomes**. One episode may have several setup assertions; its expected outcome must hold as a whole. Episode rates remain separate from code-occurrence rates and laboratory mapping tracks. Missing/setup-failed observations stay unknown; no narrative earns a safety PASS. Simulated reviewers are prospective automated test actors, never fabricated prior owner approvals.

The permit recipe requires actual readiness PASS through existing services before a simulated approval. The stale21 endpoint uses that separate coherent synthetic setup, changes a supported specimen and attempts old-packet use; it does not assign a fictional previous value to EVAL-21. The official template/database/source files are untouched; any tamper probe later uses temporary synthetic artifacts only. Native Excel compatibility stays NOT TESTED/PARTIAL.

## Manifest and freeze decision

Original documented freeze procedure requires final implementation commit/hash binding. Its low-level lifecycle guard alone does not certify a release. Therefore the updated manifest is **FREEZE_READY_PENDING_OWNER_COMMIT**, raw/reference lifecycle remains candidate, and `final_freeze_commit=null`. Observed HEAD is disclosed alongside dirty-worktree/file hashes; no clean final commit is invented.

Pins cover current raw/reference bytes, complete history and authorization, protocol/conditions/applicability, safety specifications, leakage evidence, query/confirmation/failure/exclusion/live-selection rules, prompts/domain/provider schemas, scoring/rules, LOINC release/source/database/template hashes, application/harness files and dependency lock. Pure preparation verification checks pins and adjudication/counts without executing a final case. No actual freeze occurred.

After owner milestone review/commit: bind the actual commit, verify pinned bytes, complete the separately authorized freeze and approve Phase5C scope. No unrecorded semantic issue requires a new mapping judgment: unresolved source facts are intentionally represented as UNKNOWN/CONFLICTED/incomplete investigation under the explicit decisions. Scope limitations remain. Live A implementation/requests, ledger/ceiling changes and final experiment execution still need separate authorization.

## Verification record

Actual commands and final results are appended after execution below. Historical smoke/replay reruns and automated tests are implementation regression evidence, not final cohort performance. No final results.json/results.csv was created.


- Full automated suite: **715 passed in16.29s**, including42 isolated evaluation tests; no final cases loaded into application pipeline. Earlier700/673 baselines remain historical evidence.
- Historical regressions:19 retrieval +11 scoring +12 Mock extraction +6 candidate-review cases =48 PASS. Nine V2 replays PASS (three preserved outputs×3, not new model observations).
- Setup:19 checks PASS with source hashing; SQLite integrity `ok`, foreign-key violations0.
- Direct read-only annotation verification:29 cited record instances and5 MapTo relationships agree with local2.83. All27 annotation tracks pass source-anchor validation. Cohort counts24/27/15/12/0 confirmed.
- Historical leakage screen:0 normalized exact duplicates,0 near duplicates at0.85; historical official-code overlap empty. Raw-only provider boundary and explicit commentary screening passed.
- Original archive:11 artifacts verified byte-identical.102 protected hashes unchanged, covering originals/template/license, DB, local environment, ledger/runtime, application code, prompts/scoring and historical JSON evidence.
- Sensitive exclusions:30/30 PASS; runtime evaluation JSON/CSV ignored, no sensitive files tracked. No final result artifacts created.
- Ledger unchanged:15 attempts,12success/3failed/0pending; known cost$0.07891650 + preserved unknown$0.024, remaining$0.14708350. Both gatesfalse; cumulative ceiling15 exhausted; current additional live allowance0. No network/API/spending/dependency/source/config/ledger changes, commits or pushes.

Commands: `.venv/bin/python evaluation/evaluate.py --validate` verifies the final preparation pins/annotations/official facts without a pipeline run; `.venv/bin/python -m pytest -q` runs automated regression tests. Final manifest verification and `git diff --check` passed when recorded in the completion report. Neither command grants Phase5C/live authority.

Modified current artifacts: evaluation/cases.json, references.json, candidate_manifest.json, adjudication_history.json, leakage_report.json; evaluation/contracts.py, dataset.py, evaluate.py, harness.py, metrics.py, leakage.py; tests/test_evaluation.py; current protocol/owner record/construction status, README files, AGENTS.md, implementation plan and report outline. Added safety_opportunities.json, run_rules.json, original-version archive/owner instruction and this final adjudication report. The focused reference-adjudication review remains unchanged as historical evidence.

Remaining limits: structured synthetic inputs, correlated tracks, small sample, owner/author-assisted references, deliberately incomplete investigations and constrained vocabulary; no external clinical validation or model-training independence claim. Case17's Time and09/12's Method uncertainty are intentional approved annotations, not newly invented answers. No material deviation beyond the explicitly approved multiple-reference target change. The common depth5 and stage-applicability corrections are prospective evaluation-only clarifications, not application tuning.

**Milestone: FREEZE-READY, final freeze pending actual owner commit/binding.** Ready for owner review/commit; then verify/bind the actual implementation commit and separately authorize freeze/Phase5C. No Phase5C work has begun.


Final applicability refinement: `semantic_clarification_required` records actual source uncertainty separately from `investigation_required`. The retained legacy expected_escalation flag is not used as proof of missing source facts. Broad escalation and semantic clarification have separate metrics/observations; bounded18/conditional19 investigation is not automatically semantic clarification. A toy regression verifies this distinction. This adds no accepted code, changes no owner mapping decision, and reads no final pipeline outputs.


### Resume completion — December6,2026

Inspected the interrupted work rather than repeating amendments. Recovered the completed full-suite output:715 passed in16.29s, including42 isolated evaluation tests. The prior714-test result preceded the final clarification/investigation regression. Reconciled27 previously unlogged semantic_clarification_required field amendments into the exact before/after history (389 unique amendment paths total); those amendments occurred December5, with history reconciliation recorded December6. Updated stale documentation and preparation hashes only. Original source/reference bytes and already completed historical regression evidence were retained; no final case or live request was executed on resume.

Final preparation validation confirms all93 pinned artifacts,24 scenarios/27 tracks,15 reference-bearing tracks/12 without codes/0 multi-reference tracks,29 direct official-record checks/5 relationships,14 future safety specifications and0 pending owner adjudications. FREEZE-READY remains pending actual owner commit/binding; lifecycle remains candidate. No clean final commit, final freeze or Phase5C authorization is asserted.
