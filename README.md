# LOINC Mapping & Submission Copilot

An Evidence-Grounded AI System for LOINC Candidate Discovery, Semantic Review,
and New-Term Request Preparation

DADS 5250 Generative AI in Practice capstone. Deadline: December 18, 2026.

## Current scope: Phase 0 foundation

The app displays environment diagnostics, the configured release, required file
status, and CSV header validation. It does not import terminology rows, search
candidates, score mappings, call an LLM, or generate workbooks yet.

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
LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py
.venv/bin/python -m pytest -q
LOINC_VERSION=2.83 .venv/bin/python -m streamlit run app.py --browser.gatherUsageStats false --server.address 127.0.0.1
```

Open `http://localhost:8501`. Stop the server with Control-C. If `.env` is configured,
the `LOINC_VERSION=2.83` prefix is unnecessary. No API key is needed.
The verifier exits with status 1 when required configuration/files are missing
or headers are invalid. It reads headers without importing rows or changing files.
A passing check confirms basic setup, not semantic accuracy or full release integrity.

## Release provenance

The project owner confirmed that the downloaded package is `Loinc_2.83.zip`,
release 2.83, dated **August 19, 2026**, from
[LOINC downloads](https://loinc.org/downloads), with
[release notes](https://loinc.org/kb/loinc-release-notes).
User-confirmed reference counts: **112,405 total concepts** and **69,651 laboratory concepts**.
These details are recorded as owner-confirmed provenance; the downloaded CSV has
not yet been imported or reconciled against those counts.

Phase 1 must compare actual row counts, define the laboratory subset from reliable
release documentation, and investigate discrepancies rather than silently
accepting them. `VersionLastChanged` and the license filename do not establish a
release. Future import manifests and evaluation results must carry the configured
release version. Import logic will be data-driven so later releases do not require
core-code edits. The owner reports monthly releases beginning in 2027; automatic
release updates remain out of scope. Do not infer the downloaded release solely
from whatever release is current online.

## Architecture and progress

Configuration supplies paths and release metadata; read-only header validation
checks exact official column names; shared diagnostics serve both the command-line
verifier and Streamlit. Pydantic models act like forms with validation rules,
catching invalid values before later workflow steps. Order and result profiles
remain separate. `ORDER_OBS` is supporting metadata only.

See [the implementation plan](docs/implementation_plan.md) and
[architecture decisions](docs/architecture.md). Tests use clearly labeled synthetic
inputs and header-only CSV fixtures, not invented official rows or expected codes.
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
