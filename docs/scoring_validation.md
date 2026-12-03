# Phase 1C scoring validation

AI-Assisted LOINC Mapping System — November 27, 2026 (America/Denver).
Starting commit: `c67ee4e`; initial working tree clean. Owner reported Phase 1B
manual testing, commit and push. Baseline: Python 3.12.5 and 124 passing tests.

This is **development evidence**, not final independent evaluation or clinical
validation. All manually supplied semantic profiles are hypothetical synthetic
cases. They assert a meaning for testing; they do not establish clinical facts.
Official candidates are read from the existing validated local release 2.83.

## Official-record smoke cases

Command: `LOINC_VERSION=2.83 .venv/bin/python scripts/scoring_smoke.py`

The script first verifies the previously documented development target identifiers
and all six axes against the DB. It uses unchanged retrieval, then compares/scores
its pool, retaining the target's details even if withheld. The raw evidence is in
[scoring_smoke_results.json](scoring_smoke_results.json): profiles, official values,
evidence/rule provenance, original retrieval ranks, shortlist/ranked examples,
rejections, configuration, rule version, release, UTC time and DB hashes.
All displayed candidate records include official names, axes, status, ORDER_OBS,
release and applicable notices. No official term was invented or altered.

The baseline glucose profile asserts Glucose / MCnc / Pt / Ser/Plas / Qn, leaves
the local method name unknown, and explicitly asserts with support that a method
name is not clinically distinguishing for that **synthetic** case.

| Case | Target points | Compared axes | Shortlist size | Target hard-conflict rules | Non-MATCH comparisons |
| --- | --- | --- | ---: | --- | --- |
| complete_core_method_optional | 92/100 | 5/6 | 1 | None | method=UNKNOWN |
| serum_compatible | 87/100 | 5/6 | 1 | None | system=COMPATIBLE, method=UNKNOWN |
| property_conflict | 72/100 | 5/6 | 0 | PROP.MCNC_SCNC | property=CONFLICT, method=UNKNOWN |
| specimen_conflict | 72/100 | 5/6 | 0 | SYS.DISJOINT | system=CONFLICT, method=UNKNOWN |
| missing_property | 72/100 | 4/6 | 0 | None | property=UNKNOWN, method=UNKNOWN |
| inferred_property | 72/100 | 4/6 | 0 | None | property=UNKNOWN, method=UNKNOWN |
| distinguishing_method | 92/100 | 6/6 | 0 | METHOD.REQUIRES_SPECIFIC | method=CONFLICT |
| unrecognized_method | 92/100 | 5/6 | 0 | None | method=UNKNOWN |
| panel_membership_limit | — | — | 0 | None | No target selected |
| order_track | 92/100 | 5/6 | 1 | None | method=UNKNOWN |
| empty_pool | — | — | 0 | None | No target selected |

Only one eligible candidate existed in baseline/serum/order cases; shortlists were
not padded to three. Other-status candidates remain separately accessible. The
hypothetical distinguishing-method case scores 92/100 and compares all six axes,
yet is excluded by the hard gate. Missing/inferred Property cases also score 72,
but their UNKNOWN states carry no confirmed hard conflict. These distinctions
show why neither points nor coverage are confidence or automatic approval.

The panel case retrieved 25 records but all were withheld for expert review;
the empty-pool case produced no terminology-absence claim. An unrecognized named
method is UNKNOWN and withheld, even if a no-distinction assertion was supplied;
it cannot use the exemption reserved for an absent optional method name.

## Ranking examples

The baseline target is first in the eligible review shortlist; original retrieval
rank and null lexical-score availability are preserved. A synthetic unit case
places a high-lexical-score conflict before two eligible candidates in retrieval;
semantic ranking changes that order while the conflict remains rejected. Equal
point/coverage candidates retain original retrieval rank, then code for ties.
A seven-eligible-candidate unit case returns five shortlisted records without
mislabeling the remaining two as rejected.

## Automated tests and regressions

Final automated counts and integrity evidence are recorded below after final checks.
Tests cover exact values, supported spelling aliases, unknown synonyms, modifiers,
ratios, mass/substance concentration, point/interval time, specimen directionality,
unspecified blood, XXX, scales, methodless/unknown/significant methods, inferred
values, missing cores, stable ordering, inactive/panel handling, separate tracks,
empty pools, configuration validation, and manual UI scoring/conflict handling.

The 19 existing Phase 1B official-data smoke searches were rerun. Strategies,
normalized queries, active/other counts, limit flags, expected-target membership
and ranks, and sampled top ordering matched the committed development report.
Neither `src/search.py` nor `src/normalization.py` was changed. Scoring cannot
recover the documented broad-query or synonym misses.

## Limitations and unresolved decisions

- Catalogs are deliberately small. Unrecognized synonyms, different modifiers and
  most property/method relationships remain UNKNOWN, not false equivalence/conflict.
- There is no authoritative full LOINC Part relationship graph or panel membership
  file imported. Complex panel evidence requires expert review.
- Explicit entries and applicability evidence are reviewer assertions. No clinical
  expert adjudication of the rule catalog or empirical calibration of weights has
  occurred. The PCR/Culture pair and specimen tables are conditional project policies.
- Numeric points can rank candidates but do not validate terminology assignment.
  Human review is mandatory for every shortlist entry; no recommendation is emitted.
- Inferred values may earn points when equal, but cannot satisfy explicit core
  eligibility or independently establish hard conflicts.
- The UI uses submit-based forms: displayed scores reflect the last submitted
  profile, with that profile shown. Re-submit after edits. Pool/config changes
  invalidate stored scoring displays; separate track keys prevent merging.
- Method applicability is a separate explicit assertion. A missing local method
  name may remain UNKNOWN and contribute no points while being nonessential under
  an explicit supported non-distinguishing assertion. Unknown named methods are
  not automatically treated as absent.
- Existing source/archive authenticity limitations remain: matching local hashes
  and reviewed release counts are not publisher authentication. No archive download
  or new package install was performed.
- Phase 2A should add the extraction/provider contracts, mock workflow and versioned
  structured-extraction prompt first. Live model choice, credentials and spending
  still require a separate explicit decision; no live call is needed for those tests.

## Final verification results

- `.venv/bin/python -m pytest -q`: **179 passed in 1.65s**, including all 124 prior
  tests plus semantic, configuration, eligibility and manual-profile UI cases.
- `LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes`:
  **19 PASS**, exit 0, including the new scoring-policy validation.
- Eleven synthetic-profile/official-record smoke cases completed. Their JSON
  evidence is version controlled separately from independent evaluation.
- Original SHA-256 unchanged for all five official files **and the SQLite DB**.
  SQLite integrity_check returned ok; foreign_key_check returned no rows.
  Counts remain 112,405 LOINC / 4,667 MapTo / 150 organizations.
- All 19 prior retrieval smoke cases retain identical strategies/counts/limits,
  target membership/ranks and sampled ordering. No retrieval engine change.
- Thirteen protected Git paths confirmed ignored (official files, DB and sidecars,
  environment, venv and generated output); nothing staged.
- Python compilation, dependency compatibility (`pip check`) and `git diff --check`
  passed. No new dependencies installed, source copies/modifications, database
  rebuilds, live API calls, workbook generation, commits or pushes.
- During implementation, Streamlit UI was exercised through AppTest; the agent did
  not perform a manual browser session. The owner subsequently completed browser
  verification, recorded below.

## Owner-reported manual browser verification — November 27, 2026

The owner completed the following three manual browser tests and supplied these
observations. They are recorded as reported, not rerun by the agent in this
documentation-only update. These are synthetic development smoke tests and
usability findings, **not independent clinical validation or final evaluation**.
They supplement the earlier automated/smoke evidence without replacing it.

Reference metadata below comes from the previously verified development records
in [retrieval_validation.md](retrieval_validation.md) and the existing smoke JSON;
no new source/database verification was performed for this documentation update.
Axes are Component / Property / Time / System / Scale / Method.

| Code | Official LONG_COMMON_NAME | Six official axes | STATUS | ORDER_OBS | Release |
| --- | --- | --- | --- | --- | --- |
| 2345-7 | Glucose [Mass/volume] in Serum or Plasma | Glucose / MCnc / Pt / Ser/Plas / Qn / (blank) | ACTIVE | Both | 2.83 |
| 14749-6 | Glucose [Moles/volume] in Serum or Plasma | Glucose / SCnc / Pt / Ser/Plas / Qn / (blank) | ACTIVE | Both | 2.83 |

Neither reference record has a populated external copyright notice in the prior
verified evidence. The table supplies reference context, not a new mapping decision.

### Manual Test 1 — Positive Control

Synthetic result profile: Component Glucose; Property MCnc; Time Pt;
System Ser/Plas; Scale Qn; Method unspecified. Method applicability was explicitly
defined as not clinically distinguishing for this synthetic case.

Owner-observed results:

- 2345-7 scored **92/100**, with compared-axis coverage **5/6**.
- It ranked **first in the human-review shortlist**, while its original lexical
  retrieval rank was **2**. These are separate rankings.
- No automatic LOINC assignment occurred; other candidates were withheld.
- The shortlist contained **one candidate** and was not artificially padded.

### Manual Test 2 — Confirmed Property Conflict

Property was **SCnc**, with supporting evidence explicitly specifying substance
concentration in **mmol/L**.

| Candidate | Points | Coverage | Property state | Owner-observed disposition |
| --- | --- | --- | --- | --- |
| 14749-6 | 92/100 | 5/6 | MATCH | Withheld because method applicability was unresolved |
| 2345-7 | 72/100 | 5/6 | CONFLICT | Hard conflict `PROP.MCNC_SCNC` correctly detected |

The matching Property and high score did not bypass the unresolved Method
applicability requirement. This records the observed evidence state in Test 2;
it does not assume that Test 1's applicability assertion remained resolved.

### Manual Test 3 — Missing Property

Property **and its supporting evidence** were removed.

| Candidate | Points | Coverage | Property | Method | Property hard conflict | Disposition |
| --- | --- | --- | --- | --- | --- | --- |
| 14749-6 | 72/100 | 4/6 | UNKNOWN | UNKNOWN | None | Withheld pending clarification |
| 2345-7 | 72/100 | 4/6 | UNKNOWN | UNKNOWN | None | Withheld pending clarification |

Missing Property stayed distinguishable from a confirmed Property conflict. No
conclusion about the absence of an appropriate LOINC follows from missing evidence.

### Manual usability findings and deferred follow-up

All items below are **open backlog**, not fixes implemented by this update.

1. **Evidence consistency — Phase 2A safety priority.** An explicitly entered SCnc
   value was accepted even when its supporting text stated mass concentration in
   mg/dL. Add validation between semantic assertions and supporting evidence.
   Contradictions must trigger clarification rather than silently becoming confirmed
   fact. Retain the safeguard that units alone do not uniquely determine Property.
2. **Visible profile — Phase 2A usability priority.** The owner observed all six
   semantic-axis input sections collapsed, making entry locations difficult to
   discover. Prioritize an immediately visible, AI-populated, editable six-axis
   summary, with detailed provenance/evidence in expandable sections. This is the
   reported browser observation; this update does not reinterpret or change it.
3. **Candidate classification.** Distinguish strong review candidates, potential
   candidates requiring clarification, and candidates excluded by confirmed hard
   conflicts. Labels must remain human-review classifications, not automatic approval.
4. **Decision messaging.** Keep insufficient information separate from no defensible
   match found within the current pool/evidence. Missing information alone must
   not trigger a new-term submission workflow.
5. **Evaluation coverage.** Consider weighted evidence coverage in addition to the
   existing axis-count coverage. Define its denominator and treatment of UNKNOWN,
   CONFLICT and inferred evidence before adoption; do not present it as confidence.
6. **Warnings.** Reduce repetitive warnings in later UI refinement while retaining
   important safety information and the qualified-human-review requirement.

Manual browser verification is complete **with these open findings**. No clinical
validation, final evaluation result, release approval, or authorization to implement
Phase 2A is implied. Only this document and the implementation plan were edited;
application logic, rules, retrieval, dependencies, official files and database were
not changed. Automated tests were not rerun for this documentation-only update.

## Phase 2A-1 follow-up status

The later offline extraction increment adds a bounded evidence-consistency guard
for the reported SCnc/mass-concentration inconsistency and shares the relevant
checks with manual fallback. A visible mock-populated editable six-axis summary
and independent evidence review are implemented; manual values also appear outside
expanders. New tests address these cases, but this does not revise the original
owner observations or claim comprehensive consistency/clinical validation.

Broader classification, complete no-match/submission policy, weighted coverage and
warning refinement remain future work. A minimal display guard distinguishes
insufficient/unresolved evidence for safe integration; no submission workflow is
added. See [extraction_design.md](extraction_design.md) and
[extraction_validation.md](extraction_validation.md) for measured results and limits.
New increment browser review remains pending; the Phase 1C manual record above
remains historical development evidence, not final evaluation.
