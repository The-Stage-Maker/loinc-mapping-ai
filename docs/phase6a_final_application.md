# Phase 6A — final human-in-the-loop application

**December7,2026. Offline implementation complete; owner review required. No network/API calls or spending.**

Current entry point:

```bash
.venv/bin/streamlit run app_final.py
```

`app.py` and `app_v2_1.py` remain unchanged historical entry points. The new application defaults visibly to Mock fixture playback, keeps Live locked, reuses the preserved V2.1 extraction contract/prompt/independent validator, and introduces **final-human-review-v1** only for human review/control. No vocabulary whitelist was expanded; historical failures remain failures.

## What changed and why it is safe

New `src/final_review/{service,ui}.py` separates five things: validated readings, deterministic findings, unresolved structured concerns, untrusted explanatory text and actual integrity/scope failures. Model text is displayed and retained verbatim in the current review/audit; it cannot add a fact, change a score, accept a code or authorize export. It is not parsed by an English word list. Model code/axis/severity is a hypothesis, never sufficient proof of safety.

Confirmed source-supported facts can support **discovery while concerns remain unresolved**. Approval is a separate gate. The internal unchanged scoring report can have an axis-eligible candidate while the application still withholds it from the human-review/acceptance path; it is labeled pending concern investigation. `for_downstream` recomputes the evidence/control state and refuses to supply the report to Candidate Review, human acceptance or readiness while concerns/global findings remain unresolved. No score/shortlist flag is rewritten to bypass existing checked-report guards.

A bounded caution proof requires independently validated readings/source evidence: combined System, observed missing Method identity, and explicit applicability evidence where claimed. Unknown applicability stays unknown. A proof alone does not resolve a notice. A human must read the **entire** explanation, supply an anchored relevant source citation or a genuine structured Method-absence observation, record a meaningful rationale, explicitly attest to the investigation and report that no additional material concern remains. Default is not assessed; Yes/unclear stays blocked. Receipt hashes bind current input, original/edited profile, source history, concern and policy. Draft edits to an investigation withdraw its receipt.

Unclassified/global concerns and concerns without a safe source-backed disposition cannot be acknowledged away. Actual scope, source-role/provenance and quotation-anchor failures withhold all facts and block downstream actions. Deterministic contradictions/unsupported meanings block the affected readings regardless of confirmations. Unknown values/inferences are never promoted to explicit evidence. Material unresolved source concerns require clarification or genuinely new/reconciled evidence, not a score threshold.

**Safety implication:** this is supervised expert judgment, not automatic clinical interpretation of arbitrary prose. A human can misunderstand an explanation or provide incorrect new evidence; the app does not authenticate expertise or prove clinical truth. Human rationale is not automatically true. Independent hard blockers still cannot be waived, and uncertainty must remain unresolved when the expert cannot establish its impact. Some notice categories remain conservatively blocked and need further source investigation. No new agent or notice-classification LLM was added.

## Actual field-by-field workflow

The primary screen has four English steps: enter laboratory information; review meanings/source evidence; compare official candidates; make a human decision. Description and public/synthetic package-insert excerpts are primary. Excerpts use existing `supporting_notes`, so the extraction schema/payload contract was not silently changed. Advanced structured details are optional; no unentered fields are inferred by the UI.

All six axes and Method applicability show original AI/Mock/manual value/state, current reviewed value/provenance, literal source or uncertainty/absence explanation, independent findings and normal correction/confirmation controls. JSON is read-only diagnostic material, not the editing workflow. Human corrections are separately recorded and revalidated against current source; unsupported edits stay blocked. Inferences stay inferred. The original extraction is retained separately. Mixed corrected profiles are conservatively labeled manual for the legacy downstream provenance taxonomy, with per-field source labels and the full bound audit retained in session; they are not relabeled as untouched AI output.

Contradictory source assertions are displayed with their actual fields and quotes, separately from model-detected conflict. Reconciliation requires changed authoritative description/excerpt, an anchored quotation, a rationale and fresh validation; recognizable opposing assertions cannot simply be acknowledged away. It starts a fresh unknown manual profile, retaining prior input/extraction/notices and withdrawing all old confirmations/approvals. Manual recovery on the **same** source preserves existing concerns rather than deleting them. Invalid model envelopes are never partially salvaged.

Source/profile edits, even unapplied review-control edits, withdraw comparisons and downstream availability. New concern actions, query/mode changes and revised evidence invalidate stale contexts. Readiness/download synchronization uses the existing history services; externally retained downloaded files cannot be revoked. Session history is not a durable authenticated clinical audit log.

Discovery tables distinguish unverified lexical records, supported discovery/clarification, confirmed hard conflicts, non-ACTIVE/MapTo investigation and genuinely eligible human-review candidates. Text and exact-code search remain available. Official names, release, axes, status, ORDER_OBS and copyright notices remain accessible. Direct MapTo relationships can be investigated without automatic replacement. Candidate Review V2 receives only the existing eligible context after the concern gate; no unsafe candidate is promoted to obtain an explanation. Human acceptance and protected draft generation remain separate deliberate actions. Missing information or an empty shortlist never proves global LOINC absence.

Extraction failure is explicit. Manual profile recovery and the independent manual search tab remain available; no hidden Live→Mock substitution. Live is intentionally locked in this increment, irrespective of remaining funds.

## Actual replay and application evidence

[Exposed Zinc workflow replays](phase6a_replays.json) consume the four unchanged, already accepted archived V2.1 semantic snapshots. They are **development-informed tests**, not new model outputs, revised historical metrics or actual owner actions. Before concern investigations, independently checked test-confirmed facts survive for discovery, but approval remains blocked. After explicit labeled AUTOMATED TEST investigations, the two normal snapshots support ACTIVE5763-8 (Zinc/MCnc/Pt/Ser/Plas/Qn/blank Method),92points/5axes, eligible for human review. Missing-information remains ineligible. Contradictory Property remains withheld, including the model's omitted assertion, while unrelated facts survive. This is a human-workflow result, not automated accuracy improvement or actual human acceptance.

**Full suite:978 passed in69.40s**, retaining955 previous tests plus23 new Phase6 checks. After final presentation/provenance-label refinements, all23 Phase6 checks passed again in25.84s. Actual Streamlit AppTests and shared services cover:

- Normal field confirmation, full concern investigation, grounded Mock Candidate Review and deliberate AUTOMATED TEST acceptance; source edit makes it stale.
- Missing System/applicability: supported discovery stays visible, unsupported eligibility/draft stays blocked.
- Both contradictory assertions displayed; Property cannot contribute positively or authorize acceptance/export. Shared tests verify new-source reconciliation and fresh unknown review.
- Unsupported Mock input fails visibly; manual recovery works through actual field controls, without fabricated extraction. Same-source recovery retains old concerns.
- Non-ACTIVE/direct MapTo investigation and actual final-UI new-term readiness→verified DRAFT→download→stale withdrawal, on isolated **synthetic** database/template fixtures.
- Adversarial explanatory wording does not change points or auto-resolve approval; genuine integrity/global/unsupported confirmations fail safely. Unapplied field/evidence edits immediately hide old approval/download paths.

No test action is reported as owner or clinical approval. Official source/template files were not used as writable fixtures. Historical regressions exited0:19 retrieval+11 scoring+12 offline extraction+6 review=48 cases. Nine preserved Candidate Review V2 replays passed with sockets blocked; setup19PASS; SQLite integrity/foreign keys and dependency compatibility PASS. No package installation.

[Verification record](phase6a_verification.json) and [offline code binding](../evaluation/final_application_binding.json) preserve evidence. All483 increment-start protected hashes matched before current-status documentation. Original freeze94 pins, prior V2/V2.1 prompts/contracts/policies/metrics/bindings,21 V1/30 V2/22 V2.1 archive files and74 initial B/C artifacts remain unchanged. Final checks:479/483 preexisting files unchanged; only AGENTS.md, README.md, implementation_plan.md and report_outline.md were intentionally updated.38 sensitive exclusion patterns and174 actual runtime files are ignored/untracked;134 final code/dependency pins verify. No credential appears in new outputs. New tests are test_final_review.py, test_final_app.py and test_final_downstream.py. No commit/push.

Ledger is unchanged: **29 attempts,23 transport/domain successes,6 failures,0 pending; known estimate$0.14668875 plus historical unknown hold$0.024; remaining approved$5 budget$4.82931125**. .env, both false gates, closed grants and Mock default were preserved.

## Final evaluation and Live policy

[Two-track final plan](../evaluation/final_application_plan.json) keeps the frozen remaining25-track/50-request A-v2.1/D-v2.1 order/references intact, **not executed**. Its automated track retains the pinned automated policy and transparent failures; deterministic source-verification simulations are algorithms, not human actions. It does not measure the new expert-investigation policy. No fabricated human corrections or confirmation receipts enter automated accuracy. Earlier V1/V2/V2.1 cohorts and exposed replays remain separate.

The human-assisted track predeclares five small synthetic tasks (normal, missing, contradiction/reconciliation, official inactive/MapTo investigation and guarded hypothetical draft). Inputs are recorded, and the MapTo example is selected deterministically from the local release. Owner observations are currently empty. Record initial extraction quality, actual confirmations/corrections and source evidence, unresolved items, discovery/review outcome, correction count, completed/unable/stopped status and measured elapsed time if practical. Exposed examples are development-informed, not independent clinical validation. No human-corrected accuracy is reported as automated accuracy, nor productivity improvement without a suitable comparison.

[Prospective resource policy](phase6a_resource_proposal.json) is **not active**. Current general app remains8000/4000,$0.25,ceiling15 while the ledger already has29 consumed attempts. Proposed quality-first extraction16000/8000 and review45000/8000 share the existing persistent$5 accounting policy and unknown hold. Offline complete-wire sizing: normal extraction11228; normal catalog review21070 at either4000 or proposed8000 output (same-length integer encoding). These are engineering test contexts, not future-context guarantees.

A minimal future interactive demonstration would require separate owner approval for at most **one extraction plus one conditional Candidate Review**, same snapshot/low/storeFalse/no tools/background/retries, maximum reservations$0.048+$0.06975=$0.11775, prospective cumulative ceiling31 from29. Worst-case accounted total$0.28843875 leaves$4.71156125 under5. These estimates are not billing promises or permission. Pin the exact input/version/fingerprint first; pin the actual eligible human-reviewed catalog context and obtain deliberate separate transfer consent before the second call. No eligible context means no review call or substitute.

**Remaining Live blocker:** legacy setting types/review downcasting still enforce15/$0.25/4000-output. A separately approved versioned scoped transport/resource adapter and guarded final-UI Live routing are required. Do not merely edit .env, reset/relocate the ledger, drop holds or reopen closed grants. No Live or remaining-cohort/ConditionE execution is authorized by this report.

## Essential owner usability guide

No repeated technical validation or spreadsheet round-trip is requested. Native Excel remains NOT TESTED/overall compatibility PARTIAL, as previously accepted.

1. Launch `app_final.py`; keep Mock. Expand examples, load normal and extract. Judge whether original versus reviewed values, evidence and confirmations are understandable. Investigate each full notice **only if you can genuinely establish its source-backed disposition**; otherwise leave it unresolved. Inspect candidates and optional Mock review; any acceptance is your separate educational decision.
2. Load missing information. Judge whether supported discovery versus missing System/applicability and blocked acceptance/draft are clear.
3. Load contradiction. Judge whether both source assertions and the reconciliation/new-evidence path are understandable. It is acceptable to stop and request clarification; do not force a resolution for a favorable result.

Optional later human-assessment tasks cover MapTo and guarded drafts; automation already verifies technical safety. Report usability judgments/actual actions, not guessed completion times. Current limitations: per-notice expert investigations take several clicks; existing detailed downstream panels are still verbose; broader natural language and both-track scope remain bounded; no durable/multi-user identity, production deployment or new Live allowance. The next step is owner review of this usable supervised workflow and evaluation/demo scope, not another vocabulary or model-tuning cycle.
