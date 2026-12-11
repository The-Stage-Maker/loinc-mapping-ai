# Phase 8B — Practical workflow Live readiness

December 10, 2026. **BLOCKED for Live execution; fresh case and actual browser inputs prepared.** Offline preparation only. This is post-evaluation synthetic development verification, not independent performance evaluation. No model output was generated or observed.

## Predeclared case

Objective: Find a LOINC Code. Scope: Component Code (Result).

Test name: **Synthetic chloride practical workflow check 8B**.

Laboratory Test Directory Information, exactly:

> Purpose-built synthetic development test. The measured component is Chloride. The reported property is substance concentration. Timing is point in time. The specimen is serum or plasma. Results are quantitative and reported in mmol/L. The analytical Method identity is not supplied. For this synthetic test, Method is explicitly not clinically distinguishing.

No test-page retrieval, current code, package insert or extra evidence is needed. No answer/reference identifiers or official-definition record enter the independent extraction input. Expected annotations are retained separately in [the preflight record](phase8b_preflight.json), before any model output.

|Characteristic|Expected reading|
|---|---|
|Component|Chloride, explicitly supported|
|Property|Substance concentration / SCnc, explicitly supported rather than inferred solely from units|
|Time|Point in time / Pt|
|System|Serum or plasma / Ser/Plas, without narrowing the scope|
|Scale|Quantitative / Qn|
|Method identity|Unknown; do not invent an analytical method|
|Method applicability|Explicitly not clinically distinguishing / no, solely for this synthetic case|

Proposed acceptable mapping: **2075-0 — Chloride [Moles/volume] in Serum or Plasma**. Read-only official local LOINC 2.83 lookup verified COMPONENT=Chloride, PROPERTY=SCnc, TIME_ASPCT=Pt, SYSTEM=Ser/Plas, SCALE_TYP=Qn, METHOD_TYP blank, STATUS=ACTIVE, ORDER_OBS=Both, and no populated external copyright notice. Blank official Method is distinct from the unknown local analytical identity.

A read-only chloride search across project examples, evaluation artifacts, documentation, source and tests found no matching case before declaration. The analyte was selected for novelty, not favorable observed model output. This does not establish statistical independence or clinical validation. No frozen case/reference was changed.

## Readiness and resource boundaries

Unchanged baseline: **capstone-source-resolution-v5**, `app_capstone_resolution.py`; application binding `badce24c22c2498fa3aacb67931350035898c7348951e1dfcd54eb4ad8f22365` (234 pins). API key presence checked without displaying it. Installed SDK: 2.54.0. No authentication or model-list probe was made; remote availability remains unverified in this increment.

Using the existing pure payload builder and task-local quality-first limits, the **prospective wire only** has:

- Pinned model `gpt-5.4-mini-2026-03-17`; low reasoning; unchanged `semantic-extraction-prompt-v2.1-D` and Structured Outputs schema.
- Conservative complete-request input bound **11,470**, below **16,000**; maximum output **8,000**. This is the existing byte-based conservative estimate, not measured API tokens.
- Maximum reservation **$0.048** = 16,000 × $0.75/M + 8,000 × $4.50/M.
- Proposed next attempt **83 only**, one extraction, zero Candidate Review requests, no retry/replacement/model switch.
- `store=False`, background false, tools empty, tool choice none, truncation disabled; existing shared provider has no automatic retries.
- Canonical extraction request key `90a8171477b8df1e1528a9cbcd85b8d140a196e1076572fd53f12a1f7ac2f969`: no match among the 82 existing ledger rows.

This calculation uses the existing inert extraction settings object to build the unchanged wire. Its historical cumulative limit is **not** valid execution authority for attempt83. It is not an executable v5 plan, an owner-session receipt or an active permission.

**Implementation blocker:** `src/workflow_resolution/live.py` intentionally raises for every `plan`, `Runtime.check` and provider request. The older guarded adapters are condition-bound to consumed attempts31/32 and cannot admit this application/history. Merely approving execution, checking consent, enabling gates or reusing an old grant would not fix it. No such bypass was attempted.

Minimum separately approved correction: connect v5 to the existing guarded provider/atomic persistent ledger with a new exact expiring one-use extraction scope, bound to the unchanged82-row history, the actual current UI input/source receipt, application code, canonical request and limits above. Admit only the next attempt83; preserve both holds and canonical deduplication; prohibit automatic Candidate Review; retain actual consent, response/usage preservation and gate/permission closure. This is adapter wiring, not a prompt, model, semantic policy, ranking or UI redesign. Its code/binding and intercepted safeguards must be reviewed before a real permission can be prepared. The previously diagnosed sandbox network failure also requires the approved network-enabled server/process for later execution; no connectivity check occurred here.

## Actual owner browser state

Native Chrome control became available in this increment, despite the browser host remaining unavailable. The existing tab at **http://127.0.0.1:8510/** was inspected, not replaced by a simulated session. It initially had empty visible inputs in Demo mode. The pending file-change rerun was applied while there was no accepted result, then the predeclared name and full laboratory text were entered once.

Verified through native accessibility and an actual screenshot:

- Test Information workspace; Find a LOINC Code; Component Code (Result).
- Predeclared test name and laboratory text populated.
- Optional package insert and additional evidence observed blank; Test Page Link blank. Hidden structured fields were not individually inspected.
- **Live selected; consent checkbox visible and unchecked; Analyze & Find LOINC Codes disabled.**
- The visible unavailable message attributes the situation generically to approval/consumed permission; source inspection establishes the more specific missing-v5-adapter blocker above.

No Analyze action, consent, final decision or provider call was performed. The independently calculated source binding is expressly **not** asserted to be an exported/verified owner UI execution receipt. V5 cannot currently issue a valid executable receipt/plan; the future adapter must bind the actual current session instead of requiring the owner to reconstruct fingerprints. The filled session is preparation only, not a successful extraction or recommendation screen. Existing other browser tabs were preserved.

## Practical acceptance gate and handoff

After the separately approved adapter correction and one-attempt execution approval, assess the actual response without repair or tuning: grounded characteristics, preserved unknown Method, automatic keywords, official retrieval, suitable scope-ranked recommendation containing the acceptable mapping, useful differences and a deliberate final owner decision. No manual keywords, per-axis confirmations, repeated evidence, separate already-satisfied advisory task or routine written rationale should be needed. Additional unverified prose must still receive genuine full-text human judgment within final review or focused investigation if material; success cannot be forced by dismissing it. Actual unexpected uncertainty, contradictions or integrity failures remain valid blocking outcomes. No fresh response means those end-to-end results are **not yet measured**.

**Owner action now: none in the browser.** Leave the prepared tab and unchecked consent as they are. The next decision is whether to approve the minimum offline adapter correction; execution approval alone is insufficient. Once a verified one-use permission is separately ready, the operator can provide the exact remaining consent/Analyze actions based on the then-visible session. Final mapping judgment remains the owner's own deliberate action.

Preservation checks: all82 ledger rows unchanged (**74 success /8 failed /0 pending**), unknown holds **$0.072**, both Live gates false, no new active grants. All234 application pins passed;514 captured runtime/evaluation/database/environment files remain hash-identical. Frozen final-v4 references/results and historic execution bindings were not modified. No API/external requests, spending, retries, implementation/policy changes, new dependencies, tests, commits or pushes occurred. Only this preparation report, its predeclaration/metadata JSON and milestone status were added/updated. Stop for owner review.
