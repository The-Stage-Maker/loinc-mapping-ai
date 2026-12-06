# Phase 4B — protected workbook generation and verified download

December5,2026. AI-Assisted LOINC Mapping System. Implementation/programmatic verification complete; **Phase4 milestone CONDITIONALLY ACCEPTED by owner, overall compatibility PARTIAL, native Microsoft Excel NOT TESTED**. Owner-reported Apple Numbers opening and visible field review PASS; no further manual spreadsheet testing required for this milestone. No claim of clinical validation or submission readiness.

## Architecture and authorization

`src/ooxml.py` promotes the tested Phase4A ZIP/Expat/XML core without changing its four-field default probe contract. `scripts/ooxml_compatibility.py` remains a compatibility import wrapper. Candidate workbooks are never saved by openpyxl. The application service is `src/submission.py`; `src/submission_ui.py` exposes explicit generation and verified downloads inside the existing human-review/readiness workflow.

Every generation obtains a fresh `ReadinessHistory.for_draft` packet and independently compares any supplied packet to that fresh contract. The existing gate rechecks current provisional CONSIDER_NEW_TERM decision, explicit investigation/draft approval, profile/track/report/evidence, ordinary/MapTo eligibility, release, direct relationships, scoring configuration and template inspection. The writer additionally pins the reviewed template SHA-256 `7e13ef990d6dd821dd657625d20fd2f6e43ce76a16dd935f6eadfcf894a63d98`, verifies actual headers/positions through package relationships and rejects unreviewed templates. Authorization is rechecked after processing and before retained bytes become available. A cached/serialized packet alone is not authority. No LLM, score threshold or empty pool can approve generation.

The compatibility core is a low-level mechanism, not an authorization API. The app and demonstration use only DraftSession/DraftRequest plus the readiness guard. The historical fixed-synthetic probe CLI remains explicitly NOT an approved DRAFT generator. No convenience/export path bypasses the guard.

## Verified field mapping

The approved source has three visible worksheets,28 Submission headers and12 submitter named ranges. Data entry is one row2 on the relationship-resolved Submission sheet, `xl/worksheets/sheet2.xml` for this exact template. Header meaning/positions were independently compared to actual local labels/instructions. Semantic headings identify corresponding profile concepts, with no machine-enforced vocabulary/representation rules. Known confirmed values are transferred as literal text exactly as supplied; the app does not invent full names, translate codes or infer axes from units. Analyte Description U and manufacturer/instrument fields are different concepts and remain unsupported.

| Authorized cell | Actual header | Source / representation |
| --- | --- | --- |
| F2 | Local Test Name | Explicit synthetic human draft input |
| J2 | Test Description | Supported explicit description; no generated clinical justification |
| K2 | Local Units Of Measure | Exact supplied units; blank for supported non-applicability |
| N2 | Answers | Supplied typical answers joined with `; `; missing stays blank |
| V2 | Analyte/Component (original trailing space retained) | Confirmed Component text |
| W2 | Property | Confirmed Property text, e.g.MCnc; no units-derived conversion |
| X2 | Timing | Confirmed Time text, e.g.Pt |
| Y2 | System/Specimen | Confirmed System text, e.g.Ser/Plas |
| Z2 | Scale | Confirmed Scale text, e.g.Qn |
| AA2 | Method | Supported known Method text; legitimately unknown non-distinguishing Method stays blank |
| AB2 | General Comments | Fixed application-derived DRAFT/NOT APPROVED FOR SUBMISSION safety label; no clinical narrative |

F/J/K/N and six semantic fields come only from the fresh guarded packet. AB2 is the only extra deterministic field: its verified General Comments meaning supports a constant application safety notice. It is reported as deterministic and bound to the approval, not passed off as an official requirement or clinical fact. This choice was made within scope to make the workbook itself visibly labeled when separated from its companion.

No other data-entry cells or submitter fields are populated. Missing reference/battery/local/send-out codes, normal range, formula, references, sample report, assay/manufacturer/reagent, identity/contact and unsupported details remain blank and are listed for human input if applicable. The template has no exhaustive required/optional declaration; project readiness minima remain separate from publisher submission requirements. Missing Method identity under supported non-distinguishing applicability is intentionally unknown, not missing essential evidence.

## Preservation, literal safety and independent verification

Only allowlisted empty row2 cells plus necessary row/dimension metadata may change. Every non-target ZIP-entry payload remains byte-identical; all entry names retained. Printer binaries and relationships, comments/VML, shared strings/styles, theme, workbook/named ranges, examples, other sheets and document properties remain unchanged. Target XML receives parser-derived byte-span patches, with structural and outside-edit byte comparisons. No whole-worksheet serializer or openpyxl-save fallback is used. Existing populated/formula/protected or unsupported structures are rejected, never cleared to make writing easier.

All supplied values use explicit inline-string cells, XML-safe escaping and preserved significant whitespace. No formula elements, macros or external links are introduced. Unsupported controls, noncharacters, surrogates and excessive logical/encoded UTF-16 lengths are rejected without repair/truncation. Formula-like prefixes remain text. ST_Xstring escape-like text is encoded explicitly. Because openpyxl3.1.5 returns raw inline escape tokens, verification separately compares expected raw encoding and logical decoding; the companion records both without confusing encoded text with intended value. Native Excel decoding/rendering is not inferred from that check.

Every produced file is reopened without saving and checked for ZIP/XML integrity, original inventory/non-target hashes, expected logical values/types/styles, preserved sheets/names/comments/metadata and unchanged template. Cached bytes and companion report are reverified against the fresh plan and current authorization before presenting downloads. Verification failures withhold bytes and expose bounded DRAFT.* diagnostics, not raw exceptions or inputs. Exact compressed ZIP-container binary identity and formal ISO/ECMA schema compliance are not claimed.

## Provenance and application workflow

A separate JSON companion is explicitly application-generated, DRAFT and NOT APPROVED FOR SUBMISSION, not an official template worksheet. It lists actual field/cell/value, evidence provenance/support, confirmation references, outstanding/intentional unknown information, track/release, template/output hashes, decision/approval/context references, complete scoring/MapTo evidence and required attribution. Official formatting is prioritized: no recoloring, new comments or nonofficial sheets. Text categories—not color—distinguish manual input, human-confirmed live extraction, human-confirmed Mock fixture, inferred/unknown evidence and deterministic status metadata.

ProfileProvenance travels from the existing reviewed extraction adapter into the decision context: original provider/prompt, input/extraction fingerprints and current per-axis confirmation references. It is separate from the candidate-review provider. Changes invalidate the context/readiness. Mock fixtures are never labeled real AI performance. Legacy contexts without recorded extraction origin are explicitly labeled unrecorded rather than guessed. These bindings prevent stale state; they do not authenticate identity, clinical credentials or truth. No model output may populate the provenance-control contract itself.

The UI presents readiness/blockers above a compact New-Term Submission Draft section. An explicit Generate verified DRAFT action is required; ordinary reruns do not write workbooks. One cached immutable workbook/report pair per workflow/track prevents duplicate generation for the same approved packet. Profile, facts, context, decision, approval, template/policy or relevant relationship changes withdraw current availability. Order/result are independent, never combined. Session end loses cache/approvals. Files or previously issued download URLs retained outside the app cannot be revoked; this is not production authorization or a durable audit service.

## One retained synthetic demonstration

Scenario: **Synthetic Capstone Marker Zeta**, a purpose-built fictional result case—not a real assay or global terminology-absence claim. Explicit protocol profile: Component=Synthetic Capstone Marker Zeta, Property=MCnc, Time=Pt, System=Ser/Plas, Scale=Qn; Method identity UNKNOWN with supported non-distinguishing applicability; supplied units=mg/L. Two real bounded FTS searches (`Synthetic Capstone Marker Zeta`; `Synthetic Capstone Marker Zeta serum plasma`) returned0 candidates, no truncation. Direct MapTo review completed with no relevant non-ACTIVE sources. The unchanged gate permits a protected draft only after recorded consideration and explicit investigation/draft approval.

All decision and readiness confirmations are labeled **AUTOMATED SIMULATED reviewer actions, not owner or clinical approval**. The actual service generated and verified the workbook; no monkeypatch, eligibility alteration, guard bypass, artificial database change or proposed code was used. The demo script refuses to create a duplicate once its manifest exists.

Retained, ignored repository-relative locations:

- Workbook: `runtime/demonstrations/phase4b_391bcf1926334ee5b677e517a312a67a/LOINC_New_Term_DRAFT_20261205_172218_a3fa35579e8a.xlsx`
- Companion: same directory, `LOINC_New_Term_DRAFT_20261205_172218_a3fa35579e8a.provenance.json`
- Exact machine paths, original configured template path and recorded simulated approvals: `runtime/demonstrations/phase4b_demonstration_manifest.json`.

Actual populated values: F2/V2=`Synthetic Capstone Marker Zeta`; J2=`Purpose-built fictional classroom result case. The synthetic protocol defines the confirmed semantic profile; no clinical indication, manufacturer, instrument, reagent, normal range or literature claim is supplied.`; K2=`mg/L`; W2=`MCnc`; X2=`Pt`; Y2=`Ser/Plas`; Z2=`Qn`; AB2=`DRAFT - NOT APPROVED FOR SUBMISSION. Educational prototype. Qualified human review required. No automatic code assignment or submission.`

N2 stays blank (no typical answers supplied). AA2 stays blank (intentionally unknown Method). All remaining unsupported submission and submitter fields stay blank; the companion lists31 outstanding locations, with Method's special reason separately labeled. No clinical indication, normal range, manufacturer, contact information or literature citation was invented. The demo retains all20 package entries, all19 non-target payloads unchanged; only nine supported/status cells and minimal row/dimension metadata changed. Submission readiness is false. The materials remain available for the single owner review; no automated transmission/submission occurs.

## Historical review proposal — superseded by owner decision

The following was the pre-review proposal, not an outstanding requirement after conditional acceptance: open the retained workbook once in Microsoft Excel, without modifying the source template. Check: no repair dialog; three expected visible sheets/order; row2 fields above and blank N2/AA2/unsupported fields; readable comments/examples and reasonable print preview/layout. Use the companion for full provenance and outstanding information. Record actual findings before changing the overall compatibility gate. This is one compatibility/workflow review, not clinical validation or a request to repeat prior browser tests. The original template is the configured `../loinc-source-files/LoincLabSubmissionTemplate.xlsx`; no source hash changed.

## Decisions and remaining work

Within-scope choices: one row/track, strict template hash/allowlist, fixed AB2 safety label, separate JSON rather than template colors/summary sheet, session-memory downloads and one dedicated ignored runtime demo folder. Latest owner instructions explicitly prioritize formatting/provenance reporting over the broad specification's color/optional summary-sheet plan. No unsupported clinical narrative or new AI invocation was added. A lifecycle bug found during testing was corrected: stale historical readiness records must not invalidate a newer current approval. Criteria/eligibility were not weakened; history is preserved.

No known blocking defect remains in exercised programmatic behavior. The owner has conditionally accepted Phase4 without native Excel testing for the educational scope; no broad native/version compatibility, complete clinical entailment or production security guarantee is made. Phase5 remains unstarted. After owner acceptance, define independent frozen synthetic evaluation cases/reference checks/denominators separately from this demo, and measure mapping/escalation/grounding/readiness/export safety and runtimes with Mock/live history distinguished. No new API spending or evaluation result is implied.


## Final owner decision

ProgrammaticPASS (existing673-test baseline), Apple Numbers opening/visible field reviewPASS, native Microsoft ExcelNOT TESTED, overallPARTIAL, capstone milestoneCONDITIONALLY ACCEPTED. The owner-reported clipped Component text and visible fields are recorded in workbook_validation.md; screenshots do not prove complete contents, structures, comments, print layout or Excel compatibility. The limitation is accepted for educational scope and must be disclosed in README/final report. No additional manual spreadsheet testing is required. Recommend Phase4 owner-authorized commit/push, then separately authorized independent evaluation. No new generation or policy change accompanies this documentation decision.
