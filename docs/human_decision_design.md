# Human decision workflow — Phase 3A

AI-Assisted LOINC Mapping System, December 5, 2026. Educational decision support only; not a clinically validated production mapping system. AI advice and a human's recorded acceptance are distinct. No production code assignment or external write-back occurs.

## Small service boundary

`src/human_decision.py` contains typed Pydantic inputs, immutable serialized context/evidence snapshots, a session-local history service and a deliberately unavailable Phase 3B readiness contract. `src/human_decision_ui.py` renders Human Mapping Review from existing deterministic reports. Existing review controllers return their already validated, currently displayed result; the decision adapter validates it again before labeling a record assisted. It never calls a provider. AI providers have no decision-recording tool or approval field.

The authority is the current confirmed/manual-asserted profile and deterministic pool, not an AI claim. `checked_report` reconstructs the pool in original retrieval order and reruns the unchanged comparison, eligibility and scoring policy. Disagreement, duplicate codes, bad ranks, release mismatch or recognized contradictory assertions blocks decision recording. The controller still depends on the existing validated local retrieval boundary for official membership: it does not turn arbitrary developer-created Python objects into authenticated official data. Synthetic tests deliberately use labeled synthetic identifiers. Manual evidence is a reviewer assertion; quote validity and clinical truth are not equivalent.

## Outcomes and acceptance

| Human outcome | Meaning / specification relationship |
| --- | --- |
| PENDING_REVIEW | No completed acceptance; REVIEW_REQUIRED. Merely displaying a candidate creates no record. |
| ACCEPT_EXISTING_CANDIDATE | Explicit human acceptance of a current eligible candidate; consistent with a DEFENSIBLE_CANDIDATE disposition for this case, without claiming clinical validation. |
| REQUEST_CLARIFICATION | Named missing information; INSUFFICIENT_INFORMATION, never global no-match. |
| INVESTIGATE_FURTHER | Additional search/expert review needed; REVIEW_REQUIRED. |
| CONSIDER_NEW_TERM | Provisional consideration only; neither NO_DEFENSIBLE_MATCH certification nor SUBMISSION_DRAFT_READY. |

Acceptance requires a deliberate selection (default is no selection), explicit confirmation and human rationale with at least three words and twelve alphanumeric characters. This small usability check rejects blank/trivial entries; it cannot establish rationale quality or reviewer qualification. Non-pending dispositions require rationale, and clarification requires a named need. Non-acceptance outcomes cannot carry a selected/accepted code or acceptance checkbox. No score threshold exists.

Only the relevant current shortlist is accepted. ACTIVE status, supported explicit core evidence, Method applicability, panel limitations, hard conflicts and existing candidate rejection reasons remain unchanged. A 92-point candidate may be accepted only after the action; a 100-point ineligible candidate cannot. ORDER_OBS is context, not an exclusion. Other-status terms cannot be approved through this workflow. Review without generated advice, including after provider failure, is labeled **manual**; validated Mock output is **mock_assisted**, validated live output **live_ai_assisted**. No failed live-to-Mock fallback was added. No live calls are authorized in this phase.

## Context and audit lifecycle

A context fingerprint is a content digest: changing the evidence changes the digest. It includes the complete detached ScoringReport (profile/evidence/provenance, query, strategy, pool, official metadata/release, comparisons, eligibility, scoring policy/rule version), workflow origin and validated advisory source/findings. Extraction workflow also binds the original input and reviewed confirmation snapshot. Manual and extraction-reviewed workflows use separate scopes, each split into order/result tracks.

Search runtimes are deliberately excluded from review revision tokens. Identical searches/reruns do not manufacture new identities or invalidate decisions. Advisory findings are resolved to supported facts before hashing so ephemeral reference prefixes do not create differences. Changed selected findings/provider/prompt/contract do change the context. The existing full context validation is retained; canonicalization is only for the decision fingerprint and does not relax provider grounding or paid-call deduplication.

Records contain UUID, UTC timestamps, track/scope, outcome, human rationale/confirmation, selected official candidate and fixed score/coverage snapshot, release, unresolved information, source/provider/prompt/contract, context fingerprint and full serialized report. No reviewer identity or clinical credentials are invented. States are **current**, **superseded**, **stale**. A revised decision links to its prior record; the prior current record links forward and becomes superseded. Material context changes mark the previous current record stale. Returning to old inputs does not resurrect a stale acceptance. Identical record actions return the existing record rather than append duplicates.

At each complete app render the service observes available contexts. Removed/invalid reports, reset, failed setup, edited evidence, missing tracks or changed query/configuration invalidate unobserved decisions. Each decision action independently checks the current context; downstream consumers must call `accepted_for_downstream(context)`, which rejects stale/provisional decisions and rechecks the candidate snapshot against current eligibility. It does not authorize submission. Invalid settings also invalidate session decisions. Unexpected application crashes may interrupt rendering; consumers still require a valid current context, and this prototype is not a transactional production audit system.

## Persistence and UI limitations

The smallest existing persistence mechanism is Streamlit session memory. History survives ordinary reruns; restart, new browser session or lost connection can clear it. No decision file, audit database, export or credential store was added. It is not durable, authenticated, tamper-resistant or shared between users; do not use it as a clinical audit log. History can grow within a session. Only public terminology and purpose-built synthetic inputs are permitted. No PHI collection is authorized.

The compact section presents current candidate summaries, status/release, points/coverage, matching/unknown axes, source, explicit outcome/selection/rationale/confirmation, and current validity. Detailed evidence, exclusions and history use expanders. Existing comparisons retain all official axes, ORDER_OBS and copyright notices. A session summary also shows stale records after a comparison disappears. Existing form fields reach the Python app on form submission; displayed decisions apply to the submitted profile, not unsubmitted browser-only edits.

## Phase 3B extension — no implementation yet

The local database already has `mapto(LOINC, MAP_TO, COMMENT)`, composite source/target key, target index and foreign keys to local LOINC identifiers (see database_schema.sql). Ingestion retains raw relationships. Phase 3A adds no lookup/traversal/replacement function.

Future relationship review should take the current DecisionContext/profile plus official source-target/comment records, resolve every target against the pinned local release, and independently retrieve/score the target against that same confirmed track using existing rules. A relationship never establishes eligibility or automatic replacement. Re-evaluation must create an explicitly inspectable new context/pool and invalidate any affected prior decision. Display one/many targets, raw comments, statuses, six-axis differences, names, release and notices; preserve exclusions.

`NewTermReadiness`/`new_term_readiness` is a narrow, always-unassessed, always-false placeholder for the later independent readiness gate. Missing information alone never establishes no defensible match or submission readiness. Provisional CONSIDER_NEW_TERM cannot bypass this gate. Preserve the prior potassium finding: 22760-3 was DISCOURAGED at 92 points; 2823-3 ACTIVE had a Property conflict; no eligible candidate in that pool does not establish terminology absence. MapTo traversal and workbook generation require Phase 3B/later authorization.

No material specification policy is weakened. The latest owner request refines broad specification outcomes into human actions; the mapping above preserves their distinction. Session-only history, rationale length and separate workflow scopes are documented implementation choices made within the authorized scope.
