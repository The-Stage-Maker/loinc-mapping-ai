# Phase7B-1R — Systemic notice-disposition correction

December9,2026. Offline correction and replay verification complete; owner review pending. New condition **capstone-evidence-lanes-v4**, entry `app_capstone_notice.py`; policy **evidence-notice-lanes-v1**, provisional catalog **provisional-catalog-context-v2**. Historical applications/results remain unchanged.

**Saved attempt31 now yields2345-7 at92points/5-of-6 and a valid advisory Candidate Review context, in an OFFLINE REPLAY. Final approval remains blocked by unverified model comments.** No new Live success, clinical validation or automatic mapping acceptance is claimed.

## Root cause and recurrence

The actual response correctly supplied five explicit core meanings, explicit non-distinguishing Method applicability and unknown Method identity. Its two notice details contained `system`, and `description`/`states`, outside the V2.1 finite detail vocabulary. `detail_supported` therefore failed; `dispose` retained its default GLOBAL_UNRESOLVED/all-seven-axes disposition. Phase6D `profile_for` merged those notice axes into independent evidence failures and replaced every comparison value/applicability with UNKNOWN. Keyword preparation then used the whole synthetic name, retrieved no terms, compared the separately supplied current code at0points, and prepared no catalog. The problem was not the missing words themselves: **one field was used for both evidence invalidity and unresolved approval concerns**.

| Earlier condition | Relevant behavior |
| --- | --- |
| V2 | Nonempty/free-form notice detail commonly fell through to global unresolved withholding. Model severity did not clear it. |
| V2.1 | Added independent source/consistency checks, controlled caution proofs and some localization, but retained vocabulary-dependent global fallback for unfamiliar detail. Fixed selected examples rather than fully separating the controls. |
| Phase6A | Explicitly separated independent evidence, concerns and human approval. Supported facts could survive for discovery while unresolved concerns blocked downstream approval. No prose word list controlled fact retention. Genuine provenance/integrity failure remained fail-closed. |
| Phase6D → Phase7A-1 | Simplification reused V2.1 `dispose` and merged its withheld axes into the provisional profile. Thus it reintroduced the coupling Phase6A had avoided. RAG integration preserved this inherited failure. |
| Corrected condition | Independent findings determine fact withholding; notice concerns have a separate approval flag. Discovery/review can retain facts without granting acceptance. |

Historical tests often used the historical entry points or supported fixture wording. They did not establish the architectural invariant across arbitrary notice text in the simplified final adapter. New regressions explicitly enforce that invariant, including unfamiliar wording, non-English prose and instruction-like comments.

## Systemic policy and safety boundaries

`src/evidence_lanes/` reuses the unchanged extraction contract, validators, scoring, clinical relationships, lexical retrieval, scope tie-break, finite claim catalog, prompts, human decisions, MapTo and protected writer. No words/phrases were added to COMMON, no Glucose branch or scoring exception was introduced.

| Lane | Effect |
| --- | --- |
| Independently validated Known reading | Remains available with original value, explicit/inferred provenance, field and quote; never labeled human-confirmed. |
| Controlled advisory | Combined-specimen or optional-Method caution requires its existing independent source/reading proof. Code/severity alone is insufficient. No free-text assertion becomes a fact. |
| Axis uncertainty / contradiction / unsupported evidence | Typed Unknown/Conflicted readings and independently detected interpretation, consistency, role, quotation or track defects withhold affected axes. Method dependencies remain conservative. Other independently valid axes survive. Inferred core values still cannot satisfy eligibility. |
| Unresolved material/unclassified concern | Retained verbatim and approval-blocking, but does not erase independently supported facts merely because its prose is unfamiliar. Unsupported contradictory assertions remain concerns, not new official-candidate hard conflicts. |
| Response-wide integrity | Invalid whole envelope or broken source receipt rejects the response. An explicit global-integrity risk withholds all axes. Nothing is salvaged through scores, model prose or a checkbox. |

**Conservative decision:** the existing contracts cannot establish the complete meaning of arbitrary notice prose without a human investigation or another interpretive system. Therefore a source proof clears only the finite controlled caution; **additional free-text detail remains unresolved for final approval**, even when its apparent wording is benign. Detail with no safe interpretation is not silently discarded. No new prose classifier, phrase allowlist, notice LLM or routine confirmation form was added. This intentionally fixes comparison availability without claiming automatic comprehension/clearance of every comment.

Approval and protected draft guards recompute these concerns; even a92-point candidate, a claim-catalog selection or an attestation alone cannot waive them. Fully source-proven controlled cautions without extra prose can use the existing deliberate decision gate, as verified only with labeled synthetic test actions. Missing evidence never starts a new-term workflow.

Advisory RAG is now explicitly a **discovery lane**, separate from assignment/export authority. Its current eligible set still requires unchanged semantic suitability/status/conflict guards. Every unresolved comment becomes a typed clarification topic and is supplied as untrusted data; the unchanged V2 catalog validator requires all such topics and offers no claim that clears them. The wire records approval_blocked=true/human_confirmed=false when applicable. Final decisions remain independently blocked. Thus a model can highlight facts/concerns without promoting an unsuitable code or approving a mapping.

## Before/after actual and archived replays

[Replay record](phase7b1r_replays.json) contains11 exposed development-policy replays: saved attempt31, four original V2.1 development snapshots and six accepted V2 captures. The six V2 profiles use an explicit compatibility projection only after their complete original envelopes validate; these are not new V2.1 responses or reruns/revisions of historical A-condition metrics. Raw captures and historical results remain byte-identical.

| Archived material | Phase6D retained core facts | Corrected result |
| --- | --- | --- |
| Actual attempt31 | 0; current2345-7 at0/0; no catalog | 5; current and leading candidate2345-7 at92/5; catalog prepared; approval still blocked |
| DEV21-normal A and D | 0 each | 5 each;5763-8 at92/5; provisional catalog; comments remain unresolved |
| DEV21-missing | 0 | 4 unrelated supported facts retained; no suitable shortlist |
| DEV21-contradictory | 0 | 4 unrelated facts retained; contradictory Property withheld; no suitable shortlist |
| Six V2 policy projections | Existing3–5 supported facts | Valid facts retained; only the source-supported normal A-profile has a suitable14334-7/92/5 discovery result; other insufficient/unsupported cases remain ineligible |

No raw response was repaired, regenerated or edited to reach a score. Actual31 response fingerprint remains **fa19d5509c1373d47468b4e69aab3fefe18cb48130103de84eb1df1a8feda1cf**. The replay verifies original request/source/response/ledger/diagnostics before use. Its fresh automatic **offline** case receipt is explicitly distinct from the original owner receipt; original case binding is preserved in the parent linkage, not manufactured as new consent or review.

Reproduce without any provider call:

```bash
.venv/bin/python scripts/replay_notice_cases.py
.venv/bin/streamlit run app_capstone_notice.py --server.port 8505 -- --replay-attempt31
```

The flag is an explicit local diagnostic replay of the verified fixed archive, not an upload/import feature or new Live extraction. Default launch keeps Demo default. The original actual-result session on8504 was not changed.

## Actual verification and preservation

**117 targeted/affected tests PASS in69.07seconds:**27new cases and90affected regressions. Full suite/frozen evaluation not rerun. [Verification](phase7b1r_verification.json) and [new binding](phase7b1r_application_binding.json) preserve210parent pins and add11runtime files plus the test/replay script:221runtime/223total pins.

Safety contrasts cover localized missing/contradictory/unsupported facts, fabricated quotes, invalid whole envelopes and broken receipts, global-integrity withholding, unknown Method applicability, arbitrary/unclassified/material comments, claim/clarification tampering, stale source/notice/context edits, independent Both contexts, no human approval from scores/claims, actual archive tamper rejection, disabled future review authority, full-report MapTo/protected TEMP draft checks and withdrawal of stale downloads. No human confirmations were fabricated. Historical source evidence/semantic policy tests remain unchanged and pass.

Native Chrome on8505 visibly showed the **OFFLINE REPLAY** label, actual saved facts, ACTIVE2345-7/92points/5-of-6, preserved unknown Method, separate unresolved-comment/final-approval warning and disabled review action with unchecked consent. No acceptance/download was offered and no owner action was simulated. This is browser verification of replay availability, not a new Live run or general performance evaluation.

All historical bindings/archives, official files/database and environment settings are preserved. Real ledger remains **31attempts/25success/6failed/0pending**, known estimate **$0.156522**, historical hold **$0.024**, remaining **$4.819478**. Both Live gates are false; no active permissions and no attempt32 authority. No APIs, external retrieval, spending, installations, commits or pushes.

## Candidate Review readiness and remaining limitations

**The saved result now supports a separately authorized advisory Candidate Review32**, with its successful settled actual31 parent, corrected source/track/catalog binding and unresolved comments explicitly included. Local input estimate21,548/45,000, maximum output8,000, existing maximum reservation$0.06975. This is technical preflight only; no permission or execution approval exists. Any later approval must bind the new condition and the exact current context—not reuse a historical grant or re-extract the case.

**Final human acceptance remains blocked for this actual output.** Automatically declaring its entire prose harmless would weaken the safety boundary; safe source-backed resolution of arbitrary comment text remains outside this correction. Catalog selection cannot provide that authority. The correction restores useful recommendation evidence and bounded review, not universal natural-language understanding or clinical validation. Evidence recognizers, retrieval coverage, panel/multi-component support and native Excel compatibility retain their prior limits.

Decisions made: preserve original versions through an additive condition; localize per-reading evidence defects when independently bounded; keep whole-source/envelope integrity fail-closed; quarantine unverified prose separately from facts; allow only advisory catalog discovery with mandatory unresolved-topic inclusion; retain conservative final approval instead of introducing new interpretation rules/forms. No new owner debugging task is required. Stop for owner review.
