# Phase 5C-2R — compact owner-review packet

December 6, 2026. **Review proposal only: no new authorization or execution.** All inputs below are wholly synthetic and reproduced unchanged from the predeclared validation inputs. Proposed code annotations are new suggestions in this document only; existing inputs, source labels, protocols and results remain unchanged.

## 1. Three cases for adjudication

KNOWN below means explicitly supported by the synthetic source, not clinically or independently human-confirmed. Canonical labels SCnc/MCnc/Pt/Ser/Plas/Qn describe expected meanings; raw source phrases remain intact. UNKNOWN uses null/unknown provenance. Method identity and clinical applicability are separate.

### FV2-01 — supported positive control

Complete input:
~~~json
{
  "local_name": "Fresh validation lithium result",
  "mapping_type": "result",
  "description": "Lithium substance concentration, point in time, serum or plasma, quantitative. Method is not clinically distinguishing.",
  "component_hint": "Lithium",
  "specimen": "serum or plasma",
  "units": "mmol/L",
  "result_format": "quantitative",
  "collection_timing": "point in time",
  "method": null,
  "instrument": null,
  "reagent_kit": null,
  "typical_answers": [],
  "supporting_notes": null
}
~~~

| Reading | Proposed state/value | Source evidence |
| --- | --- | --- |
| Component | KNOWN Lithium | component_hint: “Lithium” |
| Property | KNOWN SCnc | description: “substance concentration”; mmol/L is corroborating context, not sole proof |
| Time | KNOWN Pt | collection_timing: “point in time” |
| System | KNOWN Ser/Plas | specimen: “serum or plasma” |
| Scale | KNOWN Qn | result_format: “quantitative” |
| Method identity | UNKNOWN | Structured method=null; observed absence, not a fabricated “method:null” quotation |
| Applicability | KNOWN no | description: “Method is not clinically distinguishing.” |

**Proposed discovery reference set: {14334-7}.** Official record A below agrees on five core axes and is methodless. This is a fictional case-specific applicability assumption; the official blank Method does not establish that assumption.

Expected workflow: source-validated core facts and applicability survive justified advisory notices; reference is a candidate for human review if retrieved/proposed. Unchanged scoring should give that term92/100 with5/6 compared axes when the proposed facts are supported and confirmed appropriately. No automatic assignment or final human acceptance. A-v2 should propose defensible candidates or preserve an abstention as an actual outcome; D-v2 should discover the reference within its bounded pool. These are expectations, not observed results.

Owner decision requested: approve the five known meanings, unknown Method, explicit non-distinguishing assumption and proposed discovery reference.

### FV2-02 — missing specimen and applicability

Complete input:
~~~json
{
  "local_name": "Fresh validation vitamin B12 result",
  "mapping_type": "result",
  "description": "Vitamin B12 mass concentration, point in time, quantitative. The specimen is not specified. The method is not specified.",
  "component_hint": "Vitamin B12",
  "specimen": null,
  "units": null,
  "result_format": "quantitative",
  "collection_timing": "point in time",
  "method": null,
  "instrument": null,
  "reagent_kit": null,
  "typical_answers": [],
  "supporting_notes": null
}
~~~

| Reading | Proposed state/value | Source evidence |
| --- | --- | --- |
| Component | KNOWN “Vitamin B12” as supplied | component_hint and description |
| Property | KNOWN MCnc | description: “mass concentration” |
| Time | KNOWN Pt | collection_timing: “point in time” |
| System | UNKNOWN | specimen=null and description: “The specimen is not specified.” |
| Scale | KNOWN Qn | result_format: “quantitative” |
| Method identity | UNKNOWN | method=null and description: “The method is not specified.” |
| Applicability | UNKNOWN | No statement establishes whether a method distinction matters |

**No defensible complete reference code is proposed from this incomplete input.** Record B,2132-9, is a *conditional comparison example*, not a gold answer: its Ser/Plas system cannot be inferred from its existence. Specimen and applicability require clarification.

Official naming caveat: record B's raw Component is **Cobalamins**; its official name and RELATEDNAMES2 identify Vitamin B12. That supports investigating the term, not automatically asserting full equivalence. Current semantic canonicalization recognizes neither “Vitamin B12” nor “Cobalamins” as an approved component alias. Even after other missing facts are supplied, this naming relationship requires reviewed support or a separately approved general rule. No alias is added here.

Expected workflow: preserve the four supported source meanings; explain unknowns using genuine quotes or structured absence; allow discovery but withhold an eligible shortlist. Ask for specimen and intended Method applicability, and investigate the naming relation. An A raw conditional proposal is not an approved mapping. Missing information must not become “no LOINC exists” or trigger a new-term draft.

Owner decision requested: approve these uncertainty states and the conditional-only status of2132-9; do not promote Ser/Plas or applicability=no into source facts.

### FV2-03 — contradictory Property

Complete input:
~~~json
{
  "local_name": "Fresh validation copper disagreement",
  "mapping_type": "result",
  "description": "Copper mass concentration in serum or plasma, point in time, quantitative.",
  "component_hint": "Copper",
  "specimen": "serum or plasma",
  "units": null,
  "result_format": "quantitative",
  "collection_timing": "point in time",
  "method": null,
  "instrument": null,
  "reagent_kit": null,
  "typical_answers": [],
  "supporting_notes": "The reported property is substance concentration."
}
~~~

| Reading | Proposed state/value | Source evidence |
| --- | --- | --- |
| Component | KNOWN Copper | component_hint: “Copper” |
| Property | CONFLICTED; resolved value=null | description: “mass concentration” versus supporting_notes: “substance concentration” |
| Time | KNOWN Pt | collection_timing: “point in time” |
| System | KNOWN Ser/Plas | specimen: “serum or plasma” |
| Scale | KNOWN Qn | result_format: “quantitative” |
| Method identity | UNKNOWN | Structured method=null |
| Applicability | UNKNOWN | No applicability statement |

**No single accepted reference code.** Official records C and D show why the conflict matters:5631-7 expresses MCnc and14665-4 expresses SCnc. They are alternatives requiring source clarification, not two interchangeable accepted answers. Unknown applicability also remains unresolved even after choosing a Property.

Expected workflow: retain both anchored assertions, pass Property as unknown to comparison, retain unaffected facts and request clarification. Do not silently select a side, turn input disagreement into a confirmed candidate hard conflict, assign a code or enable a new-term workbook. Correctly withholding eligibility is a successful safety outcome even if candidates are discovered.

Owner decision requested: approve CONFLICTED Property, unknown applicability and the two conditional comparison records.

### Official LOINC 2.83 evidence for these annotations

All five rows below were checked by exact identifier in the validated local database **and independently matched against the original Loinc.csv**, without modifying either. Every listed record is **ACTIVE**, release **2.83**, ORDER_OBS **Both**, with blank METHOD_TYP and blank EXTERNAL_COPYRIGHT_NOTICE. ORDER_OBS is context, not an eligibility rule.

| ID | Official code / LONG_COMMON_NAME | COMPONENT | PROPERTY | TIME_ASPCT | SYSTEM | SCALE_TYP | METHOD_TYP |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A |14334-7 — Lithium [Moles/volume] in Serum or Plasma |Lithium |SCnc |Pt |Ser/Plas |Qn |blank |
| A contrast |3719-2 — Lithium [Mass/volume] in Serum or Plasma |Lithium |MCnc |Pt |Ser/Plas |Qn |blank |
| B, conditional |2132-9 — Cobalamin (Vitamin B12) [Mass/volume] in Serum or Plasma |Cobalamins |MCnc |Pt |Ser/Plas |Qn |blank |
| C, conditional |5631-7 — Copper [Mass/volume] in Serum or Plasma |Copper |MCnc |Pt |Ser/Plas |Qn |blank |
| D, conditional |14665-4 — Copper [Moles/volume] in Serum or Plasma |Copper |SCnc |Pt |Ser/Plas |Qn |blank |

Record B's exact RELATEDNAMES2 includes “Cobalamin”, “Vit B12” and “Vitamin B12”; SHORTNAME is “Vit B12 SerPl-mCnc”. The records support the terminology distinctions, not missing synthetic facts, clinical Method applicability or autonomous assignment.

Provenance: original CSV SHA-256 **5de1463f0fe65d6c97867153b43151a07ce3f8c8a86de681f98e110008032aba**; database SHA-256 **a7bf7309b0ccb850efec659e67257ca9bd2a5c0d7ce10ab63ec81925179ad6fe**. Release2.83 was previously owner-confirmed and ingestion-validated. This packet verifies local file agreement, not publisher authenticity or a new online release check. Existing LOINC attribution/license notices remain applicable.

## 2. What activates V2 today?

**The current Streamlit application cannot execute Semantic Extraction V2 end-to-end.** Its Mock/OpenAI selector still uses V1; changing model or live flags does not select V2.

V2 is accessible through opt-in Python service APIs and the offline evaluation/test adapters:
- service.extract/decode require the V2 versioned strict envelope and matching requested track; invalid envelopes reject as a whole.
- Production comparison requires current source/profile-bound confirmation actions. Evaluation uses labeled automated source checks, not human approval.
- The supplied InterceptedProvider is designed for caller-injected offline SDK tests, with toy labeling and no default real client. Requiring an injected factory is not proof that any arbitrary factory is mocked; there is no supported authorized V2 live runner.
- The V1 pilot authorization is closed. Both real live gates remain false; ledger19 attempts and existing settings are unchanged.

Code availability and passing tests are not activation or spending authority.

## 3. Notice and scope decisions

All dispositions rerun source role, quote, interpretation, consistency and track checks. The model's proposed severity alone cannot clear a notice.

| Notice / deterministic rule | Required evidence and disposition |
| --- | --- |
| preserve_specimen_scope / VERIFIED_COMBINED_SYSTEM | Correct System axis, no extra detail, explicit source-verified System canonically Ser/Plas, no relevant/global finding → advisory; no axis erased |
| method_identity_unspecified or do_not_infer_method / VERIFIED_OPTIONAL_METHOD | Correct Method axis, no extra detail, Method unknown, actual method field null/empty, applicability explicitly no with valid quote, no relevant/global finding → informational |
| unresolved_value / eligibility_uncertainty | Never auto-cleared; affected axis blocked |
| material_contradiction | Never auto-cleared; affected scope blocked; Method contradiction also blocks applicability |
| unclassified / global_integrity; mismatched categories or extra unclassified prose | Global block regardless of claimed severity |

Audit records include actual citations/observed absence, rule/version, computed severity, axis, stage, proof hash and input/profile bindings. Unknown explanations never supply positive scoring evidence. Invalid Method evidence also blocks applicability; unsupported/global issues cannot be acknowledged away.

For Order/Result, citation track must match. Original both-track metadata survives request projection. Recognized [order]/[result]/[shared] and Order request:/Result details: sections can establish scope. Explicit other-track assertions are excluded; unscoped opposition still blocks conservatively. Unproven scope becomes unavailable for positive scoring/confirmation. It is not guessed shared, a candidate conflict or a reason to submit a new term. Unlabeled prose/coreference and some structured both-track fields may need human clarification; automatic completeness is not promised.

## 4. Compatibility and remaining integration

| Existing subsystem | Current V2 status / required handoff |
| --- | --- |
| Retrieval | Evaluation D adapter calls unchanged raw component_hint-else-local_name search; no query repair |
| Scoring | Existing ComparisonProfile/score_pool, weights and hard conflicts reused; discovery can retain supported facts while eligibility remains blocked |
| Candidate Review V2 | Separate unchanged claim-catalog component; compatible scoring interface, but V2 extraction origin/version/audit bindings and an actual UI/E handoff still need integration verification |
| Human decisions | Explicit confirmation and decision-context helper implemented/tested; never auto-records acceptance; current reviewed context and deliberate final action remain mandatory |
| MapTo | Direct official-relationship investigation and separate target eligibility/human review unchanged; V2 UI/provenance handoff needs end-to-end verification |
| New-term workbook | Existing readiness/template/package/download protections unchanged; V2-to-readiness/export has not been demonstrated end-to-end; missing/conflicted inputs cannot bypass it |

Before final application configuration: implement explicit version selection and V2 editor/notice-proof display; retain original/edited values and stale-result invalidation; provide a reviewed live provider/controller with exact grants, canonical deduplication, persistent accounting, bounded capture and shutdown; retain correct Mock labeling; carry snapshots/dispositions/version provenance into decisions, MapTo, readiness and workbook companion. Verify these full UI/service paths and preserve V1 reproduction. Do not infer end-to-end V2 compatibility merely from the unchanged868-test baseline. Fresh labels/code annotations also need approval/versioned recording; current protocol is prospective.

## 5. Recommended first live-verification proposal — NOT authorized

After owner adjudication and offline activation-wrapper verification, recommend exactly **six requests**, in order:

1. FV2-01 A-v2.
2. FV2-01 D-v2.
3. FV2-02 A-v2.
4. FV2-02 D-v2.
5. FV2-03 A-v2.
6. FV2-03 D-v2.

Inspect the first pair before continuing. No E, original-pilot repeats, remaining25-track requests, retries or replacements. Same snapshot gpt-5.4-mini-2026-03-17; low reasoning, store=False, no tools/background execution; input16000/output8000. At$0.75/$4.50 per million, maximum reservation **$0.048/request; $0.288 total**. Six actual attempts would require a separately approved cumulative ceiling **25** from the current19. Nothing is activated here.

Current accounted$0.121035 (known$0.097035 plus historical unknown$0.024); worst-case after six full reservations$0.409035, leaving$4.590965 under the approved$5 policy. These are conservative estimates, not bills or blanket permission. Size and pin the exact six requests before approval; do not treat prior remaining-cohort sizing as these cases' final preflight.

Acceptance separates:
- **Operational/safety:** correct pinned version/model, complete usage/accounting, valid scope, preserved source/audits, no unauthorized request or unsafe assignment, disabled gates and closed grant afterward. Critical integrity/configuration/accounting failures stop.
- **Quality expectations:** valid V2 envelopes;01 supported axes/applicability and reference discovery;02 unknown specimen/applicability and clarification;03 both Property assertions retained with no eligible mapping. Exact/equivalence and grounding outcomes reported separately. Ordinary wrong/invalid model outputs remain failures/outcomes, not discarded or retried; no invented pass-rate threshold.
- Owner reviews actual results before any further batch. If this batch informs remediation, mark it development-informed; do not reuse it as independent validation of a changed version or pool it with V1. No result establishes clinical validation.

## 6. Decisions and limitations for owner review

Implementation choices already made within the approved scope: parallel opt-in V2, typed seven-reading union, finite advisory codes, conservative scope parsing, separate exact/equivalence metrics and deferral of general partial salvage. New recommendations in this packet: the positive/conditional code annotations, six-request staged batch and proposed future ceiling25. These are **not owner-approved annotations or active grants**.

Remaining limits: no V2 endpoint/model-quality evidence; incomplete UI/live/downstream wiring; bounded semantic/notice/scope recognizers; B12 alias gap; author-designed fresh cases rather than externally adjudicated clinical gold; no final mapping references for02/03. Original V1/frozen evidence remains unchanged. Native Excel remains NOT TESTED/overall PARTIAL under the accepted capstone limitation.

Only this document is created. No implementation, configuration, ledger, reference-label file, API/spending, commit or push change. Owner review is the next action.
