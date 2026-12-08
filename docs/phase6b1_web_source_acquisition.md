# Phase 6B-1 — public laboratory source preparation

December 7, 2026, America/Denver. **Offline implementation and verification complete; stopped for owner review. External retrieval remains locked.** New Test Mapping and Existing Mapping Review are equally important core workflows. A published directory code is a review subject, never an authoritative mapping or an independent reference label. A client question does not establish that the code is wrong.

## Architecture and implemented scope

`src/web_sources/` is an additive service, separate from the preserved Phase6A application and historical experiments:

| Module | Responsibility |
| --- | --- |
| `contracts.py` | Immutable source document, literal blocks, published mappings, citations and versioned input packet |
| `retrieval.py` | URL/public-address policy, simulation-only bounded retrieval contract and permanently locked external entry point |
| `parser.py` | Static HTML preview and manual-source preparation; no clinical interpretation |
| `adapter.py` | Deliberate human selection into the existing AssayInput, citation tracing and stale-receipt validation |
| `existing_mapping.py` | Read-only exact local lookup and unchanged comparison policy for a published code |

The boundary is source → preview → human selection/isolation/scope review → versioned packet → existing semantic extraction and human-review pipeline. Calling the adapter does not execute AI, retrieve candidates, approve a mapping or generate a workbook. There is no new Streamlit acquisition UI in this increment. Current app remains `app_final.py`; its Mock default and locked Live option are unchanged.

No new dependencies were installed or declared. Python 3.12.5 standard library `html.parser`, `urllib.parse`, `ipaddress`, hashing, dataclasses and existing project models/services suffice for this offline scope. Installed httpx0.28.1/requests2.34.2 were inspected but are not used as an allegedly SSRF-safe generic fetcher. Existing Pydantic2.14.4/pytest9.2.0 remain in use. No broad architectural rewrite or historical module modification.

## URL security and transport limits

`retrieve_public_page` always refuses external access. `acquire_offline` is explicitly a **simulation-only** function requiring injected network-free resolver and transport plus `action_confirmed=True`. There is no socket, DNS, HTTP client or production transport implementation in the package. A typed/pasted URL, module import, parser or adapter cannot initiate retrieval.

Simulated controls cover HTTPS as default; HTTP/HTTPS only; standard ports only; rejected credentials, control characters, encoded/numeric alternative hosts, local/internal names, non-global/multicast/reserved destinations and IPv6 transition addresses. All returned DNS addresses must pass; the reported peer must match the validated destination set. Every redirect is parsed and resolved again; HTTPS downgrade is rejected. Defaults: 3s connection, 5s read, 15s total, 1,000,000 bytes, at most2 redirects. Tests cover redirects to private destinations, rebinding-like destination mismatch, HTTP errors, timeouts, malformed sizes, unsupported content and oversized streaming chunks. Only status200/static `text/html`, uncompressed UTF-8/ASCII is supported. Response closing is explicit; no secondary resources, cookie jar, login, JS, crawler or browser automation exists.

**Important unimplemented boundary:** a post-response peer assertion cannot prevent an unsafe transport from already contacting a private service. Nor can the offline coordinator interrupt a blocking resolver or socket. Consequently these contract tests are not a claim of complete network SSRF protection. Before unlocking, a production transport must connect only to validated/pinned addresses, verify the actual peer *before sending HTTP*, preserve original-host TLS certificate/SNI checks, disable proxies/cookies/authentication/implicit retries/redirects, and enforce real DNS/connect/read/overall deadlines and byte limits. DNS rebinding/TOCTOU and hostname certificate behavior need intercepted low-level transport tests. This requires a separately scoped implementation/security review, not an environment flag. No real host or TLS compatibility was tested.

## Deterministic preparation and provenance

The parser preserves headings, paragraph/list/labeled text and simple rectangular table rows. Each block has its original heading, DOM line/column/node location and component association when a single explicit Component/Analyte column establishes it. Original requested/final validated URL, UTC retrieval timestamp, title, source type, SHA-256 of input bytes, parser version `web-source-v1` and limitations remain separate metadata. Hashes identify local content; they do not authenticate a publisher. DOM whitespace is normalized; text is not a byte-exact HTML transcription. The literal text used as evidence is retained verbatim in the prepared block and extraction description. Original raw HTML is not saved automatically.

Navigation, footer, script/style/template/embedded content, recognized hidden content and cookie banners are excluded from selectable evidence. Hidden/mapping-bearing material can remain quarantined for investigation. CSS-class-only visibility and arbitrary site layouts cannot be fully determined without executing CSS/JS; selection remains mandatory. Unsupported encoding, empty/oversized/deep HTML fail safely. Unrecognized bare content, irregular/merged/nested tables remain unavailable for automatic selection, with manual fallback. Missing sections are not invented; incomplete pages can still provide usable independent passages. Unavailable retrieval, unsupported parsing and unrecognized sections are reported distinctly through safe errors/block reasons/limitations.

The parser does not decide six-axis meanings, resolve contradictions or equate units with Property, turnaround with Time, schedule with collection duration, or absent Method with non-distinguishing Method. Contradictory assertions remain visible. Instruction-like text may be displayed as plain untrusted source text and passed as data, but has no configuration, provider, approval or export authority. This does not claim that a future live model is immune to prompt injection.

## Published codes and component boundaries

PublishedMapping retains code syntax, associated mapping label, original row/section text, location and specific component where established; `authoritative=False` is fixed. Recognition is not official membership. Existing mappings never populate axes, become reference labels or bias the independent payload. Mapping columns/sections/identifier-bearing passages and repeated recognizable mapping labels are quarantined. Synthetic tests cover interface/component tables, section mappings, repeats, hidden duplicates, encoded text and separate answer-like mapping names.

Automatic isolation of every answer-like label is impossible with generic HTML. Thus even apparently clean blocks require explicit human confirmation that selected names/passages are independent laboratory evidence, plus scope rationale. If that cannot be established, stop for selection/clarification or separately reviewed manual transcription. A checkbox is a record of review, not proof of clinical truth. The adapter refuses recognized quarantined blocks and mapping-bearing local names/text/headings; it does not merely strip codes and leave their official definitions behind.

On multiple-component pages, exactly one established component must be selected. Cross-component blocks cannot merge; page-wide sections need an additional applicability attestation. Unknown boundaries stay unknown. Complex panels receive a bounded fallback rather than automatic panel decomposition. Order, Result and Both must be explicitly human-selected with a scope rationale; the existing extraction service still independently validates source support and keeps both profiles separate. This source attestation cannot waive those checks.

## Existing Mapping Review

`investigate` requires a selected published mapping, matching component, one track, independent reviewed ComparisonProfile and evidence binding. An unassociated page-level code cannot be guessed onto a multicomponent page. The service calls existing exact-code search against the configured local release, preserving name/status/release/six axes/ORDER_OBS/copyright, and applies unchanged deterministic scoring. It does not put the official definition into independent extraction, use the code as the alternative lexical query or assign/replace a code.

Findings support agreement for human review, confirmed semantic conflict, insufficient evidence/unresolved compatibility, non-ACTIVE status and not-in-local-release. Status and semantic findings may coexist. **Retaining an appropriate existing code is a successful review outcome**, subject to final qualified human review. Findings are not final decisions or durable clinical audit records. Caller-supplied profile/binding cannot themselves prove independent review: the future UI must obtain them from the existing validated human-review pipeline. This inspection result is not a new approval/readiness packet. Direct MapTo and alternative discovery must retain their independent existing safeguards.

Actual read-only official lookup verified:

| Code | Component | Property | Time | System | Scale | Method | Status | ORDER_OBS | Release |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2345-7 | Glucose | MCnc | Pt | Ser/Plas | Qn | blank | ACTIVE | Both | 2.83 |
| 2951-2 | Sodium | SCnc | Pt | Ser/Plas | Qn | blank | ACTIVE | Both | 2.83 |

These definitions were checked against the existing database; synthetic page associations are test inputs, not validated real laboratory mappings or new evaluation gold references. The appropriate/conflicting/insufficient/non-ACTIVE regression scenarios use explicitly synthetic comparison records. Existing rules identify confirmed Property conflict `PROP.MCNC_SCNC`; unknown evidence does not become conflict. No replacement or automatic assignment is emitted.

## Adapter and current application compatibility

The human selects whole prepared literal blocks from one to five sources. Optional package-insert excerpts or other supporting text use `prepare_manual`; no package insert is required. Webpage-only, manual-directory-only, insert-only, other-information-only and combinations share this adapter. No PDF/file-download ingestion exists. Selections are bounded to50,000 UTF-8 bytes, with no truncation or prefilled axes.

The unchanged AssayInput stores selected passages in `description`, separated visibly. Parallel citations map exact description offsets to source hash/block/section offsets; source documents stay separate. `trace_quote` reuses existing quotation validation and additionally requires a literal anchor entirely within one block. Quotes cannot be assembled across documents. `verify_packet` detects changed input/citations/documents via a bound hash and source-text checks. This is tamper detection within a trusted local application, not a signed authenticated clinical record.

A shared Phase6A service test accepts this input and validates a supported manual Component reading without invoking a provider. Subsequent semantic extraction must use the unchanged whole-envelope/source-role/scope/consistency validation and final human-review controls. The import receipt must accompany snapshots and decision bindings in Phase6B-2; that end-to-end UI binding is **not yet implemented**. Source preparation is a prospective input condition, not evidence of performance under the frozen experiment. Existing retrieval, scoring, Candidate Review V2, human decisions, MapTo/readiness and OOXML generation modules remain byte-identical. Their regression tests pass; current UI has not gained a second review workflow yet.

## Actual verification

- **Full suite:1052 passed in71.44s** (978 existing plus74 new tests).
- Focused source/adapter/existing-review suite: **74 passed in0.33s**.
- Nine purpose-built HTML fixture pages; no copied company pages, patient data or proprietary identifiers. “Normal” also supplies the no-existing-mapping case.
- New tests block socket connections/DNS and simulate transport. Source security, byte/time limits, provenance, isolation, multiple components, missing/contradictory/instruction-like content, manual fallback, existing-code findings, stale receipt and existing review-contract handoff pass.
- Historical19 retrieval +11 scoring +12 Mock extraction +6 candidate-review development cases pass; database unchanged. Nine preserved Candidate Review V2 replay executions pass with sockets/DNS blocked.
- Setup19PASS with source hashes; SQLite integrity `ok`, foreign-key check empty; `pip check` reports no broken requirements.
- Increment-start **500 preexisting protected files all unchanged before status-document updates**. This includes .env, ledger/authorizations, original sources/database, frozen data/results, historical prompts/policies/apps and current Phase6A implementation.134 final-app and125 prior-development execution pins verified. No remaining-cohort or Condition E execution.
-13 sensitive-path probes plus174 actual runtime files are ignored/untracked, including `.env`, official sources, generated SQLite/sidecar files, outputs and prospective `runtime/web_sources/` material. Existing ignore rules suffice; no raw third-party page was saved.
- Ledger unchanged:29 attempts,23success,6failed,0pending; known estimated$0.14668875 plus historical unknown$0.024 hold, remaining approved$5 budget$4.82931125. API key presence checked without displaying it. Both Live gates remain false; Mock default unchanged. No API/network/spending/install/commit/push.

[Machine-readable verification](phase6b1_verification.json) records the final preservation result. Historical openpyxl failure and OOXML results remain intact. Native Microsoft Excel remains NOT TESTED; compatibility PARTIAL, accepted for the capstone, with no additional spreadsheet manual testing required.

## Future real-page feasibility and permission gate

No real-page request is recommended **yet**: production network transport/security obligations above remain incomplete. After separately authorized implementation and satisfactory offline security review, propose a separately approved bounded feasibility check: one exact owner-approved HTTPS test-detail URL, **one GET attempt, zero redirects, zero retries**, no linked files/resources, no AI. Pin the allowed host/path and public resolved addresses; stop on DNS/peer/TLS mismatch, non200, any redirect, blocking/login/anti-bot page, unsupported encoding/content, byte/time limit, JS-only/ambiguous content or doubtful terms. Do not substitute another URL automatically.

Before requesting authorization, record public accessibility, applicable terms and automated-access restrictions, robots guidance where applicable, request identification, minimal frequency, copyright/retention, redirect/content-type and static-HTML/JS considerations. Reviewing terms/robots may itself need additional approved requests; those are **not** hidden inside a one-page allowance. Public availability is not unrestricted reuse permission. Do not bypass restrictions. Owner-supplied real URL was not requested or accessed in this increment.

## Phase 6B-2 requirements and decisions

Prioritize two equally visible starting workflows, New Test Mapping and Existing Mapping Review. Provide a deliberate source-retrieval action only after transport approval; otherwise reviewed manual text. Preview independent and quarantined material separately, show source/heading/component boundaries, require target component and Order/Result scope, retain optional insert/other evidence, and display actionable fallback. Never render raw HTML. Preserve prior backlog: raw descriptions primary, optional advanced details, readable layout, less repetition/scrolling, field editors, original/current evidence, accessible controls and clear discovery versus eligibility.

Existing-review screen should show **current published mapping and its official definition | independently reviewed laboratory characteristics | alternative official candidates**. Show separate agreement/conflict/insufficiency/status findings; allow deliberate retention of an appropriate code and expert escalation. Never assume the questioned code is wrong. Final accept/retain/replace decisions remain qualified human actions using existing eligibility policies, with fresh bindings, stale-state withdrawal, MapTo evidence and protected readiness/export gates. Any policy change needs separate scope; source integration does not authorize it. No independent extraction may receive current/alternative code definitions or answer-like mapping labels.

Before UI handoff, integrate immutable source receipts and component identities into source/review/decision bindings; edits or reselection must invalidate extraction/confirmation/comparison/decision/download state. Keep raw source storage local/ignored with explicit retention decisions. Verify actual AppTests for both core workflows, mixed sources, wrong component/scope, adversarial content, insufficient evidence, non-ACTIVE MapTo and stale decisions. Real live-source/AI behavior still needs separately approved tests.

Implementation choices made without detailed owner instructions: standard-library conservative parser; always require human isolation/scope review; simple rectangular component tables first; default resource limits above; no production transport rather than pretend generic DNS checks are sufficient; existing input contract with a separate versioned receipt rather than changing historical prompts; no automatic persistence or UI changes. All are bounded defaults for review, not new authority. Remaining limitations include unsupported complex/dynamic/CSS layouts, uncertain answer-like labels, no real-site/TLS validation, no durable provenance store, no authenticated expertise and no clinical validation.

Recommended next task: review this increment, then scope Phase6B-2 offline source-preview and side-by-side Existing Mapping Review integration. Keep real network and AI locked. A production transport/real-page feasibility increment requires separate explicit approval.
