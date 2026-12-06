# Architecture decisions

## Approved Phase 0 — November 24, 2026

- Use the existing repository root and Python 3.12.5 in `.venv`. Isolation prevents project installs from changing Anaconda. Only dependencies listed in PROJECT_SPEC.md are direct dependencies; their package-managed dependencies are recorded in requirements-lock.txt.
- Keep `src` as the specification's simple package layout. Shared `setup_checks` avoids duplicate UI/CLI checks. No framework or settings package beyond the approved dependencies is added.
- Config precedence is process environment, then local `.env`, then safe path defaults. No release version default is hidden in code. `.env.example` records the approved 2.83 setting. Settings exclude API secrets from diagnostic representations.
- Read official sibling files in place; no original is changed or copied. Header checks preserve field spelling and only read the first CSV record. Full import validation belongs to Phase 1.
- The owner confirmed 2.83 (August 19, 2026), package Loinc_2.83.zip, 112,405 total and 69,651 laboratory concepts. Phase 1 must reconcile counts and capture hashes/version in an import manifest. Source: https://loinc.org/downloads and https://loinc.org/kb/loinc-release-notes. Provenance is owner confirmation, not an independently verified import.
- Model each order/result profile separately. A profile collection requires exactly the requested tracks. Unknown axes remain null; blank Method does not become a conflict. An explicit scale hint is deferred; the original AssayInput shape is retained for now.
- Candidate/review models define data contracts only. Their validation does not prove official database membership; the future retrieval boundary must enforce that. Human review cannot be disabled. Submission readiness will be separate from mapping outcome.
- ORDER_OBS remains supporting metadata and cannot be the sole exclusion reason. The outcome text is “No defensible match was found.”
- API model and budget decisions remain deferred. No AI calls, candidate retrieval/scoring, database import, or workbook generation are included in Phase 0.
- Future release changes use configuration and import manifests, not constants scattered through application logic. Automatic release updates remain outside capstone scope.

## Planned validation boundaries

The loader checks file/header compatibility; Pydantic checks data shape and basic
cross-field consistency; the future importer establishes official membership and
release provenance; future scoring evaluates semantic compatibility. These checks
answer different questions and must not be presented as interchangeable.

The model behavior follows [Pydantic model documentation](https://docs.pydantic.dev/latest/concepts/models/).
The UI smoke checks use Streamlit's built-in
[AppTest](https://docs.streamlit.io/develop/api-reference/app-testing), which executes
the screen without requiring a separate browser-testing dependency.

## Phase 1A — local ingestion

The owner approved this ingestion-only increment after manually verifying Phase 0
in a browser and committing/pushing that foundation (`2bea440`). No repository
mutation beyond the authorized implementation files is performed in this increment.

### Preserve source semantics and bound memory

`src/loinc_db.py` streams UTF-8/BOM-aware CSV records in batches of 1,000, using the
Python standard library. All source columns are retained under their exact names;
all values use SQLite TEXT, preserving empty strings, spacing, Unicode and multiline
fields. Counts/ranks can be interpreted later without changing the raw source layer.
Header requirements now include CLASSTYPE for documented class-count reconciliation.
Future additional columns are accepted without core-code edits; missing required
columns or names that collide case-insensitively/with SQLite rowid fail clearly.
No new dependency was installed.

Required nonblank LOINC values: LOINC_NUM, COMPONENT, PROPERTY, TIME_ASPCT, SYSTEM,
SCALE_TYP, CLASS, CLASSTYPE, STATUS, LONG_COMMON_NAME, VersionFirstReleased and
VersionLastChanged. Method, ORDER_OBS, display-name alternatives and other optional
source fields may be blank. MapTo requires both identifiers; organizations require
ID, COPYRIGHT_ID, NAME and COPYRIGHT. Identifier syntax is checked, not the LOINC
check-digit algorithm. Headers must be exact, rows must have exactly the header
width, UTF-8/quoting must parse, and NUL values are rejected. CSV fields have a
10 MiB limit to bound unusually large individual values. Errors fail the build;
no row is silently dropped, corrected, deduplicated, or replaced.

### Tables, relationships, and indexing

The [actual inspected DDL](database_schema.sql) is a documentation snapshot.
`loinc` has primary key LOINC_NUM; `mapto` has composite primary key (LOINC, MAP_TO)
and two foreign keys to loinc; `source_organization` has primary key ID.
`import_metadata` stores a versioned JSON manifest under key `manifest`.
All raw source columns are TEXT NOT NULL, with blank CSV fields stored as ''.

B-tree indexes cover status, ORDER_OBS, component, class, class type, the six-axis
combination, MapTo targets, and organization copyright IDs. The MapTo primary key
also indexes source lookups. SQLite FTS5 indexes COMPONENT, LONG_COMMON_NAME,
DisplayName, SHORTNAME and RELATEDNAMES2 using external content from loinc rowid.
This avoids copying the same field content into another ordinary table. Its
`integrity-check` also compares index contents to the source table. Only SQLite's
specific “no such module: fts5” error activates the index-unavailable fallback;
other index failures abort. Candidate retrieval/fallback search is a later phase.

MapTo references must resolve locally and cannot be self-links. Source and target
status distributions and multi-target counts are recorded without filtering or
claiming the target is suitable. This file's 80 rows pointing to non-ACTIVE terms
are preserved. SourceOrganization data is retained separately. Official documentation
identifies EXTERNAL_COPYRIGHT_LINK as a link to COPYRIGHT_ID, but no automatic join
or alteration of source notices is introduced in this increment.

### Atomic publication and provenance

A destination-specific exclusive lock prevents simultaneous builds by this tool.
The build uses a unique temporary SQLite file on the destination filesystem,
foreign-key enforcement, a transaction, DELETE journal mode and FULL synchronous
writes. After row/count/relationship checks, FTS integrity, SQLite integrity, and
source hash rechecks pass, it writes a COMPLETE manifest, commits, closes and
fsyncs the file, then uses `os.replace` to publish. Existing SQLite sidecars block
publication; do not edit the generated database concurrently with rebuilds.
Failures/interruptions clean temporary files in normal exception handling and
preserve the previous published file. Hard termination can leave a lock/orphan
temporary file, never a newly published partial database. Crash recovery of a
previous database and power-loss durability across the directory rename are not
claimed by this prototype.

The manifest records configured release, UTC timestamp, import runtime before
publication, schema version, original filenames, SHA-256, file sizes/mtimes,
source headers and row counts, validation results and release-reference evidence.
The CLI separately measures total build runtime including publication.
Release references live in data (`docs/release_reference.json`), with sources and
review date, rather than hardcoded release logic. Missing/unknown references are
explicitly unverified; a known-reference mismatch blocks replacement.

Official counts and metadata were independently reviewed at
[downloads](https://loinc.org/downloads) and
[release notes](https://loinc.org/kb/loinc-release-notes) on November 24, 2026.
Definitions were checked against the official
[table structure](https://loinc.org/kb/users-guide/loinc-database-structure/loinc-table-structure),
[MapTo structure](https://loinc.org/kb/users-guide/loinc-database-structure/mapto-table-structure), and
[SourceOrganization structure](https://loinc.org/kb/users-guide/loinc-database-structure/sourceorganization-table-structure).
Matching published counts is evidence of consistency, not cryptographic validation
of the extracted source package. The original archive checksum is not verified.

### Read-only status inspection

UI and CLI require a COMPLETE supported-schema manifest, matching configured
release, actual table counts matching manifest, and SQLite quick_check. The UI
checks current CSV size/mtime, explicitly labeled as a fast stale-data check.
The CLI's `--verify-hashes` additionally recomputes SHA-256. Corrupt, incomplete,
missing or stale databases cannot appear ready. These checks do not rerun every
semantic validation or authenticate the source publisher. The build does perform
full relational/FTS checks. No database-writing controls are exposed in the UI.

## Phase 1B — deterministic lexical retrieval and naming

The application and browser title are now **AI-Assisted LOINC Mapping System**,
with subtitle **Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term
Request Preparation**. Constants in config supply the UI titles. PROJECT_SPEC,
README, project metadata, instructions, and tests were updated without changing
planned features or the existing loinc-mapping-ai repository name.

### Search boundary and query normalization

`normalization.py` transforms only user queries, never source terms. NFKC and
casefold unify common pasted forms; Unicode letter/number tokenization separates
punctuation/underscores; tokens are deduplicated in input order. Character/token
bounds are explicit and excess input is rejected rather than silently truncated.
NUL is rejected. A small displayed alias map expands hgb, hb, haemoglobin, glu and
na. It is a lexical convenience only, not a validated semantic synonym relation.
FTS expressions quote every generated token and combine OR alternatives within
AND groups. User quotes, operators, column names, prefix marks and SQL text are
never forwarded as query language. There is no semantic normalization in this phase.

Exact-code lookup uses a separate normalizer and a primary-key equality query.
It accepts surrounding whitespace/fullwidth text and selected dash variants, but
does not repair missing digits or claim check-digit validation.

### Retrieval and stable ordering

`search.py` uses the existing schema without modifying the database. It validates
the current DB/source state, then opens a read-only connection and transaction and
rechecks the captured manifest/release. All user values and limits are bound SQL
parameters; dynamically assembled SQL contains only trusted field names and clause
shapes. A progress handler enforces a configurable SQL execution budget.

FTS5_LEXICAL searches only COMPONENT, LONG_COMMON_NAME, DisplayName, SHORTNAME and
RELATEDNAMES2. The sort tiers are: component text exactly equals normalized query;
component text equals a query token/alias; remaining textual matches. Within each
tier BM25 ranks word relevance and BINARY LOINC_NUM breaks ties. This is a lexical
field preference, not a comparison of semantic axes, clinical eligibility or a
recommendation. It prevents some common analytes being crowded out by specialized
names, but cannot guarantee retrieval of every defensible code.

ACTIVE and non-ACTIVE pools are queried separately, using at most total-limit+1
and inactive-cap+1 rows to detect truncation. Other statuses receive up to their
configured allowance, with at least one ACTIVE slot retained when available. The
combined default cap is 50 and inactive cap 10. Each partition retains its lexical
ordering. Unique primary keys plus one FTS entry per source row prevent duplicates;
no ORDER_OBS filter or semantic hard-conflict rule is applied.

LIKE_FALLBACK runs if the imported DB lacks an FTS index, the runtime lacks FTS5,
or a development caller explicitly requests fallback. It performs parameterized
escaped substring comparisons across the same five fields, using the same query
AND/OR groups. Ordering uses the same lexical component tier, then official long
name length and BINARY code. ASCII-only case folding and substring matching mean
its results can differ from FTS5. Index corruption and unexpected SQL failures
are surfaced safely rather than disguised as a fallback or empty result.

Database inspection now distinguishes FTS runtime availability from import
validity, permitting a non-FTS Python build to use otherwise valid imported tables.
Actual tests use a built non-FTS manifest/index and a simulated missing capability;
no second physical non-FTS interpreter was installed.

### Raw candidate values and independent contexts

Candidate fields now retain raw source strings (including empty Method, spacing,
and notices). User-input models keep their earlier trimming/validation behavior.
An explicit mapping connects internal field names to official columns; the release
comes from the captured manifest. Lexical/semantic scores remain null; no new
semantic score or assignment field is computed.

Each result records its order/result context, original/normalized query, aliases,
strategy, caps, limit flag and runtime. Both-context UI requests issue separate
searches. Identical queries intentionally retrieve identical pools across contexts;
ORDER_OBS is informational. Inputs/mode/config/DB changes invalidate saved UI results.
Search errors never expose filesystem paths. Detailed setup paths require an
explicit opt-in checkbox; normal diagnostics are redacted.

### Development evidence and limits

`scripts/retrieval_smoke.py` first verifies expected target identifiers and all six
axes against the official DB, then records pool membership/rank, top official
records and elapsed time. The separate development report records misses honestly
and is not used as final independent evaluation data. SQLite documentation for
[FTS5](https://sqlite.org/fts5.html) informed quoted-token syntax and BM25 use.
See [retrieval_validation.md](retrieval_validation.md) for actual measurements and
failure cases, including broad-query truncation and an unlisted synonym.

## Phase 1C — manual semantic comparison and deterministic ranking

Owner approved the reviewed Phase 1B at commit c67ee4e. This increment keeps the
retrieval engine unchanged and adds explicit stages:

- `scoring_models.py`: evidence-rich manual profiles, comparison/config/report contracts.
- `semantic_rules.json` and `semantic_comparison.py`: versioned whole-field aliases
  and bounded relationships; four uppercase comparison states with raw values and sources.
- `hard_conflicts.py`: a separate explicit-evidence gate independent of points.
- `scoring.py`: weighted points, coverage, evidence eligibility and stable ranking.
- `scoring_ui.py`: per-track profile forms and auditable review displays.

The new uppercase semantic comparison model is separate from the earlier legacy
Candidate/LLM review schema; retrieval's raw Candidate objects are copied rather
than mutated. CandidateReview is not used to recommend codes in this phase.
Scoring reports always require human review and have a null recommended_loinc.

This separation prevents a high lexical score or numeric semantic score from
clearing an established conflict. Inference-based potential conflicts remain
UNKNOWN. Eligibility is structural evidence policy (explicit comparable core
axes, compatible/applicable method, ACTIVE status, no panel limitation), never a
numeric cutoff. Missing optional Method remains UNKNOWN and unscored; a supported
explicit non-distinguishing assertion can make its absent name nonessential.
Unknown named methods do not use that exemption.

Default points use the approved 30/20/10/20/12/8 weights and experimental 1/.75/0/0
multipliers, loaded from config/scoring.json through SCORING_CONFIG_PATH. Maximum
points retain all six weights. Compared-axis coverage counts established conflicts
as well as matches, so it must not be read as correctness. Evidence counts keep
explicit and inferred comparisons distinct. Tie-breaking uses points, coverage,
original retrieval rank and code. Other statuses stay separate and rejected terms
remain accessible. Eligible candidates beyond the configured cap remain eligible,
but are not mislabeled as shortlisted or rejected.

Profiles require sources/support for known values. Method significance is an
explicit reviewer applicability assertion with supporting text, not an automatic
inference from method names or units. Component modifiers are preserved, generic
blood remains unresolved, XXX is not a wildcard, and absent Time is never Pt by
default. Whole-field equality operates on already structured semantic assertions;
lexical retrieval similarity is not passed into semantic equivalence.

The UI retains query/pool and original fields above independent evidence forms.
State signatures include the submitted profile, source text, pool/query/release and
scoring config. Updates invalidate stale scoring displays. Detailed setup remains
in its own tab, with paths hidden until explicit troubleshooting opt-in. Setup
verification now also validates the scoring policy file.

The official reference basis, bounded/provisional decisions and complete formula
are documented in [scoring_rules.md](scoring_rules.md). Actual synthetic-profile /
official-record evidence and limitations are in
[scoring_validation.md](scoring_validation.md). Development targets are not promoted
to independent evaluation data. No model provider, live call or workbook generation
is introduced. Future Phase 2A must adapt structured extraction to these evidence
contracts and preserve the deterministic hard gate, rather than allowing model
interpretations to override it.

## Phase 2A-1 — offline extraction, evidence validation and human review

The owner authorized this increment after committing Phase 1C (`0008101`). Existing
AssayInput, semantic profiles, evidence records, and scoring contracts are reused.
AssayInput and quoted evidence preserve raw strings. EvidenceItem gains a separate
inference rationale; profiles gain method applicability, contradictions and focused
questions. ExtractionResponse extends the existing track collection and adds strict
cross-field requirements without creating a duplicate axis schema.

LLMProvider is a Protocol returning ProviderReply JSON plus transport-owned metadata.
MockLLMProvider plays back exact synthetic fixtures with explicit mock labels and
refuses edited/unsupported inputs. It is not a language interpreter. A future
OpenAIProvider can satisfy the interface without changing review/scoring safeguards;
no live provider or external API is implemented. Prompt/schema assembly is offline.

Quoted-evidence validation is separate from consistency rules. The former checks
actual field/quote anchors, unknowns, rationale and bounded explicit field roles;
the latter finds limited recognizable contradictions in original fields and edited
assertions. Matching text is not proof of correct interpretation. Units alone are
only clues. Checks cannot claim comprehensive entailment, negation scope or clinical
truth. Invalid/unsupported assertions are withheld for clarification, not converted
into official-candidate hard conflicts.

ExtractionSnapshot stores original input and original response as serialized copies.
ReviewedProfile is separate controller-owned state. Confirmation hashes bind exact
input, original extraction, track, value and evidence; they protect against stale
state, not impersonation or clinical-signature fraud. Edits clear confirmations and
old evidence in the UI; the adapter revalidates all bindings and evidence before
passing any assertion into the unchanged ComparisonProfile contract. Reviewed
inferences stay inferred; only human-reviewed supported explicit applicability can
set yes/no. A reported unparsed contradiction also needs a review disposition; no
note/checkbox overrides detected inconsistencies.

The new primary tab shows all six editable values immediately, with evidence details
expandable. The original extraction is inspectable separately. Proposed queries
require inspection/editing before search; no extraction output is a code. Source,
profile, evidence, query, scoring-config and DB changes invalidate applicable results.
The existing manual fallback stays available and gains the shared consistency guard.
Its citations cannot be anchored to an independent original input artifact, so that
limitation is documented rather than presented as equivalent to source validation.

Phase 1B search.py/normalization.py and Phase 1C scoring.py/semantic comparison/rule
catalog/config are unchanged. Only UI adapters/guards and a minimal insufficient-
information display distinction were added. No final candidate taxonomy, no-match
policy, submission eligibility workflow or weighted-coverage metric was introduced.

See [extraction_design.md](extraction_design.md) for schema/provider/prompt/review
contracts and the Phase 1C usability-status matrix; [extraction_validation.md](extraction_validation.md)
records actual mock tests, local integration and regressions. These fixtures/results
are development evidence, never measured live AI performance or held-out evaluation.
Phase 2A-2 still needs explicit model/spending approval, SDK structured-output
compatibility checks and mocked API/error/budget tests before any live call.


## Phase 2A-2 — gated OpenAI extraction (offline verified)

OpenAIProvider implements the existing extraction protocol; it does not own evidence
truth, confirmation, retrieval or scoring. An inherited transport schema removes
defaults and requires all nullable/nonnullable properties for native Structured
Outputs. The installed SDK 2.54.0 `responses.parse` is tested with intercepted HTTP,
then parsed output is revalidated by the existing domain contract. Provider metadata
records requested/actual model and usage separately from original semantic output.

`OpenAISettings` is composed into existing Settings without secrets. Mock stays the
UI default. Two configuration gates plus deliberate transfer-confirmed UI action
(or explicit CLI flags) are necessary for a request. Client creation happens only
inside that guarded action; no startup/rerun request or silent mock substitution.
Calls use store=False, no tools/background, disabled truncation, no retries, a
60-second timeout and no automatic model switching. No live call was executed here.

A separate ignored `runtime/` SQLite ledger atomically reserves count/cost and a
unique request digest before submission. It survives reruns/restarts and serializes
concurrent reservations. Known usage replaces reservations; unknown/failed/pending
usage keeps them. Reasoning is already within output; cache gets no price discount
in the conservative estimate. This is local accounting, not guaranteed billing or
a tamper-resistant control. UTF-8 byte-count preflight includes instructions/schema
plus framing allowance; no exact token count or output sufficiency is claimed.

See [openai_integration.md](openai_integration.md),
[transport schema](openai_transport_schema.json), and
[offline verification](openai_validation.md) for safeguards, assumptions and the
unexecuted live approval gate. Core retrieval/scoring policies and official data
remain unchanged. Model availability, semantic accuracy and retention/security
behavior have not been independently established by mocked tests.


## Phase 2B-1 — offline grounded candidate review (December 4, 2026)

Owner reports Phase 2A-2 committed and pushed. Phase 2B-1 implementation and automated verification are complete, pending owner review; Phase 2B-2 has not started. The shared review UI packages the existing shortlist/comparisons into bounded, track-specific evidence context, validates strict structured claims and displays explicitly simulated Mock explanations. Empty shortlists use deterministic clarification without a provider request. Retrieval, scoring and extraction policy remain unchanged.

See [design](candidate_review_design.md) and [validation](candidate_review_validation.md) for context/contract details, safeguards, specification reconciliation, actual results, potassium findings and the proposed separately authorized live phase.

## Phase 2B-2 — OpenAI grounded review, offline only (December 4, 2026)

Owner reviewed/committed Phase 2B-1. OpenAICandidateReviewProvider now reuses shared guarded Responses transport, accounting, diagnostics and failure handling while keeping the strict review schema/prompt/grounding callback separate from extraction. Model-selected claims/differences are validated and rendered through controlled wording; no unrestricted prose, score edits or assignments. Mock remains default; explicit per-track OpenAI actions require gates, context-bound consent and sizing. Both live gates remain false and the ten-attempt ledger is preserved.

See [review integration/preflight and proposed live plan](openai_candidate_review_integration.md), [offline verification and exclusion investigation](openai_candidate_review_validation.md), and [actual sizing records](candidate_review_preflight_results.json). Existing 8,000-input protection blocks every measured nonempty context. No token/count/budget limit was increased. Proposed three-request live batch requires separate staged authorization and review-specific configuration implementation; no live call occurred.

## Claim catalog v2 — offline improvement (December 4, 2026)

Implemented a versioned pre-bound claim catalog instead of model-authored evidence references. Context claim_catalog_v2, dynamic strict schema OpenAIClaimSelectionV2, prompt candidate_review_v2. Existing v1 models/prompt/schema, tests, live failures and audit records remain historical artifacts. Active UI defaults to v2 Mock, with v1 explicitly selectable. No live request or spending; both gates false and count12 unchanged.

See [v2 design, constraints and next live proposal](claim_catalog_v2.md) and [measured contexts/schemas](catalog_review_v2_preflight_results.json). Model responsibilities are selection/prioritization and eligible comparisons; fixed evidence, points, status, conflicts, eligibility and wording remain application-controlled. Context-specific enums constrain candidate/option combinations in the installed SDK; local checks and the unchanged v1 grounding validator validate again. SDK/intercepted HTTP compatibility is verified offline, not actual server/model acceptance.

Positive-control bound22,280→14,768; measured five-plus-three stress60,089→33,901. All nine measured contexts fit the unchanged45,000 limit; arbitrary long-text inputs can still exceed it and are safely rejected without truncation/client/reservation. No actual usage is extrapolated from prior samples. The new version would require one separately authorized normal request, case review_glucose_with_hard_conflict_catalog_v2, proposed cumulative ceiling13 and <=$0.05175 reservation; no v1 repeat permit applies or was created. Original cause UNKNOWN and repeat GR.REFERENCE_UNKNOWN remain unchanged. Stop for owner review.


## Phase 3A — offline human decisions (December 5, 2026)

Separate human decision service/UI reuse confirmed profiles, deterministic reports and validated optional advice. Acceptance re-scores the existing pool without changing policy and requires deliberate code selection, rationale and confirmation. Session-memory history preserves stale/superseded decisions and blocks downstream reuse without a matching current context. Original input/confirmation bindings and independent workflow/order/result scopes prevent cross-case acceptance; search runtime changes alone do not invalidate unchanged evidence. No new database, authentication or provider action is introduced.

See [human decision design](human_decision_design.md) and [actual validation](human_decision_validation.md). CONSIDER_NEW_TERM is provisional; the typed readiness boundary is always unassessed/false pending Phase3B. Existing MapTo ingestion is inspected/documented only, with no traversal or automatic replacement. Educational prototype; history is not durable or clinically authenticated.


## Phase3B — official direct relationships and protected readiness

Read-only src/mapto.py validates local release/manifest, loads direct rows for relevant non-ACTIVE sources and independently scores a separate bounded target pool through unchanged services. Raw fields, comments and full official records remain intact; no chains/equivalence or automatic replacement. Parent and target human decisions bind relationship snapshots; targets use a separate human-review scope.

src/draft_readiness.py separates readiness blockers, explicit human investigation approval, session-local history and a typed Phase4 consumer. Readiness is draft-only, not submission-ready or global absence. The consumer rechecks live local relationships/template/policy before returning an in-memory packet; no workbook is written. Method may remain UNKNOWN with supported non-distinguishing applicability. See [MapTo design](mapto_design.md), [readiness/template mapping](new_term_readiness.md) and [actual validation](mapto_validation.md).


## Phase4 — stopped at template compatibility gate

The actual template uses referenced binary printer configuration and legacy comment/VML parts. Installed openpyxl3.1.5 removes both referenced printer-settings parts/relationships on an unmodified save. The owner explicitly required stopping on important feature loss. No generator, download UI or preservation exception was implemented. Application/guard/rule architecture remains unchanged.

See [actual inventory](workbook_template_inspection.json), [blocked design and next feasibility scope](workbook_design.md), and [validation](workbook_validation.md). A possible standard-library OOXML package-preserving method is only a future proposal requiring scoped review and compatibility proof, not an approved or implemented replacement.


## Phase4A — isolated package-preserving feasibility probe

The owner authorized an experimental ZIP/XML assessment after the openpyxl fidelity failure. Two scripts plus synthetic tests operate outside src/app: resolve target via OPC relationships, verify header allowlist/hash, parse bounded XML without DTD/entities, patch exact worksheet byte spans and copy all other entry payloads unchanged. Candidate openpyxl use is read-back only. Literal values are explicit inline strings, with encoded/raw-reader/logical-text distinctions and unsupported-input rejection.

Programmatic evidence passes; overall gate PARTIAL due unverified native Excel behavior. No readiness integration, production writer, provenance exporter or download UI was added. Original failure JSON remains unchanged. See [inspection](workbook_template_inspection.md), [evidence](ooxml_compatibility_assessment.json) and [Phase4B proposal](workbook_design.md).


## Phase4B — guarded package-preserving export

Promoted the Phase4A core to src/ooxml.py, retaining script compatibility defaults. src/submission.py is the sole application generation/availability service: fresh readiness packet, exact supplied-packet comparison, pinned template/header policy, literal row2 edits, independent ZIP/XML/readback verification, companion provenance and post-processing/current-download authorization. Safe filenames and immutable in-memory per-scope materials prevent duplicate actions and stale presentation. Only one explicitly authorized synthetic demonstration is persisted in canonical ignored runtime/demonstrations; no source write or automatic submission.

ProfileProvenance extends decision context with trusted controller extraction-origin/prompt/source/confirmation bindings, distinct from candidate-review provider. UI adapters pass it after existing evidence confirmation, invalidating material changes. A discovered lifecycle bug was fixed: old stale readiness records no longer invalidate a newer current approval; criteria remain unchanged.

Latest owner scope prioritizes exact official formatting: separate labeled JSON provenance/missing-information report instead of recoloring or nonofficial worksheets. Fixed AB2 General Comments carries only deterministic DRAFT safety metadata. Sources, example sheet, print/comments/style/name parts remain preserved. Native Excel remains unverified; overall gate PARTIAL. See [current design](workbook_generation.md) and [validation](workbook_validation.md).


## Phase4 milestone acceptance — documentation only

Owner conditionally accepted the educational capstone milestone after Apple Numbers opening/visible field reviewPASS. Existing programmatic verification remainsPASS (673-test baseline); native Microsoft ExcelNOT TESTED and overall compatibilityPARTIAL. No further manual spreadsheet testing required for this milestone. Screenshots do not verify complete contents, structures, comments, print layout or Excel behavior. This accepted limitation must be disclosed in README/final report; it does not alter generation, readiness, verification or submission policies. See workbook_validation.md for the owner record.
