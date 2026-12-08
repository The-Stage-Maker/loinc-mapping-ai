# Semantic Extraction V2 design

Phase5C-2R, December6,2026. Component semantic-extraction-v2.0 is **distinct from Candidate Review V2**. Offline remediation only; no new live authority. V1 source files, prompts, contracts, metrics, pilot captures and initial B/C/safety results remain unchanged.

## Architecture and intentional changes

The new opt-in production boundary lives under src/semantic_extraction_v2/. It validates a complete V2 envelope, preserves serialized input/response and original both-track scope, independently checks evidence, disposes typed notices and produces the existing ComparisonProfile. Existing retrieval/scoring, hard-conflict rules, human decisions, MapTo, readiness and workbook services are reused unchanged.

The production comparison API requires explicit current field-confirmation tokens; it never records a decision. Its decision-context helper rechecks the report against the current review and binds V2 source, response, confirmations, policy and provenance into the existing human-decision context. The evaluation adapter uses the same checks with **AUTOMATED SIMULATED** origin, not human approval. Inferences stay inferred. Candidate discovery, an eligible human-review shortlist and actual accepted mapping remain different states.

Default Streamlit UI/V1 workflow remains unchanged. V2 is implemented as an opt-in service/adapter, not silently selected at startup. The transport adapter is for injected offline SDK tests, labels replies toy and has no default real client. A future live wrapper and UI version selection require an explicit reviewed increment; no existing pilot grant can authorize these different fingerprints.

## V1 → V2 contract

| Concern | V1 | V2 |
| --- | --- | --- |
| Axis evidence | Nullable value/provenance plus metadata; cross-field rules largely outside schema | Seven typed readings: six axes plus separate Method applicability |
| Known meaning | Nonnull value required by domain | Known branch: nonempty value, explicit/inferred provenance, typed citation, rationale required for inference |
| Unknown | All support metadata must be null | Unknown branch: null value/unknown provenance; optional typed uncertainty or structured absence, never known-value support |
| Explicit uncertainty | General free-text lists; no axis-linked explanation slot | Uncertainty branch with an independently anchored quote explaining uncertainty for that axis |
| Structured absence | Cannot quote null as text | Absence branch references an actual null/empty field and track; has no quotation field |
| Contradiction | Free-text list plus bounded checks | Conflicted branch retains two–four distinct source-supported assertions, null resolved value and unknown scoring provenance |
| Source selection | Arbitrary string checked later | Enum of actual AssayInput keys, indexed typical_answers citation, track binding, independent role/anchor/meaning checks |
| Notices | Any unreviewed ambiguity/warning can globally suppress evaluation confirmation | Finite notice codes plus deterministic dispositions, severity/axis/stage separated and auditable |
| Invalid envelope | Whole response rejected | Unchanged: no general partial salvage or model_construct bypass |

Known/unknown/conflicted branches are encoded using strict anyOf schemas, required keys and forbidden extras. Strict Python types prevent silent index/type coercion. Seven unique readings and exact requested tracks are independently domain-validated. Applicability known values must be yes/no; unknown applicability cannot become no from missing Method. Conflicting assertions must actually be independently anchored and incompatibility must be established by bounded existing rules; otherwise the claim stays blocked. Source contradictions detected independently also block affected fields even if the model omits a notice.

No uncertainty/absence explanation contributes positive score or explicit provenance. A null Method with supported applicability=no can retain independently supported core meanings. Unresolved applicability continues to block eligibility under unchanged scoring policy. A contradiction in input becomes unresolved local evidence, not a confirmed hard conflict against official candidates.

Valid-shaped but unsupported evidence is withheld at its affected boundary, as in existing evidence validation. This is different from recovering fields out of a domain-invalid envelope: invalid envelopes never reach comparison.

## Prompts, schemas and diagnostics

prompts/semantic_extraction_v2.txt contains the shared evidence instructions for A-v2/D-v2. The evaluation-only A-v2 supplement adds up to five ordered code proposals, abstention and release uncertainty without weakening the shared profile contract. It has no database/reference access during generation. Only the separate post-generation audit resolves codes, preserves order and records invalid entries; there is no retrieval/backfill for A.

The shared prompt distinguishes field values from JSON serialization, actual input keys from axis names, absent/null observations from quotes, and unknown identity from applicability. Generic examples concern an unspecified measurement method and structured method=null; no pilot answers or held-out reference codes appear. Inputs remain untrusted data. Model-proposed categories/severity grant no clearance.

Source validation reuses approved semantic aliases, bounded source roles, consistency/unit clues and negation/modifier safeguards. Quotes are not stripped, concatenated, relocated or repaired. Diagnostics collect bounded independent wire/domain errors (without raw input/error values); valid envelopes then collect all obtainable source findings. JSON-schema compatibility is independently checked, not assumed to prove semantic truth.

Schemas: evaluation/semantic_v2/schema_d_v2.json and schema_a_v2.json. Prompt, domain, evidence, notice and metric versions plus schema canonical hashes and106 implementation pins are in protocol.json.

## Typed notice policy: semantic-notice-policy-v2.0

A notice declares a finite code, affected axis, proposed severity, stage and optional detail. Software computes the actual disposition.

| Notice | Conditions for nonblocking disposition | Otherwise |
| --- | --- | --- |
| preserve_specimen_scope | System explicit, source-verified, canonically Ser/Plas; correct axis; no extra prose or blocking source issue | Unclassified/global blocking |
| method_identity_unspecified / do_not_infer_method | Method remains unknown, actual method field absent, applicability explicitly no with verified quote and no relevant inconsistency; correct axis, no extra prose | Blocking |
| unresolved_value / eligibility_uncertainty | Never automatically cleared | Affected axis blocked |
| material_contradiction | Never automatically cleared | Affected scope blocked; Method contradiction also blocks applicability |
| unclassified / global_integrity | Never automatically cleared, regardless of model severity | All axes/applicability blocked |

The first three codes render controlled cautions rather than arbitrary model claims. Unsupported category/axis combinations and extra unclassified prose fail closed. Unknown/unprovable classifications cannot be acknowledged away. Supported unrelated facts may survive an axis-specific issue, but global failures suppress all confirmation. Missing/invalid Method explanation also blocks applicability to prevent an optional-Method exemption from hiding unsafe evidence.

Each disposition records rule/version, axis/stage, computed severity, blocked axes, actual citation/observed-absence evidence, proof hash, input/profile bindings and deterministic origin. There is no blanket notices_reviewed=True or fabricated human reviewer.

Bounded track scope accepts explicit [order]/[result]/[shared] sections or Order request:/Result details: sections. For both-track data, unprovable scope is withheld; structured fields are not automatically assumed shared. Projected evaluation inputs retain original both-track metadata in the snapshot. Explicitly opposite-track labeled assertions are excluded from that track's consistency comparison; unscoped opposing assertions still block conservatively. The model's track label alone cannot clear cross-track ambiguity. This conservative parser cannot resolve general prose/coreference; some remaining both-track source evidence will require clarification rather than automatic use. No frozen source is rewritten to add helpful labels.

## Partial-response recovery

**Deferred beyond capstone scope.** No raw-envelope salvage prototype is connected to ranking, acceptance or export. A future design could retain quarantined raw bytes/hash/parse failures and independently validate a separate projection, but must resolve cross-field/track/provenance dependencies, distinguish absent from dropped data, preserve contradiction constraints and invalidate all downstream decisions/exports. A correct raw code is never an accepted mapping. The current whole-response boundary is simpler and defensible.

## Versioned evaluation and protocol

Metrics semantic-extraction-metrics-v2.0 separately records raw exact-value matches and semantic equivalence using only unchanged approved canonicalization, with literal equality retained where alias coverage is absent. Raw/canonical values and reference state stay visible. Unknown/conflicted handling, source grounding, structural/domain acceptance, discovery, eligibility and actual assignment are separate. No reference-specific alias or V1 metric change occurred. These new profile diagnostics apply to A-v2/D-v2; V1 A extraction remains N/A.

The prospective protocol preserves original references and exactly the previous remaining25-track order: fifty A-v2/D-v2 requests if later authorized, frozen seed/hash ordering, A then D. No selected track was passed through a provider. Source-only simulated confirmations use the new common policy; queries remain raw component_hint else local_name. Existing scoring weights/rules are unchanged; no repair of earlier retrieval misses.

V1's four exposed observations (two scenario tracks) remain a separate development-informed cohort. Do not combine them with V2 as a homogeneous27-track result or repeat them to replace failures. Remaining25 tracks/22 scenarios/13 reference-bearing tracks are not wholly unseen: B/C outcomes and annotations were inspected previously.

Three separately predeclared fresh supplementary validation inputs, FV2-01–03, cover supported semantics, missing specimen/applicability and conflicting Property. Their source-fact labels are separate from raw inputs, contain no invented official code, and await owner adjudication/optional independent review. They have not been provider-executed or used as development fixtures. They are author-designed synthetic material, not external clinical gold. Future A/D execution of those cases would require its own authorization.

Future critical configuration/credential/accounting/integrity failures stop; normal semantic/domain/grounding errors remain measured outcomes. No retries, replacements, silent Mock fallback or post-output tuning. Approved quality-first policy remains A/D16000/8000, E45000/8000 and$5 cumulative local estimates, but actual additional allowance is zero, real ledger19 attempts unchanged, and both gates false. Candidate Review V2/E is untouched.

## Limitations and owner gate

No model-performance or endpoint-acceptance evidence exists for V2. Conservative scope/uncertainty/notice recognizers are not general clinical language understanding. A model may omit a concern; independent bounded checks cannot guarantee discovery of every problem. Human review remains mandatory. Main UI remains V1; V2 integration is through explicit service APIs. Fresh validation reference review and a future exact-scope V2 live controller are pending.

Review this component, scope limitations and prospective protocol before separately authorizing V2 live verification. No new dependency, request ceiling, API access, frozen-reference change, actual assignment, submission or commit/push is authorized by passing tests.
