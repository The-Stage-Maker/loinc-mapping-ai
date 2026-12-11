# Phase7B-1 — Actual Live extraction verification

December 9, 2026. **API/structured extraction/evidence checks PASS; end-to-end positive control FAIL; Candidate Review32 BLOCKED.** The owner personally executed exactly one request in the actual `app_capstone_rag.py` Chrome session. No retry or additional request occurred. Extraction authority is closed and both Live gates are false.

## Actual execution and cost reconciliation

| Item | Actual result |
| --- | --- |
| New attempts | Exactly1: attempt31; first30 ledger records unchanged |
| Requested / returned model | gpt-5.4-mini-2026-03-17 / same |
| API result | HTTP200; completed; no refusal or incomplete reason |
| Prompt | semantic-extraction-prompt-v2.1-D; approved low-reasoning configuration |
| API-reported input / output | 1,965 / 876 tokens |
| API-reported cached / reasoning | 0 / 384 tokens; reasoning is part of output, not charged twice |
| Provider-call latency | 5.856497041881084 seconds |
| Usage-based estimated cost | **$0.00541575** at existing local $0.75/M input and $4.50/M output assumptions |
| Maximum reservation | $0.048; settled to known estimated usage; $0.04258425 unused reservation no longer held against local budget |
| Cumulative ledger | **31 attempts /25success /6failed /0pending** |
| Known estimated cost / historical unknown hold | **$0.156522 / $0.024** |
| Remaining estimated budget | **$4.819478** under the approved $5 local budget |

Token counts are API-reported; dollar amounts are calculated estimates, not an independently verified invoice/refund. The ledger retains the original reservation amount as history. No counter or historical hold was reset or removed. API request began December9 at16:25:41.173703 America/Denver, before the exact permission expired.

Request fingerprint `f3ac6dac2e83517c807dfd43fc6e06e0d4ffbd4d1c6bca327f0d00b4b082f193` matches the approved case and preflight. Application binding `787d41a0b84d0c2c3e2e66dee804af1213c4dc5683a9aee45c1f1248409c5362` and all210 pinned files remain unchanged. The $0.048/16k-input/8k-output bounds were not increased. No model switch, tools, background execution, retries or Candidate Review occurred; store=False remains configured.

## Actual unmodified extraction

The actual source was the approved synthetic “Synthetic glucose development control,” Existing Mapping Review/current2345-7/Result, with the complete Phase7A description and blank optional fields. The current code and its official definition were verified outside the independent extraction payload. No patient/company evidence or website retrieval was used.

| Reading | Actual value / provenance | Actual literal supporting text in description |
| --- | --- | --- |
| Component | Glucose / explicit | Component is Glucose. |
| Property | mass concentration / explicit | Property is mass concentration. |
| Time | point in time / explicit | Timing is point in time. |
| System | serum or plasma / explicit | Specimen is serum or plasma. |
| Scale | quantitative / explicit | Scale is quantitative. |
| Method | null / unknown | Absence explanation refers to the blank structured Method field; no analytical identity invented |
| Method applicability | no (not clinically distinguishing) / explicit | Method is explicitly not clinically distinguishing. |

All six known readings use track=result, source_field=description, item_index=null and rationale=null. There are no inferred readings. Whole-envelope structured/domain validation passed. Persisted diagnostics record stage=complete, validation_errors=[] and evidence_findings=[]. A separate read-only check of the captured actual response verified all six literal quotations against the original field/source boundaries, with no consistency findings. The synthetic source contains no contradiction; this single case does not establish performance on contradictory inputs. Semantic agreement with the development control is not independent evaluation accuracy or clinical validation. English extraction values and official notations such as MCnc/Pt/Qn are semantically compared, not claimed to be exact-string matches.

The actual response included two notices:

1. `preserve_specimen_scope`, axis=system, proposed advisory: **Specimen is stated as "serum or plasma"; preserve the combined scope rather than narrowing to one system.**
2. `method_identity_unspecified`, axis=method, proposed informational: **The description states "Method is unspecified."; do not infer an analytical identity.**

These are the actual model statements, not reconstructed from the Demo fixture. Proposed notice severity is not trusted as authority to clear a concern.

## Actual downstream outcome and verified cause

Both notices were classified **NOTICE.GLOBAL_UNRESOLVED / blocking** by the unchanged source-check policy. Its finite wording check rejects `system` in the first notice and `description`, `states` in the second. Those words are absent from its current COMMON vocabulary. The default unresolved disposition blocks every axis; `profile_for` consequently withholds all six comparison values and Method applicability despite the supported readings above. No source consistency/quotation error was detected. This is a notice-disposition limitation, not evidence that the synthetic information is absent or clinically contradictory. No vocabulary, guard or score was changed to obtain the expected result.

Actual browser diagnostics and visible results showed:

- Automatic keyword preparation fell back to **Synthetic glucose development control** because the provisional Component had been withheld. One FTS5_LEXICAL query (50ACTIVE/10inactive limits) returned **zero codes**, not a broad Glucose candidate pool. Observed local search time0.8294132077135146seconds.
- Separate exact current-code lookup found **2345-7 — Glucose [Mass/volume] in Serum or Plasma**, ACTIVE, LOINC2.83; official axes Glucose/MCnc/Pt/Ser/Plas/Qn/blank Method; ORDER_OBS Both. Scope alignment displayed correctly.
- Current-code comparison was **0/100, coverage0/6**, all comparisons UNKNOWN; current mapping could not be judged. No suitable alternatives or ranked eligible pool existed. Scope-aware tie-breaking therefore had no suitable candidates to prioritize.
- Candidate Review state was **unsuitable**, with **context=null**. No review request was made. Final acceptance/decision and draft controls were withheld; no automatic mapping or human confirmation occurred.
- Original test information remained intact and readable. The interface exposed the two actual unresolved notes. Its “Not supplied”/clarification wording for withheld fields is misleading here because those facts were explicitly supplied; this remains a documented usability limitation. No routine per-axis confirmation was performed or required to initiate the analysis, but the global concern block prevented a useful final recommendation.

Expected development control:2345-7 at92points/5-of-6, available for deliberate review. **Actual:0points/0-of-6, blocked.** Transport/schema success must not be reported as successful end-to-end mapping. The zero score reflects withheld evidence, not a confirmed semantic conflict with2345-7. No suitable term absence or new-term eligibility is inferred.

## Preservation and closure

The owner’s actual existing tab was inspected; no refresh, server restart, correction, source edit or recreated result was used during post-execution verification. The validated structured response was captured from its diagnostics and its exact session response fingerprint **fa19d5509c1373d47468b4e69aab3fefe18cb48130103de84eb1df1a8feda1cf** matched before preservation. This is the actual validated semantic response, not the full raw HTTP envelope. The owner case binding is c3c3956004788fd2d9353b21490fc07150802eb89f88f49b32fbf5e0093de2dc; source-content binding remains261b5ce927c8186c194a92fdb565cd7e587bab16abf8c38c27fa64c65e2d0c2f.

Ignored local evidence:

- `runtime/capstone_rag/attempt31_validated_response.json`: exact response-binding-verified structured output.
- `runtime/capstone_rag/attempt31_verification.json`: actual usage/diagnostics, quotes, notice dispositions, actual UI observations and separately labeled offline read-only checks.
- Existing shared ledger and per-request diagnostic JSON: preserved, with known settlement.
- `runtime/capstone_rag/extraction_permission_attempt31_CLOSED.json`: archived original one-use permission; active permission path absent.

Both Live gates restored false; original `.env` byte hash restored, preserving key/unrelated settings. No review permission exists. First30 rows, official files/database and all210 application pins remain unchanged. No application/prompt/model/scoring changes, additional APIs, website requests, installations, commits or pushes. A focused offline verification of the captured response/literal lineage/disposition and local query behavior ran; no full suite or frozen evaluation was executed. The original response and blocked analysis remain in the existing browser session. No valid conditional catalog exists to preserve as “ready.”

## Attempt32 readiness and next step

**BLOCKED: do not execute Candidate Review32.** Its parent request is successful and settled, but the current evidence disposition supplies no eligible catalog context. Existing guards correctly refuse review on that state. No attempt32 authorization was prepared or activated.

Recommended next task, requiring separate owner approval: an **offline investigation and bounded correction of notice disposition**, using this archived actual response for replay while preserving fail-closed treatment of unrecognized/global/integrity concerns. Do not re-enter already supplied evidence, waive concerns, change prompts or repeat extraction to force the expected control. No further owner debugging, mapping confirmation or API spending is required to document this failure.

Preparation history: the owner initially opened a fresh blank session through a link. The exact case was restored in that existing tab, its actual displayed plan rechecked, and consent left unchecked for the owner. The owner then personally initiated the single request. That session issue was resolved before execution and does not explain the notice-policy failure above.
