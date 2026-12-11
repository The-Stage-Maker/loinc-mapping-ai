# AI-Assisted LOINC Mapping System

**Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation**

DADS 5250 — Generative AI in Practice capstone, due December 18, 2026.

Laboratory test names alone do not establish a correct LOINC mapping. This educational application compares laboratory evidence with official terminology across Component, Property, Time, System, Scale and Method. It supports **New Test Mapping** and **Existing Mapping Review**, including retaining an appropriate existing code. Order and Result are separate mapping tracks.

**This tool provides decision support only. Final LOINC assignment requires qualified human review.** It is not clinically validated or suitable for production use. Use purpose-built synthetic examples and approved public evidence only; never enter patient information, proprietary laboratory information or credentials.

## Final application

Features are frozen after owner acceptance of Phase 8C. Launch **`app_capstone_information.py`**, condition `capstone-information-design-v6`. It uses the source-grounded v5 evidence/decision services with the accepted compact presentation. The earlier `app.py`, `app_capstone_notice.py` and other entries are preserved historical versions, not the final launch target.

The two workspaces are **Test Information** and **Mapping Results**. One **Analyze & Find LOINC Codes** action prepares the comparison. Recommendations and characteristic comparisons appear first; original evidence, complete comments, alternatives and correction controls expand on demand. A recommendation is provisional until a reviewer deliberately records a decision.

## Architecture and course techniques

```text
Independent laboratory evidence
    → structured semantic extraction and evidence validation
    → automatic keyword preparation
    → read-only SQLite/FTS5 retrieval from official LOINC
    → deterministic six-axis comparison and suitability checks
    → scope-aware ordering of equally suitable candidates
    → conditional grounded AI candidate review
    → deliberate human decision
    → guarded new-term DRAFT preparation, when justified
```

Three course techniques are implemented:

| Technique | Implementation and boundary |
|---|---|
| Structured Outputs | Pydantic contracts constrain extraction; separate checks validate literal quotations, source lineage, contradictions and unknowns. Valid JSON does not establish clinical correctness. |
| Retrieval-augmented generation (RAG) | Candidate Review V2 receives a bounded official candidate/claim catalog and comparison evidence. Returned selections are checked locally. It cannot invent codes, change scores, clear conflicts or approve mappings. Review is conditional, not guaranteed for every case. |
| Prompt engineering | Separate versioned extraction and review prompts define task scope, evidence requirements, unknown states and code restrictions. Tests intercept provider responses; Demo plays a labeled fixture. |

Python controls retrieval, experimental scoring, evidence/notice disposition, state invalidation and workbook safeguards. AI interprets evidence and selects grounded explanatory findings. Humans make final decisions. `ORDER_OBS` breaks ties only after semantic suitability, points and coverage; it never independently excludes a term. Missing information and an unestablished relationship are distinct from a confirmed conflict.

The workbook writer applies protected OOXML cell edits; it does not use model-generated clinical facts or save the official template through openpyxl. MapTo relationships are investigation leads, never automatic replacements. See [architecture](docs/architecture.md), [scoring rules](docs/scoring_rules.md), [grounded claim catalog](docs/claim_catalog_v2.md) and [protected workbook generation](docs/workbook_generation.md).

## Setup

Tested environment: **Python 3.12.5, macOS arm64**, with a project-specific `.venv`. Do not modify Anaconda or install globally. Use this existing repository root, `loinc-mapping-ai`, without a nested project directory.

On a new machine, obtain Python 3.12.5, then run:

```sh
python3.12 --version
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python -m pip check
```

Confirm the first command reports 3.12.5. The lock file pins 53 tested direct/transitive dependencies; `requirements.txt` defines direct ranges and `pyproject.toml` requires Python 3.12. The final workflow uses Streamlit, Pydantic, pandas, SQLite and the approved OpenAI SDK; workbook utilities include openpyxl. Other operating systems have not received a fresh-install compatibility test. In VS Code, select `.venv/bin/python` as the interpreter.

### Obtain official data separately

Official datasets, the submission template and derived databases are **not distributed in this repository**. Obtain the **LOINC 2.83** package from [official LOINC downloads](https://loinc.org/downloads), accept the applicable license, and retain its notices. The pinned project release is dated **August 19, 2026**; see the recorded [release reference](docs/release_reference.json) and [ingestion validation](docs/ingestion_validation.md).

Place the original files in the sibling directory:

```text
parent-directory/
├── loinc-mapping-ai/             # this repository
└── loinc-source-files/
    ├── Loinc.csv
    ├── MapTo.csv
    ├── SourceOrganization.csv
    ├── LoincLicense_5.8.txt
    └── LoincLabSubmissionTemplate.xlsx
```

Do not edit the originals or copy them into the submission repository. `5.8` in the license filename is not the terminology release version. The recorded reference has 112,405 concepts, including 69,651 laboratory concepts (`CLASSTYPE=1`). The importer checks reviewed counts; local file hashes identify inputs but do not prove publisher authenticity. The original package ZIP checksum was not independently verified.

Optionally create local configuration **only if `.env` does not already exist**:

```sh
cp -n .env.example .env
```

Keep `OPENAI_API_KEY` blank and both `OPENAI_LIVE_ENABLED` and `OPENAI_LIVE_APPROVED` false. No API key is needed for Demo. The example supplies the sibling paths and `LOINC_VERSION=2.83`. Existing `.env` files and keys must not be overwritten.

Paths are configurable through `LOINC_SOURCE_DIR`, `LOINC_LICENSE_PATH`, `LOINC_TEMPLATE_PATH`, `LOINC_DB_PATH` and `OUTPUT_DIR`. Relative paths resolve from the repository root; process environment settings override `.env`. The following commands explicitly supply the release, so they also work without creating `.env` when the default sibling layout is used:

```sh
LOINC_VERSION=2.83 .venv/bin/python scripts/build_loinc_db.py
LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes
LOINC_VERSION=2.83 .venv/bin/python -m streamlit run app_capstone_information.py --server.address 127.0.0.1 --server.port 8511 --browser.gatherUsageStats false
```

Open **http://127.0.0.1:8511**. Stop the server with Control-C. The build streams the three CSVs into `data/loinc/loinc.sqlite3`, validates them and atomically publishes the completed database; a failed rebuild preserves the previous valid database. The application reads it without changing terminology. The setup verifier also checks the license/template and, with `--verify-hashes`, rechecks CSV hashes. A different template may fail the protected-generation hash gate; use the template documented in [workbook validation](docs/workbook_validation.md).

## Reproducible Demo — no key or API calls

1. In **Test Information**, expand **Try a Sample Test (Demo)**.
2. Click **Load synthetic glucose example**. The test name and laboratory information visibly populate. Keep Demo mode; do not edit the fixture if you want fixture playback.
3. Click **Analyze & Find LOINC Codes**.
4. Inspect **2345-7 — Glucose [Mass/volume] in Serum or Plasma**, ACTIVE in local LOINC 2.83, with **92/100 experimental points and 5/6 characteristics compared**. Method identity remains unknown; the synthetic source explicitly says Method is not clinically distinguishing. These points are not a confidence percentage.
5. Expand **Evidence and review notes** to review quotations and complete comments; optionally inspect **Other candidates**.
6. To demonstrate a synthetic final decision, personally review the evidence, choose an outcome, check the final attestation and click **Record my decision**. Nothing is assigned automatically. This records a session-local educational decision, not clinical approval.

Demo extraction and review are **deterministic fixture playback, not Live AI or measured model performance**. Arbitrary laboratory evidence is not silently substituted with the sample. With only a test name, the same Analyze action performs restricted local discovery; it cannot establish suitability or enable acceptance. Both-scope name-only search currently covers Result terms only and labels that limitation.

For **Existing Mapping Review**, load the sample, select that objective and enter `2345-7` as the current code before analysis. Retaining it is a valid deliberate outcome. Published/manually supplied codes are review subjects and remain outside independent semantic extraction. Both requires separate current Order and Result codes. Changes invalidate affected results, decisions and downloads.

Draft generation is an exceptional path with substantive evidence, closest-candidate/MapTo investigation, human-review and template gates. A missing field or empty search alone does not justify a new term. The ordinary positive-control Demo is not a shortcut to generating a submission workbook.

## Optional Live integration and authorization

The repository contains OpenAI extraction and grounded review integrations, with historical Live development evidence. **The final Phase 8C presentation currently disables Live execution and has no new execution authority.** Adding a key or changing configuration booleans does not make this entry an authorized general-purpose Live application.

A future request needs separate owner approval, a compatible exact application/task/input binding, an expiring one-use permission, deliberate evidence-transfer consent, canonical duplicate checks and the existing persistent attempt/cost ledger. Extraction and conditional Candidate Review require separate scopes. Do not reuse consumed grants, reset counters, remove unknown-usage holds or delete/relocate the owner's ledger to regain allowance.

Historical quality-first integrations use pinned `gpt-5.4-mini-2026-03-17`, low reasoning, extraction bounds 16,000 input / 8,000 output and maximum estimated reservation $0.048; review bounds 45,000 / 8,000 and $0.06975. These are historical task-scoped limits, **not** an allowance conferred by `.env.example` or this README. There are no automatic retries, model switching or tools/background actions; Responses calls specify `store=False`. Estimated dollar costs are not billing guarantees. A network-restricted sandbox cannot be assumed to reach the API; any future remote execution requires its separately approved environment.

The single-directory HTTPS importer also remains disabled pending separate policy/feasibility authorization. Manual information remains usable; there is no crawling, automated directory search, arbitrary-URL import or PDF ingestion. Site-specific settings stay in ignored local configuration.

## Evaluation: frozen v4 versus final product

The frozen evaluated application is **`capstone-evidence-lanes-v4` / `app_capstone_notice.py`**. Its protocol, references, hashes, execution bindings and results remain unchanged. The completed matched comparison covers **25 tracks from 22 synthetic scenarios**, with **13 reference-bearing tracks**. Failed requests remain in scheduled denominators. Cases are not wholly blinded/unexposed; this is not independent clinical validation.

| Frozen discovery metric | A: guarded LLM-only | B: historical lexical | C: historical oracle-profile comparison | D: final-v4 pipeline |
|---|---:|---:|---:|---:|
| Top-1 | 3/13 | 1/13 | 9/13 | 9/13 |
| Top-3 | 3/13 | 1/13 | 9/13 | 10/13 |
| Recall@50 | Not applicable | 9/13 | 9/13 | 11/13 |

D had **25/25 technically accepted outputs**, but only **4/13 suitable Top-1 results**; final approval was blocked on **20/25 tracks**. Broader escalation was flagged unnecessarily on **9/10 tracks not requiring it**. Three potential unnecessary approval blocks were indicators, not adjudicated false blocks. Finding a code, establishing suitability and completing a final human decision are different outcomes.

B/C are matched historical observations, not fresh final-policy reruns; C has privileged reference-derived profiles. D uses multiple evidence-derived searches with a union bound of 100, unlike B/C's single pool of 50. These differences prevent attributing gains solely to scope ranking or RAG. A emitted two raw invalid identifier occurrences among 11 proposals; guarding retained zero invalid among nine identifiers. D generated no free-form code proposals and displayed zero invalid among 95 discovery occurrences; this is not a universal hallucination-free claim.

**E had zero eligible contexts at the fixed opportunities**, so no final-cohort Live RAG requests ran. RAG grounding and incremental practical value were therefore not measured in that cohort. Earlier Live review development checks are exposed evidence, not replacement evaluation cases.

After evaluation, **v5** added source-grounded notice resolution; attempt83 verified one fresh synthetic Chloride workflow live. **Phase 8C** reorganized information using unchanged v5 clinical services. Archived-response regressions, synthetic AppTests and that Live development control **do not update v4 accuracy metrics or establish independent accuracy/productivity gains**. The saved Chloride UI-observation reconstruction is not a raw-response replay.

See [frozen protocol](docs/phase7c1_final_evaluation_protocol.md), [consolidated A/B/C/D report](docs/phase7c3r2_ad_evaluation_results.md), [machine-readable aggregates](docs/phase7c3r2_ad_evaluation_results.json), [v5 correction](docs/phase8a_workflow_usability.md), [actual Chloride control](docs/phase8b2_live_workflow_verification.md) and [accepted information design](docs/phase8c_information_design.md).

## Verification and reproducibility limits

Useful offline checks, from the repository root:

```sh
.venv/bin/python -m pip check
LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes
LOINC_VERSION=2.83 .venv/bin/python -m pytest -q tests/test_models.py tests/test_loader.py tests/test_information_design.py
```

Model/CSV fixtures are synthetic; final presentation checks require the built official database. No API key is required. Historical evidence-replay tests may require ignored local captures/ledgers intentionally absent from a public clone; the entire historical suite is not promised to reproduce without those private local artifacts. Do not execute historical Live/evaluation commands as setup steps.

Phase 8C recorded 56 passing targeted/affected checks and actual local Chrome Demo verification. Phase 9A additionally checked a public-file preview without `.env` or an API key, with network operations blocked, using the existing locked environment and read-only official database. This is **not** a fresh dependency installation or an independent clinical evaluation. See [submission readiness](docs/phase9a_repository_readiness.md).

## Known limitations and future work

- Frozen v4 over-escalated and lacked a connected notice-resolution path. v5 provides a source-grounded path, but has not had an independent matched performance evaluation. Unclassified/material concerns, contradictions, unknown essentials and integrity failures remain substantive blockers.
- Local correction still requires a characteristic, source field, literal quotation and reason; it can be awkward for complex cases. Unapplied edits withdraw downstream decisions/downloads. Future work should improve correction usability without treating uncertain interpretation as evidence.
- Semantic rules are bounded project policies, not an exhaustive clinical ontology. A compatible relationship is not identity; unknown relationships do not establish conflict. Bounded lexical retrieval can miss valid codes. Ranking alone cannot improve retrieval coverage.
- Conditional RAG may have no eligible context and cannot replace missing facts or human review. Development review showed modest highlighting, not established improvement in clinical outcomes.
- Comprehensive multi-component panels, automated release updates, PDF ingestion, generalized web acquisition, production deployment, authentication and EHR integration are outside the capstone.
- Decision history is session-local and non-durable. It is not a clinical audit system. Source edits invalidate decisions/download presentation; previously downloaded files cannot be revoked.
- Protected workbook programmatic checks passed and the owner opened/reviewed a synthetic draft in Apple Numbers. **Native Microsoft Excel compatibility: NOT TESTED; overall compatibility: PARTIAL.** Phase 4 was conditionally accepted for the educational scope. No additional spreadsheet testing is required for that milestone; disclose the limitation in the final technical report. Preserve historical openpyxl failure evidence and OOXML verification. No automatic submission or invented submitter information.
- No independent clinical validation, external expert cohort or measured real-world productivity study. A separate code-license choice remains open; no general redistribution right is implied for official materials.

## Repository contents and submission boundary

| Location | Contents |
|---|---|
| `app_capstone_information.py`, `src/workflow_information/` | Final presentation; earlier application versions remain historical |
| `src/`, `config/`, `prompts/` | Versioned services, experimental policies and prompts |
| `tests/`, `demo_data/` | Synthetic fixtures and automated checks |
| `evaluation/`, `docs/` | Frozen protocols/references, sanitized aggregates, historical bindings and reports |
| `.env.example`, dependency files | Non-secret configuration example and reproducible package versions |

Excluded from Git: `.env`/secrets, `.venv`, official CSVs/license/template/ZIP, local databases and sidecars, employer/site configuration, `runtime/` captures and usage ledgers, and generated outputs. Never submit a ZIP of the entire laptop working directory. Academic submission should include reviewed version-controlled files after the owner completes the separately approved commit/push; official data must be downloaded separately. No proprietary information or patient data is part of the intended submission.

## LOINC attribution

This material contains content from LOINC (http://loinc.org).
LOINC is copyright © Regenstrief Institute, Inc. and the Logical
Observation Identifiers Names and Codes (LOINC) Committee and is
available at no cost under the license at http://loinc.org/license.
LOINC® is a registered United States trademark of Regenstrief
Institute, Inc.

This application is not endorsed by Regenstrief Institute or the LOINC Committee. Retain applicable `EXTERNAL_COPYRIGHT_NOTICE` values. See [LICENSE_NOTICES.md](LICENSE_NOTICES.md). Original source files and the official template are not redistributed here.
