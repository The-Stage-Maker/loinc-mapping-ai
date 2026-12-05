# Protected new-term draft readiness and Phase 4 boundary

Phase 3B, December 5, 2026. Readiness permits **draft preparation only**, never submission or a claim that no appropriate LOINC term exists. No workbook is generated in Phase 3B.

## Gate and human authority

`src/draft_readiness.py` separates computed blockers, explicit human investigation confirmation, a session-local approval history and the Phase 4 input packet. Existing CONSIDER_NEW_TERM remains a provisional human disposition. It is not silently upgraded to an assignment, global no-match finding or submission approval. The existing `new_term_readiness` interface delegates to the full gate when all required inputs are supplied; context-only callers remain safely unassessed.

Readiness reports all applicable blockers:

- ESSENTIAL_INFORMATION_MISSING: five explicit core semantic axes (Component, Property, Time, System, Scale), supported Method applicability, Method identity if distinguishing, inferred Method requiring review, or unresolved panel membership. Synthetic local name/description support template F/J. Quantitative values need reported units or a supported, explicitly explained non-applicability decision; contradicting units/applicability and recognized units/Property inconsistency block. Unknown non-distinguishing Method is legitimately acceptable and remains UNKNOWN/unscored, never invented. Units alone do not establish Property.
- EXISTING_ELIGIBLE_CANDIDATE: any independently eligible ordinary or direct MapTo target, including eligible records outside the shortlist display cap, blocks new-term draft readiness.
- INVESTIGATION_REQUIRED: remaining ordinary ACTIVE candidate relationships with UNKNOWN meanings (except supported optional Method), or the bounded investigation has not been explicitly reviewed. Unknown evidence does not become a hard conflict.
- MAPTO_REVIEW_REQUIRED: unavailable/incomplete/mismatched lookup, unresolved direct targets or unacknowledged relevant relationship/empty-result review. A target with an established hard conflict remains rejected; status-only or unknown-relationship targets require further investigation. A checkbox cannot override these detected blockers.
- HUMAN_REVIEW_REQUIRED: no current CONSIDER_NEW_TERM record, no explicit confirmation that preparing this track's draft is appropriate, or no meaningful rationale (same three-word/twelve-alphanumeric minimum form guard as human decisions).
- TEMPLATE_REVIEW_REQUIRED: the official local template is unavailable or has an unsupported header layout.

Five explicit core axes and these blocker categories are conservative **application policies**, not publisher-mandated submission rules or calibrated clinical criteria. Inferred evidence remains inferred in the original report and cannot be silently upgraded to satisfy explicit essential evidence. Supplemental unknowns can stay missing in a protected draft. A rationale check cannot establish truth, reviewer identity or clinical competence. Human-entered assertions, including supported units non-applicability, require expert judgment.

Even with clear computed checks, the reviewer must record a separate explicit approval action. No score or AI advice can create that approval. Approval binds the parent decision ID, independent track/scope, original report/evidence/release/policy, complete MapTo packet, draft facts, template inspection/hash and confirmation/rationale. Changing any input makes the old approval stale; identical actions reuse the same approval. Revised approvals link to prior records. Session reset/disconnection can lose history; there is no durable/authenticated clinical audit database.

`ReadinessHistory.for_draft(..., settings=...)` is the narrow consumer gate. It requires a current matching approval and decision, recomputes readiness, reloads direct official relationships, re-inspects the template, and verifies the current scoring configuration. Unavailable/changed evidence blocks consumption and marks approval stale. The returned typed DraftPreparationPacket has draft_only=true and submission_ready=false. It contains release, track, approval/decision/context IDs, template SHA-256, profile/report/MapTo evidence, provenance-bearing supported fields and remaining submission information. It contains no workbook-writing method. Phase4 must use this gate immediately before any authorized generation and still preserve the original template and validate its output. No standalone serialized packet is a perpetual authorization.

## Actual template inspection and supported field mapping

Inspected the configured original without save/copy/export. SHA-256 and structural metadata are in [read-only inspection](submission_template_inspection.json). Sheets: Submitter Information, Submission, Example Submission. Submission has28 headers,17 guidance comments;12 submitter named ranges exist. The inspected workbook has no formulas, merged ranges or data-validation rules. Thus there is no machine-enforced universal required-field declaration; readiness minima above are explicitly project policy. Example rows are publisher examples, not this case's evidence, and must never be copied as facts.

| Location | Supported Phase4 input | Provenance / treatment |
| --- | --- | --- |
| Submission F / J | Synthetic local test name / supported description | Original synthetic input or explicit human draft information; editable and source-labeled |
| K | Units | User-supplied; no inferred conversion; blank if explicitly not applicable, with explanation retained in review context |
| N | Typical answers | Original synthetic input when provided; otherwise UNKNOWN, never fabricated |
| V / W / X / Y / Z / AA | Component / Property / Time / System / Scale / Method | Confirmed semantic values with original explicit/inferred/unknown source and evidence; unknown Method stays blank |
| R / S / T | Vendor / instrument model / reagent kit | Require explicit supported future inputs; no automatic split of a generic instrument string; currently not prefilled by the narrow packet |
| A–E / G–I | Reference, local/battery identifiers and panel/send-out context | Future human inputs if applicable; no proprietary codes; no fabricated IDs/panel membership |
| L / M / O / P / Q / U / AB | Range, formula, answer comments, example report, reference information, analyte description, general comments | Only supported public/synthetic content; unsupported remains missing. No patient reports or invented references. Future summary comments must distinguish facts/inferences. |
| Submitter Information B2–B11, B14–B15 | Name/contact/organization/source-care organization/project description | Explicit future human input; never infer identity from machine/account/repository or examples. Missing identity does not block an educational protected draft, but remains outstanding for actual submission. |

Phase4 preservation requirements: never overwrite the template; recheck SHA-256, preserve all sheet names, headers/comments, examples, named ranges, formatting and workbook structure, and preserve formulas/validations/objects if present in a future template. Create dated DRAFT output only after separate authorization, in ignored output/. Retain attribution, release, search summary, rejection reasons, missing information and human-review warning. Use user-explicit green/inferred blue/missing yellow labeling as specified, without changing official content. Verify original-template hashes before/after and saved workbook structure/values and visual layout. Actual export/download, narrative generation and submission are outside Phase3B.

## Remaining limitations

No global absence proof, transitive MapTo graph, automatic replacement, status override, independent clinical validation, or robust production authentication is provided. A bounded sample cannot establish terminology completeness. Unresolved relationships appropriately keep some cases blocked; no policy was tuned to make the potassium case ready. Protected readiness is an educational workflow state, not SUBMISSION_DRAFT_READY (no artifact exists yet), submission authorization or evidence of acceptance by LOINC.
