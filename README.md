# AI-Assisted LOINC Mapping System

> **Current capstone application:** `.venv/bin/streamlit run app_capstone_scope.py --server.port 8503`. Intended use breaks ties only among suitable candidates with equal points and coverage; semantic rules, scores and retrieval are unchanged. Both uses separate current-code inputs and decision summaries. Demo is default; Live and online import remain disabled. This is a new final-product condition, not a rerun of historical evaluations. See [ranking, verification and limitations](docs/phase6d_scope_prioritization.md).

> **Historical capstone-workflow-v1 application:** `.venv/bin/streamlit run app_capstone.py --server.port 8502`. Provide information once, analyze and find provisional LOINC candidates, then make a deliberate mapping decision. Two workspaces; no routine axis-confirmation or note-investigation forms. Demo is default. Live and online retrieval remain disabled; new-condition exact permission is required for future extraction. See [Phase6D product changes, verification and limitations](docs/phase6d_workflow_simplification.md).

> **Historical Phase6C-1A application:** `.venv/bin/streamlit run app_live_ready.py`. Demo is default; Live AI and online import remain disabled. Manual evidence is supported in both mapping workflows. Extraction and Candidate Review require separate future exact owner approvals; no new Live calls have been authorized. See [Phase6C-1A integration, verification and next steps](docs/phase6c1a_live_integration_readiness.md).

> **Historical Phase6B-3 polished application:** `.venv/bin/streamlit run app_polished.py`. The same four stages now distinguish suitable candidates from unresolved compatibility, show the current mapping once, align review controls with characteristics and expose the directory/manual source options. Real import and Live AI remain disabled. See [Phase6B-3 findings and owner guide](docs/phase6b3_final_polish.md).

> **Historical Phase6B-2 source-aware application:** `.venv/bin/streamlit run app_workspace.py`. Four stages: Input → Review → Compare → Decision. New Test Mapping and Existing Mapping Review are equally visible. Use manual directory information, optional insert/technical evidence or clearly labeled synthetic previews. Real webpage import and Live AI remain disabled; Mock supports exact guided demos only. See [Phase6B-2 guide, verification and limitations](docs/phase6b2_ui_refinement.md).

> **Historical Phase6A application:** `.venv/bin/streamlit run app_final.py`. Mock is default and Live is locked. The older `app.py` / `app_v2_1.py` launch instructions below are historical reproductions. See [Phase6A guide and verification](docs/phase6a_final_application.md).


> **Historical V2.1 application:** run `.venv/bin/streamlit run app_v2_1.py`. It explicitly selects V2.1 and defaults to Mock. `app.py` and older launch instructions below preserve the historical V1 reproduction. Live gates remain disabled; no new API allowance. See [V2.1 implementation and verification](docs/semantic_extraction_v2_1_remediation.md).


Evidence-Grounded Candidate Discovery, Semantic Review,
and New-Term Request Preparation

DADS 5250 Generative AI in Practice capstone. Deadline: December 18, 2026.

## Historical scope: Phase 2A-2 OpenAI extraction integration — verified offline

Start in **Laboratory input / extraction**. Load a supported synthetic demo,
extract a visibly labeled mock profile, review/edit the immediately visible six
axes and their evidence, then inspect the proposed query before local search and
comparison. The existing **Manual search fallback** and setup diagnostics remain.

**Mock Mode is deterministic fixture playback, not a real language model.** No
API key or live call is required. Arbitrary edited/custom inputs are refused by
the mock; use a supported demo or manual fallback. Schema validity does not prove
correct meaning. Quoted evidence, bounded consistency checks and explicit human
review are separate steps. Unconfirmed/contradictory claims stay UNKNOWN at scoring.

An OpenAI Responses API extraction provider is implemented behind explicit live
configuration and transfer-consent gates, with persistent request/cost guards.
**No live calls have been run or approved in this increment.** No automatic code
recommendation/assignment or workbook generation is implemented. Retrieved candidates and scores remain decision support
requiring qualified human review; original retrieval and scoring policy is unchanged.

This tool provides decision support only. Final LOINC assignment requires qualified human review.
This is a classroom prototype, not a production clinical system.
Use only official public sources and synthetic laboratory examples. Never enter
patient information, PHI, proprietary test codes, or internal organizational data.

## Local setup

Use the existing repository root; do not create a nested project directory.
Python 3.12.5 is the tested interpreter. `.venv` isolates this project's packages
from Anaconda and other Python environments. In VS Code, choose
**Python: Select Interpreter → .venv/bin/python**.

The project environment has already been created locally. To reproduce it on a
new machine, with permission to install packages:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
```

`requirements.txt` declares supported direct dependency ranges;
`requirements-lock.txt` records the exact tested direct and indirect versions
for Python 3.12 on macOS arm64. Other platforms may need compatible wheel versions.
`pyproject.toml` contains project metadata and pytest settings. No package
installation outside `.venv` is required. The installed OpenAI SDK supports the gated provider. Mock Mode and all automated
tests remain offline and require no real API key.

## Public source files and configuration

Keep original downloads outside Git in the sibling directory:

```text
../loinc-source-files/
  Loinc.csv
  MapTo.csv
  SourceOrganization.csv
  LoincLicense_5.8.txt
  LoincLabSubmissionTemplate.xlsx
```

No copying is needed. Download from the [official LOINC site](https://loinc.org/downloads)
if missing. Keep the accompanying license. For a repo-local layout on a different
machine, configure `LOINC_SOURCE_DIR=data/loinc`, an explicit license path, and
`LOINC_TEMPLATE_PATH=templates/LoincLabSubmissionTemplate.xlsx`; do not copy source
files during the current approved phase.

Optional local configuration:

```sh
cp .env.example .env
```

This copies only the example settings, not the official files. `.env.example`
contains no credentials. It sets `LOINC_VERSION=2.83`; without `.env` or an exported
`LOINC_VERSION`, the app deliberately reports the version as unconfigured.
Process environment values override `.env`. Relative file paths resolve from the
repository root, so they do not depend on the launching directory. The API key example remains blank and both live gates remain false. Do not put keys in documentation, source code, or screenshots.

## Verify and launch

From the repository root:

```sh
LOINC_VERSION=2.83 .venv/bin/python scripts/build_loinc_db.py
LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes
.venv/bin/python -m pytest -q
LOINC_VERSION=2.83 .venv/bin/python -m streamlit run app.py --browser.gatherUsageStats false --server.address 127.0.0.1
```

Open `http://localhost:8501`. Stop the server with Control-C. If `.env` is configured,
the `LOINC_VERSION=2.83` prefix is unnecessary. No API key is needed.
The build is repeatable: it creates a temporary database beside the destination,
checks it, closes it, then atomically replaces the old database. “Atomically” means
readers see the old or the completed new file, rather than a half-built file. A
failed build preserves the previous database. Close database-writing tools before
rebuilding; the app opens the database read-only. The verifier exits with status 1
for missing, invalid, stale, or release-mismatched databases/configuration.
`--verify-hashes` rehashes all three CSVs. The screen uses faster size/mtime source
checks and database counts/quick_check; it labels this limitation. Neither mode
claims clinical correctness or publisher authentication.

Set `LOINC_DB_PATH` to change the generated database location and
`LOINC_RELEASE_REFERENCE_PATH` to select a reviewed release-count reference JSON.
Both resolve relative to the repository root. All original paths remain configurable;
no personal absolute paths are embedded in application code.

The build uses 1,000-row batches, requires exact required-column spelling, rejects
blank required values and malformed rows/identifiers, and rejects duplicate primary
keys. It preserves optional blanks, including Method and ORDER_OBS. MapTo sources
and targets must exist locally; self-links and duplicate source-target pairs fail.
Multi-target relationships and non-ACTIVE targets are retained and counted.
SourceOrganization remains a separate table; no unverified join is invented.

A build lock prevents overlapping builds from this tool. If interrupted by a hard
process kill, temporary files and a lock may remain. Confirm no build is running
before manually removing a stale `*-build.lock` or orphan `*-build-*.sqlite3` file.
Do not remove an active database's SQLite recovery sidecars to bypass a build error.

## Release provenance

The project owner confirmed that the downloaded package is `Loinc_2.83.zip`,
release 2.83, dated **August 19, 2026**, from
[LOINC downloads](https://loinc.org/downloads), with
[release notes](https://loinc.org/kb/loinc-release-notes).
User-confirmed reference counts: **112,405 total concepts** and **69,651 laboratory concepts**.
The [official release notes](https://loinc.org/kb/loinc-release-notes) and download
metadata were independently checked on November 24, 2026. Reviewed counts/date
are recorded in `docs/release_reference.json`, separately from runtime configuration.
The real build matches total, class-type (laboratory is `CLASSTYPE=1`) and status
counts. The package checksum is **not** verified: the original ZIP is not available
locally. Local SHA-256 hashes identify the ingested files, without proving publisher
authenticity. MapTo and organization CSV/database counts reconcile, but no independent
published counts were found for those accessory files.

The importer refuses to publish known-release count discrepancies. An unlisted
release can still import, explicitly marked `NOT_INDEPENDENTLY_VERIFIED`; add a
reviewed reference JSON entry to compare its documented counts without editing
core application logic. `VersionLastChanged` and the license filename never
establish the dataset release. Future evaluation results must carry the configured
release. Monthly/automatic release updates remain out of scope.

See [actual schema](docs/database_schema.sql) and
[Phase 1A measured validation](docs/ingestion_validation.md) for build measurements,
source hashes, exact-value checks, MapTo status statistics, and limitations.

## Architecture and progress

Configuration supplies paths and release metadata; read-only header validation
checks exact official column names; shared diagnostics serve both the command-line
verifier and Streamlit. Pydantic models act like forms with validation rules,
catching invalid values before later workflow steps. Order and result profiles
remain separate. `ORDER_OBS` is supporting metadata only.

See [the implementation plan](docs/implementation_plan.md) and
[architecture decisions](docs/architecture.md). Tests use clearly labeled synthetic inputs, CSV rows and header-only fixtures.
Synthetic test identifiers are not claimed to be official codes or correct mappings.
`.gitignore` excludes official files, local secrets, databases, and generated output.

## LOINC attribution

This material contains content from LOINC (http://loinc.org).
LOINC is copyright © Regenstrief Institute, Inc. and the Logical
Observation Identifiers Names and Codes (LOINC) Committee and is
available at no cost under the license at http://loinc.org/license.
LOINC® is a registered United States trademark of Regenstrief
Institute, Inc.

This application is not endorsed by Regenstrief Institute or the LOINC Committee.
See [LICENSE_NOTICES.md](LICENSE_NOTICES.md). Original source data and template are
not distributed by this repository.

## Using terminology search

Open the **Manual search fallback** tab. Select Order, Result, or Both and choose text
search or exact-code lookup. Both gives separate query fields and results for each
track. Submit with **Search terminology**; **Reset search** clears results. Changing
context, mode, configuration or the database invalidates older displayed results.
No candidate is assigned automatically. A no-result search says only that the
current search found no candidates.

Query normalization affects only user search text: Unicode NFKC normalization,
case folding, punctuation/underscore separation and duplicate-token removal. It
keeps at most 256 characters and 12 distinct tokens. Lexical aliases are shown:
hgb/hb/haemoglobin → hemoglobin, glu → glucose, na → sodium. These are retrieval
hints, not verified semantic synonym rules. There is no specimen/property inference.
Exact lookup trims whitespace, normalizes fullwidth text and selected typographic
dashes, then requires the complete digits-checkdigit form without inventing digits.

Text search requires every token group; alias alternatives within a group use OR.
FTS syntax from user input is never executed. SQL values are parameterized. Results
prefer exact component-name wording (full query, then a token/alias), then use
SQLite BM25 text relevance and code ties. This is lexical ordering, not six-axis
semantic scoring or confidence. Without FTS5, LIKE_FALLBACK performs parameterized
substring matching with ASCII-only case folding and deterministic name-length/code
ordering after the same lexical tier. It can yield a different pool.

Configure bounds in .env or environment variables:

```dotenv
RETRIEVAL_LIMIT=50
INACTIVE_RETRIEVAL_LIMIT=10
RETRIEVAL_TIMEOUT_MS=3000
```

The total cap includes reserved other-status slots, and at least one ACTIVE slot
is retained if available. Empty input performs no database query. The SQL time
budget interrupts expensive work and requests a more specific query; runtime
also includes setup validation outside that SQL budget. There is no global match
count query. A limit indicator means additional matching terms may be omitted.

Local absolute paths are hidden by default. **Setup diagnostics → Show local setup
paths** is an explicit troubleshooting option. Existing source/import status and
license displays remain intact.

## Development search smoke checks

```sh
LOINC_VERSION=2.83 .venv/bin/python scripts/retrieval_smoke.py
```

This emits a JSON report. An optional `--output output/new-smoke-report.json` writes
a new file and refuses to overwrite existing reports. These development checks
are separate from final independent evaluation. Recorded results and known misses
are in [retrieval_validation.md](docs/retrieval_validation.md) and
[retrieval_smoke_results.json](docs/retrieval_smoke_results.json).

## Manual semantic comparison and scoring

After searching, use the per-track **semantic profile and comparison** form:

1. Enter/correct Component, Property, Time, System, Scale and Method.
2. Set provenance per axis. An explicit entry asserts its meaning; inferred entries
   require a source and supporting rationale. Blank entries remain UNKNOWN.
3. Separately state whether the method is clinically distinguishing, with supporting
   evidence for yes/no. Generic “blood” does not establish serum/plasma or whole blood.
4. Flag complex panels/membership limitations where applicable.
5. Submit **Compare and score result/order candidates**. Displayed scores reflect
   the submitted profile; submit again after changes.

All official fields and original retrieval results remain visible. Comparison
expanders show the four states, local/official values, rule IDs, evidence sources,
raw notices and hard-conflict/review reasons. Inactive terms never enter the active
shortlist. Fewer than three eligible terms produces a shorter list, not forced matches.

Defaults are Component 30, Property 20, Time 10, System 20, Scale 12, Method 8.
Weighted points = sum(weight × state multiplier), with MATCH 1, COMPATIBLE 0.75,
CONFLICT/UNKNOWN 0. Coverage is independently reported as compared axes out of six,
including established conflicts. Unknown axes never shrink the point maximum.
Weights/multipliers are experimental project choices, not official LOINC rules.
There is no automatic approval threshold.

Edit `config/scoring.json` (or configure SCORING_CONFIG_PATH) to change validated
weights and the 3–5 item shortlist limit. The rule catalog is version-controlled
in `src/semantic_rules.json`; restart the app after catalog edits. Source terms
remain untouched; no fuzzy semantic matching, unit-to-property inference or default
missing Time is applied. Query aliases from retrieval are not semantic rules.

```sh
LOINC_VERSION=2.83 .venv/bin/python scripts/scoring_smoke.py
```

This development-only script verifies target axes and original DB hash and emits
an auditable JSON report. `--output output/new-scoring-report.json` writes a new
report and refuses to overwrite an existing file. It does not touch final evaluation.
See [scoring rules](docs/scoring_rules.md),
[scoring validation](docs/scoring_validation.md), and
[recorded smoke results](docs/scoring_smoke_results.json).

## Offline mock extraction workflow

1. Choose a **Supported synthetic development case**, then **Load synthetic demo**.
2. Inspect the test name, description, mapping type, hint, specimen, units and format.
   Timing, Method, instrument, reagent, answers and notes are under additional details.
3. Click **Extract Semantic Profile**. The mock accepts only its exact fixture input.
   Source edits invalidate extraction and downstream results and need fresh extraction;
   edited arbitrary input will be unsupported by this fixture-only provider.
4. Review each visible axis. Detailed provenance, source field, quoted text and
   inference rationale are expandable. Original extracted values remain separate.
5. Review the method-applicability evidence independently. Check only values/evidence
   you have reviewed. Editing a value clears its old evidence and confirmation;
   corrections cannot automatically inherit extraction evidence.
6. Click **Validate and confirm order/result profile**. Invalid quotes, contradictions,
   unsupported assertions and unchecked values are withheld as UNKNOWN. A quote's
   occurrence does not prove the interpretation. Inferred values remain inferred.
7. Inspect/edit the proposed query and **Search and compare** using the existing
   local DB and scoring engine. Both-track profiles and confirmations stay separate.

The known Phase 1C SCnc/mass-concentration inconsistency now triggers clarification
through a bounded shared guard, including the manual fallback. No general
natural-language contradiction detector or clinical correctness guarantee is claimed.
Broader candidate classification and final decision/submission policy remain future
work. Missing information alone does not initiate a submission workflow.

```sh
# Offline extraction-only smoke report (no database needed):
.venv/bin/python scripts/extraction_smoke.py

# Also exercise the existing local read-only retrieval/scoring pipeline:
LOINC_VERSION=2.83 .venv/bin/python scripts/extraction_smoke.py --with-database
```

Optional `--output output/new-extraction-report.json` writes a new synthetic report
and refuses to overwrite existing files. Smoke confirmations are simulated software
test actions, not actual human clinical review. Development cases/results remain
separate from final independent evaluation. Read
[extraction_design.md](docs/extraction_design.md),
[extraction_validation.md](docs/extraction_validation.md), and
[extraction_schema.json](docs/extraction_schema.json) for contracts, rules and limits.

`prompts/semantic_extraction_v1.txt` is reused by the gated OpenAI provider. It has
not been sent to a live model during implementation. See
[OpenAI integration, secure key setup and limits](docs/openai_integration.md) and
[offline validation / planned live gate](docs/openai_validation.md).

## Gated OpenAI extraction — no live calls yet

Default **Mock Mode** remains fixture playback. **OpenAI Live Mode** uses actual
model-generated extraction only after separate owner approval, both live configuration
gates, external-data-transfer confirmation and a deliberate request button. Failures
never silently substitute mock data; manual fallback stays available.

Proposed model: `gpt-5.4-mini-2026-03-17`; installed SDK: `openai 2.54.0`.
Availability, server compatibility and model quality remain unverified live.
Owner-supplied price estimates are $0.75/million input and $4.50/million output.
Caps are 10 attempts, 8,000 conservatively estimated input tokens, 4,000 output
including reasoning, $0.25 estimated aggregate spending, no retries or switching.
The worst configured reservation is **$0.024/request, $0.24 for ten**. This is
not an exact billing guarantee. Oversized inputs are rejected without truncation.

Private usage records persist in ignored `runtime/openai_usage.sqlite3`; failed
attempts with unknown usage retain reservations. Repeated identical requests are
blocked across reruns/restarts. Do not reset/change this ledger to regain budget.

Keep `OPENAI_API_KEY` local in ignored `.env` or the process environment; never
paste keys into chat or commit them. Keep OPENAI_LIVE_ENABLED and
OPENAI_LIVE_APPROVED **false until separate approval**. Settings/logs contain no key
or raw laboratory descriptions. `store=False` does not guarantee zero provider
retention; use synthetic/authorized public inputs only.

Safe preflight, without network or key:

```sh
.venv/bin/python scripts/live_extraction_smoke.py --case glucose_mass
```

The [nine-case synthetic live plan](demo_data/live_extraction_smoke_plan.json)
is prepared but **not executed**. Seven required cases reserve at most $0.168;
adding order/both probes totals $0.216 under the stated estimates. Follow the
[approval and execution instructions](docs/openai_integration.md#offline-verification-and-planned-live-gate)
before any actual request. These development cases are not final independent evaluation.


## Phase 2B-1 — offline grounded candidate review (December 4, 2026)

Owner reports Phase 2A-2 committed and pushed. Phase 2B-1 implementation and automated verification are complete, pending owner review; Phase 2B-2 has not started. The shared review UI packages the existing shortlist/comparisons into bounded, track-specific evidence context, validates strict structured claims and displays explicitly simulated Mock explanations. Empty shortlists use deterministic clarification without a provider request. Retrieval, scoring and extraction policy remain unchanged.

See [design](docs/candidate_review_design.md) and [validation](docs/candidate_review_validation.md) for context/contract details, safeguards, specification reconciliation, actual results, potassium findings and the proposed separately authorized live phase.

Run `.venv/bin/python -m streamlit run app.py` and explicitly choose Generate Mock grounded review after reviewing a profile and running semantic comparison. Test with `.venv/bin/python -m pytest -q`; reproduce local review examples with `.venv/bin/python scripts/candidate_review_smoke.py --output /tmp/candidate-review-new.json` (choose a new path). No API is used.


## Phase 2B-2 status — offline integration

OpenAI grounded-review integration is implemented and offline tested; no live review was run. Mock remains default. The OpenAI selector requires an explicit action and transfer consent, and current false gates, exhausted request ceiling and input limit block execution. No settings were raised. See [integration, sizing and proposed authorization](docs/openai_candidate_review_integration.md) and [verification](docs/openai_candidate_review_validation.md).

Safe offline sizing: `.venv/bin/python scripts/candidate_review_preflight.py --output /tmp/review-preflight-new.json` (choose a new path). It has no send option. Do not raise limits or reset the ledger to make it run live; separate owner approval is required.

December 4 live-review update: exactly one authorized glucose review completed HTTP200 but was rejected by local grounding validation; the specific rule is unknown and no review was accepted. Both gates are false, all11 attempts are preserved and the ceiling is exhausted. See [actual result](docs/openai_candidate_review_live_positive.json) and [validation](docs/openai_candidate_review_validation.md). No further live request/retry is authorized. Extraction remains8,000/4,000; review-only limits are45,000/4,000.

Audited review-repeat update (December4): one separately authorized diagnostic repeat was executed and rejected as GR.REFERENCE_UNKNOWN; output withheld. Both live gates false, ceiling12 exhausted, original eleven rows and extraction grant preserved, one review grant consumed. No further calls/repeats authorized. See [actual repeat](docs/openai_candidate_review_diagnostic_repeat.json) and [diagnostic findings](docs/grounding_diagnostics.md). Historical original failure remains UNKNOWN.

## Claim catalog v2 — current offline review contract

The review UI now defaults to **Claim catalog v2 / Mock Mode**. The model selects and prioritizes pre-grounded options; dynamic schema enums and local validation prevent arbitrary citations. Historical v1 remains selectable and its failed live results are preserved. No v2 live request has run; both gates are false and the twelve-attempt ceiling is exhausted.

See [v2 design and future one-request proposal](docs/claim_catalog_v2.md). Reproduce offline sizing with `.venv/bin/python scripts/catalog_review_preflight.py --output /tmp/catalog-v2-new.json` (use a new path). The script has no send option. No permission to raise limits or make a call is implied.

First live v2 control: one synthetic glucose review was accepted by the API/dynamic schema and all grounding checks. Actual selection prioritized semantic findings and the verified Property conflict; no code assigned. This is one development control, not clinical validation or full Phase2B acceptance. Both gatesfalse, Mockdefault, cap13 exhausted. V1 failures preserved. See [actual selections/usage](docs/openai_catalog_v2_live_positive.json) and [assessment](docs/claim_catalog_v2.md). No further live request authorized.

Phase 2B status (December 5, 2026): owner reports reviewed, committed and pushed; bounded V2 live verification complete; both live gates disabled and Mock default. See [milestone report](docs/phase2b_milestone_review.md) for actual results, modest usefulness, limitations and offline checks. No further live calls authorized; subsequent offline Phase3A is documented below.


### Phase 3A human review

After confirming a profile and comparing candidates, use **Human Mapping Review** to select an outcome. Accepting an existing candidate requires deliberate selection, a meaningful rationale and explicit confirmation; AI advice is optional. Matching scores do not approve codes. Order/result and manual/extraction-reviewed workflows remain separate.

History survives ordinary reruns in this browser session only; restart/disconnection can clear it. Changed evidence, query/pool, release, policy or relevant advice makes prior decisions stale. Revisions preserve history. New-term consideration is provisional and cannot enable submission. This is an educational prototype, not a clinically validated system or durable clinical audit log. No new API calls are authorized.

See [design](docs/human_decision_design.md) and [verification](docs/human_decision_validation.md). Run `.venv/bin/streamlit run app.py`; test with `.venv/bin/python -m pytest -q`. Phase3A awaits owner review; MapTo/readiness and workbook generation remain later work.


### Phase3B: official MapTo and draft readiness

Human Mapping Review now includes direct official MapTo relationships for retrieved non-ACTIVE terms. Targets are independently scored and separately reviewed; a link never approves replacement. New-term consideration needs a separate current human-approved draft-readiness gate. Existing eligible candidates, unresolved evidence/investigation, incomplete MapTo review or missing essential facts block it. Missing information is not terminology absence.

Readiness permits protected draft preparation only. No workbook/export/submission is implemented yet. Approvals and human history remain session-only. Both live gates remain disabled; no new API calls authorized. See [Phase3B results and limitations](docs/mapto_validation.md), [relationship design](docs/mapto_design.md) and [Phase4 field/interface preparation](docs/new_term_readiness.md).

Run `.venv/bin/streamlit run app.py` and `.venv/bin/python -m pytest -q`. To reproduce the official potassium investigation, choose a new output path: `.venv/bin/python scripts/mapto_smoke.py --output /tmp/potassium-mapto-review.json`. Phase3B awaits owner review before Phase4; no commits/pushes performed.


### Phase4 compatibility blocker

Phase3B was approved/committed/pushed per owner. Phase4 stopped at its required template-fidelity gate: installed openpyxl3.1.5 removes two referenced printer-settings parts and their relationships during an unmodified-template round trip. The original is unchanged. No workbook generator/download workflow or demonstration DRAFT was implemented; Phase4 is incomplete.

See [inspection evidence](docs/workbook_template_inspection.json), [design/blocker and proposed next scope](docs/workbook_design.md), and [actual validation](docs/workbook_validation.md). Existing578 tests,48 regressions,nineV2 replays and19 setup checks remain green. No API calls, spending, dependency changes, commits or pushes. Owner review of a compatibility-only package-preservation feasibility increment is the recommended next gate; Phase5 remains deferred.


### Phase4A package-preservation assessment

An isolated OOXML ZIP probe preserves all19 non-target entry payloads exactly, including printer settings/relationships/comments/VML. It modifies only verified blank row2 cells and minimal dimension metadata. Programmatic checks PASS; overall gate PARTIAL because native Excel rendering, repair dialogs and print/comment behavior remain unverified. No final generator, approved DRAFT or download workflow has been implemented.

See [actual package/literal evidence](docs/ooxml_compatibility_assessment.json), [inspection and limitations](docs/workbook_template_inspection.md), [verification](docs/workbook_validation.md) and [proposed Phase4B plan](docs/workbook_design.md).635 tests,57 historical regression/replays,19setup/30exclusions passed. All34 protected hashes and the API ledger/configuration are unchanged.

To repeat this compatibility experiment only, choose a new report path: `.venv/bin/python scripts/workbook_compatibility_probe.py --report /tmp/loinc-ooxml-assessment.json`. Probe workbooks are temporary/deleted; the report is not submission approval. Phase4B requires separate owner review/authorization. No commits or pushes.


### Phase4B: protected generation and verified download

After a current CONSIDER_NEW_TERM decision and explicit draft-readiness approval, **New-Term Submission Draft** offers an explicit Generate verified DRAFT action. Downloads appear only after fresh authorization and package/value verification; ordinary reruns do not generate duplicates. Workbook and companion stay in memory. Changed facts, approvals, source/template/policy or context withdraw current availability. Previously downloaded files/issued links cannot be revoked.

The official template keeps its three sheets, instructions, styles/comments/VML/printer settings, named ranges and examples. Supported confirmed row2 fields and a fixed AB2 DRAFT label are populated; unsupported/identity fields stay blank. A separate application-generated JSON report records provenance, evidence and outstanding information. No recoloring/extra worksheets, code assignment or automatic submission.

Implementation/programmatic checks are complete:673 tests,57 historical regression/replays,19setup and30exclusions plus retained-demo exclusions passed;38 protected hashes and API ledger/configuration unchanged. **Phase4 is CONDITIONALLY ACCEPTED for the capstone: programmatic verification PASS; owner-reported Apple Numbers opening/visible field review PASS; native Microsoft Excel NOT TESTED; overall compatibility PARTIAL.** No additional manual spreadsheet testing is required for this milestone. No API calls or new dependencies.

See [current design and ONE retained synthetic owner-review workbook](docs/workbook_generation.md) and [actual validation](docs/workbook_validation.md). Exact local paths and simulated approvals are in ignored `runtime/demonstrations/phase4b_demonstration_manifest.json`. Do not rerun the demonstration script to create duplicates. This is a fictional classroom case, DRAFT and not approved for submission.

Launch `.venv/bin/streamlit run app.py`; test `.venv/bin/python -m pytest -q`. No commits/pushes or Phase5 work performed.


### Phase4 conditional acceptance and compatibility limitation

The owner successfully opened the synthetic DRAFT in Apple Numbers and reported the intended visible field placement, mg/L units, MCnc/Pt/Ser/Plas/Qn axes, blank Method/Normal Range/Formula/Answers and DRAFT not-approved notice. Analyte/Component was populated but clipped by column width. No visible placement defect was identified in the supplied screenshots.

**Programmatic verification PASS; Apple Numbers opening/visible field review PASS; native Microsoft Excel NOT TESTED; overall compatibility PARTIAL; Phase4 milestone CONDITIONALLY ACCEPTED.** Screenshots do not establish full cell contents, all worksheet structures, comments, print layout or native Excel compatibility. The owner accepts this remaining limitation for the educational capstone; it must also be disclosed in the final technical report. No additional manual spreadsheet testing is required for this milestone. This is not clinical validation or approval to submit the DRAFT.

Existing implementation verification baseline:673 passing automated tests (not rerun for this documentation update). See the [final owner review record](docs/workbook_validation.md). Phase4 is recommended ready for owner-authorized commit/push, then separately authorized Phase5 independent evaluation. No commit/push or Phase5 implementation was performed.


### Independent offline evaluation results

Phase5C-1 bound committed baseline `4c7e944f0214f4a5d672527f9db4a0e4aede35a8`, froze24 scenarios/27 tracks (15 reference-bearing), and executed B raw lexical and C oracle-profile deterministic scoring. Both retrieved11/15 references. B Top1/Top3=1/15; C discovery Top1/Top3=11/15, eligible Top1/Top3=9/15. C receives structured reference inputs; this is not live extraction performance or a pure reranking-only comparison. All14 controlled safety episodes passed, with no clinical/native Excel validation claim.

See [actual offline results](docs/evaluation_offline_results.md), [sanitized aggregates](docs/evaluation_offline_summary.json) and [pre-run execution design](docs/evaluation_execution_design.md). The report links the separately archived frozen manifest and ignored immutable runtime observations. Original candidates/history remain unchanged. Final execution wiring/generated freeze artifacts are not falsely attributed to the bound commit; exact hashes are recorded.

Full suite:735 passing tests; prior715 baseline preserved. No live-model requests were made; both live gates remain disabled and the15-attempt ceiling exhausted. A/D/E and Phase5D remediation require separate authorization. Use the report's read-only frozen verification command; initial execution deliberately refuses overwrite/re-execution in this workspace. Phase5B preparation validation is historical once milestone documents change.


### Guarded live evaluation preparation (Phase 5C-2A)

Offline-only preparation is complete. Frozen source/hash rules selected EVAL-01/result and EVAL-09/result for two prospective A/D pairs; optional EVAL-01 review remains disabled. The evaluation-only LLM baseline, production Hybrid wiring, source-only simulated confirmations, raw/guarded audit and exact authorization proposal are described in [the preflight report](docs/evaluation_live_preflight.md).

764 tests passed, including 29 new offline tests. No selected held-out case was run through a model provider. Both live gates remain false, actual ceiling 15 and historical ledger unchanged; the proposed 19 ceiling is inactive. Four prospective reservations total $0.096; optional review is not guaranteed. D input estimates fit with only 20/47 headroom, and actual endpoint acceptance is unverified. No live results or clinical validation are claimed.

Safe inspection: .venv/bin/python -m evaluation.live.preflight; tests: .venv/bin/python -m pytest -q. Separate explicit owner approval is required before live execution. Frozen offline results remain unchanged.


### Quality-first live evaluation redesign (Phase 5C-2A-R)

The earlier two-pair final-evaluation proposal is **superseded historical design and must not be activated**. The new inactive design covers all27 tracks in A and D (54 separate track-conditioned requests) and six prospectively selected E opportunities, with N/A reviews retained rather than replaced. Pilot01/result and09/result remain first and count once if settings remain identical.

Proposed A/D16000-input/8000-output and E45000/8000 limits fit all serialized A/D inputs (maximum8389). Exact E sizes await actual D contexts. Maximum new reservation$3.0105 leaves$1.88658350 headroom under a proposed$5 cap including historical accounting. **Actual gates remain false, ceiling15/cap$0.25 and ledger unchanged; no calls or spending authorized.** Separate pilot, remaining-cohort and exact-context E approvals are required.

797 automated tests passed, including33 new redesign tests; historical regressions, setup and protected hashes pass. See [quality-first plan and actual verification](docs/evaluation_quality_first_plan.md) and [prospective protocol amendment](docs/evaluation_live_protocol_amendment.md). Safe sizing only: .venv/bin/python -m evaluation.quality.preflight. No final cases were executed through providers; no clinical validation or Phase5D remediation.


### Actual quality-first pilot (Phase 5C-2B-1)

Exactly four owner-authorized A/D requests were attempted once on01/result and09/result. All returned HTTP200/completed, but three failed local evidence/domain validation; only01/D produced an accepted extraction and it yielded no eligible shortlist because unresolved notices blocked simulated confirmation. Rejected A raw proposals were real reference codes, preserved separately from accepted outcomes. No response was repaired or retried.

Actual new token usage5000input/3193output (840reasoning included); estimated new cost$0.01811850. Ledger19 attempts:13success/6failed/0pending; known estimate$0.097035 plus historical unknown$0.024 held; remaining approved$5 budget$4.878965. Both gatesfalse, Mockdefault, pilot CLOSED; no additional calls authorized. General app limits stayed unchanged; larger resources were evaluation-scoped.

808 tests passed before and after; frozen artifacts/source/database/.env unchanged and historical ledger rows preserved. See [actual results and limitations](docs/evaluation_quality_first_pilot_results.md) and [sanitized machine summary](docs/evaluation_quality_first_pilot_summary.json). Three domain failures warrant owner review before authorizing remaining50; no Phase5D or prompt/policy remediation was performed. No clinical-validation claim.


### Semantic Extraction V2 — offline remediation

A separate opt-in Semantic Extraction V2 service now distinguishes known support, uncertainty/absence explanations and contradictory source assertions. Evidence-grounded finite notice dispositions preserve supported unrelated facts while unclassified/global/material problems remain blocked. Unknown applicability can retain discovery information while preventing eligibility. No whole-envelope salvage, code assignment or automatic submission.

V1/default UI and historical results remain unchanged; this is distinct from Candidate Review V2. [Design](docs/semantic_extraction_v2_design.md), [actual validation](docs/semantic_extraction_v2_validation.md) and evaluation/semantic_v2/protocol.json record the new contract and prospective A-v2/D-v2 condition.868 tests passed (60 new), historical checks/preserved review replays/source integrity passed. Unchanged V1 pilot replay retains3invalid/1valid; all four are old-format and remain invalid as V2 without migration.

Only serialization sized the remaining50 prospective requests: A-v2 bounds11164–11410,D-v2 10268–10514, within16000. Three fresh validation inputs/source labels await owner adjudication; no provider execution. Both-track unproven scope remains fail-closed. No V2 endpoint/model-performance claim, API/spending/configuration/ledger change, new dependency, commit or push. Both gatesfalse/Mockdefault; additional allowance0. Owner review and separately scoped V2 live authorization are required.

Safe inspection: .venv/bin/python -m evaluation.semantic_v2.prepare_protocol. Tests: .venv/bin/python -m pytest tests/test_semantic_extraction_v2.py -q. Partial-response recovery is deferred beyond the capstone scope; existing human/MapTo/draft safeguards are reused unchanged.


### Phase 5C-2R-F — supplementary adjudication and offline V2 readiness

Owner-approved fresh references are recorded separately in evaluation/semantic_v2/supplementary_references_v1.json. Only FV2-01 has a complete discovery gold; B12 and conflicting Copper records remain conditional, outside gold-ranking denominators. Frozen references and historical results are unchanged.

A genuine V2 OpenAI transport/controller now reuses shared accounting, capture and duplicate guards. Exactly six A-v2/D-v2 requests are serialized and pinned, with proposed $0.048 each/$0.288 total and ceiling25 from19. The grant is **PROPOSED_NOT_APPROVED**; no runtime authorization, real counter/configuration change or provider execution. Both gates remain false, Mock default. Current Streamlit extraction still uses V1; V2 endpoint acceptance and final UI integration remain unverified.

**903 tests passed**, including35 new controller tests using generic toy inputs/isolated ledgers. Historical regressions and protected source/database/ledger checks passed. See the [consolidated preflight and final application integration plan](docs/semantic_extraction_v2_live_preflight.md). Ready for owner review and separate exact live authorization only; remaining25-track cohort and E are not authorized. Native Excel compatibility remains NOT TESTED/overall PARTIAL as previously accepted.


### Phase 5C-2R-L — actual six-request V2 verification

Six owner-authorized fresh A-v2/D-v2 calls completed once, with the exact model snapshot and all strict-schema/domain checks accepted. None produced an eligible mapping. Global notice withholding, D axis specificity/omitted conflict and malformed A identifiers remain quality problems; no remediation or response repair occurred. The independent read-only state audit discloses an uppercase/lowercase applicability-metric defect while preserving recorded flags.

[Actual consolidated results](docs/semantic_extraction_v2_live_results.md) and [sanitized evidence summary](docs/semantic_extraction_v2_live_summary.json) are separate from V1 pilots and the remaining25-track cohort. New cost estimate$0.030915; finalledger25/19success/6failed/0pending, known$0.127950 plus historical$0.024 held, remaining approved5=$4.848050. Scope CLOSED, both gatesfalse/Mockdefault, no further authority.903 tests passed after execution; source/database/.env and original19 rows preserved.

Endpoint acceptance is demonstrated for these six wires; Streamlit still uses V1 and end-to-end V2 application integration remains pending. Recommend owner review before remaining25-track evaluation. No clinical-validation claim, commit or push. Native Excel NOT TESTED/overallPARTIAL remains disclosed.


### Phase 5C-2R-U — V2.1 offline utility and application integration

Versioned V2.1 now localizes verified notices, preserves unrelated facts, blocks recognizable axis confusion and exposes model versus independently detected conflicts. Discovery, eligibility and explicit human decisions remain separate. The current app uses the same backend as evaluation; manual recovery and all MapTo/readiness/protected workbook guards remain. Profile corrections use a complete validated JSON editor; this remains a usability limitation.

941 tests passed (38 new), including actual Streamlit normal/missing/contradictory workflows and a synthetic-template downstream workbook handoff. Exposed replays of six unchanged V2 responses are policy regressions, not new model accuracy. All historical artifacts and real ledger25/19success/6failed/0pending remain unchanged; both gatesfalse/Mockdefault. General app8000/4000/$0.25/ceiling15 was not expanded to evaluation settings.

[Consolidated remediation report](docs/semantic_extraction_v2_1_remediation.md), [exposed replays](docs/semantic_extraction_v2_1_replays.json) and [prospective protocol](evaluation/semantic_v2_1/protocol.json) document limits and next decisions. Fifty remaining requests were only serialized; none executed. Recommend a separately approved four-call bounded development check before remaining-cohort review. No spending, installation, commit or push. Native Excel NOT TESTED/overallPARTIAL unchanged.


### Actual bounded V2.1 live development verification

Exactly four authorized calls completed, allHTTP200/completed/exactsnapshot/schema/domainaccepted. Normal core meanings and missing states were correct, but six of seven notice details triggered global withholding; no eligible mapping resulted. Contradictory D omitted opposing Property evidence, independently detected and blocked. A returned valid bare5763-8; discovery and actual human eligibility remain separate. No post-output tuning.

[Actual report](docs/semantic_extraction_v2_1_live_verification.md), [sanitized summary](docs/semantic_extraction_v2_1_live_summary.json) and [owner UI backlog](docs/ui_refinement_backlog.md) preserve results/limitations.955tests passed after execution; historical and integrity checks passed. New estimate$0.01873875; ledger29/23success/6failed/0pending, known$0.14668875+historical$0.024held, remainingapproved5=$4.82931125. ScopeCLOSED; bothgatesfalse/Mockdefault; generalappsettingsunchanged.

Controller execution used the same backend as app_v2_1.py but was not a native interactive Live UI test. Hold remaining25-track evaluation for owner review; unchanged descriptive evaluation would need separate approval, with transparent failure reporting/manual recovery. UI backlog is recorded only, not implemented. No further API allowance, dependency installation, commit or push.


### Phase6A — final human-in-the-loop workflow

The current app_final.py uses raw descriptions/supporting excerpts, optional structured details and field-by-field review. Validated facts support discovery without a vocabulary whitelist; untrusted explanations cannot change scores or accept a code. Separate source-backed human investigations gate Candidate Review/acceptance/readiness. Integrity/contradiction blockers remain; source changes and even unapplied edits invalidate stale results. Manual recovery retains same-source concerns.

Full978tests passed (23new), plus final23checks after display refinements;48 historical cases/nine preserved CandidateReview replays/19setup/integrity passed. Unchanged Zinc snapshots are exposed workflow tests with labeled test actions, not new model/owner outcomes. [Report/essential owner guide](docs/phase6a_final_application.md), [replays](docs/phase6a_replays.json), [two-track evaluation plan](evaluation/final_application_plan.json), [prospective Live policy](docs/phase6a_resource_proposal.json).

Ledger29/23success/6failed/0pending,knownestimate$0.14668875/unknown$0.024held/remainingapproved5=$4.82931125 unchanged. Bothgatesfalse,closedgrantspreserved,noAPI/network/spending/install/commit/push. Currentgeneralapp limits unchanged; proposed two-call interactive demo and resource adapter need separate approval. Owner assessment records are empty; remaining25/E not executed. No automated-accuracy/productivity/clinical-validation claim. NativeExcel NOT TESTED/PARTIAL remains.


### Offline public laboratory source preparation (Phase 6B-1)

The additive `src/web_sources/` service prepares human-selected static HTML/manual evidence, preserves component-specific published mappings separately, and supports official local existing-code investigation. New Test Mapping and Existing Mapping Review are equally core; retaining an appropriate current code is a valid human-review outcome. Published directory codes are never gold references or independent extraction facts.

External fetching is locked; only synthetic/intercepted transport was tested. Current `app_final.py` is unchanged; acquisition preview and side-by-side review UI are planned for Phase6B-2. Read [scope, security limits, actual tests and follow-up gates](docs/phase6b1_web_source_acquisition.md). No actual website compatibility or clinical validation is claimed.

```bash
.venv/bin/python -m pytest tests/test_web_sources.py tests/test_web_existing_mapping.py -q
.venv/bin/streamlit run app_final.py
```


### Single-directory HTTPS readiness (Phase6B-1T)

Scope is now one locally configured Laboratory Test Directory. The dedicated transport pins a validated public address, checks its connected peer before HTTP, and uses the original hostname for verified TLS. Actual employer-specific settings remain in ignored local configuration. No real DNS/website/TLS endpoint was tested, retrieval stays disabled, and no owner grant exists. The existing app and locked entry point are unchanged.

```bash
.venv/bin/python scripts/verify_directory_transport.py
.venv/bin/python -m pytest tests/test_directory_transport.py -q
```

The first command is offline and shows no hostname/path values. See [transport readiness, limitations and separate future permission scopes](docs/phase6b1_transport_readiness.md). Phase6B-2 will retain native directory search via an Open Test Directory link and import only a deliberately selected approved detail page; manual/optional supporting sources remain available. No arbitrary-URL, automated search or crawling feature is planned.
