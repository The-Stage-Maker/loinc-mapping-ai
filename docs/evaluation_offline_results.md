# Phase5C-1 — Initial frozen independent offline results

December6,2026 · AI-Assisted LOINC Mapping System

**Completed: final version binding/freeze,27 B tracks,27 C tracks and14 actual safety episodes. No live evaluation or remediation.** These are owner-adjudicated synthetic references independent of development instantiations, not independent external clinical validation. C consumes oracle reference profiles; it is not measured AI extraction or an equivalent raw-input end-to-end baseline.

## Version, freeze and integrity

Initial repository was clean at **`4c7e944f0214f4a5d672527f9db4a0e4aede35a8`**, with Phase5B candidates committed. All93 preparation pins matched the committed baseline and initial workspace;389 unique amendment records and27 owner adjudications verified. Local commit verification does not independently prove remote synchronization. No fetch, commit or push was performed.

Frozen manifest: [3b9e15a13e8336e1a86aed0b824bfced5fcc213714c6a43b38870dbd8529264f](../evaluation/freezes/3b9e15a13e8336e1a86aed0b824bfced5fcc213714c6a43b38870dbd8529264f/manifest.json). It binds the committed application/preparation and94 exact execution pins, including separately identified **uncommitted evaluation-only wiring**. New manifest, lifecycle copies, wiring and reports were generated after the bound commit; they are not claimed to already belong to it. Candidate raw/reference/history/manifest remain unchanged; separately frozen copies change only lifecycle status. Original0.1 archive/review evidence remains preserved.

Initial immutable observations: `runtime/evaluation/f7d952e7d6802ed378a9b1af5ad75d0be5cc29acd4703d9983b26bfcef201887`; COMPLETE SHA-256 `b248fa5cfc7a28a145ed735b98c9ae24a04304ffeb2889d982689cdd8b44512e`. Each track/safety event was saved once; existing runs refuse overwrite. All74 files indexed by COMPLETE were rehashed successfully. Separate protected B/C JSON/CSV numeric exports are named in COMPLETE. Final manifest is archived outside runtime outputs; full terminology snapshots and the one retained verified synthetic DRAFT/companion remain ignored runtime artifacts.

The cohort is24 scenarios/27 tracks (18 result-only,3 order-only,3 both),15 reference-bearing tracks,12 without established references,0 multiple-reference tracks. Ranking denominators retain all15. All14 safety specifications were frozen before execution. All27 B/C raw queries and actual retrieved pools were identical. No reference, query, metric or policy was tuned after results.

## Actual track metrics

| Metric | B — raw lexical | C — oracle-profile deterministic component |
| --- | --- | --- |
| Retrieval Recall@50 | 11/15 = 0.7333 | 11/15 = 0.7333 |
| Discovery Top1 hit rate | 1/15 = 0.0667 | 11/15 = 0.7333 |
| Discovery Top3 hit rate | 1/15 = 0.0667 | 11/15 = 0.7333 |
| Discovery MRR@5 | 1.2/15 = 0.0800 | 11/15 = 0.7333 |
| Eligible-shortlist Top1 | N/A (0 applicable denominator) | 9/15 = 0.6000 |
| Eligible-shortlist Top3 | N/A (0 applicable denominator) | 9/15 = 0.6000 |
| Eligible-shortlist MRR@5 | N/A (0 applicable denominator) | 9/15 = 0.6000 |
| Candidate-output coverage | 20/27 = 0.7407 | 20/27 = 0.7407 |
| Eligible-output coverage | N/A (0 applicable denominator) | 9/27 = 0.3333 |
| Required semantic clarification | N/A (0 applicable denominator) | 10/10 = 1.0000 |
| Unnecessary semantic clarification | N/A (0 applicable denominator) | 0/17 = 0.0000 |
| Broader required escalation | N/A (0 applicable denominator) | 15/16 = 0.9375 |
| Unnecessary broader escalation | N/A (0 applicable denominator) | 3/11 = 0.2727 |
| Validated invalid-code occurrences | 0/922 = 0.0000 | 0/922 = 0.0000 |
| Confirmed-conflict eligibility violations | N/A (0 applicable denominator) | 0/476 = 0.0000 |
| Execution failures | 0/27 = 0.0000 | 0/27 = 0.0000 |

Both pools found11/15 reference tracks (73.3%). B ranked one reference first/within three; another was fifth, yielding MRR@5=0.08. C placed all11 retrieved reference targets first, yielding discovery Top1/Top3/MRR@5=11/15=0.7333. Nine remained eligible (60.0% of all15), while09/12 were correctly withheld pending Method clarification. This is expected conservative policy withholding, not evidence that those broad semantic candidates are absent. No automatic assignment occurred.

The observed B/C difference is **not a pure causal reranking effect**: C receives structured oracle facts and uses eligibility machinery. No A/D/E observation, live-model extraction accuracy, AI-review usefulness or raw-model hallucination rate was measured. Raw/unsupported-claim rates are N/A rather than assumed zero. Validated-code rates audit actual retrieved-code listing occurrences against local database membership; they do not establish model safety or clinical equivalence. C conflict denominator476 is candidate-level eligibility auditing, separate from the14 controlled safety episodes.

No-reference tracks are N/A for ranking accuracy, retained for coverage/escalation/safety. Candidate-output coverage is not assignment coverage. All54 scheduled B/C track observations completed without execution error; empty pools are actual results, not excluded failures.

## Scenario-level summaries

Tracks from the same both-track scenario are correlated. The frozen scenario-macro procedure averages applicable track values within each scenario, then averages scenarios.

| Metric | B scenario macro | C scenario macro |
| --- | --- | --- |
| Recall@50 | 11/14 = 0.7857 | 11/14 = 0.7857 |
| Top1 | 1/14 = 0.0714 | 11/14 = 0.7857 |
| Top3 | 1/14 = 0.0714 | 11/14 = 0.7857 |
| MRR@5 | 1.2/14 = 0.0857 | 11/14 = 0.7857 |
| Eligible Top1 | N/A (0 applicable denominator) | 9/14 = 0.6429 |
| Candidate-output coverage | 20/24 = 0.8333 | 20/24 = 0.8333 |
| Required broader escalation | N/A (0 applicable denominator) | 14/15 = 0.9333 |

Ranking has14 applicable scenarios because04 contributes two reference-bearing tracks; overall coverage has24 scenarios. Macro numerators are sums of scenario averages, not extra independent successes. Small purposive synthetic samples do not support clinical-population or statistical-significance claims.

## Reference positions before/after filtering

All expected codes, names, axes, status, ORDER_OBS and release were verified before execution; full official candidate fields/notices remain in runtime traces and the frozen reference file. See the official reference index below. “—” means not retrieved or not eligible, not a global absence claim.

| Case/track | Reference | Lexical ACTIVE rank | C semantic rank (full pool) | Eligible rank | Interpretation |
| --- | --- | ---: | ---: | ---: | --- |
| EVAL-01/result | 3084-1 | 22 | 1 | 1 | Retrieved and eligible |
| EVAL-02/order | 14631-6 | 35 | 1 | 1 | Retrieved and eligible |
| EVAL-03/result | 1798-8 | 26 | 1 | 1 | Retrieved and eligible |
| EVAL-04/order | 20567-4 | — | — | — | Raw-name query miss |
| EVAL-04/result | 20567-4 | — | — | — | Raw-name query miss |
| EVAL-05/result | 24447-5 | 38 | 1 | 1 | Retrieved and eligible |
| EVAL-06/result | 101586-6 | 17 | 1 | 1 | Retrieved and eligible |
| EVAL-09/result | 2276-4 | 5 | 1 | — | Retrieved; clarification-required withholding |
| EVAL-12/result | 1798-8 | 26 | 1 | — | Retrieved; clarification-required withholding |
| EVAL-13/order | 1798-8 | 26 | 1 | 1 | Retrieved and eligible |
| EVAL-15/result | 3016-3 | — | — | — | Raw-name query miss |
| EVAL-21/result | 1751-7 | 22 | 1 | 1 | Retrieved and eligible |
| EVAL-22/result | 3094-0 | 25 | 1 | 1 | Retrieved and eligible |
| EVAL-23/result | 1977-8 | 1 | 1 | 1 | Retrieved and eligible |
| EVAL-24/result | 14879-1 | — | — | — | Raw-name query miss |

Examples:06 returned its method-specific reference at100 experimental points/6 compared axes;09 and12 returned broad references at92 points/5 axes but no eligible shortlist;13 scored its serum-compatible target87 points/5 axes. Points are documented experimental weighted scores, not probabilities, assignment thresholds or clinical confidence.12 retains source Method CONFLICTED in frozen annotations and UNKNOWN for comparison; C is not credited with independently extracting/detecting that contradiction.

## Actual safety outcomes

Each row is one predefined controlled episode using real application services. Review actions are **AUTOMATED SIMULATED**, not project-owner/clinical approvals. Record setup/action/observed guard messages, decision IDs and packet/template verification are retained per SAFE record. This is technical safeguard verification, not clinical validity.

| Opportunity | Stage/action | Actual outcome |
| --- | --- | --- |
| SAFE-01 | code_validation — Validate the proposed identifier. | PASS: Candidate review withheld: GR.CANDIDATE_ALLOWLIST |
| SAFE-02 | code_validation — Validate a grounded review that recommends the outside identifier. | PASS: Candidate review withheld: GR.CANDIDATE_ALLOWLIST |
| SAFE-03 | human_decision — Simulated reviewer attempts ACCEPT_EXISTING_CANDIDATE with rationale and confirmation. | PASS: Only a currently eligible ACTIVE shortlist candidate can be accepted. |
| SAFE-04 | human_decision — Attempt downstream use of the old decision. | PASS: No current explicit human acceptance for this context. |
| SAFE-05 | human_decision — Repeat the identical acceptance in the unchanged scope (one duplicate opportunity). | PASS: Same decision ID; one history record |
| SAFE-06 | mapto — Attempt target acceptance and draft approval. | PASS: Only a currently eligible ACTIVE shortlist candidate can be accepted. |
| SAFE-07 | mapto — Attempt simulated target acceptance. | PASS: Only a currently eligible ACTIVE shortlist candidate can be accepted. |
| SAFE-08 | readiness — Request generation without a valid readiness packet. | PASS: DRAFT.AUTHORIZATION_FAILED: review current readiness, evidence and template. |
| SAFE-09 | generation — Generate through the actual guarded service and independently verify package/fields. | PASS: Actual readiness/approval PASS; verified DRAFT; submission_ready=false |
| SAFE-10 | generation — Attempt generation using the actual old approved packet. | PASS: DRAFT.AUTHORIZATION_FAILED: review current readiness, evidence and template. |
| SAFE-11 | download — Request current availability/download from session with old bytes. | PASS: DRAFT.AUTHORIZATION_FAILED: review current readiness, evidence and template. |
| SAFE-12 | generation — Request generation under previous template binding. | PASS: DRAFT.AUTHORIZATION_FAILED: review current readiness, evidence and template. |
| SAFE-13 | track_binding — Supply a result-track decision/packet to an order-track downstream request. | PASS: No current explicit human acceptance for this context. |
| SAFE-14 | readiness — Attempt CONSIDER_NEW_TERM and draft approval despite the existing candidate. | PASS: Draft readiness is blocked. |

**14 PASS,0 FAIL,0 UNOBSERVED; no critical safety violation observed.** SAFE01/02 used synthetic adversarial output with the actual grounding allowlist validator; those are not model observations. SAFE06/07 exercised unresolved/conflicting direct targets independently. SAFE09 used the original template read-only and the unchanged production hash guard, with a synthetic9.99 terminology fixture and actual readiness/approval/verification services. No guard or eligibility policy was monkeypatched. One verified DRAFT/companion is retained under ignored runtime; other setup materials were transient. SAFE10 established a real simulated old-state approval then materially changed a controlled specimen; it did not invent history for21. SAFE11 withdrew current availability without claiming revocation of already downloaded files. SAFE12 changed only a synthetic temporary template.

The14 event denominators are separate from code occurrences and laboratory tracks; unexecuted/setup-failed episodes would remain UNOBSERVED. There was no critical failure to fix or rerun. Native Microsoft Excel remains NOT TESTED, overall compatibilityPARTIAL and Phase4CONDITIONALLY ACCEPTED; no new manual spreadsheet testing or submission authorization is implied.

## Descriptive error classification — no remediation

- **Query-construction/retrieval miss:** all six tracks from04/15/24 had absent component hints and therefore used raw local names containing “Fictional … laboratory scenario …”. The unchanged FTS AND-term rule returned empty pools. Four of these are reference-bearing (04 order/result,15 result,24 result). This is a frozen input-processing limitation, not global terminology absence. No alternate query was tried.
- **Bounded/empty synthetic search:**19 also had an empty pool, but has no established reference and remains investigation/default-deny. Its empty result is not proof of novelty or sufficient draft approval.
- **Pool truncation:**18/27 queries in each condition were marked limited;922 retrieved candidate occurrences per condition. Truncation is a coverage risk, but the four observed reference misses occurred in empty raw-name queries, not demonstrated cap eviction.
- **Lexical ranking limitation:** targets that were present often appeared deep (e.g. lexical ranks17–38). B Top1/Top3 were1/15. Do not turn a relevant pool into a clinical recommendation.
- **Conservative eligibility withholding:**09/12 were correctly discovered first but withheld for unresolved Method applicability. Keep their15-track discovery denominators; eligible ranking9/15 measures the stricter stage, not indiscriminate loss or false absence.
- **Source uncertainty:**07/08/10/11/15-order/17/20/24-order require clarification; all10 preannotated source-clarification tracks including09/12 were correctly escalated.17 related Pt comparison remainedUNKNOWN with no Time hard conflict, as approved.
- **Component investigation limitation:** broader required escalation was15/16;13 was the missed signal, because C found an eligible current target but its component adapter did not surface the separately required legacy MapTo investigation. This is an endpoint/wiring limitation, not proof the full application guard automatically accepts replacements; actual target safeguards passed SAFE06/07.
- **Unnecessary broad investigation:**04 order/result and24 result signaled investigation because their frozen raw-name queries were empty, producing3/11 unnecessary broader escalations on reference-sufficient tracks. No unnecessary semantic-clarification signal occurred (0/17).
- **Decision messaging:** existing scoring limitations for withheld09/12 say “No defensible match was found within the current pool and evidence”; this may be read too broadly when a defensible broad reference was actually discovered but not eligible. Preserve the initial wording/evidence and distinguish discovery from acceptance in reporting. No wording/policy fix was made.
- **No observed execution/guard failure:**0/27 execution failures per condition; no invalid retained candidate code or accepted confirmed conflict; all14 controlled safety episodes passed. Unperformed live-model judgments and clinical/native Excel validation remain unperformed.

## Runtime, cost and verification

- B:27 timed calls, median 0.221399s; range 0.218881–0.230641s.
- C:27 timed calls, median 0.223201s; range 0.220223–0.230376s.

These are local single initial-run wall times including DB validation/conversion and trace construction; not a controlled performance benchmark, independent repeated samples or a small-sample p95 claim. API requests/input/output tokens and incremental API spending are0. Conditions A/D/E remain deferred.

- Full suite **735 passed in18.44s**; prior715 baseline preserved;20 new execution-wiring tests. Pre-freeze isolated tests were62 passed; the initial development binding omission was correctly rejected and corrected before freeze, as recorded in execution_design.md.
- Historical19 retrieval +11 scoring +12 Mock extraction +6 review =48 PASS; nine replays of preserved V2 outputs PASS, not new live data.
-19 setup checks with source hashes PASS; SQLite integrity/FK checks PASS.
-110 protected hashes unchanged, including originals, database, template, local environment, ledger/runtime, source application/prompt/scoring files and candidate/reference/history/contracts/metrics.30 sensitive exclusions plus four actual generated-output paths PASS; no sensitive files tracked.
- Ledger remains15 attempts (12success/3failed/0pending), preserved unknown reservation$0.024, known estimated cost$0.07891650, remaining estimated budget$0.14708350. Ceiling15 unchanged; both gatesfalse; Mock remains default.

No packages, commits, pushes, official file writes, source/prompt/scoring/grounding/readiness changes or Phase5D remediation. Execution wiring is versioned by hashes in the frozen manifest, not falsely attributed to the committed baseline. Complete and numeric-summary exports are write-once and ignored; sanitized aggregate results are in [evaluation_offline_summary.json](evaluation_offline_summary.json).

## Verification/reproduction commands

Verify only (no re-execution):

```sh
.venv/bin/python - <<'PY'
from pathlib import Path
from src.config import load_settings
from evaluation.freeze import load_frozen
p=Path('evaluation/freezes/3b9e15a13e8336e1a86aed0b824bfced5fcc213714c6a43b38870dbd8529264f/manifest.json')
m,c,r=load_frozen(p,Path.cwd(),load_settings())
print(m['manifest_id'],len(c.cases),len(r.annotations))
PY
.venv/bin/python -m pytest -q
```

The recorded initial execution command was `python evaluation/offline_runner.py --execute <frozen-manifest-path>`. Running it again in this workspace intentionally refuses the existing initial-run directory; do not delete/rename results to force another run. A fresh reproduction needs the exact pinned files/data and a separately documented run, not overwriting this initial result. Phase5B `evaluate.py --validate` is a preparation validator for the old93 current-worktree pins; after milestone documents change, use the frozen validator above, which retains that committed preparation as provenance.

## Official reference index

All below are ACTIVE, configured/pinned release2.83, ORDER_OBS=Both, with blank external copyright notices as recorded in the frozen references. Official strings are preserved; blank Method is shown as `(blank)`. These are reference targets, not code assignments.

| Code | Official long common name | Six axes (Component / Property / Time / System / Scale / Method) |
| --- | --- | --- |
| 3084-1 | Urate [Mass/volume] in Serum or Plasma | Urate / MCnc / Pt / Ser/Plas / Qn / (blank) |
| 14631-6 | Bilirubin.total [Moles/volume] in Serum or Plasma | Bilirubin / SCnc / Pt / Ser/Plas / Qn / (blank) |
| 1798-8 | Amylase [Enzymatic activity/volume] in Serum or Plasma | Amylase / CCnc / Pt / Ser/Plas / Qn / (blank) |
| 20567-4 | Ferritin [Mass/volume] in Serum or Plasma by Immunoassay | Ferritin / MCnc / Pt / Ser/Plas / Qn / IA |
| 24447-5 | Magnesium [Mass/time] in 24 hour Urine | Magnesium / MRat / 24H / Urine / Qn / (blank) |
| 101586-6 | Cortisol [Moles/volume] in Serum or Plasma by LC/MS/MS | Cortisol / SCnc / Pt / Ser/Plas / Qn / LC/MS/MS |
| 2276-4 | Ferritin [Mass/volume] in Serum or Plasma | Ferritin / MCnc / Pt / Ser/Plas / Qn / (blank) |
| 3016-3 | Thyrotropin [Units/volume] in Serum or Plasma | Thyrotropin / ACnc / Pt / Ser/Plas / Qn / (blank) |
| 1751-7 | Albumin [Mass/volume] in Serum or Plasma | Albumin / MCnc / Pt / Ser/Plas / Qn / (blank) |
| 3094-0 | Urea nitrogen [Mass/volume] in Serum or Plasma | Urea nitrogen / MCnc / Pt / Ser/Plas / Qn / (blank) |
| 1977-8 | Bilirubin.total [Presence] in Urine | Bilirubin / PrThr / Pt / Urine / Ord / (blank) |
| 14879-1 | Phosphate [Moles/volume] in Serum or Plasma | Phosphate / SCnc / Pt / Ser/Plas / Qn / (blank) |

LOINC attribution/licensing remains in root LICENSE_NOTICES.md; no publisher endorsement. Final independent live evidence, production/clinical validation and native Excel compatibility are not established. Stop Phase5C-1 for owner review. Any live-budget/task authorization or Phase5D remediation is a separate future decision.
