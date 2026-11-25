# Phase 1A measured validation

Executed November 24, 2026 (America/Denver), using the existing Python 3.12.5
`.venv`. Starting repository commit: `2bea440`; working tree was clean.
The owner reported that Phase 0 had been manually browser-tested, committed and pushed.
No new dependencies, commits, pushes, source copies, or source modifications were made.

## Final actual-file build

Command: `LOINC_VERSION=2.83 .venv/bin/python scripts/build_loinc_db.py`

- Destination: `data/loinc/loinc.sqlite3` (ignored by Git).
- Size: **135,249,920 bytes** (128.98 MiB).
- Total CLI build runtime: **2.2618 seconds**.
- Manifest runtime before commit/publication: **2.2334 seconds**.
- UTC manifest timestamp: `2026-11-25T03:40:55.142272+00:00`.
- Configured release: **2.83**; schema version: **1**.
- Import state: COMPLETE; FTS5 available and its integrity check passed.
- The real-data build was repeated successfully. Synthetic failure tests separately
  establish preservation of the prior DB after failed rebuilds.

| Original CSV | Imported rows | Preserved columns |
| --- | ---: | ---: |
| Loinc.csv | 112,405 | 40 |
| MapTo.csv | 4,667 | 3 |
| SourceOrganization.csv | 150 | 6 |

SQLite integrity_check and foreign_key_check passed. No malformed rows, missing
required values, duplicate primary keys or duplicate MapTo source/target pairs
were accepted. Source CSV and SQLite counts reconciled.

## Release verification

The official [download page](https://loinc.org/downloads) and
[release notes](https://loinc.org/kb/loinc-release-notes) were independently read on
November 24, 2026. They identify release 2.83, August 19, 2026, Loinc_2.83.zip.
The imported total is consistent with the reviewed documentation. Laboratory
means CLASSTYPE=1, including all statuses. The reviewed reference data is stored
in `docs/release_reference.json`; it is not inferred from an individual term.

| CLASSTYPE | Imported / documented count |
| --- | ---: |
| 1 — Laboratory | 69,651 |
| 2 — Clinical | 28,786 |
| 3 — Attachments | 1,161 |
| 4 — Survey | 12,807 |

| Status | Imported / documented count |
| --- | ---: |
| ACTIVE | 99,737 |
| DEPRECATED | 5,008 |
| DISCOURAGED | 2,224 |
| TRIAL | 5,436 |

No count discrepancy was observed. No independent published accessory-file counts
were located; MapTo and organization counts are CSV/database reconciliations only.
The original ZIP is not present, so the published archive checksum was not checked.
A documented-count match and local hashes do not prove publisher authenticity.
Known upstream release issues are not silently patched into the extracted data;
see the official notes before extending scope beyond the supplied files.

## MapTo validation

- Orphan source/target references and self-links: **0**.
- Sources with more than one target: **322**.
- Source-status row counts: DEPRECATED 3,773; DISCOURAGED 894.
- Target-status row counts: ACTIVE 4,587; DISCOURAGED 76; TRIAL 4.
- All targets and original comments retained. Status distributions count relationships,
  not distinct codes; no automatic replacement is performed.

## Exact values and original integrity

A separate read-only streaming comparison checked every field in every row of all
three CSVs against SQLite in import order, and checked exact header equality.
**All values matched**, including **50,886 blank Method values** and **7,355 populated
EXTERNAL_COPYRIGHT_NOTICE values**. Unicode, whitespace and multiline content are
preserved. Source organization fields remain separate without an invented join.

SHA-256 before/after checks matched for **all five original files**, including the
license and workbook. The importer manifest records the three CSV hashes:

| File | SHA-256 |
| --- | --- |
| Loinc.csv | `5de1463f0fe65d6c97867153b43151a07ce3f8c8a86de681f98e110008032aba` |
| MapTo.csv | `775bab444c9c617edc7e6cf4e5f775a500f0391956552f40b2635ef7209ceeb0` |
| SourceOrganization.csv | `da06b0eabfcfea1600d850efa6941852bcc89cc375d0841585270cc51d6cdab3` |

The license and workbook were not imported; their unchanged-hash check was part
of this session's independent source-protection verification.

## Automated checks

- `.venv/bin/python -m pytest -q`: **69 passed in 1.90s**.
- `LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes`:
  **18 checks passed**, exit 0; database COMPLETE and current source hashes match.
- `.venv/bin/python -m pip check`: no broken requirements.
- Importer tests use explicitly synthetic rows/identifiers and exercise value
  preservation, relationships, extra future columns, required values, duplicates,
  malformed CSV, failed first builds, failed rebuilds, count discrepancy, source
  mutation, FTS failure/unavailability, publish failure, locks, sidecars, stale/
  corrupt/incomplete databases, CLI execution from another directory, and UI metadata.
- The Streamlit app was checked through AppTest. No live browser check was performed
  during this increment; the owner's browser confirmation was for Phase 0.

## Git exclusion checks

`git check-ignore` confirmed **19 protected paths ignored**: generated database,
WAL/SHM/journal files, build lock and temp DB paths (including outside data/loinc),
all three official CSV names, original license/template names, .env variants,
.venv, internal-data path, and output. **Five intended paths remain trackable**:
.env.example, release reference JSON, schema snapshot, importer, and build script.
Existing ignore rules already cover these artifacts; no .gitignore change was needed.
No original sources or generated database are tracked or staged.

## Limits and handoff

Syntax checks do not implement the LOINC check-digit algorithm. Normal UI source
checks are size/mtime, while the explicit CLI hash option is stronger. Current
manifest checks do not authenticate a publisher or guarantee arbitrary manual DB
changes are semantically valid. Generated databases should remain read-only to
consumers and be replaced only through the build script.

No candidate retrieval, semantic scoring, live AI, or workbook generation is included.
Proceed to Phase 1B only after owner review.
