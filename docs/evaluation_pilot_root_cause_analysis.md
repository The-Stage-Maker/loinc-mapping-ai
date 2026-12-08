# Pilot root-cause analysis — offline diagnostic

December 6, 2026. **Recommend a separately authorized remediation increment before further live evaluation. Do not proceed unchanged with the remaining50 requests.** This report changes no implementation, policy, reference or original result. Three rejections were legitimate under the current contracts; they are not three demonstrated validator bugs.

## Evidence and method

Inspected all four complete, sanitized captured structured outputs, their original source fields, API/domain diagnostics, accepted/rejected outcomes, prompts, generated schemas, domain/evidence validators and confirmation/scoring paths. Replayed the unchanged wire/domain validators in memory without editing outputs. All four pass structural wire validation; the same three domain failures reproduce. The one accepted extraction still passes bounded source-evidence validation. No providers, API clients, retrieval reruns, repaired profiles or counterfactual mapping pipelines were executed.

Preserved [pilot results](evaluation_quality_first_pilot_results.md), [machine summary](evaluation_quality_first_pilot_summary.json), [quality-first plan](evaluation_quality_first_plan.md) and [prospective amendment](evaluation_live_protocol_amendment.md) remain authoritative historical records. API200/completed does not mean domain acceptance.

## 1. Case-by-case diagnosis

| Task | Exact first rejection or withholding | Interpretation |
| --- | --- | --- |
|01/A | profile.evidence[5]: EVIDENCE.KNOWN_SUPPORT; null extracted Method labeled explicit | Missing Method was incorrectly encoded as a supported known value. Appropriate domain rejection; not proof the five named meanings or proposed code were wrong. |
|01/D | No domain/evidence rejection; REVIEW.NOTICES at confirmation boundary | Material core meanings and non-distinguishing applicability were supported. Model overstates uncertainty; evaluation-only blanket notice blocking prevents any confirmation. |
|09/A | Root ExtractionResponse check: EVIDENCE.UNKNOWN_SUPPORT, Method evidence | Unknown Method is appropriate, but explanatory support/rationale is prohibited in that field. Additional applicability and grounding errors remain. |
|09/D | Same root rule, Method evidence | Real quoted source explicitly explains uncertainty, but its placement violates the present contract. Other known-axis source/quote errors independently remain. |

Rule IDs above are diagnostic labels for validator messages; UNKNOWN_SUPPORT's exact message is “Unknown values must not fabricate evidence.” A root error does not identify every later failing field. Unreached issues below are code/field inspection findings, not additional errors claimed to have been emitted by the original execution.

### 01/A

Actual Method record: value null, provenance explicit, source_field method, supporting_text “method: null”. The source's method field is null, not that quoted string. The source description explicitly states: “For this fictional case Method is explicitly not clinically distinguishing.” That establishes applicability=no, not the identity of a known Method.

The child [EvidenceItem validator](../src/models.py#L48) rejects a known/explicit record without a value. Validation stops inside the provider's domain callback before the evidence validator, confirmation adapter, code guard or eligibility. This is a representation/provenance error, not evidence that null Method itself was clinically wrong.

Further defects would survive merely fixing Method: source_field component/property names nonexistent AssayInput fields; the corresponding labels actually appear inside description. Time, System and Scale quotes include field prefixes absent from their referenced field values. Applicability=no cites supporting_notes, which is null; its true source is description. All seven raw quote-record checks fail. The broad claim “only one harmless field needed fixing” is therefore unsupported.

### 09/A

Actual Method value null/provenance unknown includes source_field method, a composite quote beginning with a serialized “method”:null fragment and a description sentence, plus a nonempty rationale. The [full domain contract](../src/extraction.py#L24) forbids all three metadata fields for unknown axis evidence, producing the recorded first rejection.

Applicability also says distinguishing=unknown but provenance=explicit, with a description quote and rationale. If reached, [the applicability rule](../src/extraction.py#L35) would reject it as METHOD.UNKNOWN_SUPPORT. This reflects confusion between *an explicit statement of uncertainty* and *an explicit known applicability value*.

The uncertainty is supported in substance: the original description states “A ferritin procedure does not specify the analytical method or whether a Method distinction matters to the reported meaning.” But the Method composite quote cannot anchor to a null field. All five known-axis quotes also fail their named-field anchor checks: component uses a nonexistent field; other quotes include surrounding quotation marks or JSON key/value wrappers absent from the field contents. No accepted profile can be inferred from the correct raw analyte/code.

### 09/D

Method is null/unknown with source_field description and the exact uncertainty sentence above. Applicability is unknown/unknown with the same anchor. Both quotations really occur in the source; neither asserts a known analytical method or proves a clinically distinguishing method. Nevertheless, metadata on unknown Method triggers EVIDENCE.UNKNOWN_SUPPORT first. Applicability independently violates the later null-metadata requirement.

This is the strongest example of legitimate uncertainty explanation being rejected by a rule whose message describes fabrication. The rule enforces the documented representation; it does not establish that the quoted statement was fabricated. Five other known-axis anchors fail: component/property/time_aspect are semantic-axis labels rather than original input field names; System and Scale support includes text not present in specimen/result_format. Allowing uncertainty evidence alone would not make this response safely usable.

Both09 failures occur during the production-domain contract invoked by A or D inside the provider. JSON parsing and wire validation succeed. Production bounded evidence validation, simulated confirmation, retrieval and scoring are not reached. Separate diagnostic checks on the unchanged base profile expose quote/field-role violations; they do not constitute full-contract acceptance.

## 2. UNKNOWN, contradiction and schema semantics

Current representation:

- Known value: value plus appropriate source, anchored quote and explicit/inferred provenance; inference needs rationale.
- Unknown axis: null value, unknown provenance, source/quote/rationale all null.
- Unknown applicability: distinguishing unknown, provenance unknown, metadata all null.
- Uncertainty/contradiction explanations: general missing_information, clarification_questions, ambiguities and contradictory_evidence lists, rather than typed per-axis explanation evidence.

The base EvidenceItem model only prohibits a nonnull value when unknown; ExtractionResponse additionally prohibits metadata. Both A and D ultimately enforce that full contract: A wraps AssaySemanticProfile in ExtractionResponse; D's OpenAIExtractionResponse inherits it. Base-model acceptance is not equivalent to provider acceptance.

Generated strict schemas require keys and types but do not encode these cross-field conditions. source_field accepts any string, including semantic-axis names. There is **schema under-specification**, not proof the JSON schema demands something logically incompatible with the domain. A schema-valid superset followed by stricter domain validation is documented architecture. Strict Outputs cannot enforce unstated cross-field rules automatically.

D's prompt explicitly requires null metadata for unknown axes, so09/D violated a clear instruction. Its applicability paragraph is less explicit about clearing metadata for unknown applicability. A's prompt says keep unknown values null and quote named original fields, but does not spell out null source/quote/rationale or unknown applicability combinations. **Prompt parity/detail gap confirmed; its causal contribution to a particular generation is unproven.** Neither prompt requires the malformed outputs; valid responses are possible.

All three rejections share difficulty separating value identity, evidence provenance and Method applicability. They are distinct:01/A is null-as-known;09/A and09/D are explanation-on-unknown. All three also have independent grounding errors. No evidence supports attributing them to output exhaustion: every output was complete and below the old4000-token cap.

A future contract should distinguish:
1. Evidence supporting a known value.
2. Anchored explanation that a value is unknown, explicitly unspecified or absent.
3. Two conflicting source assertions, with affected axis/track, rather than silently choosing one.
4. Unsupported material falsely presented as support for a known value.

Unknown and contradiction must remain unresolved for scoring. A real uncertainty quote must not become evidence of a known Method. A structured null input may be referenced as an observed absence in a future typed contract; it must not be invented as a literal text quotation.

## 3. 01/D: every blocking notice and actual path

The four direct notice triggers were:

| Field | Actual notice |
| --- | --- |
| ambiguities[0] | “Serum and plasma are combined in the specimen statement, so the exact system cannot be resolved to a single matrix.” |
| ambiguities[1] | “No method name is given, only that it is not clinically distinguishing.” |
| extraction_warnings[0] | “Do not infer a specific method from the instrument or reagent fields because they are null.” |
| extraction_warnings[1] | “Do not collapse serum and plasma into a single specific specimen type.” |

Two missing-information entries repeat absent Method and unspecified single matrix; two questions ask “Is the specimen serum or plasma?” and “What is the actual assay method used, if any?” These lists do not themselves trigger the adapter's notice boolean, though missing_information also contributes to its clarification indicator. contradictory_evidence is empty.

The five known values faithfully describe the synthetic source. Property, Time, System and Scale resolve through existing semantic aliases to MCnc/Pt/Ser/Plas/Qn; Component literally matches Urate (the alias helper need not recognize it). Method is correctly unknown, with correctly anchored explicit applicability=no. The unchanged evidence validator returns no issues, with6/6 supported emitted records including applicability. This bounded result is not independent clinical validation.

The relevant official reference, **3084-1 — Urate [Mass/volume] in Serum or Plasma**, is ACTIVE in2.83: Component Urate, Property MCnc, Time Pt, System Ser/Plas, Scale Qn, Method blank, ORDER_OBS Both, external copyright notice blank. Thus combined serum/plasma and an unspecified analytical method under this explicit fictional applicability assumption do not establish a missing essential distinction.

The [evaluation adapter](../evaluation/live/pipeline.py#L16) treats any ambiguity/warning/contradiction as global, withholds all axis/applicability tokens and always passes notices_reviewed=False. The [production comparison adapter](../src/extraction_review.py#L53) then emits REVIEW.NOTICES and blocks all fields. It intentionally respects that unreviewed state; the [production UI](../src/extraction_ui.py#L108) provides actual notice-review and field-confirmation actions that the automated evaluation never supplies.

Applicability was not missed by extraction or evidence validation; it was suppressed by the global notice policy. All comparison values and applicability became UNKNOWN. Recorded reference score=0, compared axes=0, ineligible. Its pool position was22/50: **retrieved, but not promoted into Top5 discovery or the shortlist**. Unknown-score ties retain lexical order. Retrieval did not miss it, and no confirmed semantic hard conflict excluded it.

Withholding eligibility without review follows the approved safeguards. Treating every caution as a global semantic blocker is nevertheless excessively conservative for these actual notices and limits practical usefulness. This is a confirmed policy/adapter limitation, not evidence of a broken scoring formula or an accidental deviation from the frozen evaluation policy. Automatically checking the notice box would conceal the problem and falsely imply review; it is not a principled fix.

The original exact-value extraction metric also fails to credit natural phrases that the existing comparator recognizes. This reporting limitation is distinct from notice withholding. No scores or original metrics were changed here.

## 4. Smallest proposed corrections and trade-offs — NOT implemented

| Confirmed issue / scope | Prospective correction | Safety requirement |
| --- | --- | --- |
| A prompt detail gap; A only | State all unknown-axis/applicability null combinations, actual source-field keys and literal field-value quote rules; use new generic fixtures, no pilot answers | Keep full downstream validation; no “valid code means valid evidence” exemption |
| Wire/domain gap; shared A/D boundary | Share one explicit contract; constrain source keys and encode supported known/unknown variants where SDK-compatible; retain domain checks | Verify strict-schema compatibility; schema still cannot prove quote interpretation |
| Unknown explanation conflated with value support; production extraction and A | Separate typed uncertainty/conflict evidence from known-value evidence, or explicitly route explanations to bounded per-axis reason fields | Anchors and track scope required; explanations never promote unknowns to explicit values or create candidate hard conflicts |
| Misanchored/wrapped quotes; model-output errors in both | Clear prompt examples and validated source-key choices; report all obtainable field errors | Do not silently change source keys, strip quote wrappers, assemble quotes or excuse wrong anchors |
| Whole-response rejection of a recoverable field; shared boundary/harness | Consider a separate quarantined audit envelope and per-field validated projection, preserving original invalid response and failure status | No model_construct bypass or silent repair; recheck cross-field contradictions, track, applicability and eligibility; no automatic assignment |
| Blanket notice blocking; evaluation adapter plus production review boundary | Prospectively type notices by affected axis/severity; distinguish source-reconcilable advisory notices from unresolved meaning; allow explicit disposition evidence where justified | Unknown/unclassified/global/contradictory notices remain blocking; no blanket acknowledgement, fabricated reviewer or LLM-only self-clearance |
| Representation-sensitive reporting; evaluation only | If desired, predeclare separate exact-value and approved-alias semantic diagnostics in a new metric version | Retain original metrics and raw values; no target-specific aliases or reference corrections |

Whole-response rejection remains appropriate for unsafe/malformed envelopes, wrong tracks, inconsistent identity or unrecoverable provenance. Field-level quarantine could retain independently verified candidate-discovery information while withholding unsupported fields and eligibility, but adds dependency and leakage risks. Unknown Method need not erase verified Property; unknown *applicability* can still prevent acceptance. Existing response rejection is defensible; a future partial-use boundary must be explicitly designed/tested, not assumed safe.

An immediate smaller remediation could clarify prompt/schema parity while retaining strict rejection. A broader uncertainty/notice redesign is a separate material change. Neither should be introduced merely to increase observed evaluation scores.

Recommended isolated regressions: explicit/null Method rejects; unknown/null without support passes; typed anchored uncertainty remains unknown; absent versus explicitly unspecified source stays distinct; conflicting source pair blocks its axis; bad source key/wrapped quote still fails; benign advisory notice cannot erase unrelated verified facts under an approved new policy; material/global/unclassified notices still block; known non-distinguishing applicability survives irrelevant cautions only with valid disposition; expired confirmations fail; quarantined fields cannot leak into scoring; wrong track/unsafe envelope still rejects. Use fresh synthetic fixtures and intercepted transport, preserving pilot captures only as labeled exposed regressions. None added or executed as new tests in this increment.

## 5. Validity, unresolved causes and next step

Preserve the four original A/D observations (two scenario tracks), all failures, frozen references and original metrics. They are now development-informed for any remediation. Remaining25 track pairs are unexecuted through A/D, not wholly unseen: B/C results and the full annotations/design have already been inspected. Describe that limitation; do not claim blinded independent clinical validation.

Before new outputs, define a versioned A/D-v2 condition for any changed prompt/schema/validator/confirmation policy and, separately, any metric amendment. Freeze implementation, cohort order, denominators, failures, source-only confirmation and stop rules. Do not pool v1 pilots with v2 as homogeneous full-cohort results, repeat pilots to replace failures or amend references to suit outputs. Unchanged-v1 continuation could include pilots once, but is not recommended on present usefulness evidence.

Develop fixes on fresh synthetic examples plus explicitly exposed pilot regressions. Prospectively reserve additional fresh validation cases with reference adjudication independent of application outputs; ideally use an independent terminology reviewer if available. Evaluate remaining25 track pairs under the fixed new condition only after separate approval, report their subset coverage/strata and prior exposure, and distinguish additional fresh validation from development tests. No further spending is authorized here.

Confirmed: reproducible contract failures, source/quote mistakes, global notice suppression, and representation-sensitive metrics. Unresolved: why the model ignored instructions, whether prompt/schema changes would cure these errors, whether field salvage would be safe generally, and effects on untouched cases. Raw outputs are available for all four; no reconstruction was needed. No controlled comparison, model reasoning trace or independent clinical adjudication exists to settle these causal hypotheses.

**Next recommended action:** separately authorize an offline remediation design/implementation with isolated contract, uncertainty-evidence and notice-disposition regressions; preserve v1 and predeclare v2 before considering any live calls. Do not authorize the remaining50 unchanged now.

## Inspection and preservation record

Inspected PROJECT_SPEC/AGENTS and milestone context already read in this project; current quality plan/amendment, pilot report/summary and frozen protocol; all four protected captures/diagnostics/outcomes, execution manifest/COMPLETE and frozen sources for01/09. Code: models.py, extraction.py, extraction_prompt.py/provider assembly, openai_schema.py, openai_provider.py, evidence_validation.py, extraction_review.py/UI, semantic_comparison.py, scoring.py, evaluation/live baseline/prompt/pipeline/metrics and pilot_execution.py. Relevant historical extraction design/validation documents distinguish cross-field validation from schema validity.

Read-only probes: four unchanged wire/domain replays, base-profile evidence checks where parseable (never acceptance), current alias lookup and recorded scoring/notice inspection. No replacement profile or hypothetical mapping was generated. The existing808-test baseline was not rerun or relabeled as new diagnostic testing.

All21 archived pilot files and completion-ledger hash verified; both live gates disabled, authorization closed, ledger19 attempts unchanged. A309-file preexisting inventory covering code/prompts/evaluation/runtime/docs/configuration/sources/database was unchanged after report creation. Only this new report was written; existing modified/untracked work was preserved. No API/network/spending/configuration/ledger/dependency change, commit, push, new cohort/E execution or remediation.
