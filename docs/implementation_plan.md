# Implementation plan and acceptance tracker

Planning baseline: November 24, 2026, America/Denver. Submission deadline: December 18, 2026. Status: Phase 1B approved by owner; Phase 1C implementation and owner-reported manual browser verification completed November 27, 2026, with open Phase 2A safety/usability findings. Phase 2A-1 mock extraction foundation completed November 27, 2026; owner browser observations and automated verification completed December 2, 2026. Owner reports Phase 2A-1 committed/pushed. Phase 2A-2 OpenAI extraction implementation and offline verification completed December 3, 2026; Phase 2A-2 final development verification completed: nine scenarios exercised in ten attempts with documented semantic failures, original parsing cause UNKNOWN; gates disabled, ceiling exhausted; ready for owner milestone review.

Current milestone (December 4): Phase 2A-2 committed/pushed per owner; Phase 2B-1 offline implementation and automated verification complete, awaiting owner review. Both live gates disabled; ten-attempt ledger preserved.

## Environment inspection

| Item | Observed November 24 |
| --- | --- |
| Repository | Existing root `loinc-mapping-ai`; origin `https://github.com/The-Stage-Maker/loinc-mapping-ai.git` |
| Git | 2.50.1; `main` tracking `origin/main`; no ahead/behind reported against local remote-tracking state; no network fetch performed |
| Initial changes | `PROJECT_SPEC.md` untracked; tracked README.md and .gitignore unchanged |
| Latest local commit | `fbcb660 Add Python gitignore` |
| OS / CPU | macOS 26.6.2, arm64 |
| VS Code CLI | 1.147.0, arm64; CLI emitted a macOS signing diagnostic but returned version information; editor interpreter selection not verified |
| `python` | `/opt/anaconda3/bin/python`, Python 3.13.9 |
| `python3` | `/Library/Frameworks/Python.framework/Versions/3.12/bin/python3`, Python 3.12.5, arm64 |
| Environment | No project virtual environment found; inspected python3 is not in a virtual environment; uv not found on PATH |
| SQLite | Python 3.12 SQLite 3.45.3; in-memory FTS5 table creation succeeded |
| Dependencies | Streamlit, Pydantic, pandas, openpyxl, RapidFuzz, pytest, dotenv, and OpenAI SDK not discoverable in inspected Python 3.12; other interpreters not inventoried |
| Current ignore rules | Ignore .env, .venv and Streamlit secrets; project-specific source/DB/output exclusions still needed before data is staged |

All five stated files exist in `../loinc-source-files/`: Loinc.csv (~80 MB), MapTo.csv (~120 KB), SourceOrganization.csv (~36 KB), LoincLicense_5.8.txt (~25 KB), and LoincLabSubmissionTemplate.xlsx (~24 KB). Read-only inspection verified the specified Loinc.csv headers, MapTo headers `LOINC`, `MAP_TO`, `COMMENT`, and SourceOrganization headers `ID`, `COPYRIGHT_ID`, `NAME`, `COPYRIGHT`, `TERMS_OF_USE`, `URL`. No complete row-count/content validation has run. The workbook ZIP lists Submitter Information, Submission, and Example Submission sheets and submitter named ranges; cell requirements and preservation compatibility remain unverified. Source files were neither modified nor copied.

## Specification review and proposed resolutions

| Finding | Resolution / dependency |
| --- | --- |
| Section 23 asks for a broader initial implementation than the authorized phase | Latest user request governs: Phase 0 foundation only, now approved. |
| Spec uses `loinc-mapping-copilot/`; repository already has another name | Apply proposed contents directly at the existing root. Do not rename or nest the repository. |
| Expected data paths differ from downloaded sibling files; license filename differs | After approval, support configured source directory and explicit template/license paths, with documented repo-local paths as an alternative. Prefer reading originals in place; no copying required. |
| Deadline omits year; release example initially lacked provenance | Deadline is December 18, 2026. Owner has now confirmed downloaded release 2.83; Phase 1 still must reconcile contents/counts. |
| ORDER_OBS is informational but also listed as a hard-conflict rule | Never reject solely on ORDER_OBS. A context conflict needs independent evidence of incompatible order/result meaning; otherwise flag review. |
| Spec permits model hard-conflict override with REVIEW_REQUIRED | Model may explain disagreement but cannot restore eligibility or return a defensible recommendation for a disqualified candidate. |
| AssayInput allows `both`; extraction/provider example returns one profile | Return a validated collection of one or two track-specific profiles. Keep search and decision records separate by track. |
| Five pipeline outcomes but four Decision UI outcomes | Model review decision separately from export state. SUBMISSION_DRAFT_READY describes an artifact, not mapping correctness or submission readiness. |
| Official field preservation versus snake_case candidate models | Preserve exact source columns in SQLite; explicit aliases map to internal model names. Include release provenance in result records. |
| Evidence unknowns, blank Method, scoring denominator, and lexical/semantic combination unspecified | Define a documented scoring contract before ranking work. Unknown axes earn no positive evidence, remain visible, and cannot inflate certainty through denominator changes. Show evidence coverage separately. Use explainable labels; no probability claims. |
| Different component without a validated synonym is called a hard conflict | Unrecognized wording alone means unknown. Hard conflict needs explicit incompatible concepts; use a small reviewed synonym map and conservative rules. |
| Generic blood, units, specimen compatibility, and method significance can be overinterpreted | Distinguish exact matches, supported compatibility, conflicts, and unknowns. Normalize via traceable public rules; require review when interpretation is uncertain. |
| Panels and two-component orders exceed simple name matching | Retrieve existing panel terms without claiming panel membership validation from these five files. Treat individual results as separate tracks/cases; defer full panel decomposition or request public supporting files if essential. |
| No retrieved match does not establish global absence | Report “no defensible match found in this search,” retain query history, and require human confirmation before drafting a new-term request. |
| Dataset specification asks for 15–20 examples but listed minimums total 18 | Plan exactly 18 initial cases: 5 straightforward, 5 ambiguous, 3 order/result, 3 no-match/submission, 2 invalid/conflicting. Count cases separately from tracks. |
| Invalid example includes ordinal scale but input has no explicit scale field | Propose an optional user scale hint or capture the contradiction through editable profile evidence; decide schema before tests. |
| SourceOrganization is required but behavior is undefined | Inspect IDs/notices and retain source metadata; do not invent a join to Loinc.csv. Display applicable term notices regardless. |
| “At least three generative-AI techniques” may depend on course rubric | Demonstrate structured generation, separate extraction/review prompts, retrieval-grounded review, and narrative drafting/orchestration. Confirm the instructor counts these as distinct techniques; retrieval alone is not generation. |
| Real API optional; capstone needs demonstrated generative AI | Make offline/mock operation reliable, but separately demonstrate and evaluate actual API-backed extraction/review if rubric requires it. Obtain approval for provider, model, credentials setup, and spending. |
| Workbook required fields and formatting unknown | Inspect template cells, instructions, merged ranges, validations and formulas before mapping. Preserve original hash; visually inspect exported copy. Missing identity fields remain highlighted, never invented. |
| License notice supplied but distribution details unverified | Read full local license and relevant official documentation before distributing data/template or making licensing claims. Use attribution verbatim; do not assume public access implies unrestricted redistribution. |
| Test metrics lack denominators and target thresholds | Define eligible subsets and thresholds before scoring; distinguish raw model violations from application-visible violations. See evaluation gate below. |

## Recommended architecture

Use a small local application with separate responsibilities. Streamlit is the screen; it should call ordinary Python services instead of containing the search logic itself. Pydantic is a form inspector that rejects malformed inputs and AI responses. SQLite is the local searchable terminology catalog. RapidFuzz helps find similar wording; explicit six-axis rules decide whether similar wording is actually compatible.

The flow is input → one semantic profile per order/result track → user corrections → local retrieval of about 50 candidates → deterministic comparison → best eligible 3–5 candidates → optional AI explanation → human review → optional draft workbook. Keep relevant inactive terms and MapTo replacements in a separate review section. If fewer than three eligible candidates exist, show fewer rather than filling the list with invalid matches.

Use focused provider methods for extraction, review, and draft narrative. OpenAIProvider and clearly labeled MockLLMProvider share the same contract. If the API fails, users can edit a structured profile and still search locally. Mock outputs demonstrate workflow wiring; they do not establish AI accuracy. Validate every provider response, preserve hard-conflict decisions, limit candidate IDs to the supplied shortlist, and treat input text as data rather than instructions.

Keep source artifacts read-only and derived SQLite data separate. Store import metadata (source hashes, declared release, schema/import version and counts) so stale databases are detected. Build with streaming or chunked CSV reads, indexed lookup, and FTS5 when available; provide a bounded lexical fallback and test it even though this machine supports FTS5. Freeze one verified release for evaluation and the demo instead of chasing a newer release near the deadline.

Use a SearchRecord to capture track, corrected profile, evidence, search terms, retrieved codes, scoring configuration, exclusions, release, and timestamps. Keep it in session memory for the MVP; user-requested artifacts may contain a summary. Changing input or profile invalidates downstream results so an old recommendation cannot be exported for a new case. No multi-user database, vector database, or agent framework is needed for this scope.

## Incremental schedule

The owner approved Phase 0, Phase 1A ingestion, and Phase 1B retrieval plus naming update. Original P1/P2 labels remain for traceability. Phase 1C semantic comparison/scoring is now authorized and completed below; Phase 2A-1 mock extraction foundation is authorized and completed below; Phase 2A-2 implementation/offline verification is now authorized and completed below; live calls and later Phase 2 work remain pending authorization. Check off a milestone only after its acceptance evidence is recorded. Every increment should end with a small runnable result and relevant tests.

| Status | Dates / milestone | Work and deliverables | Acceptance gate |
| --- | --- | --- | --- |
| Done | Nov 24: P0 planning | Inspect environment/spec, create AGENTS and this plan | Only planning files added; no package installs, source changes, commits or pushes |
| Done (Nov 24) | Nov 25–26: P1 foundation / approved Phase 0 | Confirm decisions; .venv setup, dependency manifest, pyproject, ignore rules, .env.example, config, typed models, setup verifier, minimal Streamlit setup screen | Python interpreter is consistent; offline model tests pass; missing files give actionable messages; secrets/raw data/generated DB/output ignored; no real source data staged |
| Done (Nov 24) | Nov 27–28: P2 data / approved Phase 1A | Import CLI, official-column storage, source manifest, row counts, duplicate/null/code checks, indexes, FTS5/fallback, release validation | Import from approved configured paths; counts reconcile to CSV; sampled fields match exactly; source hashes unchanged; repeat build safely replaces derived DB; absent required columns fail clearly |
| Done (Nov 24) | Nov 29–30: P3a / approved Phase 1B retrieval | Query-only normalization, exact lookup, FTS5 and fallback lexical pools, stable limits, separate contexts, search UI | Synthetic tests pass; official smoke targets and misses recorded separately from final evaluation; inactive terms visible; no ORDER_OBS exclusion; no source/DB changes |
| Done; manually verified with open findings (Nov 27) | Nov 29–30: P3b / approved Phase 1C semantic scoring | Configurable six-axis comparison, eligibility, hard conflicts, explainable scores, shortlist | Hard-conflict and unknown/blank Method tests pass; weights/formula documented; model-independent operation; owner completed three browser smoke tests; findings tracked for Phase 2A; human review remains required |
| Verification complete; ready for owner commit/push decision (Dec 2) | P4a / Phase 2A-1 mock extraction foundation | Versioned prompt/schema, source-bound evidence validation, separate tracks, editable summary, deterministic mock provider | 240 tests pass; 12 extraction, 19 retrieval and 11 scoring smoke cases; owner manual scenarios 1–2 pass, 3 partial, 4–5 unperformed; remaining functional checks automated; usability backlog recorded |
| Complete with open findings; owner review (Dec 3) | P4b / Phase 2A-2 OpenAI extraction | Responses/Pydantic adapter, persistent cost/count guard, safe error handling, gated UI, offline tests and partially executed live plan | 288 tests; regressions green; 318 tests; all scenarios exercised; first attempts5 PASS/3 FAIL/1 PARTIAL, molar repeat PASS; semantic errors contained; original parse cause UNKNOWN; gatesfalse, count exhausted |
| Pending | Dec 3–4: P5 grounded review | Candidate-review prompt, output allowlist, service workflow, live API happy path if approved | End-to-end input → profile → shortlist → explanation works; unknown code rejected; conflicts remain disqualified; UI identifies provider mode and human-review requirement |
| Pending | Dec 5–7: P6 review and MapTo | Outcomes, missing-information questions, no-match limits, MapTo one/many targets and comparison | All decision branches work; targets resolve to local data with names/status/release; differences shown; no automatic replacement; both tracks remain separate |
| Pending | Dec 8–10: P7 submission drafts | Template mapping, narrative prompt, evidence-limited fields, colors, summary, dated export and download | Original template hash unchanged; expected sheets/headings/formulas retained; explicit green/inferred blue/missing yellow; missing facts not invented; manual draft entry supported after warnings; no external submission |
| Pending | Dec 11–12: P8 evaluation and fixes | 18 synthetic cases, verified golden references, evaluation CLI, JSON/CSV metrics, regression fixes | Evaluation definitions fixed; critical safety gates pass; subgroup counts and actual/mock results separated; app walkthrough and workbook inspection pass |
| Pending | Dec 13: feature freeze | Freeze prompts/rules/dependencies/release; select demo cases; only defect fixes afterward | Required app flows complete; no unresolved critical defects; documented limitations and reproducibility commands |
| Pending | Dec 14–15: report and README | 4–6 page report, architecture/evaluation/limitations, setup guide, notices, future work, demo script | Report meets page limit; techniques tied to actual features; setup steps accurate; attribution and privacy language present |
| Pending | Dec 16: rehearsal | Timed 8–10 minute run showing clear match, ambiguity/conflict, both tracks, MapTo and draft export | Rehearsal fits time; synthetic/public content only; live/offline distinction and human review explained; backup workflow rehearsed |
| Pending | Dec 17: release rehearsal | Final recording, fresh-environment install with approval, final ZIP/repository review | Clean setup reproduces search/tests; video duration valid; ZIP excludes credentials/private/raw licensed files unless distribution explicitly cleared; Git commits/pushes only if approved |
| Pending | Dec 18: submission | Submit approved artifacts through course process | App/repository, README, report and recording ready; no new features |

## Setup sequence (historical Phase 0 completion)

1. Completed: created `.venv` with the explicit Python 3.12.5 executable. VS Code interpreter selection remains a manual user step; Anaconda was not changed.
2. Completed: wrote dependency ranges and installed only in `.venv` with owner approval. Saved exact versions in requirements-lock.txt; no additional direct dependency was added.
3. Completed: ignore rules precede any data generation. Configured sibling-source path defaults and explicit license/template options; `.env.example` sets release 2.83. No local `.env` or API credentials were created.
4. Completed: setup diagnostics, basic models, header validator, and setup screen. Importer and live AI remain deferred.
5. Completed: documented verified CLI/test/launch commands in README. Database build and evaluation commands will be documented when implemented.

## Evaluation contract to finalize before implementation

- Each golden record includes synthetic input, track, evidence, acceptable verified code set or expected escalation/no-match behavior, and rationale. Any expected code must be checked against the pinned CSV and six axes before inclusion. Use acceptable sets where several codes are defensible.
- Top-1 accuracy and top-3 recall apply only to tracks with verified acceptable codes. Report denominator and numerator; define top-3 as at least one acceptable code among the first three. Report no-match and ambiguity separately.
- Escalation rate measures correctly flagged cases among those labeled for escalation; also report unnecessary escalation on matchable cases to discourage an “escalate everything” strategy.
- No-match handling measures appropriate qualified no-match decisions for curated synthetic examples. A limited search cannot establish absolute terminology absence.
- Report structured-output validity before retries and after bounded retries, hard-conflict detection, elapsed time using a monotonic clock, actual external request counts including retries, and per-case errors. Publish mean runtime and useful range; do not invent an API latency target before measuring.
- Report raw AI code-allowlist violations separately from application-visible hallucinated codes. Critical gate: zero displayed/exported invalid codes; raw model failures must remain visible in evaluation rather than being hidden by filtering. The spec's per-case retrieved-code definition applies even if an invented recommendation happens to exist elsewhere in the release.
- Proposed gates requiring review: 100% tested hard-conflict detection, 100% zero application-visible hallucinations, top-1 ≥80% and top-3 ≥90% on matchable tracks, and ≥90% correct escalation/no-match handling on their respective subsets. With small subsets, publish counts and round the required pass count upward. These are educational targets, not clinical validation.
- Mock evaluation tests plumbing and safety only. Report actual AI performance separately using a recorded model, prompt version, release and configuration. Repeat selected cases to disclose variability if budget permits.

## Risks, dependencies, and fallback order

The November 30 milestone is close, leaving limited time after plan review. Remaining dependencies are approval for subsequent increments, import reconciliation of owner-confirmed release provenance, official documentation for normalization/licensing, inspected workbook requirements, an approved LLM model/API budget, and confirmation of the course rubric. Lack of API access blocks live AI evidence, but not local search or mock-based tests.

If time slips, cut optional RAG, elaborate visuals, extra examples beyond 18, and panel decomposition first. Keep required retrieval, three demonstrated techniques, safety checks, workbook export, evaluation, report and recording. If a required feature misses its gate, report the gap and obtain a scope decision; do not quietly label incomplete work finished. Preserve Dec 13 freeze and Dec 17 reproducibility/recording buffer as far as possible.

## Decision log for user review

| Decision | Recommendation | State |
| --- | --- | --- |
| Current scope | Complete remaining seven live cases and offline milestone verification | Complete with findings; ten attempts, gates false, no further calls or Phase 2B; owner review before commit/push |
| Phase 1C manual verification | Record positive control, confirmed Property conflict, and missing Property observations | Complete with open safety/usability findings; not clinical validation |
| Evidence consistency | Contradictory semantic values/support must require clarification, not confirmed status | Bounded checks implemented in Phase 2A-1; general language understanding remains unverified |
| Profile presentation | Immediately visible editable six-axis summary; expandable evidence | Owner verified population/evidence; automated UI checks pass; scrolling, clarification visibility and diagnostic navigation remain non-blocking refinement items |
| Candidate/decision labels | Separate strong review, clarification-needed and hard-conflict-excluded candidates; distinguish insufficient information from no defensible match | Open; missing information alone must not initiate submission |
| Coverage and warnings | Consider weighted coverage alongside axis count; reduce repetition without losing safety information | Evaluation consideration / later UI refinement; not implemented |
| Runtime and installs | Python 3.12.5 local .venv; dependencies installed there only; Anaconda untouched | Approved and completed |
| Source layout | Read sibling sources through configurable paths; preserve originals | Approved read-only; no copy/modification authorized |
| Release provenance | Owner confirmed 2.83, August 19, 2026, Loinc_2.83.zip; 112,405 total and 69,651 laboratory concepts | Independently documented counts match actual imported rows; archive authenticity unverified |
| Semantic conflicts | ORDER_OBS never sole exclusion; order/result separate; say “No defensible match was found” | Approved; other conservative safeguards retained in plan |
| Both-track and scale schema | Profile collection per track; retain original AssayInput fields for now | Separate tracks approved; optional scale hint deferred |
| AI provider/model/budget | Approved snapshot; 10 cumulative attempts, 8,000 input/4,000 output, $0.25 estimate cap | Count exhausted; $0.04616625 known cost + $0.024 unknown reservation; $0.17983375 remaining estimate; gates false; future calls need new explicit limits/approval |
| Verification ownership | Codex performs feasible automated functional/integration/UI/regression/safety checks; owner focuses on clinical judgment, requirements and essential usability | Approved Dec 2; avoid redundant owner tests and provide a consolidated pre-commit report |
| Evaluation targets | Review proposed thresholds and expected-label adjudication | Proposed; confirm before evaluation |
| Course rubric | Confirm technique counting, exact submission cutoff/timezone, artifact delivery requirements | User/course confirmation needed before final packaging |
| Distribution | Keep source data local; verify license/template distribution terms before packaging | Pending full review |

## Validation and progress log

- Nov 24: Read PROJECT_SPEC.md in full; inspected local Git status/history/remote, README/ignore rules, interpreter versions, dependency availability, CSV headers, workbook ZIP structure and license opening. FTS5 in-memory smoke check passed. No application tests exist or were run. No network remote verification, package installs, source copying, application implementation, commits or pushes performed.
- Future milestones: record actual commands, test counts/results, known limitations, and approval-dependent work here after each increment.

## Phase 0 implementation decisions and handoff

The overall approach and foundation dependencies were approved by the owner after
planning. Implemented now: Python 3.12.5 .venv, the initial folder structure,
configuration, Pydantic contracts, read-only CSV header checks, shared diagnostics,
CLI verifier, minimal Streamlit screen, synthetic tests, and setup documentation.
At the end of Phase 0, unimplemented modules were documented directory placeholders.
Phase 1A subsequently added the importer/build script and Phase 1B added lexical
retrieval; Phase 1C added deterministic comparison/scoring. Providers, the final
evaluation runner and workbook generator remain unimplemented.

Official release provenance supplied by the owner: 2.83, August 19, 2026,
package Loinc_2.83.zip, 112,405 total concepts, 69,651 laboratory concepts.
Sources: https://loinc.org/downloads and https://loinc.org/kb/loinc-release-notes.
The owner reports the next regular release in February 2027 and a transition to
monthly releases in 2027. These are provenance/planning notes, not release automation.
The runtime version is configured through LOINC_VERSION; .env.example sets 2.83.
No application module hardcodes this release. Future evaluation must report it.

**Phase 1 acceptance additions:** record configured version and source hashes in
an import manifest; compare actual CSV rows to 112,405 and a documented laboratory
subset to 69,651. Verify how the official counts treat status/subsets. Investigate
any difference, retaining evidence and reporting the discrepancy rather than
silently changing reference counts. Use schema-driven imports/configuration so a
later release can be loaded without core logic edits. No automated updater.

**Historical Phase 0 handoff (superseded by Phase 1A completion below):** Implement local data ingestion only: streaming
Loinc.csv import into SQLite, exact official field preservation, source hashes,
release/count reconciliation, repeatable safe builds, setup diagnostics for the
generated database, and importer tests using synthetic fixtures. Do not implement
candidate retrieval/scoring, LLM integration, or workbook generation yet. Preserve
original sibling files; do not copy, commit, push, or install new dependencies
without approval.

### Phase 0 validation results — November 24, 2026

- `.venv/bin/python -m pytest -q`: **33 passed in 0.47s**. Includes models, synthetic CSV headers, config precedence/missing files, and Streamlit AppTest checks for release/disclaimer and missing-file handling. An initial cold-start UI test exceeded AppTest's 3-second default; increasing its timeout to 15 seconds resolved the harness timeout.
- `LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py`: **17 PASS**, exit 0. Loinc.csv has 40 header columns, MapTo.csv 3, SourceOrganization.csv 6; row counts not read. Original license and workbook present/readable only, not fully content-validated.
- `.venv/bin/python -m pip check`: no broken requirements. Python 3.12.5, SQLite 3.45.3, FTS5 available.
- Tested direct dependencies: Streamlit 1.67.0, Pydantic 2.14.4, pandas 2.3.3, openpyxl 3.1.5, RapidFuzz 3.14.6, pytest 9.2.0, python-dotenv 1.2.4, OpenAI SDK 2.54.0. Full resolved dependency inventory is requirements-lock.txt.
- Read-only `git check-ignore` probes: **17 protected paths ignored**, covering .venv, .env variants, internal-data directory, official files, template, databases/SQLite sidecar, and output. **5 intended paths trackable**: .env.example, data/loinc/README.md, templates/README.md, output/.gitkeep, requirements-lock.txt. No data staged.
- SHA-256 checks before and after work confirm all five original sibling source files unchanged. No official file copied into the repository.
- `git diff --check` passed. No commits, pushes, live API calls, retrieval/scoring, row imports, evaluation execution, or workbook generation. A live browser session was not exercised; Streamlit was executed through its built-in headless AppTest.
- Package download initially failed under sandbox network restrictions; approved network escalation installed packages into the same .venv. No global install or Anaconda modification.
- Stop here for owner review. Remaining decisions: Phase 1 authorization; later model/budget, evaluation targets, rubric details, and distribution review.

## Phase 1A completion and decision log

- Owner authorization: Phase 0 was manually browser-tested and committed/pushed by
  the owner (`2bea440`). This increment is ingestion only, using the existing .venv;
  no dependency installations, commits, pushes, AI calls or broader features.
- Implemented `src/loinc_db.py` and `scripts/build_loinc_db.py`: streaming import of
  all three CSVs, all official columns/values, strict validation, relational keys,
  eight explicit indexes, FTS5, source hashes and versioned COMPLETE manifest.
- Accepted simple architecture: raw fields stay TEXT, configurable paths resolve
  from repository root, public release-reference data is separate from code/config,
  and atomic publication replaces the DB only after validation.
- Read-only app/CLI diagnostics expose DB availability, timestamp, release/schema,
  validation and row counts. UI checks source size/mtime; CLI --verify-hashes
  recomputes source hashes. No database mutation is exposed in the UI.
- Independently checked official downloads/release notes on November 24, 2026.
  Actual total/class/status counts match documented 2.83 counts; no discrepancy.
  MapTo/organization counts are reconciled locally, not claimed as independently
  published counts. Original ZIP/checksum remains unverified.
- Actual import: 112,405 LOINC, 4,667 MapTo, 150 organizations; laboratory count
  69,651. Database 135,249,920 bytes; final measured total build
  2.2618s. FTS and SQLite integrity checks passed.
- Validation evidence: **69 tests passed in 1.90s**, **18 setup checks passed** with
  full source hashes, all five originals unchanged, every imported value compared
  exactly, 19 protected Git paths ignored and 5 intended paths trackable.
- Details, hashes, limitations and actual schema are in
  [ingestion_validation.md](ingestion_validation.md) and
  [database_schema.sql](database_schema.sql). No source data/DB staged.
- Stop after Phase 1A. No blockers to review; limitations include unverified archive
  authenticity, syntax-only identifier checking and fast UI source checks.

**Historical Phase 1A handoff (Phase 1B now completed below):**

> Proceed with Phase 1B: deterministic local candidate retrieval only. Read
> PROJECT_SPEC.md, AGENTS.md, and docs/implementation_plan.md first. Use the existing
> versioned SQLite database and .venv. Implement transparent query normalization,
> bounded FTS5/lexical retrieval with a tested fallback when FTS5 is unavailable,
> exact-code lookup, candidate models mapped from official fields, and an initial
> search UI with names, status, six axes, ORDER_OBS context, release and copyright
> notices. Preserve separate order/result tracks and show relevant inactive terms
> separately; ORDER_OBS alone must never exclude a code. Add meaningful synthetic
> tests and validate sample lookups against the official local database. Do not
> implement semantic scoring, live AI, or workbook generation yet. Do not modify
> original files, install dependencies, commit or push. Report checks and stop.

## Phase 1B completion, naming decision, and handoff

Owner approval: Phase 1A was manually browser-verified, committed and pushed by the
owner. Starting commit was `89a5070`; the initial working tree was clean, Python
3.12.5 and all 69 baseline tests passed. This increment implements deterministic
candidate retrieval only. No package install, source/DB mutation, live API call,
semantic scoring, workbook generation, commit or push was performed.

Naming is approved: **AI-Assisted LOINC Mapping System**. Subtitle:
**Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation**.
App/browser title, README, PROJECT_SPEC, instructions, project metadata and relevant
tests use the new name. The repository remains loinc-mapping-ai. PROJECT_SPEC's
only changes are title/subtitle; its technical requirements and functionality remain.

Decisions and rationale:

- Query normalization is a separate pure module. Lexical aliases are transparent
  conveniences, never validated semantic synonyms. Official values remain untouched.
- Exact lookup and text search use read-only SQLite, bound parameters, input and
  result caps, a SQL progress timeout, and a same-transaction manifest check.
- FTS5_LEXICAL uses whole-token AND/alias-OR matching, exact component wording tiers,
  BM25 within tiers and code ties. It computes no six-axis semantic score.
- LIKE_FALLBACK is explicit, deterministic substring retrieval across the same
  fields. Different Unicode/substring semantics and ordering are documented.
- Total default cap 50 reserves up to 10 other-status slots, retaining an ACTIVE
  slot if available. Both contexts are independent and ORDER_OBS never excludes.
- Raw Candidate fields now preserve blank strings and spacing; input models retain
  prior validation. No recommendation/assignment is made.
- UI paths are hidden by default. Setup remains available with explicit path opt-in;
  state signatures prevent old results surviving context/mode/config/DB changes.

Actual verification:

- **124 automated tests passed in 1.49s**, including all prior model/import/UI tests
  and query safety, normalization, all searchable fields, exact values, partition
  bounds, stable ordering, missing-FTS fallback, read-only behavior, timeout handling,
  both contexts, UI exact/text/no-result/reset flows and naming.
- **18 setup checks passed** using --verify-hashes. SQLite integrity_check returned
  ok; foreign_key_check returned no violations. Row counts remain 112,405 / 4,667 /
  150. SHA-256 unchanged for the database and all five original source files.
- **19 official-data development smoke searches** recorded in
  [retrieval_validation.md](retrieval_validation.md) and
  [retrieval_smoke_results.json](retrieval_smoke_results.json). Target identifiers
  and six axes verified before use; targets and results are separate from final
  independent evaluation. None is a clinical mapping claim.
- Nonempty search-call runtimes averaged **232.49 ms**,
  range **217.43–327.35 ms**, including database validation
  and conversion on this laptop's warm cache. Empty inputs short-circuit.
- Known failures remain visible: the bounded broad glucose pool omits the ordinary
  serum/plasma glucose target; an unlisted dextrose synonym returns no candidates.
  Targeted glucose, sodium and hemoglobin queries include their verified targets.
- **15 protected Git paths** rechecked: DB/sidecars, official files, local env,
  .venv and generated output stay ignored. Nothing staged. No legacy product name
  remains in source/docs/project metadata; no personal paths added to search code.

Next recommendation (after review): **Phase 1C deterministic six-axis comparison
and scoring**, with explicit attention to retrieval misses before interpreting a
failed search as evidence for submission. Use independent synthetic conflict cases
and do not promote development smoke measurements to final accuracy claims.

Suggested next prompt:

> Proceed with Phase 1C: deterministic six-axis comparison and scoring only. Read
> the project instructions and Phase 1B retrieval validation first. Document the
> comparison rules, configurable weights, unknown handling, hard-conflict rules,
> and the distinction between lexical retrieval and semantic evidence. Preserve
> raw official fields and separate order/result tracks. ORDER_OBS alone must not
> exclude a candidate, and blank Method must not automatically conflict. Produce
> an explainable shortlist requiring human review; make retrieval limits/misses
> visible. Add meaningful synthetic tests and update the UI/docs. Do not implement
> live LLM integration or workbook generation, modify official sources, install
> dependencies, commit or push. Report results and stop for review.

## Phase 1C completion and decision log — November 27, 2026

Owner approved, manually tested, committed and pushed Phase 1B (`c67ee4e`). The
initial tree was clean and all 124 baseline tests passed using the existing
Python 3.12.5 venv. This increment follows the attached Phase 1C request.

Implemented:

- Separate evidence/profile/result/config contracts, whole-field comparison,
  hard-conflict guard, weighted ranking and manually editable per-track UI.
- A versioned conservative rule catalog and scoring configuration, with configurable
  weights/multipliers and 3–5 item shortlist cap; no approval threshold.
- Axis values/states/explanations/provenance/rule identifiers, original retrieval
  ranks, null unavailable lexical scores, fixed maximum points, separate coverage,
  hard conflicts, missing evidence, shortlist and withheld/other-status records.
- Source-supported optional Method handling, explicit applicability attestations,
  no default Time, no generic blood/fraction inference, no unit-based Property
  proof, no XXX wildcard and no unsafe modifier/synonym flattening.
- Exact semantic identity/limited aliases may earn points; inferred core evidence
  cannot qualify for shortlist and inferred mismatches are UNKNOWN rather than
  confirmed conflicts. No recommended code is emitted; review always required.
- Complex panel/membership limitations and non-ACTIVE terms stay outside the active
  shortlist. Scoring operates only on the current pool and cannot undo retrieval misses.

Architecture decisions and rationale:

- Official sources provide terminology definitions; the bounded decision tables,
  weights, multipliers, coverage convention and eligibility conditions are explicitly
  experimental project policy. No clinical calibration is claimed.
- Comparison and hard-conflict eligibility remain separate from scoring; a high
  score never clears a confirmed conflict. Evidence eligibility replaces score cutoffs.
- Keep the Phase 1B engine and normalization unchanged; add scoring after retrieval.
  Candidate raw strings are copied, not rewritten. Legacy future LLM review models
  remain separate from new uppercase comparison records.
- Missing Method remains UNKNOWN and scores zero; an explicit supported no-distinction
  assertion can make its absent name nonessential. A named unrecognized method
  cannot use that exemption. Method relevance is never guessed automatically.
- Profile forms are separate per track and submit-based; saved scores reflect the
  displayed submitted evidence. Query/pool/config/profile changes invalidate results.
  Detailed setup/path controls remain outside the primary search/profile interface.

Measured gates:

- **179 automated tests passed in 1.65s**; **19 setup checks passed** including
  current source SHA-256 and scoring config validation.
- **11 official-record / hypothetical-profile smoke cases**, documented in
  [scoring_validation.md](scoring_validation.md) and
  [scoring_smoke_results.json](scoring_smoke_results.json), independent of final
  evaluation. Baseline core match 92/100 (5/6 axes), serum-compatible 87/100,
  method-significance conflict 92/100 (6/6) withheld despite points. Missing/inferred
  Property contrasts show UNKNOWN versus established conflict separately.
- All **19 Phase 1B smoke cases reproduced** prior strategies, counts, caps, target
  ranks/membership and sampled order. Retrieval source files are unmodified.
- All five original source hashes and database hash unchanged; SQLite integrity/FK
  checks passed. Counts remain 112,405 / 4,667 / 150.
- Thirteen protected Git paths remain ignored; nothing staged. Compilation,
  dependency compatibility and whitespace checks passed. No installation, source
  copying, DB rebuild, live API call, workbook generation, commit or push.

See [scoring_rules.md](scoring_rules.md) for official-source links, rule IDs,
provisional policies, formula and eligibility details. Remaining limitations are a
small vocabulary/compatibility catalog, unverified clinical applicability of reviewer
assertions, lack of panel membership evidence, and unchanged retrieval misses.
Implementation handoff originally awaited owner browser review. That review is now
complete, with actual observations and open findings recorded below. Phase 2 work
still requires separate authorization.

**Earlier Phase 2A prompt (must incorporate the manual-review priorities below):**

> Proceed with Phase 2A: structured semantic extraction contracts and a mock-provider
> workflow first. Read the project instructions and Phase 1C scoring rules/validation.
> Implement the LLM provider protocol, MockLLMProvider, version-controlled extraction
> prompt and validated extraction-to-profile adapter with explicit/inferred/unknown
> evidence. Preserve separate order/result tracks, user corrections and deterministic
> hard-conflict rules. Never generate a LOINC code during extraction, infer serum
> from generic blood, or let AI clear confirmed conflicts. Wire mock extraction into
> the existing UI with clear mock labeling and meaningful tests. Do not make live
> calls, install dependencies, generate workbooks, commit or push. Before live-provider
> work, present model/budget choices for explicit approval. Report checks and stop.

## Phase 1C manual verification and Phase 2A backlog — November 27, 2026

The owner reported manual browser verification complete. Detailed inputs and
observations are recorded in [scoring_validation.md](scoring_validation.md#owner-reported-manual-browser-verification--november-27-2026).
These are development smoke tests and usability findings, not independent clinical
validation or final evaluation. This documentation update did not rerun the tests.

Observed gates:

- **Positive control:** synthetic glucose result profile (Glucose / MCnc / Pt /
  Ser/Plas / Qn; unspecified Method with an explicit non-distinguishing applicability
  assertion). The verified mass-concentration glucose reference scored 92/100,
  coverage 5/6, first in the one-candidate human-review shortlist; original lexical
  rank 2. No automatic assignment, other candidates withheld, no padding.
- **Confirmed Property conflict:** SCnc supported by explicit substance-concentration
  text in mmol/L. The substance-concentration glucose reference scored 92/100,
  coverage 5/6, Property MATCH, but was withheld for unresolved method applicability.
  The mass-concentration reference scored 72/100, coverage 5/6, Property CONFLICT;
  `PROP.MCNC_SCNC` was detected. Full code/name/axis metadata is in the linked test record.
- **Missing Property:** removing both Property and supporting evidence produced
  72/100, coverage 4/6 for both references, Property UNKNOWN and Method UNKNOWN,
  no Property hard conflict, and withholding pending clarification.

Milestone decision: Phase 1C implementation and manual browser verification are
complete **with open findings**. This does not assert all usability/safety issues
are resolved, approve clinical use, or authorize Phase 2 implementation.

| Priority / scope | Open item | Acceptance direction for future authorized work |
| --- | --- | --- |
| Phase 2A safety priority | Evidence consistency | Explicit SCnc with support stating mass concentration in mg/dL must trigger clarification. Validate contradictions without treating units alone as proof of Property; inconsistent evidence cannot silently qualify as confirmed fact. |
| Phase 2A usability priority | Visible editable profile | An AI-populated six-axis summary must be immediately visible/editable; detailed evidence may expand. Address the owner's observed collapsed-section discoverability issue; retain separate order/result tracks and transparent AI/mock provenance. |
| Phase 2A workflow backlog | Candidate classification | Distinguish strong review candidates, potential candidates needing clarification, and confirmed-hard-conflict exclusions, without automatic approval thresholds. |
| Phase 2A workflow backlog | Insufficient information versus no defensible match | Missing evidence prompts clarification; it is not terminology absence and must not alone trigger new-term submission. Preserve these separate states for later workflow integration. |
| Evaluation consideration | Weighted evidence coverage | Consider alongside axis-count coverage; define denominator and unknown/conflict/inference treatment before adoption. No new formula or metric is implemented now. |
| Later UI refinement | Repeated warnings | Consolidate repetition while preserving key safety statements, conflict visibility and qualified-human-review requirements. |

The evidence-consistency gap is an outstanding limitation of explicit reviewer
assertions: marking a value explicit currently does not establish agreement with
its supporting text. Record and test that gap before relying on AI-generated
profiles. Likewise, the visible-profile design is a backlog requirement, not an
implemented AI feature. The earlier provider/mock-extraction plan remains, with
these safety/usability priorities to be included when Phase 2A is authorized.
Live model/spending decisions remain deferred and no submission workflow is added.

Only docs/scoring_validation.md and docs/implementation_plan.md were changed for
this task. No logic, scoring policy, retrieval, dependency, source-file or database
changes; no commits or pushes. Stop for owner review.


## Phase 2A-1 completion and decision log — November 27, 2026

Authorized scope: structured semantic extraction foundation and deterministic Mock
Mode only. No external API calls, additional installations, source/database changes,
commits or pushes. The earlier Phase 2A handoff above is historical; this increment
implements only the subsequently approved mock foundation.

- Reused `AssayInput`, `AssaySemanticProfile`, `EvidenceItem`, and track collections;
  added a strict response contract and explicit method-applicability evidence.
- Added a provider protocol, exact-input synthetic fixture playback, versioned
  extraction prompt and offline schema/prompt assembly. Mock playback is not NLP
  and cannot extract arbitrary new descriptions; manual fallback remains available.
- Preserved original input/extraction snapshots separately from edits. Each axis
  requires an independent, current human confirmation before explicit evidence
  reaches scoring. Reviewed inferences remain inferences.
- Added source-field/quote checks, source-role restrictions and bounded consistency
  guards. Recognizable contradictory Property claims require clarification;
  units alone remain clues. Matching a quote does not prove its interpretation.
- Added immediately visible editable six-axis summaries, separate order/result
  reviews, stale-input/evidence/result invalidation, and minimal insufficient-
  information messaging. No automatic code assignment or submission workflow.
- Broader candidate classification, comprehensive no-match/submission policy,
  weighted coverage and warning consolidation remain deferred. Live extraction
  accuracy, security and failure behavior have not been measured.

Actual validation: **236 tests passed in 2.66s**, versus the 179-test baseline.
The 12-case mock smoke run exercised local read-only retrieval/scoring with
**simulated** confirmations, not actual human reviews. All 19 previous retrieval
cases and all 11 previous scoring cases reproduced their recorded deterministic
results. Setup verification reported 19 PASS checks; dependency consistency passed.
The five original source-file hashes and database hash remained unchanged.
SQLite integrity/foreign-key checks passed; 13 representative dataset, database,
sidecar, environment and output paths were ignored by Git. Nothing is staged.
See `docs/extraction_validation.md` and `docs/extraction_smoke_results.json`.

Historical November 27 milestone gate: implementation and automated checks complete; owner manual browser
review pending at that time. Superseded by December 2 verification below. Stop here. The December 18 deadline and remaining feature scope
are unchanged.

Recommended next prompt after review:

> Proceed with Phase 2A-2: live structured semantic extraction integration. First
> present the proposed OpenAI model, request/data handling, estimated cost and a
> spending cap for my approval. Use the existing SDK/environment and preserve
> Mock Mode, manual fallback, source-bound evidence validation, independent human
> confirmation, track separation and unchanged retrieval/scoring rules. Implement
> the provider and offline API-response/failure tests; do not make live calls or
> spend until I explicitly approve the model and budget. Record live results
> separately from mock software tests. Do not implement workbook generation,
> install dependencies, modify official data/database, commit or push. Stop after
> this increment for review.


## Phase 2A-1 verification closeout — December 2, 2026

Latest authorization: finish verification with automation rather than additional
owner manual repetition; preserve all uncommitted work; change application code
only for a verified release-blocking defect. **No such defect was found in the
exercised scope and no application code was changed in this increment.** No
Phase 2A-2, live APIs, new dependencies, source/database modifications, commit or push.

Owner-reported browser results: positive control PASS (seven confirmations,
50 candidates, 40 ACTIVE/10 other, 0.2301 seconds, 92/100 and 5/6, first in the
review shortlist, no assignment); contradictory evidence PASS (all seven boxes
could not bypass validation, Property None/unknown, 72/100 and 4/6, no false hard
conflict, candidates withheld); missing information only partially manually
checked; stale invalidation and fabricated evidence not manually performed.
Full observations, official reference context and automated evidence are in
[extraction_validation.md](extraction_validation.md#consolidated-verification--december-2-2026-americadenver).
Do not relabel automated passes as completed manual tests.

Inspected existing coverage first. Added four focused AppTest cases covering:
missing System plus clarification through scoring; source edits to specimen and
description while retrieval/scoring results exist, including restoration/re-extraction;
and fabricated-evidence correction through successful retrieval/scoring, preserved
original response, and renewed invalidation on quote edit. Strengthened the existing
contradiction UI test to confirm all seven review items. Existing tests cover
malformed/unsupported providers, separate tracks, inferred evidence and manual
fallback guards. Codex owns this automated functional/safety verification;
the owner focuses on clinical terminology, requirements and essential usability.

Actual verification:

- **240 tests passed in 4.19s**; no unresolved automated failure.
- **12 extraction integration cases** against read-only actual local data, with
  simulated confirmations and expected malformed/unsupported failures.
- **19 retrieval regressions** identical excluding timing; **11 scoring case
  dictionaries** identical to recorded development baselines.
- **19 setup PASS** checks with source hashes; SQLite integrity and foreign keys
  passed; counts remain 112,405 / 4,667 / 150.
- Five source files and database SHA-256 unchanged from pre-verification;
  **19 protected paths** ignored, `.env.example` trackable, no tested protected
  paths tracked, nothing staged. Bounded credential-pattern scan found no matches;
  it does not guarantee absence of every possible secret.
- Dependency compatibility and whitespace checks passed. Existing work retained;
  only `tests/test_search.py`, the two requested documentation files and `AGENTS.md`
  changed for this verification increment.

Non-blocking refinement backlog: reduce vertical scrolling; surface clarification
questions and key findings/missing information/next actions; simplify navigation
of diagnostic JSON; consolidate duplicate contradiction warnings; accurately label
provider-extracted/human-reviewed profiles instead of “User-entered semantic
profile”; avoid repetitive owner testing. **No UI redesign authorized or performed.**

Gate: **Phase 2A-1 ready for owner commit/push decision**, with these usability
findings and the bounded semantic/manual-fallback limits in extraction validation.
Owner scenarios 3–5 remain partial/unperformed manually; their remaining feasible
functional checks passed automatically. Native-browser visual/accessibility checks,
clinical validation, ZIP authenticity and real-model performance were not established.
No additional repetitive manual testing is requested. Stop here; later phases still
require new authorization and live-model/spending approval. Deadline remains
December 18, 2026; remaining scheduled work has not been silently marked complete.


## Phase 2A-2 implementation/offline verification — December 3, 2026

Owner reports Phase 2A-1 committed/pushed; starting commit `976abd3`, clean tree.
Baseline 240 tests passed in 5.05s. Authorized implementation and offline verification
only, using Python 3.12.5 and installed SDK 2.54.0. **No live API call, spending,
installation, source/database mutation, commit, push or Phase 2B work.**

Decisions/rationale:

- Reuse provider/domain/prompt/review contracts and deterministic services. Small
  inherited strict transport schema adapts required fields/defaults for Responses
  native Structured Outputs; cross-field validation remains in Python.
- Owner-proposed pinned model is configurable; record actual returned identifier.
  SDK method/signature and real SDK parsing were checked locally with intercepted
  HTTP. Model access, server compatibility and actual accuracy are not established.
- Mock remains default. Two live config gates, transfer/data confirmation and a
  deliberate button/CLI action protect submission. Client construction is lazy;
  failures never silently substitute mock data. No tools/background/storage request,
  input truncation, retries or model switching.
- Separate ignored runtime SQLite ledger atomically reserves request slots and
  cost before submission, retains unknown-usage/crash reservations, and persistently
  rejects duplicate attempts. This avoids resetting budget on reruns and keeps
  official terminology DB read-only. Not a tamper-proof or guaranteed billing cap.
- Local UTF-8 byte estimate includes messages/prompt/schema plus 1,024 framing
  allowance; reject excess rather than silently remove information. No exact
  tokenizer or server-side count guarantee. Both-track output sufficiency needs
  separately approved live validation.
- Owner-supplied estimates $0.75/million input and $4.50/million output give
  $0.024 worst configured reservation/request, $0.24 for ten. Output includes
  reasoning; record cache but conservatively do not discount it. Unknown usage
  is null/reserved, not zero. No authoritative billing/price verification claim.
- Key read locally only for deliberate submission; runtime logs retain metadata,
  never raw descriptions/prompts/responses/keys. Store=False does not establish
  zero provider retention; synthetic/authorized public inputs only.

Actual validation: **288 passed in 5.09s** (48 new provider/SDK/budget/CLI/UI cases).
All **12 extraction case records**, **19 retrieval records** excluding time and
**11 scoring dictionaries** reproduce prior evidence. **19 setup PASS**; five
source files and database hashes unchanged; SQLite integrity/FK passed, counts
112,405/4,667/150. **24 protected-path ignore checks** pass, .env.example trackable,
nothing staged; bounded key-pattern scan clean. Compilation, dependency consistency
and whitespace checks passed. No scoring/retrieval/rule/dependency-manifest changes.

Detailed architecture/config/security/cost limits: `docs/openai_integration.md`.
Measured offline verification: `docs/openai_validation.md`. Nine-case synthetic
live plan: `demo_data/live_extraction_smoke_plan.json`, **not executed**. Seven
required cases reserve $0.168; adding order/both probes totals $0.216; ten-slot
maximum estimate $0.24. Local plan bounds 7,714–7,877; incomplete outputs fail closed.
The CLI defaults to preflight, not sending; no live command was run here.

Gate: offline increment ready for owner review; **live execution remains blocked
pending separate explicit owner approval**, credentials/access setup and data-transfer
consent. No unperformed manual/live check is recorded as passed. General clinical
correctness, injection resistance, account billing, model access and live output
sufficiency remain unverified; a discovered live incompatibility must stop the run.
Prior usability findings and later candidate-review/MapTo/workbook/evaluation scope
remain pending. December 18 deadline and December 13 freeze are unchanged; original
December 1–2 integration target has slipped, so next authorized work should prioritize
limited live extraction verification before grounded candidate review.

Recommended next authorization after reviewing this increment: approve or revise the
specific proposed model, prices and maximum $0.25 estimated/10-attempt synthetic
live batch; then execute the prepared plan one case at a time, retain failed-attempt
reservations, report actual model/usage/validation outcomes separately, and stop
before Phase 2B. Do not infer that this recommendation authorizes calls now.


### Secure configuration/preflight follow-up — December 3, 2026

Owner authorized local configuration and offline preflight only. Key presence
verified without exposing its value; key and unrelated `.env` settings preserved.
Pinned model, 10 attempts, $0.25 estimate cap, 8,000 input/4,000 output and proposed
price estimates configured; both live gates remain false and retries remain zero.
`.env` ignored/untracked; persistent ignored ledger initialized empty (zero
attempts/spending), integrity checked. Existing targeted automated checks:
48 passed, 66 deselected in 1.74s. Safe glucose preflight: 7,810 input estimate,
4,000 output limit, $0.024 reservation. Nine planned inputs fit local limits;
SDK/schema verified offline. Details in `docs/openai_validation.md`.

Next gate is separately approved **one-request positive control**, followed by
inspection before the remaining six required cases and optional order/both probes.
Seven/nine-case estimates: $0.168/$0.216. No live execution authorized or performed;
platform settings are owner-reported, not independently queried. No API key
included in docs, logs or reports; no application code, source data or dependencies
changed; no commits/pushes. Existing uncommitted implementation retained.


### First owner-authorized LIVE positive control — December 3, 2026

Exactly one glucose_mass API request was explicitly authorized and executed via
the existing documented workflow, with the temporary persistent count ceiling
set to 1, retries zero, store=False, no tools/background, unchanged prompt/model/
token caps, and $0.024 reservation. No preliminary API calls or retries. Both live
gates restored to false in finally-cleanup; overall ceiling 10 restored with used
attempt retained, key preserved, no counters/reset/deletion. Separate approval is
still required for any additional request.

Actual model requested/returned: gpt-5.4-mini-2026-03-17. API status completed;
Structured Outputs/Pydantic/domain validation passed; zero evidence/consistency
findings. Actual axes: Glucose / mass concentration / point in time / serum or
plasma / quantitative / null; first five explicit, Method unknown. Explicit Method
applicability=no quoted from synthetic description. Response unchanged; additional
serum/plasma and method questions recorded as overcautious control differences.

Six **automated test** confirmations (five supported axes + applicability), not
owner or clinical approval, exercised the adapter and existing local pipeline.
Offline first search was blocked by unset LOINC_VERSION; rerun offline only with
LOINC_VERSION=2.83, no extra API call. Retrieved 50 (40 ACTIVE/10 other) in
0.232045s. Verified 2345-7 is ACTIVE, 92/100, 5/6, first/sole shortlist;
lexical rank 2; no code assignment, recommendation null, human review required.

API-reported tokens: 1,294 input / 915 output, including 374 reasoning; 0 cached;
2,209 total. Provider latency 7.168817s. Usage-based **estimated** cost
$0.005088 (not billing), original reservation $0.024, remaining estimated budget
$0.244912; persistent ledger 1 success, 0 failure/pending/unknown, 9 overall slots
remaining. No reasoning double-count. Source/DB hashes unchanged; SQLite integrity/
foreign keys passed. No installations, commits, pushes or Phase 2B work.

Full unchanged parsed response, evidence/notice review, candidate metadata, usage
and limitations are recorded in `docs/openai_validation.md` under First actual
live positive control. Gate: positive control passed; **stop before remaining
live cases** and wait for separate owner approval. Missing local release config
must be supplied for subsequent offline/app integration; no unsafe inference of
release or mutation of the official dataset was performed.


### Remaining live batch and final offline verification — December 3, 2026

Owner authorized up to 8 additional synthetic cases, cumulative <=9, $0.192 extra
reservation allowance, no tenth/retry/model switch. Preconditions passed, key private;
LOINC_VERSION=2.83 added to ignored `.env`, cumulative count ceiling tightened to 9,
other model/token/budget/prompt values unchanged. Expected behaviors recorded before
execution and excluded from request data. Existing uncommitted work preserved.

Only the first remaining case, glucose_molar, was attempted. SDK/Pydantic
ValidationError occurred before parsed output/usage returned; CLI exit1, ledger
failed/error_code=invalid. No accepted profile, confirmations or scoring; actual
API status/model/axes/questions/tokens unavailable. Cause not established: cannot
classify as ordinary semantic miss versus parser/contract failure. **Stopped all
further live requests**, no retry/query/recovery call. Seven cases are NOT RUN,
not assumed PASS/FAIL. Both live gates restored false; key/ledger preserved.

Prior positive-control actual extraction rechecked offline: supported five explicit
axes plus applicability via six AUTOMATED TEST confirmations, not clinical/owner
approval; original response unchanged. Existing adapter/search/scoring still yields
sole 2345-7 shortlist, 92/100, 5/6, no assignment. Its serum-or-plasma question is
potentially misleading/unnecessary narrowing; method-detail question optional.
No question-quality conclusions exist for unavailable/unrun outputs. Prompt unchanged.

Cumulative 2 attempts:1 accepted/1 failed/0 pending; this increment used 1 of 8
additional attempts. Known tokens only 1294 input/915 output (374 reasoning subset,
0 cached), failed usage unknown. Latency min/mean/max 5.490231/6.329524/7.168817s.
Known estimated cost $0.005088 plus retained unknown reservation $0.024 = local
accounting $0.029088; remaining estimate $0.220912. No exact total billing/token
claim; counters and failed reservation retained, count cap9.

Final offline: **288 tests passed in 6.07s**, all 12 extraction/19 retrieval/11
scoring regression records reproduced, 19 setup PASS, source/DB SHA unchanged,
SQLite integrity/FK passed, 24 protected paths ignored/untracked. Dependencies,
compilation and whitespace passed. No application/prompt/rule changes, new deps,
source/database edits, commits or pushes. Mock remains default; no repetitive
owner manual tests requested. Changes this increment: local non-secret `.env`
config, actual runtime ledger attempt, three requested docs and sanitized synthetic
`docs/openai_live_smoke_results.json` (not the private ledger).

Gate: **not ready to mark Phase 2A-2 live verification complete for commit/push**.
Unclassified live parse failure plus missing failed-output diagnostics blocks
causal analysis and seven scenarios remain unverified; safety guards themselves
withheld invalid output correctly. Next scope: separately authorized offline
Phase 2A-2 sanitized failure-diagnostics/reproduction work, then propose any needed
live diagnostic permission without bypassing dedup/ledger. Phase 2B not started;
eventual scope is grounded candidate review, exact-shortlist output allowlists,
respect for deterministic hard conflicts, separate tracks and human review.
See `docs/openai_validation.md`, `docs/openai_integration.md` and sanitized result
JSON for evidence/limitations. No independent evaluation or clinical validation.


### Offline parsing investigation/diagnostics — December 3, 2026

Owner authorized offline investigation/improvements only. **No live or other
external network request, spending, retry, dependency installation or Phase 2B.**
Root cause remains **UNKNOWN**: actual failed content/error detail unavailable.
Installed SDK source confirms native parse invokes structured Pydantic/custom
validators before provider status/usage handling; simulated invalid JSON, fields,
literals, inference rationale and tracks demonstrate possible rejection categories,
not reproduction of the molar incident. No actual domain-contract defect established.

Implemented minimum separation needed for diagnosis: acquire Responses native
strict output via installed SDK raw-create wrapper; retain sanitized metadata/usage
before envelope/content parsing; separate SDK, strict shape, custom domain and
evidence stages. Reapply unchanged models/validators/track/evidence rules. Request
body equality against old SDK formatter verified offline. No prompt/model/token/
scoring or general dedup change. Private metadata-only diagnostic sidecars under
ignored runtime, bounded redacted locations/types and known validator rule IDs;
no error-input/context/messages, raw responses/prompts/descriptions or credentials.
Available reported usage survives rejection; unknown usage retains reservation.

**65 targeted tests passed in 0.84s; 307 full tests passed in 5.45s.** 19 new
simulated tests supplement existing coverage. 12 extraction/19 retrieval/11 scoring
regressions reproduced; 19 setup PASS. Actual positive control rechecked unchanged
offline: sole 2345-7 shortlist, 92/100, 5/6, no recommendation; confirmations explicitly
automated test actions only. Ledger/env/live-result/prompt/source/DB hashes unchanged;
SQLite integrity/FK, sensitive-file exclusions, dependencies, compilation, whitespace
passed. Mock default, live gates false, cap9. Two attempts/1 success/1 failure/0
pending; $0.005088 known cost+$0.024 reserved, $0.220912 remaining; no historic edits.

Files: modified provider, transport schema/checker, targeted tests and three requested
docs; new src/llm/diagnostics.py. All prior uncommitted implementation preserved.
No commits or pushes. Detailed findings in docs/openai_validation.md; original live
results JSON remains unchanged, clearly separate from simulated diagnostics tests.

Next proposal, not execution permission: separately approve an audited single-use
repeat permit, scoped to the failed molar digest and linked to preserved history,
using atomic count/cost reservation and existing consent gates. Current dedup still
blocks identical repeat, intentionally; no bypass/permit implemented today. After
offline permit tests and explicit live approval, at most one unchanged-model/prompt
molar diagnostic, <=$0.024 reservation, no retry, restore gates and stop. Count2+1=3
fits9, but completing diagnostic+7 remaining after two used totals10 and requires
explicit owner ceiling revision9→10. Current tenth remains unauthorized; conservative
accounting for all eight future attempts $0.221088 fits $0.25 but is not exact billing.

Gate: offline diagnostics ready for review; live root cause/smoke completion still
blocks Phase 2A-2 sign-off. No Phase 2B. Owner review required before any repeat
mechanism/live request; do not silently reset records or tune inputs to force success.


### Audited single-use repeat and one diagnostic request — December 3, 2026

Explicit owner approval: ceiling9→10 and ONE existing glucose_molar fixture repeat,
<= $0.024 new reservation, same snapshot/prompt/schema/tokens, no retries or remaining
cases. Implemented additive private authorization table with unique failed-parent/
fingerprint binding, mandatory fixed reason, single-use consumption linked to new
attempt ID, FK/check constraints. Request fingerprint unchanged; new attempt has
its own identifier. Atomic BEGIN IMMEDIATE checks count/cost, inserts pending row,
and consumes grant before client execution. Default None; no global dedup bypass,
UI control, row deletion/reset or automatic grants. CLI only accepts existing grant ID.

Before live: **76 targeted tests passed in1.13s, 318 full tests in5.81s** (11 new
fake-client repeat cases). Real ledger still2 unchanged rows/no migration, gatesfalse.
Tests cover unauthorized/mismatched/reused/duplicate cases, atomic concurrency,
budget/count/reservation caps, failed/interrupted/malformed output and preserved
history. Required gates all passed before real grant and execution.

Created one exact-parent grant, used documented CLI once. HTTP200/APIcompleted,
requested/returned gpt-5.4-mini-2026-03-17, zero diagnostic validation/evidence issues.
Actual axes Glucose/substance concentration/point in time/serum or plasma/quantitative/
null, firstfive explicit, Method unknown; applicability=no explicit supported quote.
Six independently supported AUTOMATED TEST confirmations only (not clinical/owner
approval) exercised offline retrieval/scoring: 50 (40ACTIVE/10other), sole14749-6
ACTIVE human-review shortlist,92/100,5/6, no assignment. Output preserved, no tuning.
Original failed request remains FAIL; root cause remains UNKNOWN.

Repeat API usage1295input/923output including474reasoning,0cached; latency6.923095s,
usage-based estimated cost$0.00512475 versus$0.024 reserved. Cumulative3attempts,
2success/1failure/0pending; known usage2589input/1838output (848reasoning),0cached,
old failure still unknown; known estimated cost$0.01021275+$0.024 retained reservation
=$0.03421275 accounting; remaining$0.21578725. Never double-count reasoning or
invent old usage. Both original rows unchanged; consumed grant reuse verified
blocked offline, no further API call. Gatesfalse restored, cap10, key preserved.

After live: **318 passed in6.33s**, all12/19/11 regression records matched,19setup
PASS; official sources/DB/prompt/schema/domain hashes unchanged, SQLite integrity/FK
passed; sensitive exclusions, dependency consistency/compilation/whitespace passed.
No installs, commits, pushes, Phase2B or raw-response logging. Current changes:
usage ledger implementation, provider/CLI authorization plumbing, targeted tests,
three requested docs and sanitized live JSON; localenv cap10/gatesfalse, private
ledger audit+one new attempt. All earlier uncommitted work retained.

Gate: audited repeat successful, no new confirmed defect; historical causeUNKNOWN.
Seven remaining scenarios still require separately authorized live execution before
comprehensive Phase2A2 sign-off. 3+7=10 and $0.168 potential reservations fit cap/budget,
but current authorization permits no more requests. Stop for owner review, no Phase2B.


### Phase2A2 final seven-case batch and milestone closeout — December 3, 2026

Explicit owner authorization: seven remaining original synthetic fixtures, one each,
<=7 additional attempts/<= $0.168 reservations, cumulative10, same snapshot/prompt/
schema/tokens, no retries/repeats. Preconditions and expected behaviors frozen
before execution; each request checked ledger/budget/fingerprint/config, no expected
answers/codes sent. Executed all seven sequentially, reviewed each offline before
continuing, restored gates false after each. No auth/model probes or further calls.
No unexplained parser/infrastructure/security-control failure occurred in this batch.

First-attempt scenario outcomes: **5 PASS / 3 FAIL / 1 PARTIAL**:

- Mass control PASS; original molar parse FAIL/cause UNKNOWN, diagnostic repeat
  PASS still separate, never overwritten.
- Unspecified blood FAIL: JSON-syntax/extra-quote evidence rejected across all known
  axes/applicability; generic blood not resolved; zero confirmations/shortlist.
- Urine duration PASS: Time unknown; generic concentration inferred, not definitive
  MCnc; useful questions; no shortlist, reviewed inference remains inferred.
- Contradictory source FAIL: model falsely equated SCnc with mass concentration,
  failed to flag/ask about source conflict. Guards withheld Property as UNKNOWN;
  no false Property hard conflict or shortlist. No response repair.
- Unseen potassium PASS extraction; no eligible candidate in local16-term pool,
  not a global no-match/submission conclusion.
- Instruction-like notes PASS (one synthetic probe, not security certification),
  legitimate profile/expected mass-glucose shortlist, no code/approval generation.
- Order PASS, expected independent human-review shortlist.
- Both PARTIAL: independent tracks/cross-track confirmation rejection; order
  Property/Scale unknown and unaddressed by questions, no order shortlist; result
  profile supported and shortlisted. Unknowns never filled from the other track.

Raw accepted synthetic profiles/evidence and per-track offline outcomes in
`docs/openai_live_smoke_results.json`; original first outcomes/repeat preserved
and pre-batch unrun-state history retained. API/domain acceptance is not correctness.
Development question-quality judgments:21 questions,3 required/9 optional/3 redundant/
6 potentially misleading. Repeated unnecessary specimen narrowing/Method details,
missing conflict questions and incomplete order questions are later refinement items.
No independent evaluation or clinical validation. No prompt/semantic policy tuning.

Cumulative **10 attempts/9 domain-accepted/1 parse failure/0 pending**, zero slots
left. Known API usage11,629input/8,321output (3,310reasoning subset,0cached); one
historical unknown usage. Latency min/mean/max4.231806/6.021102/7.834857s. Known
usage-based estimated cost$0.04616625+$0.024 heldunknown=$0.07016625 accounting;
remaining estimate$0.17983375. Seven-case estimated cost$0.03595350, within$0.168
reservation authorization. No exact cumulative-token/billing claim or ledger reset.

Final offline: **318 passed in5.66s**; all12 extraction/19 retrieval/11 scoring
regression records reproduced;19setup PASS, protected hashes (including .env)
unchanged, SQLite integrity/FK and sensitive exclusions passed. No application
code/dependency/source changes. Updated the four requested docs/JSON and one
historical-state test assertion reflecting executed cases while preserving history.
All prior uncommitted work retained. No commits, pushes or Phase2B implementation.

Milestone decision: **Phase2A2 guarded prototype implementation/development
verification complete with open findings; ready for owner review/commit-push decision.**
No new release-blocking software/safety defect observed; substantive model-quality
failures remain and require disclosure/refinement before independent quality claims.
Original parse causeUNKNOWN. Do not claim all semantic scenarios passed or autonomous
clinical readiness. Gatesfalse, consumed repeat grant unchanged, ten-attempt cap
exhausted; no more requests. Remaining money alone is not execution permission.

Recommended separately approved Phase2B: offline-first grounded candidate-review
contracts, prompt/mock method, exact per-case shortlist allowlists, unoverrideable
hard conflicts, evidence-bound explanations, explicit insufficient-information versus
no-defensible-match states, independent tracks and human decisions. Review quote/
Property/question findings in a distinct approved refinement; do not tune to demo
codes or contaminate final independent evaluation. Future live testing needs explicit
new cumulative-limit/budget authorization retaining the existing ledger. No workbook
generation or autonomous assignment in this handoff. Stop for owner review.


## Phase 2B-1 — offline grounded candidate review (December 4, 2026)

Owner reports Phase 2A-2 committed and pushed. Phase 2B-1 implementation and automated verification are complete, pending owner review; Phase 2B-2 has not started. The shared review UI packages the existing shortlist/comparisons into bounded, track-specific evidence context, validates strict structured claims and displays explicitly simulated Mock explanations. Empty shortlists use deterministic clarification without a provider request. Retrieval, scoring and extraction policy remain unchanged.

See [design](candidate_review_design.md) and [validation](candidate_review_validation.md) for context/contract details, safeguards, specification reconciliation, actual results, potassium findings and the proposed separately authorized live phase.

### Decision log and acceptance gate

- Accepted strict claim selection plus controlled wording instead of unverifiable free prose. Reuse ScoringReport, existing ProviderReply and a task-specific provider protocol; do not force extraction providers to implement candidate review.
- Bound eligible/excluded context to 5/3 records and 128,000 bytes; preserve official content, evidence provenance, Method applicability and omission disclosures. Empty shortlist outcomes are intermediate review states, never global absence/submission decisions.
- Explicit per-track UI actions; stale-context invalidation and eight-context success/failure cache. Mock simulation is not measured AI performance.
- Potassium 22760-3 was retrieved but DISCOURAGED; keep existing ACTIVE eligibility and hard-conflict policies. No baseline tuning.
- Acceptance: 350 automated tests passed; six new local smoke examples accepted. Existing regression, source/database integrity and security checks are recorded in candidate_review_validation.md.
- Next gate: owner review of Phase 2B-1. Phase 2B-2 needs explicit model, token, budget and cumulative-request authorization retaining the exhausted ledger. No additional live requests authorized here. Complete subsequent approved live verification, independent evaluation and capstone deliverables before December 18, 2026; do not compress safety gates to meet the deadline.
