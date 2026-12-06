# Phase 4 workbook design — blocked at compatibility gate

December 5, 2026. AI-Assisted LOINC Mapping System. Owner reports Phase3B reviewed, committed and pushed. Phase4 requested entirely offline, using installed openpyxl and the existing human-approved readiness guard.

Current Phase4 milestone status: CONDITIONALLY ACCEPTED by owner; programmatic PASS, Apple Numbers opening/visible field review PASS, native Microsoft Excel NOT TESTED, overall compatibility PARTIAL. No additional manual spreadsheet testing required for this milestone. See final owner record in workbook_validation.md. Historical Phase4/4A findings below are preserved; current implementation is described in workbook_generation.md.

**Status: generation not implemented.** The required unmodified-template round trip failed preservation of referenced printer settings. The owner explicitly instructed: “If the installed library cannot preserve important template features, stop and document the limitation rather than silently degrading the official workbook.” Work stopped at that gate. No submission/export UI, new generator, companion report generator or application test fixture was implemented. No readiness/scoring policy was changed.

## Actual source and compatibility findings

Configured source: LoincLabSubmissionTemplate.xlsx, read in place. SHA-256:

`7e13ef990d6dd821dd657625d20fd2f6e43ce76a16dd935f6eadfcf894a63d98`

Inventory and before/after package relationships: [workbook_template_inspection.json](workbook_template_inspection.json).

| Actual feature | Observed |
| --- | --- |
| Worksheet names/order/visibility | Submitter Information; Submission; Example Submission — all visible |
| Dimensions | A1:B15; A1:AB1; A1:AB7 respectively |
| Entry location | Submission has headers only; row2 is the first prospective submission row. No row was populated. |
| Submission headers/guidance |28 headers,17 header comments; example sheet retains corresponding guidance and publisher examples |
| Named ranges |12 submitter ranges; no submitter identity populated by this work |
| Formulas / validations / conditional formatting / merged cells |None observed |
| Sheet protection |No sheet-protection flag set; no protection was removed |
| Formatting |Existing cell styles, theme, row/column dimensions, page margins and print setup; full inventory retained |
| Embedded content |Two binary printer-settings parts, two legacy VML comment drawings and comment XML parts |
| Macros / images / charts / external-link parts or relationships |None observed in this specific template |

There is no machine-enforced required/optional field declaration in this workbook. Guidance comments and existing application readiness minima must remain distinct. Units guidance stresses their importance; this does not establish an exhaustive publisher mandatory-field schema. Publisher example values are not this application's case evidence and must not be copied into a new case.

Installed openpyxl3.1.5 loaded and saved a disposable temporary copy without emitting warnings. OOXML inspection nevertheless confirmed that it removed `xl/printerSettings/printerSettings1.bin` and `printerSettings2.bin`, and the corresponding printerSettings relationships. The original Submission and Example Submission pageSetup elements reference these settings using rId1. Thus these are referenced workbook features, not merely unused ZIP entries. Comment and VML parts were also rewritten/renamed. Shared strings were reserialized, which alone is not proof of a semantic failure; the referenced printer configuration loss is sufficient to block generation. No claim of complete comment-shape, print or visual fidelity is made.

The original SHA-256 remained unchanged. The disposable probe is not a verified application DRAFT, not a demonstration submission and not made available for download. No exception was accepted to template preservation.

## Verified existing packet-to-field mapping — not written

The current guarded DraftPreparationPacket supports these verified template columns (prospective row2 only):

| Column / official header | Existing supported packet value | Treatment |
| --- | --- | --- |
| F / Local Test Name | local_name | Explicit synthetic human input |
| J / Test Description | description | Supported synthetic human description; no clinical details invented |
| K / Local Units Of Measure | units | Explicit input or blank with approved non-applicability evidence |
| N / Answers | typical_answers | Supplied synthetic examples only; absent remains blank |
| V / Analyte/Component | Component | Current confirmed value and original evidence/provenance |
| W / Property | Property | Current confirmed value; not inferred solely from units |
| X / Timing | Time | Current confirmed value |
| Y / System/Specimen | System | Current confirmed value |
| Z / Scale | Scale | Current confirmed value |
| AA / Method | Method | Confirmed supported value or legitimately unknown/non-distinguishing blank |

The literal V1 header has a trailing space; raw headers must remain untouched. The mapping already exists in Phase3B and was inspected, not newly implemented or exported here.

Unsupported fields remain blank: submitter/organization/contact information, local/battery/send-out codes, panel membership, clinical indication, normal range, formulas, references, example reports, manufacturer/instrument/reagent details and unsupported comments. Their outstanding status must be reported without claiming every field is always required by the publisher. Human-confirmed AI-extracted values must remain distinguishable from manual assertions; current packet axis provenance alone does not fully express extraction origin, so a future report must derive that category from the current context's trusted source/origin and confirmation bindings rather than infer it from wording or score. Inferred and UNKNOWN values must never be relabeled explicit.

## Required generation boundary — unimplemented

A future implementation must obtain a fresh packet through `ReadinessHistory.for_draft(...,settings=...)`, compare any caller-supplied packet to that fresh authorized packet, bind current track/decision/approval/context/release/template/policy and refresh relevant MapTo evidence. A serialized packet alone cannot authorize generation. It must retain all readiness blockers and keep submission_ready=false.

Proposed smallest scope: one row, one track, in-memory bytes; separate order/result actions. Safe dated DRAFT filename without assay/organizational names. Deliberate action only, content-bound duplicate prevention, verified bytes only, and immediate withdrawal of stale downloads. No AI invocation or automatic submission. Full verification must reopen the workbook, compare authorized cells, source/package structures, metadata, formulas/validations/protections and template hashes, and reject unapproved executable/external content. All supplied text must be stored literally, with tests for formula-triggering characters and control/whitespace variants. These safeguards are requirements, not claims of completed implementation.

The latest request prioritizes template fidelity over color/comments. Prefer a separate clearly labeled DRAFT provenance/missing-information report if added styling/comments would disturb official content. Do not add nonofficial worksheets automatically. This is a documented refinement of the broad specification's optional summary sheet and color plan, not approval to omit provenance or safety labeling.

## Recommended next owner decision

Authorize a **compatibility-only feasibility increment** for a narrowly scoped OOXML package-preserving approach using installed standard-library ZIP/XML tooling, with openpyxl used for independent readback. Demonstrate that all unrelated parts, printer configuration, relationships, comment/VML content, styles, protections and examples remain preserved before resuming generation. Assess safety/maintenance tradeoffs and test isolated synthetic workbooks; do not assume this approach is already safe or implemented. No dependency installation or weakened preservation requirement is proposed.

Phase4 remains incomplete and blocks progression to Phase5. After protected export exists, proposed Phase5 is an independent, frozen synthetic evaluation with separately verified references, subgroup denominators, safety/escalation/draft integrity metrics and clear separation from curated development smoke cases. No Phase5 work was started.

## Phase4A update — package-preserving experiment (December5,2026)

The owner subsequently authorized compatibility assessment only. Historical openpyxl failure evidence above remains valid and unchanged. The new method modifies parser-identified worksheet byte spans inside a copied ZIP package; openpyxl is read-back only. Actual base probe changes F2/J2/K2/N2 plus strictly necessary row/dimension metadata, resolves the target through relationships, and preserves all19 non-target entries byte-for-byte. Details, supported/rejected operations, escape behavior and complete evidence are in [package inspection](workbook_template_inspection.md) and [assessment JSON](ooxml_compatibility_assessment.json).

Measured programmatic preservation **PASS**; overall compatibility gate **PARTIAL**, because native Excel rendering/repair-dialog/comment/print behavior and formal schema validation remain unverified. No important package feature was lost in the measured experiment. The method is suitable for proposing a narrow Phase4B implementation, not for claiming a completed or universally compatible export service. The original template, original failure JSON, application code and Phase3B safeguards remain unchanged.

### Proposed Phase4B plan — no implementation authorized here

1. After owner acceptance of Phase4A, isolate a production writer with a reviewed, hash-bound template/feature policy. Extend the probe's four-cell allowlist only to the separately verified packet columns needed for one track/one row (F/J/K/N/V/W/X/Y/Z/AA). Reassess any new template hash/layout; do not silently broaden support.
2. Generate only from a fresh `ReadinessHistory.for_draft(...,settings=...)` packet. Independently compare caller-supplied packet content to that fresh packet and bind approval/decision/track/report/release/template/policy/MapTo evidence. Stale, changed, fabricated or unapproved packets must fail; no score or AI response authorizes export.
3. Preserve every other ZIP entry and unrelated worksheet byte. Keep the tested literal-string encoding/rejection policy; expand adversarial and package/structural verification for all supported mapped cells. Never change original headers/examples, add formulas/macros/external links, remove protections or save candidates through openpyxl.
4. Use in-memory bytes with a safe dated DRAFT filename. Keep provenance and missing-information reporting in a clearly labeled companion report/UI, avoiding official sheet/style/VML changes. Distinguish manual, human-confirmed AI-extracted, derived and UNKNOWN evidence from trusted context/confirmation state; no invented unsupported fields or identities.
5. Verify before release and recheck validity before display/download: package inventory/hashes, target structural/lexical allowlist, cells/types/values/styles, metadata/relationships and template integrity. Add context-bound duplicate protection and invalidate stale bytes. Keep independent order/result actions; no automatic submission or new API call.
6. Record native Excel verification limits explicitly. A programmatically valid package is not evidence of native repair-free opening, visual comment fidelity or correct print layout. Obtain appropriate native compatibility evidence before claiming those properties or actual submission readiness.

Phase4B and Phase5 have not begun. No clinical or final independent evaluation claim follows from these compatibility fixtures.


## Phase4B implementation — December5,2026

Owner accepted Phase4A programmatic evidence to proceed while retaining the native-review gate. Implemented src/ooxml.py promotion, guarded src/submission.py, companion JSON, explicit Streamlit generation/download and one retained genuine synthetic scenario. No openpyxl-save fallback or new dependency. Fresh packet equality, current authorization before/after processing and before presenting downloads, full package/target verification and duplicate/stale controls are enforced.

Supported F/J/K/N/V/W/X/Y/Z/AA row2 fields were verified against actual headers. AB2 is a fixed deterministic DRAFT safety label in the verified General Comments entry field; it is not clinical narrative or fabricated assay information. No recoloring or extra sheets. Profile extraction-origin/confirmation metadata is bound into context and reported separately from candidate-review AI.

Current [design and exact retained demonstration](workbook_generation.md) and [actual validation](workbook_validation.md) supersede the earlier proposed/unimplemented status only.673 tests/57 regression-replays/19setup/30exclusions plus demo exclusions passed;38 protected hashes unchanged. Native Excel rendering/repair/comment/print behavior remains unverified and overall compatibility PARTIAL. No Phase5 implementation or automatic submission.


## Owner acceptance update

The owner accepts the untested native Excel limitation for this educational capstone after successful Apple Numbers opening and limited visible-field review. Phase4 is CONDITIONALLY ACCEPTED; overall compatibility remains PARTIAL. Clipped Component text was observed; full contents/structures/comments/print layout and native Excel compatibility were not visually verified. No further manual spreadsheet testing is required for this milestone. Preserve all historical failure/OOXML evidence and disclose this limitation in README/final technical report. Recommend Phase4 commit/push only with owner authorization, then Phase5 after separate scope approval.
