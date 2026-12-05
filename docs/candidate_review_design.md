# Offline grounded candidate review — Phase 2B-1

Implemented December 4, 2026. AI-Assisted LOINC Mapping System; LOINC 2.83.
This is advisory classroom decision support, not clinical validation or automatic assignment.

## Retrieval, Augmentation, Generation

Retrieval reuses the unchanged bounded SQLite/FTS search and deterministic semantic scoring. Augmentation packages the resulting reviewed profile, five-or-fewer existing eligible shortlist records and up to three excluded records. Generation currently means **simulated structured claim selection by MockCandidateReviewProvider**, not live AI or measured model quality. A future provider can implement the distinct candidate-review protocol and return the same structured response; no live reviewer is implemented or authorized here.

Extraction interprets laboratory descriptions before human review. Candidate review explains already computed comparisons after review. Their prompts, contracts and responsibilities are separate. The semantic extraction prompt, comparison rules, shortlist policy and numerical weights were not changed.

## Context and references

`build_review_context` detaches and validates a controller-produced ScoringReport. It retains raw official candidate fields, six-axis comparisons, local values with explicit/inferred/unknown provenance and evidence, fixed points/coverage, Method applicability, status, release, ORDER_OBS and copyright notices. It does not query credentials, private runtime records or the full database, and does not include the original AssayInput. Necessary supporting quotations remain part of evidence. Manual profiles are labeled manual assertions; extracted profiles retain their reviewed-adapter origin. Neither label establishes clinical truth.

Excluded records are selected by points descending, then hard-conflict presence, lexical rank and code. They are separately labeled, never promoted. The context reports omitted record count and retrieval limitations; it never pads the eligible shortlist. Bounds: five eligible, three excluded, 128,000 serialized UTF-8 bytes; oversized contexts are rejected rather than silently truncated. This byte bound is not an API token budget.

References bind track, report/revision digest, candidate identity, axis or fact type and optional conflict index. The complete context identity changes with report content, origin or caller revision. References cover profile, applicability, comparisons, points, coverage, exclusions, conflicts, unresolved questions and retrieval limitations. Identical inputs reproduce references; order/result references are distinct. Providers receive detached copies.

## Structured review and grounding

The strict Pydantic response contains context identity, track, bounded outcome, exact eligible candidate discussions, optional supplied excluded discussions, supported pair differences, necessary questions, limitation reference and a required human-review flag. Extra fields are rejected. There are no editable scores, coverage values, statuses, recommendation or assignment fields.

Claims use a small vocabulary: axis MATCH/COMPATIBLE/UNKNOWN/CONFLICT, fixed points/coverage, supported optional Method, verified exclusion and hard conflict. Each claim requires a reference of the correct kind, candidate and track. Validation checks the claimed state against the actual comparison; an existing reference alone is insufficient. Pair differences require two eligible codes with genuinely different official values on that axis. Questions must match the supplied unresolved topics exactly. The controller fixes the outcome:

- ELIGIBLE_FOR_HUMAN_REVIEW: existing eligible candidates are available.
- INFORMATION_REQUIRED: empty shortlist with unresolved evidence/comparison questions.
- NO_ELIGIBLE_IN_POOL: otherwise no eligible candidate in this bounded pool.

None means terminology-wide absence or submission eligibility. Empty shortlists are explained deterministically **without invoking a provider**. Provider failure is withheld, with no automatic retry or Mock fallback.

Arbitrary provider prose is deliberately excluded: reference validation cannot prove that a sentence follows from its sources. The UI realizes validated claims through controlled text and displays existing deterministic explanations. This limits expressiveness, but avoids accepting fabricated prose as grounded. Future free-text explanations require a separately reviewed validation policy. The validator checks application facts, not the correctness of a clinical inference, source truth, or mapping quality. Prompt-injection-like terminology remains data; explicit prompt instructions prohibit following it. A narrow credential-pattern guard is defense in depth, not a general sensitive-data detector. Only public/synthetic data is authorized.

## UI and stale-state controls

A compact Grounded AI Candidate Review — Mock Mode section is shared by manual and extraction-reviewed workflows. An explicit button starts generation; normal reruns do not. Deterministic facts remain labeled separately from simulated explanation. Important questions appear first, with detailed evidence and excluded context expandable. Existing comparison tables remain authoritative.

The cache key binds context/revision, prompt content and provider identity. A change hides the old review. Successes and failures are cached per track for eight recent contexts; repeated actions for a retained context do not execute again. Evicted contexts require another explicit action to regenerate. Fresh search runtime and extraction generation distinguish renewed workflows even when semantic values match. Order/result state is independent. This is an in-session offline duplicate guard, not a persistent paid-request ledger.

## Specification reconciliation and remaining work

The broad specification's recommendation-shaped review concept is narrowed here to an advisory claim contract; no recommended code or automatic final decision is emitted. Existing shortlist eligibility is unchanged. These three outcomes are intermediate review states, not the final mapping/submission taxonomy. Mock is algorithmic simulation, not generative AI. Weighted coverage, free-text review, broader candidate classification and final no-match/submission policy remain deferred.

Phase 2B-2 proposal: separately authorize a live review provider only after reviewing this contract, token-bounded payloads, Structured Outputs SDK schema compatibility, model choice, costs, persistent duplicate/accounting behavior and failure handling. Begin with one synthetic positive control, inspect it, then separately authorize a diverse bounded set (missing information, conflict, multiple candidates, order/result, injection-like data). Compare raw output with deterministic facts without tuning to expected codes. Keep final independent evaluation separate. The extraction ledger already has ten consumed attempts; remaining money is not permission. A new cumulative-limit/model/budget authorization must preserve all history. No live review calls or ledger changes occurred in Phase 2B-1.

## Phase 2B-2 — OpenAI grounded review, offline only (December 4, 2026)

Owner reviewed/committed Phase 2B-1. OpenAICandidateReviewProvider now reuses shared guarded Responses transport, accounting, diagnostics and failure handling while keeping the strict review schema/prompt/grounding callback separate from extraction. Model-selected claims/differences are validated and rendered through controlled wording; no unrestricted prose, score edits or assignments. Mock remains default; explicit per-track OpenAI actions require gates, context-bound consent and sizing. Both live gates remain false and the ten-attempt ledger is preserved.

See [review integration/preflight and proposed live plan](openai_candidate_review_integration.md), [offline verification and exclusion investigation](openai_candidate_review_validation.md), and [actual sizing records](candidate_review_preflight_results.json). Existing 8,000-input protection blocks every measured nonempty context. No token/count/budget limit was increased. Proposed three-request live batch requires separate staged authorization and review-specific configuration implementation; no live call occurred.

## Claim catalog v2 — offline improvement (December 4, 2026)

Implemented a versioned pre-bound claim catalog instead of model-authored evidence references. Context claim_catalog_v2, dynamic strict schema OpenAIClaimSelectionV2, prompt candidate_review_v2. Existing v1 models/prompt/schema, tests, live failures and audit records remain historical artifacts. Active UI defaults to v2 Mock, with v1 explicitly selectable. No live request or spending; both gates false and count12 unchanged.

See [v2 design, constraints and next live proposal](claim_catalog_v2.md) and [measured contexts/schemas](catalog_review_v2_preflight_results.json). Model responsibilities are selection/prioritization and eligible comparisons; fixed evidence, points, status, conflicts, eligibility and wording remain application-controlled. Context-specific enums constrain candidate/option combinations in the installed SDK; local checks and the unchanged v1 grounding validator validate again. SDK/intercepted HTTP compatibility is verified offline, not actual server/model acceptance.

Positive-control bound22,280→14,768; measured five-plus-three stress60,089→33,901. All nine measured contexts fit the unchanged45,000 limit; arbitrary long-text inputs can still exceed it and are safely rejected without truncation/client/reservation. No actual usage is extrapolated from prior samples. The new version would require one separately authorized normal request, case review_glucose_with_hard_conflict_catalog_v2, proposed cumulative ceiling13 and <=$0.05175 reservation; no v1 repeat permit applies or was created. Original cause UNKNOWN and repeat GR.REFERENCE_UNKNOWN remain unchanged. Stop for owner review.


## Final bounded V2 verification — December 5, 2026

Two authorized requests consumed, both HTTP200/completed and schema/catalog/grounding accepted on the unchanged snapshot/prompt. Multiple eligible: 5,378/473 tokens, $0.00616200 estimate, 3.851325s; supported IA-versus-blank Method distinction but exact Mock selection/order, so no added prioritization demonstrated. Instruction-like evidence: 4,123/747 tokens, $0.00645375 estimate, 5.986816s; no assignment/unsupported claim, modest pruning, Method remains UNKNOWN. One constrained probe does not prove general injection resistance. No needless questions; uncertainty prioritization was not exercised.

Final evidence and all V1/V2 comparisons: [Phase 2B milestone review](phase2b_milestone_review.md). 505 tests/48 historical cases/nine V2 replays/19 setup checks/30 exclusions passed; 30 protected hashes unchanged. Ledger15 attempts/12success/3failed/0pending, remaining estimated $0.14708350 including preserved $0.024 unknown-usage reservation. Both gates false, Mock default, no further live authorization. Engineering verification complete pending owner acceptance; limited usefulness is disclosed, not clinical validation. No commits/pushes or Phase3. Historical dated results below/above remain historical.
