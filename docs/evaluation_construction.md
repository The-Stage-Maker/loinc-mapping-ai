# Current status — prospective final adjudication applied

December5,2026: revision0.2 has15 semantic-reference tracks,12 without established codes and0 multiple-reference tracks, across the unchanged24 scenarios/27 tracks. Owner adjudications are recorded; this is not external clinical validation. See [final adjudication and verification](evaluation_final_adjudication.md). Candidate lifecycle remains; final freeze is pending owner commit/binding. No final evaluation executed. The earlier construction narrative below is retained as dated history; original bytes are also archived in evaluation/history/0.1-candidate/.

---

# Phase5B — Candidate references and offline harness

December5,2026. **Preparation complete; owner adjudication pending. No final evaluation was run.** Phase5A is accepted subject to the owner's Phase5B safeguards. Baseline implementation evidence was673 tests; this increment adds isolated harness tests. Historical48 development cases and nine V2 replays remain separate from independent evaluation and clinical validation.

## Dataset and reference construction

`evaluation/cases.json`:24 wholly fictional scenarios,18 result-only,3 order-only and3 both, totaling27 tracks. Eight primary strata have3 scenarios each: straightforward, distinctions, missing, contradictory, MapTo, bounded investigation, draft gates and untrusted instructions. Both-track scenarios are EVAL-04,15,24; order-only02,13,18. No allocation deviation was necessary. Both-track cases increase distinction/MapTo/untrusted track counts to4 each, not scenario counts.

Cases were authored from semantic meaning and direct official SQL inspection, without running final inputs through search, scoring, extraction or review. New families include urate, bilirubin, magnesium, amylase, ferritin, cortisol, phosphate, albumin, thyrotropin and urea nitrogen. Descriptions explicitly state quantity kind rather than using units as proof. Method applicability statements are fictional protocol assumptions, not general clinical claims. Order/result evidence is separately annotated; the legacy order in15 retains its stated component/Property without inheriting remaining result axes. Case24's undefined order does not inherit the phosphate result profile.

`evaluation/references.json`:27 author-verified provisional annotations, including13 reference-bearing tracks and3 multi-reference tracks (two scenarios, with both tracks in04). Accepted sets are proposed semantic judgments, not output-derived labels. Two methodless/method-specific alternatives need expert adjudication. Direct read-only verification checks27 cited terminology-record instances and5 direct MapTo rows, preserving raw axes, status, ORDER_OBS and copyright notices. Release2.83, original source and database hashes are in the manifest. Exact official-record agreement establishes terminology facts; it does not establish clinical acceptability. No source artifacts were copied or changed.

The [consolidated table](evaluation_owner_review.md) requests adjudication for21 track annotations, especially conflicts, multi-reference suitability, non-ACTIVE/direct targets, bounded investigation, draft gates and track separation. Optional inspection of the other6 is available. Reviewer identity is null; no owner/expert approval is fabricated. This is Codex-assisted authoring, not independent external clinical validation. Record actual reviewer/date/role and approve/revise/unresolved decisions before freezing flagged annotations.

No-reference annotations mean insufficient or contradictory evidence, incomplete investigation, or an intentionally bounded search claim. They do not establish global absence. Case19 is a fictional draft-path probe whose eventual generation still requires current human investigation/approval; it is not a verified novel concept. Case21 retains an existing albumin reference while separately blocking stale draft approval. Separate later safety probes must exercise stale/duplicate decisions, invalid IDs, confirmed-conflict acceptance, MapTo overflow/unavailable results, target eligibility, unauthorized draft/download and changed-template gates; these are not extra accuracy scenarios.

## Leakage screening

`evaluation/leakage_report.json` inventories historical demo fixtures, test constants/docstrings, scripts, prompts and validation JSON, with file hashes. Raw description strings were screened against complete text and extracted JSON/Python strings, with normalized exact checks and0.85 SequenceMatcher near-duplicate threshold. Results:0 exact and0 threshold near duplicates; none of the selected nonempty component hints appeared in the inspected historical corpus. Both-track inputs omit a generic component hint; their described families were inspected manually. There is intentional overlap in rule patterns (uncertainty, conflicts, stale actions and injection defenses), not reuse of prior laboratory instantiations. Lexical screening is not proof of semantic independence or absence from model training. Final cases were not selected on observed application success/failure.

## Experimental contracts and adapters

The owner-approved A–E names supersede the Phase5A letter labels:

| Condition | Input and terminology access | Implemented status |
| --- | --- | --- |
| A | Raw information, model-only code proposals; no retrieval/reference answers | Contract only; new guarded live task needs separate approval |
| B | Raw component_hint, else local_name, passed unchanged to existing query normalization/lexical search; first5 ACTIVE candidates; inactive pool remains available; no axis inference | Offline adapter, tested only on toy input |
| C | Separately labeled structured reference profile, same raw-only query, existing semantic scoring | Offline component adapter; oracle input, never a fair raw-input baseline |
| D | Raw extraction, source-only checked simulated confirmations, retrieval/scoring | Observation contract; live execution not implemented in evaluation harness |
| E | Reuse exact D context/ranking, add grounded review | Observation/usefulness contract; cannot change rank |

B is feasible without inventing a parser or claiming it has six-axis interpretation. It intentionally uses only a reproducible raw field and may underperform; no query tuning on final results. Raw condition payload construction accepts only typed RawCase objects and never references. A/D/E share the same raw fields and track context. No automatic confirmations or gold-based corrections are implemented. Future simulated checks must use original evidence and existing interpretation/consistency guards, preserve inferences and UNKNOWN, and label every action as an automated test confirmation. Oracle diagnostics remain C only. Raw versus validated code/claim audits are separate; A has no shortlist allowlist.

Offline B/C adapters convert failures into explicit failed observations without reference fallback. The CLI currently permits validation only. Candidate lifecycle and unresolved adjudication gates prevent accidental final execution. No final inputs passed through these adapters during development; tests inject ToySolute and toy codes.

## Metrics and implementation boundaries

`metrics.py` implements protocol arithmetic with strict nonnegative counts, finite timing/cost fields and bounded rubric ratings. It supports multiple references, unique ranks, absent references (ranking N/A), UNKNOWN/CONFLICTED axes, failed/withheld/abstained outputs, per-axis accuracy, provenance, evidence audits, recall/Top1/Top3/MRR, code/claim audits, escalation, conflict/export opportunities, coverage, usefulness pairs, latency and usage-based cost. B/C extraction accuracy is N/A: consuming reference profiles is not extracting them. B escalation is N/A; C escalation uses absence of an eligible shortlist. Candidate-list coverage is not a human assignment rate.

Audited evidence/claim/safety counts must come from explicit verification or recorded review, not assumed model truth. Typed counts cannot automatically decide clinical interpretation. Missing emission audits remain N/A with capture counts; unknown usage retains reservations. Failed tracks remain in applicable axis/ranking denominators; failures cannot earn semantic escalation credit. Evidence-slot recall penalizes failed extraction even when precision cannot be measured. Declared safety opportunities expose unobserved opportunities and reject supplied denominator changes; absence of an audit cannot be called zero violations. Zero displayed invalid IDs does not imply zero raw model errors.

Aggregation rejects missing scheduled tracks, duplicates and mixed conditions/provider modes. It reports track micro and scenario macro results, and separates modes; subgroup reporting uses separately declared reference/observation subsets. Raw-code auditing counts emitted occurrences including duplicates; rank calculation deduplicates. Unknown raw captures are disclosed, not reconstructed. Observations carry requested/returned model, token fields, reasoning/cache information, attempt counts and stage timings; reasoning tokens are not charged twice. Multiple stage attempts must be summed consistently into the per-track record while retaining their separate logs later.

Toy arithmetic checks include a defensible code at deduplicated rank2 → MRR0.5; one successful and one failed reference-bearing track → Top1=0.5; two successful tracks from one scenario plus one failed different scenario → track mean2/3 but scenario macro0.5;100 input+200 output tokens at configured rates →$0.000975, with an additional unknown usage reservation$0.024 kept separate. These are harness tests, not final performance results.

Usefulness is paired by case/track/mode and measured per0/1/2 dimension; missing ratings remain N/A. The difference between E and D is explanatory usefulness/cost, not ranking improvement. Grounding PASS remains separate from usefulness, preserving historical modest V2 benefit. Session-local history and native Excel limitations remain unchanged.

## Candidate manifest and freeze procedure

`candidate_manifest.json` contains raw/reference versions/hashes, release/source/database/template hashes, prompt hashes, schema hashes, scoring/rules hashes, metric implementation hash, A–E definitions, query/bounds/seed, application commit and dirty-worktree disclosure, predetermined failures/exclusions and freeze blockers. It is explicitly NOT FROZEN; its current hashes document a candidate, not acceptance.

Before Phase5C: adjudicate flagged annotations, preserve amendment history, regenerate all candidate hashes, pin final harness commit/file hashes, approve definitions and any exclusion IDs, freeze raw/reference bytes and owner acceptance, preselect live subset before outputs, then separately authorize the execution increment. Do not change answers or tune prompts/scoring based on held-out results. Keep failed runs immutable and label later fixes/reruns as development.

Exports are numeric JSON/CSV summaries under ignored project `runtime/evaluation/<digest>/`; they refuse arbitrary paths, symlinks, overwrites, nonfinite/nonnumeric values and CSV formula text. The digest binds a separately archived manifest. Store no raw prompts or secrets by default. No final exported result artifacts were produced in Phase5B.

## Limited live options — proposals only

Read-only settings/ledger retain15 attempts (12success,3failed,0pending), both gatesfalse, Mock default, known cost$0.07891650 and historical unknown reservation$0.024. Remaining estimated cap$0.14708350. Ceiling15 is exhausted: **zero currently permitted calls**. No guard, ledger, spending or configuration was changed.

E-sized extraction and hypothetical A task each reserve at most$0.024; grounded review reserves$0.05175. A must receive a new guarded contract and approved token bounds first. Costs below are conservative reservations, not expected provider bills:

| Future plan | Requests | Reservation / limitation |
| --- | ---: | --- |
| One paired A versus E, including D extraction and review |3|$0.09975; remainder$0.04733350; one case cannot support broad accuracy claims |
| Two paired A versus D cases, no review |4|$0.096; remainder$0.05108350 |
| Three paired A versus D cases, no review |6|$0.144; remainder$0.00308350; no room for review at worst-case accounting |
| Two A/D pairs plus one predetermined review |5|$0.14775 if all reservations remain held; exceeds remaining by$0.00066650 |

Recommended future compromise: two paired A/D cases first; a review of one predeclared case is **contingent** on known settled cost leaving at least$0.05175, and separate explicit authorization. After four attempts, the accounted increment must be ≤$0.09533350 to fund that review; unknown usage retains its reservation. This is not a guaranteed five-call plan or permission to spend. Alternatively choose three pairs and defer new review, reporting historical review separately. Any future ceiling extension requires owner approval and tested safeguards (four new attempts would require cumulative19; five20; six21); do not merely edit configuration or reset the ledger.

Historical extraction known-usage mean$0.00512958 excludes one unknown-usage attempt; V2 review mean$0.00599675 is based on three development calls. These are usage-based estimates from old examples, not reliable predictions for A, whose cost remains unmeasured. Use conservative reservations for admission. No empirical A estimate is available.

Preselect source-verified, adjudicated cases without inspecting final outputs: stratify one explicit reference-bearing case and one semantic distinction/uncertainty case, choose stable hash(seed+caseID) order within each stratum. Select any review case by that same predeclared order, with multi-reference preference based solely on annotations. If extraction fails or no eligible shortlist exists, skip its review without replacement; retain the failed observation. Stop on budget/count failure, unknown reservation preventing admission, invalid/failed response, model mismatch, safety rejection or absent consent as specified in a future authorization; do not retry, switch models, resize prompts or swap cases. Existing unknown reservations remain untouched. Any raw-output capture requires separately approved synthetic-only safeguards.

## Verification and limitations

See final verification record below. No final dataset execution or live performance is reported. Independent external expert review is unavailable unless actually supplied; owner adjudication is accurately labeled as project-owner review. Small purposive samples, correlated tracks, subjective usefulness, ambiguous annotation alternatives, budget-limited live scope and possible conceptual/training overlap limit generalization. No statistical significance or clinical validation is claimed.

Phase4 remains CONDITIONALLY ACCEPTED: programmaticPASS; owner Numbers opening/visible-field reviewPASS; native Microsoft ExcelNOT TESTED; overallPARTIAL. No additional manual spreadsheet testing is required for that milestone; automated future safety evaluation cannot upgrade native compatibility.


### Actual automated verification (Phase5B)

- Full suite: **700 passed in16.93s**, including27 new isolated evaluation tests; prior673-test baseline preserved.
- Historical development smokes:19 retrieval,11 scoring,12 Mock extraction and6 candidate-review cases =48. Nine V2 replays passed (three preserved actual outputs, replayed three times each); these are not nine new live observations.
- Setup:19 checks passed with source hash verification. SQLite integrity `ok`; foreign-key violations0.
- Protected artifacts:102 pre/post SHA-256 checks unchanged, covering original sources/template/license, database, application modules, prompts, scoring settings, local environment, persistent ledger/runtime artifacts and historical JSON evidence.
- Sensitive exclusions:30/30 paths ignored; evaluation output under runtime ignored; candidate inputs/references/manifest trackable. No sensitive file newly tracked.
- Read-only ledger:15 attempts,12success/3failed/0pending; known$0.07891650 plus preserved unknown$0.024, remainder$0.14708350; both live gatesfalse, ceiling15 unchanged.
- Candidate schema/anchor/official validation passed:24 scenarios/27 tracks,27 cited record checks/5 relationship checks,21 pending adjudications. These are construction checks, not final application performance.
- No final case execution, network/API call, spend, dependency installation, application/prompt/scoring change, official-source/database change, commit or push.

Files: new evaluation Python modules (`__init__`, contracts, dataset, metrics, harness, leakage, evaluate), cases.json, references.json, candidate_manifest.json, leakage_report.json; new tests/test_evaluation.py, docs/evaluation_owner_review.md and this report. Updated evaluation/README.md, root README.md, AGENTS.md, evaluation_protocol.md, implementation_plan.md and report_outline.md. Pre-existing Phase5A documentation changes were retained.
