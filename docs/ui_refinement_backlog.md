# Next UI refinement backlog — owner requirements

Recorded December7,2026 from Phase5C-2R-U-L owner review. **Documentation only; none of these changes was implemented in this increment.** Screenshots establish owner usability observations, not native Live UI performance or clinical validation.

The next bounded increment should:

- Make raw laboratory descriptions and public/synthetic reagent package-insert excerpts the primary input workflow.
- Group advanced structured inputs as optional supporting information; never force users to invent missing meanings.
- Reduce vertical scrolling and repetitive V2.1 labels while keeping actual version/provider provenance accessible.
- Move technical settings, resource policy and diagnostics out of the main workflow, retaining visible blocking status and essential safety information.
- Replace user-facing JSON editing with structured field-by-field controls. Preserve original extraction, evidence/provenance and current validated edits separately.
- Clearly separate discovery-only records, withheld candidates, confirmed hard conflicts, non-ACTIVE/MapTo investigation and eligible human-review candidates. Lexical visibility must not imply semantic recommendation.
- Preserve evidence, uncertainty, actionable notices, explicit final human review and all stale-decision/readiness/download invalidation. UI simplification cannot clear a blocked backend concern or infer new-term readiness from missing information.
- Maintain readable font sizes, adequate contrast, keyboard navigation/focus and usable interaction targets; verify actual Streamlit interactions and essential owner usability observations.

## Input contracts and experimental comparability — decide before implementation

A layout-only emphasis on existing `description`/`supporting_notes` can retain the current AssayInput contract if entered values, source-field identity, null/empty handling and backend semantics remain unchanged. Do not prefill structured facts from expected labels or silently replace contradictory input. Both-track scope still requires independent source support.

A dedicated package-insert-excerpt field, excerpt/source metadata, changed parsing, new context projections or different field precedence requires a versioned input contract, Quote Source enum/role/anchor validation, prompt/schema and snapshot/hash changes. Excerpts remain untrusted source data, never instructions. Use authorized public/synthetic material only; no patient reports, proprietary inserts or new upload/parsing feature is implicitly approved. Preserve licensing/attribution and original source wording. Whole-envelope and consistency boundaries remain mandatory.

Freeze the proposed behavior and resource policy before evaluating it. A pure layout change need not alter the existing backend experiment; changed payloads, defaults, queries, precedence, interpretation or confirmation policy do affect comparability. Record a prospective protocol amendment/version, keep original frozen cases/references/results intact and report conditions separately. Do not tune using exposed development outputs and call them independent validation of the changed version.

Actual V2.1 Live development showed that some supported facts trigger global notice withholding, despite successful Mock workflows. Do not confuse this with absent source facts, silently suppress it in a friendlier UI or claim screenshots resolve it. Keep manual search/evidence recovery and transparent limits available. Any backend change requires separately scoped approval; no broad remediation or additional Live cycle is authorized by this backlog.

Future acceptance checks should cover normal/missing/contradictory raw descriptions and excerpts, actual field editing and evidence anchors, discovery-versus-eligibility, manual recovery, Candidate Review/human decision/MapTo transitions and stale exports. Offline AppTests first; native interactive Live testing needs separate request/budget approval. General application resource limits were not expanded to evaluation settings. Phase4 native Excel limitation remains accepted; no additional spreadsheet testing is required for that milestone.


## Phase6B-2 source-aware workflows — owner addition (December7,2026)

Retain the earlier readability/accessibility/raw-evidence requirements above. Phase6B-1 prepares offline services only; final UI integration is pending. New Test Mapping and Existing Mapping Review must be equally visible. Prioritize a side-by-side current published code/official local definition, independently reviewed lab characteristics, and alternative official candidates. Retaining an appropriate current code is a successful review; no automatic replacement or assumption of error. Show agreement, confirmed conflict, insufficient evidence and non-ACTIVE status distinctly.

Preview/select source sections with component and Order/Result scope, quarantine mapping codes/answer-like labels before independent extraction, and preserve source receipts through all stale-state gates. Page-wide facts need explicit applicability review. Support optional inserts/other technical sources without requiring them. Source download is deliberate only and remains locked until separate transport/security/permission work; no raw HTML rendering, autoAI, hidden authentication or crawling. See phase6b1_web_source_acquisition.md for unresolved network and isolation limits.


## Single-directory handoff — Phase6B-1T owner clarification

One ignored local directory configuration supersedes generalized/multi-site acquisition. Future final UI must expose Open Test Directory using the configured homepage, preserve the site's native search, accept a pasted selected detail URL and fetch only after deliberate action plus separate permission. Homepage/search pages are outside automated detail retrieval scope. No crawler/search results/JS/browser automation. No site HTML assumptions before authorized feasibility. Keep employer-specific host/path/URLs out of public source/fixtures/docs.

Transport is prepared offline, disabled/no grant; original entry remains locked. Policy review and one-page feasibility need separate approval. Preserve optional inserts/manual/other evidence, component/track and code isolation, receipt/stale bindings, equal New Test Mapping/Existing Mapping Review, and side-by-side current mapping/reviewed evidence/alternatives. No automatic replacement; retention can be successful.


## Phase6B-2 disposition (December7,2026)

Implemented in app_workspace.py: four separately rendered stages; equal NewTestMapping/ExistingMappingReview; optional source combinations; configured directory link/URL input with disabledimport; synthetic preview/component selection/quarantine; receipt and literal-lineage binding; compact7-rowreview/oneeditor; verified consideration-citation reuse; semantic-first results/currentcode side-by-side; deliberate retention/conflict/insufficiency/status investigation; stale state/decision/readiness/download controls. Historical apps/policies preserved. See phase6b2_ui_refinement.md for actual tests and minimal owner clarity check.

Remaining: owner subjective usability judgment; separately authorized websitepolicy/realpage/parserverification; arbitrary-inputLiveAI/finalLiveUIrouting; real browser/accessibility assessment. Expanded legacy optional MapTo/readiness/advisory details remain verbose. No new models, scoring tuning, sourceframework, network, spending or grants in this increment.


## Phase6B-3 bounded disposition

Owner-reported Zinc usability issues addressed without redesign: suitable alternatives use existing full eligibility and exclude current code from display; unresolved compatibility is separate from pending considerations and confirmed conflicts. Policy/points/eligibility unchanged. Directory/manual entry visible; current code near objective; evidence review controls only when evidence exists; row-local checks/plain labels/full literal evidence; no duplicate unchanged values; separate Unknown/Conflicted/applicability wording; current case/status across stages. Component changes clear obsolete selections. Historical6B2 preserved; new entry app_polished.py.

Remaining: owner optional clarity spot-check, System-relationship policy review if desired, separately authorized website permission/feasibility and LiveAI integration. No new semantic rule, model experiment or real retrieval. See phase6b3_final_polish.md; do not ask owner to rerun technical regressions.


## December 8 — Phase6C-1A bounded copy and execution readiness

Owner-requested plain-language source labels/instructions, optional insert labeling, unavailable-import message and Advanced Diagnostics disclosure applied in the new `app_live_ready.py` condition. Historical entry points are preserved. Demo remains default; no website or Live AI activation. Actual AppTests verify the requested wording and deliberate separate extraction/review controls. See [readiness report](phase6c1a_live_integration_readiness.md). Owner visual/usability judgment remains pending; no broader redesign or new semantic policy.


## Phase6C-1B-E owner observation — December 8, 2026

Before Live analysis, the manual-review placeholder displays Unknown characteristics and a misleading ready-to-compare status. Future bounded UX correction should distinguish "Not analyzed / awaiting Live extraction" from completed extraction and from deliberately initiated manual review, without suppressing genuine unknown evidence or changing scoring/eligibility. Owner-reported concern recorded only; no bound UI/application changes during the single-request verification. Test confirmations must not be presented as owner review.


## Phase6D product correction — December8,2026

New app_capstone.py condition removes routine source essays, per-axis confirmation and informational-note investigation forms before useful comparison. New automatic source/provisional/decision-level policy is explicit and separately bound; old apps unchanged. Two workspaces, automatic bounded discovery/grounded deterministic explanation, current mapping retention/conflict/uncertainty and protected draft flow. No pre-analysis Unknown profile; pending corrections withdraw results; consumed exact Live authority disables the action. Owner usefulness judgment remains pending, not inferred from automated control counts. No real permissions or external execution; see phase6d_workflow_simplification.md for bounded component parser/notice/capture limitations.


## Phase6D final scope-aware ranking disposition — December 8, 2026

Implemented in separately bound app_capstone_scope.py: semantic-first non-excluding intended-use tie-break, professional scope explanation, leading suitable candidates with optional additional suitable terms, separate Both current-code fields and both decision summaries. Track-local decision changes retain the other track; source/interpretation changes withdraw stale decisions/downloads. All safety/clinical rules unchanged.100targeted/affected tests and actual local Chrome Demo/field verification PASS; owner usefulness review remains pending. Both name-only discovery remains Result-only (labeled); comprehensive multi-component/panel support deferred beyond capstone. Live/directory access remains disabled. See phase6d_scope_prioritization.md.
