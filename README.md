# LOINC Mapping & Submission Copilot

An Evidence-Grounded AI System for LOINC Candidate Discovery, Semantic Review,
and New-Term Request Preparation

DADS 5250 Generative AI in Practice capstone. Deadline: December 18, 2026.

## Current scope: Phase 1A local ingestion

The app displays environment/source checks and the local database's import status,
release comparison, row counts, hashes, schema version and validation results.
The importer reads the original CSVs in place, preserving all columns and values,
then builds SQLite tables and a full-text index for future use. Candidate retrieval,
scoring, AI integration, and workbook generation are not implemented.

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
installation outside `.venv` is required. The OpenAI SDK is installed for future
work but is not invoked and requires no key in this phase.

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
repository root, so they do not depend on the launching directory. API settings
remain blank. Do not put keys in documentation, source code, or screenshots.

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
