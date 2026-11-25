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
