# Phase 2A-1 structured extraction design

AI-Assisted LOINC Mapping System — November 27, 2026 (America/Denver).
This increment is offline Mock Mode only: no live model, API client, key, external
API call, additional dependency, workbook generation or code assignment.

## Workflow and responsibilities

Laboratory input → provider reply → structured response validation → quoted-evidence
and consistency checks → visible editable summary → explicit human review →
evidence-preserving adapter → unchanged local retrieval and deterministic scoring.
Retrieval is still lexical; scoring is still the Phase 1C experimental policy.
Neither an extracted profile nor a review shortlist is a final mapping approval.

The existing `AssayInput`, `EvidenceItem`, `AssaySemanticProfile` and `SemanticProfiles`
models are reused. Input strings and quoted evidence now preserve original spacing
and characters rather than silently trimming them; required names/descriptions
still reject blank-only values. Existing scoring contracts are not duplicated.

## Structured contract versus factual correctness

`ExtractionResponse` extends `SemanticProfiles`. It requires exactly the requested
order/result tracks and exactly one evidence record for each of six axes. Each
axis value must agree with its evidence record. Known values require a source and
quote; inferred values require an additional rationale. Unknown axes have null
values without invented evidence. Codes/code-like identifiers, recommendation
fields and human-confirmation fields are not allowed in provider content.

Profiles also contain missing information, ambiguities, contradictory evidence,
warnings, clarification questions and method applicability. `MethodApplicability`
records yes/no/unknown, explicit/inferred/unknown provenance, source, supporting
text and inference rationale. An unspecified method does not imply a clinically
non-distinguishing method.

The generated [JSON Schema](extraction_schema.json) documents the API-facing
contract. Cross-field relationships still require Python validation; a future
API's schema enforcement cannot replace those checks. Valid JSON proves structure,
not evidence integrity, correct interpretation, clinical truth or human confirmation.
A model reporting an explicit value is not an independent verification of that value.

## Provider abstraction and prompt

`LLMProvider.extract_semantics(AssayInput) -> ProviderReply` is a small Protocol.
The reply carries raw JSON content and controller-owned provider/mode/prompt metadata.
The extraction boundary parses and validates the content and binds a serialized
copy to the original input. A future OpenAIProvider can implement the same interface;
none is implemented or instantiated in this increment.

`MockLLMProvider` returns fixed, explicitly synthetic fixtures from
`demo_data/extraction_cases.json`. The selected case must match the complete input
fingerprint. Edited/unsupported input is refused rather than given a canned unrelated
answer. Fixtures include shape-valid but semantically incorrect responses, an invalid
response and an unsupported case to test safeguards. This is deterministic playback,
not NLP, actual AI generation, accuracy measurement, or proof of future model safety.

`prompts/semantic_extraction_v1.txt` is version controlled. `extraction_prompt.py`
assembles a system instruction, JSON-serialized input as user DATA, and the response
schema without any API call. It separates quotes from reasoning, forbids codes and
approval claims, preserves modifiers, keeps tracks separate, prohibits generic-blood
and missing-time assumptions, and requests contradictions/clarification questions.
Instruction-like descriptions/notes remain data. Mock tests do not establish that
a real model is immune to prompt injection; live adversarial tests remain future work.

## Evidence validation

`evidence_validation.py` verifies source-field existence and quote occurrence in
that exact original field. Matching uses NFKC Unicode normalization, case folding
and whitespace collapse for comparison only. Original input/quotes remain intact.
A quote from typical_answers must occur inside one actual item; quotes cannot be
assembled across separate answers or fields.

Explicit assertions have bounded source-role checks: instrument/reagent names do
not prove Method, units alone do not prove Property, and unrelated metadata cannot
establish a clinical axis. Known aliases or literal values must support recognized
explicit interpretations. Inference rationales are required but cannot be proven
correct by their mere existence. Unrecognized explicit interpretations, fabricated
quotes, obvious hidden negations and omitted adjacent component modifiers are
flagged for clarification. This is not general semantic entailment or complete
modifier detection.

## Consistency rules and limits

`consistency.py` is a separate bounded layer. It recognizes limited positive
statements/codes in original fields and compares them with extracted/reviewed claims:

| Family | Recognizable contradiction | Handling |
| --- | --- | --- |
| Property | Explicit mass concentration/MCnc versus substance or molar concentration/SCnc | Confirmed contradiction when assertions are explicit/unqualified |
| Scale | Explicit quantitative/Qn versus ordinal/Ord | Confirmed; numeric alone is only a possible clue |
| Specimen | Listed disjoint whole-blood, fraction, urine or CSF assertions | Confirmed only within the bounded table; generic blood remains unresolved |
| Time | Explicit Pt/point-in-time versus a 24H statement | Confirmed coded-meaning disagreement; no default Time or actual-duration conversion |
| Method applicability | Explicit clinically distinguishing versus not clinically distinguishing statements | Require clarification; withhold applicability and Method from confirmed scoring evidence |

Unit clues (mg/dL, mg/L, mmol/L, mol/L) can flag a **possible** Property inconsistency,
never independently prove a Property. Qualifiers/negations and mixed both-track
contexts downgrade recognized disagreements to possible inconsistencies where
supported by the narrow rules. Complex narratives, alternate valid specimens,
negation scope, cross-track context and unlisted wording are not generally understood.
False positives/negatives remain possible. No clinical validation is claimed.

Issues contain severity, rule ID, affected axis, explanation and conflicting source
text. Both confirmed contradictions and possible inconsistencies withhold affected
assertions from confirmation. They are NOT official-candidate hard conflicts.
The adapter passes affected values as UNKNOWN, so a contradictory model assertion
cannot become a confirmed conflict against a real LOINC candidate.

The Phase 1C manual fallback uses the same relevant consistency guard before
scoring. It can validate entered assertions against their supporting text, but it
has no independent original-input artifact to anchor arbitrary manual citations.
Its remaining limits are explicit; no claim of comprehensive factual verification.

## Human review, corrections and stale results

`ExtractionSnapshot` keeps original input and validated original extraction as
serialized copies. Editing a returned profile cannot mutate the original snapshot.
`ReviewedProfile` is separate controller state, never provider-authorized output.

All six values are immediately visible/editable; evidence/source/rationale is in
expanders. Each value starts unconfirmed, even when the mock reports it explicit.
Changing a value clears its previous source, quote, rationale, provenance and
checkbox. Editing evidence clears confirmation. The reviewer must explicitly
review the current value and evidence before it can pass as confirmed.

Confirmations bind the input, original extraction, track, current value and current
evidence with a content hash. This is stale-data protection, not authentication or
a clinical signature. The adapter revalidates fingerprints, track, schema, evidence
and contradictions every time. Source changes require fresh extraction/review;
profile/evidence/query/config/database changes invalidate applicable saved results.
Both tracks have independent state. Original and edited values remain inspectable.

Unconfirmed, invalid or contradictory assertions become UNKNOWN. Reviewed inferred
values stay inferred and cannot satisfy Phase 1C explicit-core eligibility. Only
human-reviewed explicit, supported method applicability can enable the optional
method-name exemption. Provider ambiguities/warnings require acknowledgement;
unparsed reported contradictions also require an explicit review disposition.
A disposition note never overrides the bounded validation checks.

The proposed retrieval query is visible and editable before search; it is a search
aid, not semantic evidence. The same retrieval/scoring functions execute afterward.
The renderer makes a minimal safe distinction for insufficient/unresolved evidence,
without adding a final decision engine or any submission workflow. Missing
information alone cannot start a new-term request.

## Phase 1C finding status

| Finding | Phase 2A-1 disposition |
| --- | --- |
| SCnc accepted with mass-concentration support | Bounded shared consistency guard implemented and tested for provider, human correction and manual fallback; general NLP consistency remains unproven |
| Hidden semantic entry locations | Visible mock-populated editable six-axis summary implemented; manual fallback values also moved outside evidence expanders; browser review pending |
| Strong/potential/hard-conflict classification | Broader taxonomy remains future workflow work; existing shortlist/withholding/hard-conflict records retained |
| Insufficient information versus no defensible match | Minimal renderer guard for safe integration implemented; broader decision/submission eligibility policy remains future work; no submission workflow exists |
| Weighted evidence coverage | Still an evaluation consideration; original axis-count coverage unchanged |
| Repeated warnings | Broad refinement deferred; required safety and mock labels retained |

## Remaining live integration work

Before Phase 2A-2 live calls: obtain explicit model/spending approval, implement an
OpenAIProvider using the installed SDK, verify current selected-model structured
output compatibility, and add mocked SDK/error/retry/usage-budget tests. Keep the
same validation/review adapter, no raw prompt logging, no automatic assignments,
no full-database prompts, and no changes to deterministic hard-conflict authority.
No live credentials or API usage are required to test this foundation.
