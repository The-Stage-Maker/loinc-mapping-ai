# Phase7A — Final Live integration preflight

December 9, 2026. **BLOCKED for the requested complete two-request workflow. Extraction adapter compatible; execution remains disabled and unauthorized.** Feature Freeze is preserved. Only this report was added; no application correction was implemented.

## Frozen application and current state

- Baseline: `app_capstone_scope.py`, **capstone-scope-workflow-v2**, ranking **scope-suitable-tiebreak-v1**. Commit `bb2eea2b7b643be4b29ecdadc9ca7a6eb488990f` on `main`. Working tree was clean at inspection; HEAD and locally recorded upstream are equal (0 ahead/0 behind). No remote fetch or GitHub verification was performed.
- All **202 committed file pins** match [the final binding](phase6d_scope_prioritization_binding.json); its 200-file runtime binding recomputes to `9f87a358fa5ce91292a7988c04ad8d14ebc34e495e421a7e4a451e6755c3bda5`.
- Official local database: release **2.83**, import COMPLETE, SQLite integrity `ok`, zero foreign-key violations, FTS5 available. Manifest counts and CSV SHA-256 checks pass: Loinc **112,405**, MapTo **4,667**, SourceOrganization **150**. Database SHA-256 remains `a7bf7309b0ccb850efec659e67257ca9bd2a5c0d7ce10ab63ec81925179ad6fe`. Local hashes establish unchanged artifacts, not independent publisher authenticity.
- Actual ledger: **30 attempts / 24 success / 6 failed / 0 pending**; known estimated cost **$0.15110625**, historical unknown hold **$0.024**, remaining estimated budget **$4.82489375**. Ledger SHA-256 `733d50ccae250a07a6be03c4feed6ffcf17779b591c71d584c4fd662d30ece0b`. No hold/counter was released or reset.
- API key present without disclosure; `.env` ignored and untracked. Both Live gates remain **false**, Demo remains default, directory retrieval disabled. No current extraction/review/retrieval permission or retrieval claim exists; historical closed records are preserved.
- Python **3.12.5**, OpenAI SDK **2.54.0**. Local strict-schema conversion and actual Responses.create parameter compatibility checks pass; no client/authentication/model-list request was made. This does not establish current server/model availability.

## Verified integration blocker

The final application connects independent V2.1 extraction → automatic local keyword preparation → official retrieval → provisional six-axis comparison → scope-aware proposal ordering → professional deterministic explanations → deliberate human decision. **It does not call Candidate Review V2.** No second AI request generates keywords or explanations.

`src/capstone_scope/{service,ui,live}.py` has no catalog-review execution, result presentation or parent-review permission path. The extraction plan explicitly records `review_requests=0`. This was a documented Phase6D boundary, not a newly discovered transport failure; see [Phase6D workflow policy](phase6d_workflow_simplification.md) and [final ranking report](phase6d_scope_prioritization.md).

The reusable `src/claim_catalog.py` service and its strict claim/code validators exist, but `src/final_live/service.py` connects them to the **historical** source-workspace and human-confirmed review contract. Its origin labels do not honestly describe the current machine-validated provisional profile, and its historical authorization expects extraction at attempt30 and review at31. Current task-local settings also cap requests at31. Those paths cannot authorize a review at32 or simply be relabeled/reused as final-product authority.

A bounded integration correction is required before calling the complete workflow ready: adapt the existing catalog service to the exact current provisional evidence/provenance, scope-ranked eligible set and source/analysis binding; reuse unchanged finite claims, validation, prompt and professional rendering; bind the returned review and its parent extraction to the current decision context; invalidate stale review results; and add a separate exact parent-dependent review permission for attempt32. Preserve exclusions, unknowns and human approval. Reuse the current two-workspace interaction and existing transport/ledger, with no routine per-axis confirmation forms. This needs a reviewed, updated application binding and targeted offline integration checks. **No correction, new origin label, expanded ceiling or permission was implemented here.** Do not substitute an old human-reviewed context or fabricate confirmations to get a successful call.

## Exact proposed synthetic case

Use the existing sample so the owner need not transcribe evidence:

- Workflow: **Review an Existing Mapping**.
- Test name: **Synthetic glucose development control**.
- Scope: **Component Code (Result)**.
- Current code: **2345-7**, entered only in its separate current-code field.
- Laboratory Test Directory Information, in full:

> Synthetic development test. Component is Glucose. Property is mass concentration. Timing is point in time. Specimen is serum or plasma. Scale is quantitative. Units are mg/dL. Method is unspecified. For this synthetic case, Method is explicitly not clinically distinguishing.

Test Page Link, insert, extra information and all structured details: blank. No website retrieval or company/patient information. This is a development positive control, not independent evaluation.

Read-only official lookup confirms **2345-7 — Glucose [Mass/volume] in Serum or Plasma**, ACTIVE, release2.83, axes **Glucose / MCnc / Pt / Ser/Plas / Qn / blank Method**, ORDER_OBS **Both**. Expected provisional comparison, only if actual evidence supports it: 92 experimental points, coverage5/6, unknown Method identity and independently supported non-distinguishing applicability. Neither this expected outcome nor the current code/official definition belongs in the extraction input. Payload isolation was checked; no automatic assignment or fabricated review is permitted.

The existing content-bound extraction plan is locally preparable and has **zero canonical duplicates** in the actual ledger. Request key: `f3ac6dac2e83517c807dfd43fc6e06e0d4ffbd4d1c6bca327f0d00b4b082f193`. Conservative complete-request estimate **11,377 / 16,000** uses the existing byte-based upper-bound approximation, not an API-reported token count. This is an operator-prepared plan, not the owner's actual current UI receipt or transfer consent. A correction changing the binding requires a fresh final preflight; this key alone grants nothing.

## Proposed separate request scopes — not active

| Scope | Exact maximum | Resource bounds | Prerequisites |
| --- | --- | --- | --- |
| Extraction | **One attempt, slot31; $0.048 reservation** | gpt-5.4-mini-2026-03-17; low reasoning; 16,000 input; 8,000 output | Separate owner approval, exact current application/content/resource/request binding, unchanged 30-row ledger digest, expiring one-use permission, actual transfer consent and deliberate UI action. |
| Conditional Candidate Review | **One attempt, slot32; $0.06975 reservation** | Same model/low reasoning; 45,000 input; 8,000 output | First-stage success with known settled usage and validated model/schema/domain/quotes/source lineage; no material blocking concern; suitable ACTIVE candidates; exact current scope-ranked catalog; matching source/analysis/parent request and response; canonical duplicate check; separate owner approval/consent and expiring one-use review permission. Currently BLOCKED by the integration/ceiling gaps above. |

**At most two API attempts, combined maximum reservation $0.11775.** After reserving both maxima, remaining local budget would be **$4.70714375**, retaining the unknown hold. Monetary amounts use existing local accounting assumptions, not verified current prices or actual billing. Review count is zero if extraction fails, usage is unresolved, the context changes or no suitable candidates exist. The actual review request size, catalog fingerprint and duplicate check cannot be finalized until the actual first response exists; do not pre-authorize a generic catalog. A prospective cumulative ceiling32 requires explicit approval and a narrowly bound correction; remaining money is not permission.

Both tasks retain store=False, background=False, no tools/model switching, disabled truncation, zero automatic retries and the persistent shared ledger. After each separately approved increment, close that task's permission and return both gates to false. A failed request is not retried. Preserve any unresolved reservation and stop for separately authorized reconciliation.

## Acceptance and minimal owner handoff

Before any remote execution, accept a narrowly scoped correction for the verified Candidate Review blocker, then review its final binding and offline tests. The recommended first approval remains extraction-only; inspect its actual result before approving the exact conditional review. Do not spend on extraction merely to work around the missing second-stage integration.

Later owner actions: load the existing sample, choose Existing Mapping Review, enter2345-7, select Live, personally consent and click **Analyze & Find LOINC Codes** after the operator prepares the exact permission. The adapter binds stable actual source content, fields, component, workflow/current code and resources; it does not require the owner to calculate/copy a fingerprint or recreate a receipt. Preserve the same UI session. The operator performs technical binding/duplicate/ledger preparation. After validated extraction, separately approve and initiate the eligible review with consent. Finally review the original evidence, meaningful differences and limitations, choose the mapping outcome, attest and record the decision. Retaining2345-7 is a valid optional human outcome, never a required result.

Review acceptance requires valid scoped claim IDs/codes, preserved scores/eligibility/unknowns/conflicts, professional explanations and no automatic human acceptance. Record actual tokens, latency, estimated cost, outcome and discrepancies; model agreement with this control is not clinical or independent evaluation accuracy.

Necessary checks in this increment were read-only binding/Git/database/source/ledger/configuration/payload/schema/SDK checks, all PASS, with sockets blocked during Python preflight. **285 protected source/database/environment/runtime/evaluation files remained byte-identical.** Existing Phase6D 100-test and Chrome evidence was inspected rather than rerun; no full suite, repeated UI debugging, browser action or frozen evaluation was performed. No application, model, prompt, configuration, ledger, historical artifact or authorization changes; no API/external requests, spending, dependency installation, commit or push.

**Handoff: complete workflow BLOCKED pending reviewed integration correction; no Live execution approved.**
