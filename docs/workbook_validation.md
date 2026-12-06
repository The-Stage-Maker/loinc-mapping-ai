# Phase 4 workbook validation and milestone record


**Current owner decision (December 5, 2026):** Phase 4 capstone milestone CONDITIONALLY ACCEPTED by owner. Programmatic verification PASS; Apple Numbers opening/visible field review PASS; native Microsoft Excel NOT TESTED; overall compatibility PARTIAL. No additional manual spreadsheet testing is required for this milestone. The dated sections below retain historical results; see the final owner-review section for the accepted scope.

December 5, 2026. Starting commit f6f1458 (owner-reported Phase3B approved/committed/pushed); working tree initially clean. This increment stopped at the owner's explicit template-preservation gate. No application generator or export UI was implemented, no demonstration draft was created, and Phase4 is **not ready for acceptance**.

## Actual inspection performed

- Read the configured original template using installed openpyxl3.1.5 and ZIP/XML inspection.
- Recorded sheets/order/visibility, headers and guidance, prospective data-entry row, formulas, validations, conditional formatting, merged cells, named ranges, protections, styles/dimensions, comment/VML, printer-settings and external/executable content inventory.
- Performed one disposable, unmodified-template load/save round trip in a task-specific temporary directory. It produced no library warnings.
- Compared actual ZIP member lists, changed parts and original/round-tripped relationships. Both referenced printerSettings binary parts and their relationships were lost. Comment/VML parts were rewritten. Printer settings are referenced by original Submission/Example Submission pageSetup elements. This fails the required fidelity gate.
- Rechecked original SHA-256 unchanged. The temporary compatibility probe was not promoted to a verified DRAFT or offered for download. No example values, submitter details or clinical facts were fabricated.
- Inspected applicable supplied license preservation/attribution provisions; existing attribution, local-only source handling and copyright notices remain unchanged. No redistribution or new licensing permission is claimed.

Evidence: [full inventory and package comparison](workbook_template_inspection.json). Interpretation and proposed next feasibility increment: [workbook design/blocker](workbook_design.md).

## Automated checks

- Full unchanged application suite: **578 passed in14.34 seconds**. Existing human-decision, MapTo and readiness tests remain included.
- All48 historical cases reproduced:12 extraction,19 retrieval,11 scoring,six candidate-review Mock cases. Runtime/timestamp differences excluded.
- Nine V2 context/schema/fingerprint/sizing/Mock replays reproduced; prior annotations preserved.
- Setup with full source hashes:19 PASS, exit0. All30 sensitive paths remain excluded; `.env` untracked.
- All33 protected hashes unchanged, including original source files/template, terminology database, ledger, `.env`, prompts and all historical documentation JSON. Terminology/ledger SQLite integrity_check and foreign_key_check passed. Nothing staged, no credential values printed or included in changed files.
- Ledger unchanged:15 attempts,12successful,3failed,0pending; remaining estimated budget$0.14708350. Both live gates remain false; configuration unchanged.

Existing test coverage is not evidence that an unimplemented workbook generator passes. No new Phase4 generator/UI tests were added after the stop gate.

The existing full suite includes human decision, MapTo, readiness, stale approval, malformed/fabricated context and sensitive-file protections. Historical smoke scripts use new temporary outputs and do not overwrite prior evidence. No live runner or API request is needed for these checks.

## Unperformed and withheld

Protected generation, packet-to-workbook enforcement, literal-cell injection handling, provenance report creation, duplicate-generation/download lifecycle, independent workbook verification and representative generated examples remain **unimplemented/unverified**. No populated cells or outstanding-fields demonstration workbook exists. No manual Excel/browser visual-fidelity verification was performed. It would be incorrect to claim submission readiness, complete visual preservation or Phase4 completion.

The only workbook written was the explicitly requested disposable compatibility probe; no official source/template/terminology DB, API ledger, credentials or configuration was modified. No package installation, external call, spending, request-limit change, automatic mapping/submission, commit/push or Phase5 work occurred.

## Documentation-only changes after the gate

Created docs/workbook_template_inspection.json, docs/workbook_design.md and docs/workbook_validation.md. Updated README.md, AGENTS.md, docs/architecture.md and docs/implementation_plan.md to mark Phase4 blocked. Application code, prompts, dependencies and readiness/scoring rules are unchanged.

Next action is owner review of the documented preservation blocker and a separately scoped compatibility-only OOXML feasibility proposal. Do not silently switch writing methods, accept feature loss or begin Phase5.

## Phase4A compatibility-only verification — December5,2026

The preceding Phase4 load/save failure and all original evidence are preserved. The working tree already contained that inspection/documentation work; it was not overwritten or reverted. Owner now authorized isolated standard-library ZIP/XML assessment, not a final generator or download UI.

Actual programmatic result: **PASS**. Overall compatibility gate: **PARTIAL**, owing to unverified native Excel rendering/repair/comment/print behavior and no formal schema validation. No important package part was lost by the assessed method.

Evidence and exact values: [new assessment JSON](ooxml_compatibility_assessment.json), [template/package inspection](workbook_template_inspection.md). Workbook relationships resolved Submission to xl/worksheets/sheet2.xml; original source hash remains7e13ef990d6dd821dd657625d20fd2f6e43ce76a16dd935f6eadfcf894a63d98. Base probe inserts only F2/J2/K2/N2, a new row2 and dimension A1:AB1→A1:AB2. All20 entry names retained; all19 non-target uncompressed payloads identical, including printer binaries, relationships, comments/VML, shared strings/styles, workbook/named ranges and other worksheets. Target structural and outside-edit byte comparison passes. All ZIP/XML checks and independent openpyxl3.1.5 read-back pass without saving the candidate.

The script runs12 literal cases and seven safe rejections against the actual official template, plus the base probe (13 successful disposable packages). Actual generated values are clearly synthetic and not supported clinical field content. All probe files are temporary/deleted; no approved DRAFT is retained or downloadable. Escaped literal tokens are preserved by explicit encoding and logical decoding; openpyxl's raw inline-token limitation is documented, not hidden by modifying expected output. Native Excel behavior remains unverified; no suitable installed validator was found in checked locations and no native app/service was invoked.

Targeted tests: **57 passed in0.65 seconds** using isolated synthetic input packages. They cover ordinary/Unicode/whitespace/multiline/XML/escape-like text, formula-like leading characters, invalid controls/lengths, hash/allowlist binding, no existing-value/formula overwrite, styled blank cells and blank-row expansion, row/cell ordering, relationship/part/ID/prefix discovery, ignorable metadata/extension/PI/comment preservation, duplicate/unsafe/symlink/signed/encrypted/macro/external/dangling/DTD/protected structures, out-of-grid coordinates and independent verifier rejection of unauthorized non-target/namespace/comment/dimension/formula changes. Synthetic fixture authoring may use openpyxl to create an INPUT; no candidate output is saved by openpyxl.

Initial probe tests exposed valid OPC root-relative relationship URIs in synthetic fixtures and a literal-token decoder overlap bug. Root-relative internal paths are now normalized and inventory-checked; external/unsafe paths remain rejected. Escape-like underscore/token pairs are decoded atomically. A renamed synthetic sheet also needed its own relationship part renamed for the fixture to remain valid; the orphan-part guard was retained. Warnings from deprecated fixture construction/element truth testing were removed. Full tests pass after corrections; no original failure was concealed.

Final verification:

- **635 passed in14.53 seconds**, including578 prior tests and57 new targeted compatibility tests, without warnings in the final targeted run.
- All48 historical regression cases andnine V2 replays reproduced; historical JSON unchanged.
- Setup19 PASS with full source hashes;30 sensitive exclusions passed. SQLite integrity/FK checks passed for terminology and API usage databases.
- All34 protected hashes unchanged, including five source artifacts/template, terminology database, ledger, `.env`, prompts and historical JSON/failure evidence. Secret values were neither displayed nor found in changed deliverables; nothing staged.
- Ledger15 attempts/12success/3failed/0pending unchanged, estimated remaining$0.14708350. Both gates false, limits/configuration untouched, Mock default.
- Dependency consistency, compilation and Git whitespace checks passed. No packages installed.

Existing human-decision/MapTo/readiness guards are not modified. No generator, approved DRAFT, UI action, approval bypass, provenance export, patient data, API call, spending, configuration/ledger change, package installation, commit/push, Phase4B or Phase5 implementation occurred.

Created this increment: scripts/ooxml_compatibility.py, scripts/workbook_compatibility_probe.py, tests/test_ooxml_compatibility.py, docs/ooxml_compatibility_assessment.json and docs/workbook_template_inspection.md. Updated this design/validation history and current README/AGENTS/architecture/implementation-plan status. Original workbook_template_inspection.json is deliberately unchanged to preserve the openpyxl failure evidence.

Reproduce with a NEW JSON output path (temporary workbook probes clean up automatically):

```sh
.venv/bin/python scripts/workbook_compatibility_probe.py --report /tmp/loinc-ooxml-assessment.json
.venv/bin/python -m pytest -q tests/test_ooxml_compatibility.py
```

Recommendation: owner review of Phase4A evidence, then separately authorize the bounded Phase4B plan in workbook_design.md. No automatic continuation or claim of native Excel compatibility.

## Phase4B — actual guarded generation and download verification (December5,2026)

Owner accepted Phase4A programmatic evidence as sufficient to implement; overall compatibility stays PARTIAL pending native Excel review. Promoted the tested core to src/ooxml.py with the original four-field probe defaults retained. src/submission.py adds pinned-template mapping, fresh guarded-packet comparison, independent verification and session-bound materials. src/submission_ui.py integrates deliberate generation and verified workbook/companion downloads. Only the authorized synthetic demonstration is saved to an ignored runtime directory; normal app generation stays in memory.

Actual template-specific mapping and nine populated demonstration values/31 outstanding locations: [implemented design and demonstration](workbook_generation.md). All11 supported/status header positions were checked against the actual source; values remain plain confirmed/raw text. The fixed AB2 safety notice is explicitly deterministic and not clinical prose. Six semantic columns preserve corresponding confirmed meanings; no manufacturer/indication/identity or U analyte-description inference was introduced. Method/Answers remain blank in the demonstration; isolated service tests additionally verify populated Method and Answers.

Actual demo verification:20 ZIP entries retained,19 non-target payloads byte-identical; nine row2 cells plus minimal row/dimension changes; structural/outside-edit comparisons, logical literal values, independent reopening and unchanged original-template hash all PASS. The retained bytes were subsequently checked again through the current authorization/readback service using the originally recorded simulated decisions, without regeneration or new approvals. No native Excel app was invoked. Exactly one official-template demonstration workbook exists and remains retained, along with its companion and manifest, all ignored/untracked.

New targeted tests:38 PASS in2.60s (36 service checks/two Streamlit action tests). Coverage includes complete allowlisted mapping, fresh/current approvals, modified/fabricated packet fields/track/IDs/context, existing eligible candidate and incomplete investigation/MapTo blocking, missing essentials, changed template/policy, full package preservation, unsupported values, formula-like text/ST_Xstring/Unicode/whitespace, provenance/intentional unknowns/outstanding fields, explicit Method/Answers, no identity invention, duplicate write prevention, stale-download withdrawal, order/result independence, verification failure withholding, tampered bytes, bounded diagnostics, safe filenames/runtime-symlink rejection, revocation during verification and no AI/network call. Original57 compatibility tests remain included and green. UI tests verify no automatic generation, two downloads only after verification, unchanged filename on duplicate actions/reruns and withdrawal after approval revocation.

Initial targeted failures exposed an existing readiness-history lifecycle bug: synchronize iterated stale historical records and could invalidate a newer current approval. It now checks only current records; a dedicated revision test proves stale history is retained while legitimate new approval remains usable. A temporary synthetic output-symlink test also showed that merely checking project containment allowed writing outside the ignored runtime subtree; disk output now requires canonical non-symlink runtime/demonstrations paths. No official artifact was changed and no eligibility/readiness condition was loosened.

Final verification:

- **673 tests passed in16.45 seconds**, including635 baseline tests and38 new generator/UI checks; all57 original compatibility tests remain green.
- All48 historical cases andnine V2 replays reproduced;19 setup checks with full hashes passed.
- All30 existing sensitive paths plus the retained workbook/companion/manifest are ignored/untracked. Exactly ONE official-template demonstration workbook retained.
- All38 protected hashes unchanged, including five original source artifacts/template, terminology database, API ledger, `.env`, prompts, scoring code/rules/configuration and historical JSON. Both databases' integrity/FK checks passed.
- Ledger15attempts/12success/3failed/0pending unchanged; remaining estimated$0.14708350. Both gates false, model/token/request/budget settings unchanged; Mock default.
- Credentials absent from changed files and demonstration materials; no key printed. Dependency consistency, compilation and Git whitespace checks passed; nothing staged.

Historical Phase4 openpyxl failure JSON and Phase4A evidence remain unchanged. No source/template/DB write, API request/spending/configuration/ledger change, installation, automatic code assignment/submission, commit/push or Phase5 implementation occurred. Native rendering, repair dialogs, print/comment behavior and formal schema certification remain unverified; **overall compatibility is PARTIAL**.

Files created for Phase4B: src/ooxml.py, src/submission.py, src/submission_ui.py, scripts/create_workbook_demonstration.py, tests/test_submission.py, tests/test_submission_ui.py, docs/workbook_generation.md. Updated compatibility wrapper, readiness lifecycle, decision provenance, extraction/scoring/human-review/MapTo UI adapters, app and project documentation. Earlier Phase4/4A uncommitted work is preserved; no user changes overwritten.


## Final owner review and conditional capstone acceptance — December 5, 2026

This documentation-only update records the owner's reported Apple Numbers review and supplied Submission-worksheet screenshot observations. The owner does not have native Microsoft Excel installed. No additional spreadsheet opening, screenshot inspection or automated test run was performed by the agent for this update. Observations below are owner-reported, not newly measured agent results.

| Evidence / decision | Recorded status | Scope |
| --- | --- | --- |
| Programmatic workbook verification | PASS | Existing Phase4B implementation verification; baseline673 passing automated tests |
| Apple Numbers opening and visible field review | PASS | Owner successfully opened the synthetic DRAFT and reported the visible Submission fields below |
| Native Microsoft Excel compatibility | NOT TESTED | Numbers review does not establish native Excel compatibility |
| Overall compatibility assessment | PARTIAL | Remaining native Excel limitation explicitly retained |
| Phase4 capstone milestone | CONDITIONALLY ACCEPTED | Owner accepts the compatibility limitation for the educational capstone scope |

Owner-observed results:

- The generated synthetic DRAFT opened successfully in Apple Numbers.
- Test Description and Local Units of Measure appeared in their intended fields; units displayed as mg/L.
- Analyte/Component was visibly populated, but full text was clipped by column width. Full cell contents were not visually verified.
- Property displayed MCnc; Timing Pt; System/Specimen Ser/Plas; Scale Qn.
- Method remained blank. Normal Range, Formula and Answers remained blank.
- General Comments displayed the DRAFT — NOT APPROVED FOR SUBMISSION notice.
- No visible field-placement defect was identified in the supplied screenshots, as reported by the owner.

The screenshots do not verify complete cell contents, all worksheet structures, comments, print layout, or native Microsoft Excel compatibility. They do not replace the separate programmatic OOXML checks or establish clinical validity, submission readiness or compatibility across spreadsheet applications/versions. The clipped component text is recorded as an observation, not proof of missing stored data and not authorization to change formatting.

The owner explicitly accepts the remaining native Excel limitation for this educational capstone. **No additional manual spreadsheet testing is required for this milestone.** Native Excel remains NOT TESTED, and overall compatibility remains PARTIAL; conditional milestone acceptance is not a compatibility PASS or approval to submit the DRAFT. This limitation must be disclosed in README and the final technical report.

The673-test result is the existing implementation verification baseline, not a new test run. Historical openpyxl round-trip failure evidence, Phase4A OOXML results, Phase4B automated results and all generated materials remain unchanged. No application logic, readiness policy, official artifact, workbook content, API configuration or ledger was modified.

Recommendation: Phase4 is ready for owner-authorized commit and push with this limitation disclosed, followed by separately authorized Phase5 independent evaluation. This update does not perform or authorize a commit/push and does not begin Phase5. Evaluation should use independently defined/frozen synthetic cases and references, separate from the curated workbook demonstration; no evaluation results are claimed here.
