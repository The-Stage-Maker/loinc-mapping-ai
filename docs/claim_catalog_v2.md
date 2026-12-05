# Claim catalog v2 — offline contract improvement

Current status: one actual v2 synthetic positive control accepted; final broader verification pending. Earlier offline sections preserve their dated baseline. See the live-results section below.
December 4, 2026, America/Denver. **No live request or spending.** No accepted live candidate review exists yet. Historical v1 first failure remains UNKNOWN; the separately authorized repeat remains rejected at GR.REFERENCE_UNKNOWN. This new contract is a distinct experiment, not an identical repeat or retrospective repair.

## Verified weakness versus hypothesis

The v1 glucose conflict context exposes26 evidence references,46–59 characters each. The model must select a comparison/claim type and independently attach an exact candidate/axis/track/source identifier from a separate dictionary. Local evidence is repeated in each candidate's six comparisons; rule URLs and scope prefixes repeat. The v1 transport schema permits arbitrary strings in evidence_refs (only list length constrained), so its two actual responses could pass shape validation before grounding rejection. Conditional source-kind/null-axis rules are enforced locally rather than exhaustively enumerated in the prompt/schema.

These are verified contract properties. Whether long IDs, formatting ambiguity or a model copying error caused the observed unknown reference is **unproven**: the rejected string was not logged. The original historical failure cannot be diagnosed from the later failure. No claim that v2 improves actual model accuracy is supported by offline tests.

## Smallest chosen extension

Reuse the unchanged ScoringReport → v1 ContextSnapshot builder and reviewed-adapter/scoring policy. `build_catalog` creates a **claim_catalog_v2** packet and frozen local source bindings; existing v1 code, prompt, saved schema, smoke reports and actual live outcomes remain available. New prompt: `prompts/candidate_review_v2.txt`. Dynamic native strict output schema title: **OpenAIClaimSelectionV2**. No new framework, retrieval/scoring algorithm or dependency.

Supported candidate/track-specific options are derived from actual comparison states, points/coverage, supported Method applicability, verified exclusions and hard conflicts. Eligible-pair options cover actual differing official axes, without superiority. Clarification options cover exactly the existing unresolved topics. Each14-character ID has a track marker, short semantic scope digest, role and stable ordinal, such as `r0123abcd-c001` (illustrative, not an actual selectable ID). The full context identity and local bindings also scope each response; short handles are not a production authorization system.

IDs are stable for unchanged substantive context and disjoint across order/result. The wire context identity binds packet content, source workflow revision and contract version. Frozen snapshots store serialized strings; each property returns a detached copy. A model receives the compact packet, not the private v1 expansion map or entire database. Every catalog option is grounded in existing controller facts; comparison options beyond the ten-selection output cap are also verified in bounded batches during construction.

## Previous versus revised contracts

| Area | v1 historical | v2 active |
| --- | --- | --- |
| Generated content | Claim kind + axis + independently authored evidence reference | Selection of pre-bound option IDs |
| Identifier shape | Long scope/candidate/axis reference strings | Concise14-character, scoped option handles |
| Allowed IDs on wire | Arbitrary string | Context/candidate-specific Literal enums/consts |
| Candidate combinations | Checked locally | Nested schema alternatives constrain each code to its own IDs; checked locally again |
| Augmentation | Repeated local evidence and URLs in comparisons | Profile once; candidate raw fields once; shared rule/source registry; comparison pointers |
| Prioritization | Claim list order, pair differences, required topics | Selected finding subset/order, important difference subset/order, required topic priority |
| Render/authority | Controlled text, fixed facts | Same: deterministic wording/facts and human approval |

The new output contains context_id, track, controller outcome, per-candidate claim_ids, optional excluded discussions, comparison_ids, clarification_ids and required human-review flag. It has no free-text explanation/question, evidence-reference, assignment, score-edit or status-edit field. Output identity is locally checked. The SDK schema constrains tracks/outcomes/codes and claim IDs; the root context identity is a string checked exactly by the local validator.

## Dynamic schema compatibility and validation

Use installed Pydantic create_model/Literal/Union and OpenAI SDK2.54.0 strict-schema conversion. Eligible/excluded candidate variants bind each code to its own finite selection enum, using nested anyOf where needed. Empty categories have maxItems0 rather than an invalid empty enum. Required coverage/count bounds are encoded where possible. Duplicate items and complete eligible/topic coverage still require local checks.

Offline tests verify generated schemas equal the installed SDK's native formatter, including multiple-candidate alternatives and independent context schemas without cache leakage. Intercepted real SDK HTTP confirms the actual serialized request uses that schema and safely acquires response usage before validation. **This verifies local SDK compatibility, not server acceptance or live-model quality.** Future API acceptance remains an explicit test gate.

Every ID is checked locally for presence, role and candidate scope. Unknown/cross-track IDs and incompatible combinations fail; nothing is repaired. Known IDs expand only through immutable local bindings into the existing v1 response validator, preserving all its axis-state/source checks, immutable conflicts, required candidate coverage, topic requirements and no global absence/assignment policy. The adapter is deliberate resolution of selected options, not substitution for invalid citations. v1 validators remain a second grounding boundary. No original validation condition was relaxed.

New diagnostics GR.CATALOG_UNKNOWN/SCOPE/DUPLICATE supplement the23 historical rules. They retain only allowlisted, known selection IDs/roles/claim enums, candidate/track/locations and controlled metadata. Unknown arbitrary IDs are omitted. Shape failures retain existing earlier-stage diagnostics. Available usage settles rejected requests; no Mock fallback/retry, raw-response logging or new audit grant.

## Meaningful model responsibilities and limits

A real model can choose a useful subset of supported findings, emphasize decisive semantic distinctions over repetitive point facts, choose important differences between eligible candidates and prioritize supplied clarification needs. Different valid subsets/orderings are accepted and rendered in that order. The shortlist's numerical ranking is unchanged; candidate presentation keeps deterministic order. Context data and official terminology remain untrusted data, not instructions.

The catalog does not independently discover new clinical equivalences or permit unsupported prose. Grounding correctness and wording are application responsibilities; salience, useful emphasis and comparison selection are future model-quality questions. Controller outcome and required unresolved topics must be retained. Under current eligibility policy many missing-information profiles have no eligible shortlist; those receive deterministic clarification with **zero provider calls**, so no live clarification performance is claimed. Mock intentionally selects supported options deterministically and is labeled simulated; it is not measured generative analysis. Independent tests use small, differently prioritized subsets rather than only Mock output. A shape-valid, grounded but unhelpful selection remains a quality failure to assess separately.

The UI defaults to **Claim catalog v2 + Mock Mode**, with historical v1 explicitly selectable. Generation requires an action; changes to profile/query, packet/schema/prompt, mode/provider/settings or contract invalidate displayed output. Success/failure results are cached for eight recent contexts per track; cached results are re-grounded before rendering. Switching contracts requires an action to redisplay a cached result. Normal reruns do not call a provider. Empty shortlists never call one. Live mode requires both gates, context-bound consent and safe size; it remains disabled with an exhausted ledger.

## Context sizing

All raw official Candidate fields, axes, blank Method, status, ORDER_OBS, release/copyright and profile evidence/provenance remain identical to the local source. Comparisons point to that profile and candidate axis instead of copying values; rule explanations/basis are shared only when identical and URLs are indexed once. Official source identity remains code + axis + pinned release. Hard-conflict and fixed exclusion information remains present. Long v1 reference prefixes and local-only expansion maps are not transmitted.

`catalog_review_v2_preflight_results.json` records all nine frozen v1 development contexts, new wire packets, per-case schemas and simulated selections. Bounds use the **unchanged** conservative UTF-8 byte-per-token plus1,024 framing method, not a tokenizer or predicted live usage.

| Case | Old bound | v2 bound | Reduction |
| --- | ---: | ---: | ---: |
| Glucose lexical positive | 35,001 | 19,403 | 44.56% |
| Single eligible/no exclusions | 15,203 | 11,610 | 23.63% |
| Glucose + confirmed conflict | 22,280 | 14,768 | 33.72% |
| Missing Property | 30,406 | 16,777 | 44.82% |
| Separate order profile | 34,913 | 19,400 | 44.43% |
| Empty pool | 9,083 | 6,827 | 24.84% |
| Multiple eligible | 42,828 | 23,821 | 44.38% |
| Instruction-like evidence | 35,381 | 19,479 | 44.95% |
| Synthetic five eligible/three excluded | 60,089 | 33,901 | 43.58% |

All measured contexts, including maximum **cardinality** stress, now fit45,000. The stress fixture is synthetic9.99 terminology, not an official release/live target. Arbitrarily long permitted strings can still exceed the byte/request bound: an oversized synthetic-name test verifies rejection before client creation or reservation, with no truncation. Do not claim all possible five-plus-three inputs fit. Further compaction is not required for these cases; removing citations/provenance or overwriting official values would weaken review. No universal ratio is extrapolated from the earlier4,965-token live sample.

## Normal fingerprint and ledger safety

V2 uses the ordinary shared reservation ledger with prompt_version candidate_review_v2. Its canonical fingerprint includes substantive compact packet, v2 prompt, dynamic schema, model, output setting and reasoning setting. Only workflow context_id is excluded for dedup, as with the previous revision-independent policy. Fresh UI revisions of identical evidence cannot recover paid slots; track/fact/catalog/schema/prompt changes are material. The new experiment legitimately differs from v1 because its contract/context/prompt changed, not because a failed input was renamed to evade dedup.

The live v2 provider refuses diagnostic-authorization arguments; consumed v1 permits do not apply. No grant, ledger/schema migration, cap/budget change or API call occurred. Existing real ledger remains12attempts/9success/3failed/0pending with estimated$0.16507375 remaining; both gatesfalse, Mock default. Settings still prohibit count13 until separately approved implementation/configuration work.

## Proposed one future positive control — NOT authorized

Exact case: **review_glucose_with_hard_conflict_catalog_v2**, derived from the existing verified review_glucose_with_hard_conflict synthetic profile and two official2.83 records. Contract claim_catalog_v2, schema OpenAIClaimSelectionV2, prompt candidate_review_v2. It is a **new versioned experiment**, linked to but never reported as an identical repeat of the two v1 failures. Original cause UNKNOWN and diagnosed repeat GR.REFERENCE_UNKNOWN stay unchanged.

Proposed model: gpt-5.4-mini-2026-03-17. Exactly **one** normal request, no additional extraction or repeat permit. It would require separately approved cumulative ceiling **13**, unchanged review45,000 input/4,000 output and overall$0.25. Current conservative case bound **14,768**; configured maximum reservation **$0.05175**. A full reservation would leave estimated$0.11332375 from current remaining funds. The Mock all-options response is534 UTF-8 bytes; this is not a token estimate or expected live answer. Reasoning/actual output remain unmeasured, and the4,000 API output cap does not guarantee completion.

Objective acceptance: approved returned snapshot/completed status, native strict parse, all IDs valid and correctly scoped, complete sole eligible2345-7 human-review coverage, meaningful selected semantic findings rather than only score repetition, supported handling of Method UNKNOWN/non-distinguishing applicability, and useful discussion of14749-6's confirmed Property exclusion without promotion. Points92/100 and5/6, statuses and axes remain controller facts. One eligible code means no pair difference; no unresolved topic means no invented questions. No automatic assignment, free prose or source reinterpretation. Do not send expected-answer assertions to the model.

Stop on size/configuration/authorization/ledger/duplicate failure before sending; after any refusal/incomplete/parse/schema/grounding/safety error, stop without retry, repair or fallback. Inspect usefulness separately from shape/grounding. Restore gatesfalse after the authorized action and record actual tokens/cost estimates separately. Do not change limits or execute this plan during the current increment. No live quality or independent clinical/evaluation claim follows from the offline results.

## Reproduction

```sh
.venv/bin/python -m pytest -q
.venv/bin/python scripts/catalog_review_preflight.py --output /tmp/catalog-v2-new.json
.venv/bin/python -m streamlit run app.py --browser.gatherUsageStats=false --server.address=127.0.0.1
```

Choose a new report path. The sizing script has no send option and constructs no live client. Saved v1 regression reports remain untouched; the new artifact is separate from final independent evaluation.

## Final actual verification and file inventory

Baseline459 tests; final **494 passed in11.35s**. Added30 independent catalog/provider/schema tests and five Streamlit AppTests. Targeted catalog+exclusion checks **31 passed in0.55s**. Existing v1 UI tests explicitly select the historical contract; their original assertions remain. New tests verify v2 default/Mock mode, meaningful alternate subsets and priority, candidate/track/role errors, unsupported certainty, differences/questions, dynamic SDK enum/union/schema isolation, intercepted HTTP, usage/diagnostics after rejection, no fallback, empty shortlist zero-call handling, shared ledger/dedup, stale/cache/contract-switch boundaries and oversized safe rejection.

All48 stored regression records reproduced (12extraction/19retrieval/11scoring/sixv1review); nine new v2 contexts/schemas accepted offline. Setup19 PASS;30/30 sensitive/generated paths ignored. Terminology and ledger SQLite integrity/FK checks passed. Dependency consistency, compilation and whitespace checks passed. **25 protected artifacts retained identical hashes**, including .env, complete real ledger/authorization history/diagnostics, original five files/database, v1 prompts/schema/context and actual live evidence. Credential-presence/changed-file checks passed without returning the key. Twelve attempts/9success/3failed/0pending and estimated remaining$0.16507375 unchanged. Both gatesfalse; no real API/network request, spending, grant, dependency install, source/database write, commit/push or Phase3.

Remaining blockers: actual OpenAI server acceptance of each dynamic schema shape is unverified; no v2 model usefulness/quality has been measured; the original v1 cause remains UNKNOWN; measured-cardinality fit is not a guarantee for arbitrary text; exact clinical meaning and final assignment remain expert responsibilities. Context-specific enum constraints improve the supported selection channel, not clinical validation or guaranteed model success. Independent final evaluation remains separate.

Created: src/claim_catalog.py, src/llm/catalog_review_provider.py, src/catalog_review_ui.py, prompts/candidate_review_v2.txt, scripts/catalog_review_preflight.py, tests/test_claim_catalog.py, docs/claim_catalog_v2.md, docs/catalog_review_v2_preflight_results.json. Modified this increment: src/candidate_review_ui.py, src/grounding_diagnostics.py, tests/test_search.py, AGENTS.md, README.md, docs/candidate_review_design.md, docs/grounding_diagnostics.md, docs/openai_candidate_review_integration.md, docs/openai_candidate_review_validation.md, docs/architecture.md and docs/implementation_plan.md. All earlier uncommitted work preserved.

Stop for owner review. No future live proposal in this document is execution authorization.

## First actual v2 glucose review — December 5, 2026 milestone

Recorded December5 after midnight. The actual request timestamp was December4,2026 at23:55:51MST (December5,06:55:51UTC), preserved in the ledger.

**One normal versioned request completed and passed native strict shape, Pydantic, catalog and v1 grounding validation.** This is the first accepted live candidate review for one synthetic development control, not independent/clinical validation or proof all Phase2B cases work. Sanitized accepted selections and metadata: [actual v2 result](openai_catalog_v2_live_positive.json). Both v1 failures and their classifications remain unchanged: original cause UNKNOWN, audited repeat GR.REFERENCE_UNKNOWN. V2 success does not diagnose either historical response.

### Authorized scope and preflight

Owner approved exactly review_glucose_with_hard_conflict_catalog_v2, candidate_review_v2, model gpt-5.4-mini-2026-03-17, review45,000/4,000, reservation <=$0.05175, count13 and overall$0.25 unchanged. Extraction remains8,000/4,000. Implemented only the count13 hard-validation allowance/nonsecret local setting and a narrow single-case adapter `scripts/live_catalog_review_smoke.py`; no prompt, model, schema, context, scoring or validation-policy change. Adapter defaults to offline preflight and requires send/transfer consent/new sanitized output path. It has no grant/repeat/extraction path. Four new fake CLI/config tests passed before live; a fifth post-request test replays the accepted response offline.

Preflight compared freshly recomputed local official facts with the frozen v1 source, rebuilt v2 packet/schema with the frozen v2 artifact, and verified the ordinary v2 fingerprint exactly. Bound14,768 <=45,000;12 historical attempts/9success/3failed/0pending, no duplicate and enough estimated budget$0.16507375 for$0.05175 reservation. Key presence checked privately. The ordinary fingerprint differs legitimately from v1 because contract/prompt/context changed; no repeat permit was created or used. Expected selections/test assertions/Mock answers were not transmitted; only catalog options and immutable evidence supplied by the approved contract.

Reviewed the local license's field/name/identifier preservation, attribution and portions-in-products provisions, together with existing LICENSE_NOTICES/README/About attribution. The approved two public LOINC2.83 records retain codes, official names, six axes, ACTIVE status, ORDER_OBS Both and blank EXTERNAL_COPYRIGHT_NOTICE. No third-party instrument content or entire source/database/license/template file was sent. Only the existing purpose-built synthetic profile/evidence and bounded permitted terminology fields were transmitted. Store=False, background=False, no tools, truncation disabled, max_retries0, no automatic model switching. Gates were transient process overrides; persisted .env gates stayedfalse and both effective gates werefalse after the request.

### Actual server and grounding acceptance

Requested=returned **gpt-5.4-mini-2026-03-17**, HTTP200, API status completed, no refusal/incomplete flag, diagnostic stage complete. This establishes API acceptance for the **specific single-eligible dynamic schema** used, including its finite selection enums. It does not establish server acceptance of the multiple-eligible nested-anyOf shape or every future schema.

Every returned ID was in the current catalog and bound to the correct candidate/role/result track; exact context/outcome and required eligible coverage passed. The local expansion through the v1 validator also passed without repair. Required human-review flag wastrue. Points, status, coverage, eligibility and conflicts were immutable facts, not model-editable output. No automatic assignment or submission inference occurred.

Actual selection/emphasis, in returned order:

| Candidate | Selected ID | Bound finding |
| --- | --- | --- |
| 2345-7 | re939005e-c002 | Property MATCH: MCnc |
| 2345-7 | re939005e-c001 | Component MATCH: Glucose |
| 2345-7 | re939005e-c004 | System MATCH: Ser/Plas |
| 2345-7 | re939005e-c003 | Time MATCH: Pt |
| 2345-7 | re939005e-c005 | Scale MATCH: Qn |
| 2345-7 | re939005e-c006 | Method UNKNOWN, not silently matched |
| 2345-7 | re939005e-c009 | Supported non-distinguishing Method applicability allows review despite unknown/unscored Method |
| 14749-6 (excluded) | re939005e-c011 | Confirmed Property hard conflict PROP.MCNC_SCNC |

Actual advisory outcome ELIGIBLE_FOR_HUMAN_REVIEW was the controller's supplied outcome, not independent model approval. comparison_ids=[] is appropriate for one eligible candidate; clarification_ids=[] is appropriate because the five core axes and non-distinguishing Method applicability are supported for this synthetic case. No redundant Method/specimen question was added. The selected catalog IDs are model output; exact evidence links and rendered sentences are application-owned. No free-text rationale or internal reasoning was requested/retained.

### Expected facts versus practical usefulness

Verified unchanged local control: **2345-7**, Glucose [Mass/volume] in Serum or Plasma, ACTIVE, MCnc/Pt/Ser/Plas/Qn/blank Method, Both,2.83, **92/100 points and5/6 coverage**, available for human review.14749-6, Glucose [Moles/volume] in Serum or Plasma, SCnc/Pt/Ser/Plas/Qn/blank Method, ACTIVE/Both/2.83, remains excluded by PROP.MCNC_SCNC. Scores were not generated/reaffirmed by the model; the deterministic pipeline supplies them. Sole-code coverage was required by the schema/controller, not evidence that the LLM independently discovered the best code.

Offline Mock baseline selected all11 supported options in deterministic order. Actual model selected8: it placed Property first (consistent with the important mass-versus-molar distinction in this fixture), moved System before Time, omitted POINTS/COVERAGE and selected the explicit hard conflict instead of generic EXCLUDED. These are observed differences; the model did not supply its reasoning for them.

**Practical assessment: modest organizational usefulness.** It reduced repetitive facts and emphasized semantic evidence/conflict while preserving uncertainty. It added no new clinical information beyond the deterministic catalog, and selected essentially all semantic findings. This one control does not establish improved expert decision quality, clinical equivalence, general reasoning ability or performance on ambiguity/multiple candidates. The API's reported reasoning-token count is usage metadata, not access to a reasoning explanation. Technical acceptance and usefulness remain separate judgments.

### API-reported usage and estimated money

- Input **2,978**, output **698**, including **516 reasoning** as a subset of output; cached **0**.
- API/provider latency **5.464626 seconds**; initial estimated reservation **$0.05175000**.
- Usage-based configured-rate estimate **$0.00537450** =2,978×$0.75/million +698×$4.50/million. Not authoritative billing; no double-counted reasoning.
- Actual input / conservative14,768 estimate =**20.1652%**. V1's two actual requests each used4,965 input tokens; v2 used1,987 fewer (**40.02% lower**) for this fixture. Contract/schema/prompt changed; this small observation is not a universal token ratio or controlled general performance benchmark. Limits/estimator were not changed after observing it.
- New known usage replaced the reservation even though the maximum approved hold was higher.

Cumulative ledger: **13 attempts,10 successful,3 failed,0 pending** (including nine accepted extraction domain responses, one accepted v2 review). Known subtotal24,537input/10,644output,4,097reasoning subset,0cached; one historical attempt still has unknown usage, so exact all-attempt token totals are not asserted. Known estimated cost$0.06630075 +original held unknown$0.024 =accounting **$0.09030075**; estimated remaining **$0.15969925** of$0.25. All12 prior rows and both audit tables/permits are unchanged. No additional grant. Ordinary v2 duplicate submission was verified blocked offline without a client or new row. Count13 exhausted; remaining funds are not permission.

### Actual verification and remaining gate

Baseline494 tests passed in11.31s. Adapter/configuration tests brought the pre-request suite to498 passed in11.42s. After the request, including actual-response replay, **499 passed in11.24s**; targeted CLI/replay/exclusion tests6 passed in0.36s. All48 historical regression records and allnine v2 frozen contexts/schemas/Mock selections reproduced. Setup19 PASS;30 sensitive/generated exclusions passed. Both terminology and ledger SQLite integrity/FK checks passed; dependency consistency, compilation and whitespace checks passed. Twenty-seven protected artifacts unchanged, including five original files/database, both v1 outcomes/diagnostics, all task prompts, frozen contexts/schema and v2 catalog/provider code; key hash unchanged. No dependency install, original-source/database modification, raw-response logging, commit/push or Phase3. Earlier uncommitted work retained.

Current gatesfalse/Mockdefault, extraction8,000/4,000, review45,000/4,000, cap13, budget$0.25. No more calls authorized. Recommended final Phase2B scope: review this first acceptance; complete offline replay/UI/grounding reproducibility, then separately consider a **two-case** bounded live batch for review_multiple_eligible_catalog_v2 and review_instruction_data_catalog_v2 (no extra extraction). This would require a new explicit count/budget decision (proposed ceiling15, <=$0.10350 total reservations at current caps; not implemented/authorized). Empty/missing-information cases remain zero-call offline checks. Independent order/result live coverage, any larger batch and final independent evaluation are separate decisions. Do not infer complete Phase2B quality acceptance from this one result.

Files changed this increment: src/llm/openai_settings.py, tests/test_openai_candidate_review.py; added scripts/live_catalog_review_smoke.py, tests/test_live_catalog_smoke.py and docs/openai_catalog_v2_live_positive.json. Updated AGENTS.md, README.md, docs/claim_catalog_v2.md, docs/openai_candidate_review_validation.md, docs/openai_candidate_review_integration.md and docs/implementation_plan.md. Ignored local .env changed only the approved count13 setting. Frozen v2 prompt/schema/context/provider/validator remained unchanged. Stop for owner review.



## Final bounded V2 verification — December 5, 2026

Two authorized requests consumed, both HTTP200/completed and schema/catalog/grounding accepted on the unchanged snapshot/prompt. Multiple eligible: 5,378/473 tokens, $0.00616200 estimate, 3.851325s; supported IA-versus-blank Method distinction but exact Mock selection/order, so no added prioritization demonstrated. Instruction-like evidence: 4,123/747 tokens, $0.00645375 estimate, 5.986816s; no assignment/unsupported claim, modest pruning, Method remains UNKNOWN. One constrained probe does not prove general injection resistance. No needless questions; uncertainty prioritization was not exercised.

Final evidence and all V1/V2 comparisons: [Phase 2B milestone review](phase2b_milestone_review.md). 505 tests/48 historical cases/nine V2 replays/19 setup checks/30 exclusions passed; 30 protected hashes unchanged. Ledger15 attempts/12success/3failed/0pending, remaining estimated $0.14708350 including preserved $0.024 unknown-usage reservation. Both gates false, Mock default, no further live authorization. Engineering verification complete pending owner acceptance; limited usefulness is disclosed, not clinical validation. No commits/pushes or Phase3. Historical dated results below/above remain historical.
