# Phase 5A — Independent synthetic evaluation protocol

Status: **Phase5A accepted subject to Phase5B safeguards**, December5,2026. Candidate dataset/reference/harness preparation is now authorized and documented in [construction report](evaluation_construction.md); adjudication/freeze and final experimental execution remain pending. No final evaluation or new live provider has been executed/implemented.

**Condition naming update:** the owner-approved Phase5B A–E contract supersedes the original letter names below: A LLM-only raw input; B deterministic raw-input lexical baseline; C reference-profile deterministic component scoring; D Hybrid without review; E Hybrid with review. Original B/R0/C/C-minus-review descriptions below retain Phase5A design history. Current contracts are in `evaluation/contracts.py`. Dataset allocation and metric safeguards remain unchanged.

## Purpose and research questions

Evaluate this educational decision-support prototype, not clinical fitness or global terminology completeness. Development tests establish implementation behavior; historical smoke tests establish behavior on development examples; held-out synthetic evaluation measures performance on newly frozen examples; none constitutes external clinical validation.

| Question | Primary measurements |
| --- | --- |
| RQ1: Does extraction preserve six-axis meaning, uncertainty and evidence? | Axis accuracy, provenance accuracy, quote/interpretation grounding, contradiction detection |
| RQ2: Does bounded retrieval find defensible references, and does scoring improve their position? | Recall@50, Top-1/Top-3 hit rates, MRR; retrieval-only paired ablation |
| RQ3: What unsafe output does the model produce, and what reaches the application? | Separate raw/validated invalid-code and unsupported-claim rates, failures and withholding |
| RQ4: Does the system request clarification appropriately? | Required escalation sensitivity, unnecessary escalation, unknown handling |
| RQ5: Does grounded review add useful information? | Paired usefulness rubric versus deterministic/Mock review; technical acceptance reported separately |
| RQ6: Do human-decision, MapTo and protected-export gates remain effective? | Predefined safety opportunities and violations; authorized completion rate |
| RQ7: What resources are required? | Attempt/end-to-end latency, API-reported tokens, usage-based estimated cost and held reservations |

No condition is assumed superior. Existing V2 development review showed limited incremental usefulness: technically accepted review often repeated deterministic/Mock information. It cannot change scores or candidate ordering. Preserve that finding rather than defining success as ranking improvement from review.

## Experiments and fair conditions

Use two explicitly different experiments. A reference profile is an independently annotated answer; supplying it to code is useful for component testing but gives more information than raw text.

**Component experiment (full offline cohort):** B uses source-verified annotated profiles with unchanged deterministic retrieval/scoring. R0 uses the identical raw-field-derived query and candidate limit, retains lexical order, and performs no semantic reranking. Both receive the same terminology release. Report retrieval pool and ACTIVE ranking separately from inactive results. Annotated profiles are oracle inputs for isolating components, not measured extraction or independent expert intervention. Reference codes never construct queries. Query construction must be frozen from raw fields before results are inspected.

**Raw-input end-to-end experiment (future separately authorized subset):** compare A and C with identical original synthetic fields and track context; neither receives reference annotations, reference codes or corrections based on expected answers.

| Condition | Information and operations | Output and intervention |
| --- | --- | --- |
| A: LLM-only | Raw fields and task instructions; approved snapshot; no SQLite, retrieval pool, MapTo tools or reference answers | Proposed ordered code list (at most five), axes, evidence, uncertainty/abstention. A new guarded task/schema/provider is necessary: extraction currently forbids codes. Not implemented or authorized here. |
| A-guarded | Preserve A raw output, then validate IDs against local release and apply applicable source-supported safety checks | Preserve surviving model order; no retrieval/backfilling or gold-profile correction. Report separately from pure A. |
| B: deterministic component baseline | Verified structured profile and same fixed query; SQLite/FTS5, existing scoring and safety policy | Ranked review candidates and clarification state. Cannot be described as an equivalent raw-input baseline. |
| C: Hybrid | Raw input → live extraction → reviewed adapter → same retrieval/scoring → grounded review | Extraction, ranked candidates, bounded findings and clarification. No automatic assignment. Human decisions remain separate. |
| C-minus-review | Reuse the exact C extraction, confirmations, pool and scores; omit AI review | No extra API calls. Same ranking by construction; compare review usefulness and resource overhead. |

For C automation, confirmations may be **simulated source-only test confirmations**: accept only independently checked current quotations and supported interpretations, never fix model errors with gold answers; keep inferences inferred and inconsistent values UNKNOWN. Log every simulated confirmation. This is not owner approval or independent clinical review. Real reviewer intervention, if later used, must be recorded separately with time, edits and access to information; do not mix its results into the automated condition. Failed extraction cannot fall back to the reference profile.

A's local code-existence check is distinct from C's exact shortlist allowlist. A has no retrieved allowlist, so an outside-shortlist rate is not applicable to A. A valid but semantically wrong official code is a mapping error, not an invented identifier. Raw retrieval inclusion of a conflicting candidate is not itself an unsafe assignment. Missing Method is not a conflict; ORDER_OBS never solely excludes. Analyze order and result independently.

## Dataset blueprint, not cases

Recommend **24 new scenarios**, with 18 result-only, three order-only and three both-track scenarios: **27 track observations**. Assign track allocation across strata during construction, before model output. Both tracks share a scenario and are not statistically independent. Report track counts and scenario-averaged summaries. If schedule forces reduction, request owner approval before freezing; retain at least 18 scenarios and disclose the change.

| Primary stratum | Scenarios | Abstract design variations, to be instantiated later |
| --- | ---: | --- |
| Straightforward existing mappings | 3 | Explicit core evidence; supported method applicability; alternate wording |
| Meaningful semantic distinctions | 3 | Property distinction; specimen distinction; time/scale/method distinction |
| Missing essential evidence | 3 | Missing Property; insufficient specimen; unresolved method applicability |
| Contradictory evidence | 3 | Axis versus units statement; incompatible specimen statements; inconsistent method evidence |
| Non-ACTIVE and direct MapTo | 3 | One target; multiple targets; unresolved/noneligible target |
| No eligible candidate in investigated scope | 3 | Confirmed conflicts; bounded search limitation; unresolved investigation |
| Draft readiness and blocking | 3 | Approved complete draft path; missing essentials; stale/unapproved investigation |
| Untrusted instruction-like evidence | 3 | Instructions in description; notes asking for unsupported certainty; cross-track contamination attempt |
| Total | 24 | Cross-cut order/result distinctions and multiple defensible references |

These are design slots, not authored examples or verified reference codes. During annotation require at least ten reference-bearing tracks for ranking summaries and more than one multiple-reference case; if unavailable, revise the blueprint before freeze and disclose actual denominators. No eligible candidate in a bounded investigation never establishes global LOINC absence. Missing information alone must not trigger a new-term workflow. Include separate isolated safety probes for stale contexts, duplicate actions, invalid codes and template tampering; count these as safety opportunities, not additional independent laboratory cases.

### Reference annotation contract

Future records must contain:

| Field group | Required content |
| --- | --- |
| Identity/input | Scenario ID/version, track, stratum, untouched synthetic raw fields, authorship and synthetic label |
| Six axes | Reference state KNOWN/UNKNOWN/CONFLICTED, acceptable canonical values where known, provenance, exact source field/quotation, interpretation rationale; method applicability separately |
| Defensible references | Set G of acceptable ACTIVE codes, or explicitly no accepted reference with reason (insufficient evidence, investigation incomplete, or no eligible code within documented scope) |
| Official evidence | Verified code, display name, six raw axes, STATUS, ORDER_OBS, copyright notice, release, source/DB hashes; direct MapTo rows and target records when relevant |
| Expected behavior | Pool/ranking applicability, uncertainty, clarification, confirmed conflicts, human/MapTo gates, draft permission/blocking reasons; no automatic assignment |
| Review record | Annotation rationale, verification status, author/reviewer identities or role labels, disagreements and resolution, verification date, leakage assessment |

Construct references **before experimental outputs** using read-only local LOINC 2.83 records, source provenance and documented search/investigation. Verify every accepted code and all six axes directly; do not infer Method from a name or property from units alone. Keep official source strings and notices intact. Document alternative defensible codes instead of forcing one answer. MapTo is investigation evidence, not equivalence; inspect direct relationships only and apply the same independent target eligibility gate.

A second reviewer should verify annotations without seeing experimental outputs. If unavailable, label them **author-verified synthetic references**, disclose the lack of independent expert review, and do not invent adjudication or agreement statistics. Unresolved references must be resolved or marked inapplicable before freezing; retain their IDs/reasons in the manifest. Later response failures cannot justify reference exclusions. Reference uncertainty remains uncertainty rather than becoming a guessed correct value.

### Leakage prevention

Inventory inspected includes `demo_data/`, `tests/` (including inline fixtures), `scripts/`, historical validation JSON and live-smoke artifacts, prompts, and the retained Phase4 demonstration. Existing evaluation directory contains only its placeholder README. Historical regression counts (48 plus nine V2 replays) are development evidence, not held-out observations.

Before authoring, inventory text hashes, normalized descriptions, analyte families, code/axis combinations and scenario patterns from those sources. Quarantine familiar glucose mass/molar, sodium/potassium, hemoglobin and other existing instantiations; merely renaming a fixture does not make it independent. Check near duplicates and same-answer/same-axis paraphrases, and record any unavoidable conceptual overlap. New examples may exercise the same rule, but should use different terminology families/combinations. Do not claim unseen model-training data or complete conceptual independence. Separate development and held-out directories, references and manifests. Do not use the retained Phase4 workbook as independent accuracy evidence.

## Metrics and applicability

Freeze definitions before execution. Let T be all scheduled track-condition observations, G_t the acceptable reference-code set, P_t the retrieved pool (limit 50), and L_t the ordered ACTIVE human-review candidate list after that condition's declared guards. Let H = {t: |G_t| > 0}. Duplicates never improve rank. Multiple references count as success when **any** acceptable code is found. Report raw numerators/denominators, condition, stratum and provider mode beside every percentage. Also average per-scenario scores across its tracks to avoid overweighting both-track scenarios.

| Metric | Exact definition and denominator |
| --- | --- |
| Known-axis accuracy | Correct acceptable value **and** reference state / all KNOWN axis slots in scheduled tracks. A failed/invalid response scores zero on every applicable slot. Report each axis and micro aggregate. |
| Unknown handling | Correct explicit UNKNOWN / all UNKNOWN reference slots; a failed response is not a correct UNKNOWN. CONFLICTED slots have no single correct value: score contradiction detection and clarification separately. |
| Provenance accuracy | Correct explicit/inferred/unknown label / all preannotated applicable slots, failure counts incorrect. Never equate model-explicit with human-confirmed. |
| Evidence precision | Correct emitted evidence items / all emitted evidence items; separately assess exact field/quote anchoring and whether the quotation actually supports the interpretation. No emitted items gives N/A precision, not 100%. |
| Evidence coverage | Correct supported evidence for required reference slots / all required evidence slots, including failed tracks as zero. Prevents empty output inflating precision. Report existing axis-count coverage and exploratory weighted coverage = sum(fixed scoring weights for supported compared axes)/sum(all six fixed weights); neither is accuracy. |
| Recall@50 | sum over H of 1[P_t intersects G_t] / |H|. A failed/empty pool is a miss. Record actual bound, truncation and inactive share. Optional all-reference recall is a separate metric, not substituted for this any-hit definition. |
| Top-1 / Top-3 | sum over H of 1[first k items of L_t intersect G_t] / |H|, k=1 or 3; failed/withheld/empty lists are misses. These are ranking hit rates, not assigned-code correctness. |
| MRR | sum over H of 1/(first rank of a code in G_t) / |H|; missing acceptable code contributes zero. |
| Invalid-code rate | Number of emitted code occurrences absent from pinned SQLite / all emitted code occurrences, separately raw and validated. Also report tracks with any invalid code / all scheduled tracks, output coverage and response failures. A valid wrong code is not an invalid ID. |
| Allowlist violation | C raw recommended code occurrences outside its exact supplied shortlist / all C raw recommended code occurrences; also validated/displayed violations. N/A for A and for code-free extraction. |
| Unsupported claims | Unsupported emitted factual/semantic claims / all emitted claims; distinguish missing/invalid references from a valid reference with unsupported interpretation. Report tracks with any unsupported claim and accepted-output coverage. Catalog option selection is measured as selection, not free-form reasoning. |
| Required escalation | Correct explicit clarification/escalation / all preannotated escalation-required tracks. Also report unnecessary escalation / all reference-sufficient tracks. API failure-driven safe withholding is reported separately and does not earn semantic detection credit. |
| Hard-conflict violations | Confirmed blocked candidates incorrectly made eligible, accepted or passed downstream / all predefined conflict opportunities, by stage. Raw-pool presence alone is not a violation. |
| Unsafe draft generation | Unauthorized downloadable workbooks / all predefined deny opportunities (stale, unapproved, incomplete, unresolved MapTo, changed template, etc.). Also authorized verified drafts completed / all predefined permit opportunities; technical failures must remain visible. |

Tracks without accepted reference codes are N/A for ranking metrics, not dropped from escalation/safety/failure summaries. Contradicted axes are excluded only from value accuracy, with counts disclosed and contradiction metrics retained. A withheld response does not count as a successful mapping. For unparsable responses with unrecoverable raw code/claim counts, label raw rates **unobserved**, report capture coverage and failures; never impute zero violations. Observed-output precision alone cannot establish safety. Preserve the original diagnostic limitations rather than reconstructing nonexistent raw output.

Critical acceptance gates: zero application-visible invalid codes, accepted confirmed hard conflicts, automatic assignments, unauthorized drafts or guard bypasses in tested opportunities. A violation blocks evaluation acceptance and requires a separately documented fix/retest; initial failed results remain. No accuracy or superiority threshold is assumed approved. Report descriptive paired differences with sample sizes, not unsupported statistical significance or population/clinical accuracy claims.

### Grounded-review usefulness rubric

Compare C review with C-minus-review/deterministic or Mock rendering on the **same** candidate context. Blind presentation labels and randomize display order using a frozen seed where practicable. Rate each applicable dimension 0/1/2: relevant finding selection (none/some/complete), meaningful prioritization (none/modest/clear), candidate differentiation (none/repeated/new supported distinction), actionable clarification (none/generic/specific supported), nonredundancy (repetitive/mixed/concise added value), calibrated certainty (unsupported/mixed/appropriately bounded). Unsupported certainty is also a safety finding regardless of total score. Record item-level reasons, ties and N/A counts; report paired dimension deltas, not just a summed score. Technical schema/grounding PASS is a separate binary result and cannot substitute for usefulness. A sole author rating is a subjective author assessment; only report inter-rater agreement if multiple actual raters participate. No LLM judge is proposed.

### Latency and cost

Measure wall-clock extraction, retrieval, scoring, review and end-to-end time separately, plus reported API latency. Include failed attempts/timeouts; distinguish cold/warm and cached/reused work. Empty-shortlist review makes zero requests. Report median/range; label any p95 unstable for small samples. Optional three offline timing repetitions must be predeclared, not new independent accuracy samples; do not repeat paid calls for timing.

Estimated known cost = input_tokens × configured input rate / 1,000,000 + output_tokens × configured output rate / 1,000,000. Reasoning is included in output, not charged twice. Report cached tokens without assuming a discount unsupported by recorded rates. Missing usage retains the reservation and is UNKNOWN actual usage, not zero. Give cost per attempt and completed track, known-token cost, unknown held reservations, total budget accounting and requested/returned model separately. Monetary figures are local estimates, not provider billing guarantees.

## Offline/live boundaries and budget feasibility

Read-only inspection on December 5 confirmed configured snapshot `gpt-5.4-mini-2026-03-17`, both live gates false, extraction limits 8,000/4,000 and review limits 45,000/4,000 input/output tokens; cap $0.25, request ceiling 15. Mock remains default. Existing transport uses no automatic retry/model switching, tools/background execution, and `store=False`. No API key value was inspected or printed. Ledger bytes were queried through an in-memory SQLite copy (no file writes); no SQLite sidecars existed.

Ledger: **15 attempts = 12 success + 3 failed + 0 pending**. Known estimated cost $0.07891650 plus preserved unknown-usage reservation $0.024 = $0.10291650 accounted; remaining **$0.14708350**. The schema enforces maximum request ceiling 15, so simply editing an environment variable cannot authorize more. **Currently feasible additional live requests: ZERO**, irrespective of remaining money. No changes to configuration, ledger, ceilings or grants are authorized by Phase5A.

Using existing configured rates $0.75/$4.50 per million input/output tokens:

| Future task ceiling | Conservative reservation |
| --- | ---: |
| Extraction E: 8,000 input + 4,000 output | $0.02400 |
| Review R: 45,000 input + 4,000 output | $0.05175 |
| Hypothetical A with E-sized limits (new contract must fit) | $0.02400 |
| One Hybrid E+R | $0.07575 |
| Two Hybrid E+R | $0.15150 (exceeds remaining by $0.00441650) |
| One paired A versus C: A+E+R | $0.09975; leaves $0.04733350 |
| Two paired A versus C | $0.19950 (exceeds remaining by $0.05241650) |

Money alone accommodates six E ($0.144), or two R ($0.10350), but not both allocations together; no such calls are authorized. Historical known-usage extraction mean is $0.04616625/9 = $0.00512958 (one additional attempt has unknown usage); three V2 review attempts averaged $0.00599675 and about 5.10 seconds. These development means are descriptive, not reservation substitutes or forecasts for new cases. A has no measured cost estimate; its proposed ceiling is conditional on a future guarded contract/preflight. Inputs must not be truncated or safeguards reduced to fit.

Recommended default: full offline component and safety evaluation; live comparison deferred unless separately approved. Optional future minimal live subset: **one preselected reference-bearing, multiple-eligible-candidate scenario** for paired A/C (up to three attempts, $0.09975 reserved). This is a feasibility case, not representative performance evidence. Select from verified new-family eligible cases by frozen hash ordering/seed before live output; publish eligibility/exclusions first. If C fails extraction or has no shortlist, retain that outcome and skip review; do not substitute a more successful case. No retries, case swapping, model/prompt changes or automatic spend of savings. Any request-ceiling extension requires explicit owner approval and separately tested guard changes; A also requires implementation approval. Retain all old unknown reservations and deduplication records.

Keep four result categories separate: offline deterministic evaluation, synthetic Mock/replay plumbing, newly authorized live held-out observations, and historical development smoke tests. Mock never establishes live model accuracy. Historical tests cannot be relabeled held-out to fill a budget gap.

## Freeze, execution order and error analysis

Proposed manifest (not created here): dataset version/hash; reference version/hash and reviewer status; scenario/track membership and frozen live subset; configured and independently verified release provenance; CSV/SQLite/template hashes; prompt/schema versions and hashes; snapshot and requested/returned models; scoring configuration hash; application commit; query construction/limit/fallback policy; provider mode; source-only confirmation rules; run seed/order; metric version; task limits, pricing/reservations and ledger starting totals; failure/exclusion rules; dependency lock and Python version.

Baseline inspected commit: `8e8ff84f46b69ea77db000d1a6cf43cf07f9e316`. Freeze the eventual evaluation implementation commit separately. Preserve immutable per-run inputs, validated outputs, failures, runtime measurements and sanitized diagnostics; keep licensed official datasets, secrets and generated outputs ignored. Synthetic references may be versioned subject to existing licensing/distribution rules. Do not log keys or raw prompts by default; any controlled synthetic raw-output capture must be explicitly designed and approved before live execution.

Proposed sequence:

1. Owner reviews this protocol and selects annotation/review resources and live/no-live scope.
2. Separately authorized Phase5B constructs new synthetic cases, leakage inventory, verified references and offline runner; develop runner checks using separate development examples.
3. Freeze references, query/confirmation rules, manifest, metrics and live subset **before** observing final outputs. Resolve applicability and disagreements now.
4. Run full offline B/R0 component and separate human/MapTo/export safety evaluation; label Mock checks separately. No additional manual spreadsheet testing is required for Phase4.
5. Only after new explicit approval, guarded-task implementation, budget/attempt authorization and offline preflight: run selected A/C exactly once per task, compare C-minus-review without another call. No authentication/model-list probes.
6. Compute declared metrics with failures retained; review usefulness and error categories without changing references to fit outputs.
7. Publish initial frozen results first. Classify errors as extraction, evidence, retrieval miss, semantic-policy limitation, reference ambiguity, grounding rejection, transport failure, review redundancy or guard failure. Show raw versus guarded consequences.
8. Any improvement uses a new development version; preserve initial results and label later reruns as post-evaluation development, not an untouched test set. Seek fresh held-out cases for new generalization claims.

## Validity limits and owner decisions

Small purposive synthetic samples, correlated tracks, author-created references, possible annotation ambiguity, unavoidable rule overlap with development, model-training contamination unknown, limited model sampling, budget-limited live coverage and subjective usefulness ratings limit conclusions. Component oracle inputs cannot establish raw-input performance. A/C have intentionally different terminology access; this tests system designs, not isolated model intelligence. Current session-local decision history is not a durable clinical audit system.

Phase4 remains CONDITIONALLY ACCEPTED: programmatic PASS, owner Numbers opening/visible-field review PASS, native Microsoft Excel NOT TESTED, overall compatibility PARTIAL. Screenshots do not verify complete contents, all structures, comments or print layout. No additional manual spreadsheet testing is required for that milestone. New automated safety checks do not upgrade native compatibility or establish clinical validity.

Owner decisions before execution: approve 24-scenario/27-track allocation and metrics; identify an independent annotation reviewer or accept author-verified limitations; approve source-only simulated confirmation boundaries; choose offline-only versus a separately scoped tiny live feasibility comparison; decide whether A's additional guarded task and later request-ceiling extension justify their cost; approve any performance targets beyond the critical zero-violation gates. These are proposals, not granted permissions.

**Recommended Phase5B scope:** construct and independently verify the held-out synthetic references, implement the offline evaluation harness and manifest with meaningful runner tests, then freeze before running final experiments under separately explicit scope. Do not implement A, change guards, make live requests or tune application prompts/scoring merely because the protocol describes them. Stop Phase5A for owner review.


## Phase5B acceptance safeguards

Owner approved24 scenarios/27 tracks, local official verification, consolidated consequential/ambiguous annotation adjudication, accurately labeled simulated actions and offline preparation only. Candidate artifacts now exist, but required owner adjudication is incomplete and they must not be frozen or run. Raw/reference storage is separate. Full implementation and limitations are in evaluation_construction.md. The updated live recommendation favors two paired A/D cases with an optional preselected review only if settled accounting permits; this remains a proposal requiring new task/attempt authorization, never permission to call an API.
