# Phase 9A — Final repository readiness

December 10, 2026 (America/Denver). **Application features frozen; documentation and offline checks complete. Submission handoff is pending owner version-control review.**

## Final baseline and documentation

The owner accepted Phase 8C. Final entry: `app_capstone_information.py`, condition `capstone-information-design-v6`, using unchanged v5 clinical services. All **255 application pins** still match binding `d11f2778eca50610d065db53b32082b4859de267e16d1dedeb6f096384ec16c1`. No application, prompt, model, scoring, retrieval or approval-policy changes.

Updated `README.md` replaces the accumulated historical launch log with project purpose, architecture, three course techniques (Structured Outputs, RAG and prompt engineering), Python/.venv setup, official 2.83 data requirements, final launch/Demo steps, optional Live restrictions, evaluation distinctions, limitations, future work and LOINC attribution. Historical reports and results remain unchanged. `AGENTS.md` and `docs/implementation_plan.md` record owner acceptance and feature freeze.

The README explicitly distinguishes frozen final-v4 evaluation from post-evaluation v5 notice resolution, the actual Chloride development control and Phase 8C presentation tests. It discloses v4 approval blocking 20/25, suitable Top-1 4/13, excessive escalation, historical/oracle B/C differences and zero eligible final-cohort E contexts. No improved independent accuracy or clinical/productivity claim is made. Correction usability, conditional RAG, session-local history and native Excel NOT TESTED / compatibility PARTIAL remain explicit limitations.

## Actual verification

| Check | Actual result |
|---|---|
| Interpreter / dependency consistency | Python 3.12.5; all 53 installed lock entries match; `pip check`: no broken requirements |
| Direct dependencies | Streamlit1.67.0, Pydantic2.14.4, pandas2.3.3, openpyxl3.1.5, RapidFuzz3.14.6, pytest9.2.0, python-dotenv1.2.4, OpenAI2.54.0; approved ranges/metadata unchanged |
| README setup command | `scripts/verify_setup.py --verify-hashes`: exit0, **19 PASS / 0 FAIL**; no database rebuild or original-file change |
| README test command | `LOINC_VERSION=2.83 .venv/bin/python -m pytest -q tests/test_models.py tests/test_loader.py tests/test_information_design.py`: **44 PASS in 16.59 seconds** |
| No-key Demo reproduction | PASS in a temporary copy of public worktree files, without`.env` or runtime data; API key absent and DNS/socket access explicitly blocked. Reused existing locked environment and read-only official database through configured paths. Sample visibly populated AppTest fields; Analyze returned 2345-7 / 92 points / 5 of 6; final attestation unchecked / Record disabled; no usage ledger created |
| Preservation | **656 protected files byte-identical**, including source/services, prompts, evaluation/runtime artifacts, original official files, database and.env; all 255 final application pins valid |
| Resource safety | Ledger **83 attempts / 75success / 8failed / 0pending** unchanged; **$0.072 unknown holds** preserved; both Live gates false |

The isolated check verifies the final entry can run without credentials, not a fresh dependency installation or browser test. Actual Chrome Demo verification is preserved from accepted Phase 8C; it was not unnecessarily repeated. Build CLI `--help` was checked, but a new official-data import was not needed. No API calls, external requests, installations, active grants, spending, full-suite rerun, commits or pushes occurred.

## Submission-file audit

At entry, Git contained **422 tracked files**, four modified tracked documents and **90 nonignored untracked files**. All 512 public worktree candidates were scanned. No official CSV/license/template/ZIP, database/sidecar, credential/configuration, runtime capture/ledger, generated-output or virtual-environment artifact was found among these candidates. The final rescan covers **513 public candidates**, including this new report, with the same clean exclusion/credential/site checks. The tracked placeholders are `.env.example`, `data/loinc/README.md`, `templates/README.md` and `output/.gitkeep`; the real artifacts remain outside version control.

Credential checks compared against the actual locally configured key without printing it, and scanned common API-key/private-key patterns. No matches were found. Another read-only scan of **648 reachable local Git blobs** (10,873,018 bytes) found no such credential matches. This covers locally reachable refs, not remote-only or unreachable objects. No configured directory/employer-hostname or personal absolute-path indicators were found in the public worktree candidates. Source/test design and fixture labels were reviewed for synthetic/public use; automated pattern checks are not a formal proof that arbitrary text could never contain sensitive information.

**18/18 ignore probes passed**: .env and environment variants, Streamlit secrets, runtime permissions/site settings/usage ledger, official CSVs/license/template/archive, SQLite/database sidecars, output workbooks, internal-data folders and.venv. No ignore-rule changes were needed. No public candidate exceeded 5 MB and no unfinished-work marker was found. Sanitized aggregates, synthetic references and selected attributed official term definitions are intentionally public; raw runtime records are excluded.

## Remaining submission gates

1. **The current commit is still `bb2eea2`, the Phase6D commit.** The accepted final entry, newer services/tests and evaluation/Phase8 reports are among the 90 pre-existing untracked files. A clone or archive of current HEAD would omit them. Owner review and a separately approved inclusion/commit/push are required before academic handoff. No files were staged or history rewritten. Do not archive the entire working directory, which contains intentionally ignored local records.
2. A clean-machine dependency installation and other-platform check were not performed because this increment forbids installations. Reproduction checked the exact installed lock and no-key application path; official data must be acquired separately. The official source ZIP authenticity checksum is not established.
3. The project-code license is still unselected. LOINC attribution and third-party/license restrictions remain; no redistribution of official data/template is authorized by this repository. A license choice is an owner decision, not silently supplied here.
4. Live execution remains unavailable in the final presentation. Historical one-use authority is consumed and does not transfer to a fresh clone or new binding. Optional future Live work needs compatible separately approved permissions, actual consent, duplicate/budget guards and persistent accounting. No new Live readiness or clinical validation is implied.

## Owner handoff

Final launch:

```sh
LOINC_VERSION=2.83 .venv/bin/python -m streamlit run app_capstone_information.py --server.address 127.0.0.1 --server.port 8511 --browser.gatherUsageStats false
```

Use the README Demo sequence; no API key is needed after the official local database is built. This phase changed only `README.md`, `AGENTS.md`, `docs/implementation_plan.md` and this report. Stop for owner review before version-control/submission actions.
