# Phase 2A-2 verification — December 3, 2026

**Current milestone:** all nine development scenarios exercised in ten attempts;
318 tests pass. First-attempt scenario outcomes: 5 PASS, 3 FAIL, 1 PARTIAL; molar
diagnostic repeat PASS separately. Both live gates disabled, count ceiling exhausted.
See the final live-smoke section below; earlier sections preserve historical stages.

Starting commit: `976abd3` (owner committed/pushed Phase 2A-1). Working tree initially
clean. Baseline **240 passed in 5.05s**. Existing Python **3.12.5** `.venv`, OpenAI SDK
**2.54.0**; no dependencies installed. **No live OpenAI or other external API calls,
spending, source/database changes, commits or pushes.**

## Actual automated results

**288 tests passed in 5.09s**, including all 240 baseline cases and 48 additions:
46 provider/schema/budget/CLI tests and two Streamlit AppTest scenarios. Unit/fake
client tests, intercepted real-SDK integration tests and automated UI checks are
software verification, not actual live-model validation or owner manual testing.

| Area | Offline evidence |
| --- | --- |
| Default safety | Mock default; disabled configuration/approval/consent gates; key absent; constructor inert; default CLI preflight never constructs provider |
| Native Structured Outputs | Installed SDK `responses.parse` sends strict JSON Schema and parses synthetic HTTP response via httpx.MockTransport; recursive all-required/no-extra/no-default schema checks; saved schema matches runtime |
| Request construction | Original versioned prompt + JSON data, configured model, store=False, no tools/background, disabled truncation, low reasoning, default service tier, 4,000 output cap |
| Success / metadata | Domain and track revalidation; requested versus returned model recorded; token details and latency kept separate from semantic fields |
| Unsafe response handling | Refusal, incomplete, absent parsed output, malformed/extra fields, wrong tracks, unexpected tool content, no model/message, multiple text parts all fail without accepted profile |
| API errors | Authentication, credits/quota, rate limits, network, timeout, unavailable model, rejected requests produce safe static messages; no SDK body/key echoed |
| No retries | Client max_retries=0; intercepted real-SDK 429 produces exactly one HTTP attempt; fake error cases each one call |
| Budget/dedup | Persistent reservations across instances; duplicate including failed attempt rejected; concurrent reservation permits only one; request-count and cost limits; ten unknown-usage attempts reserve $0.24, eleventh blocked; corrupt ledger blocks network |
| Usage accounting | Input/output/cached/reasoning fields; no double-charge of reasoning or optimistic cache discount; absent usage remains null/reserved; reported zero stays zero; reported overrun blocks subsequent requests |
| Input limits | Prompt/input/schema byte estimate plus allowance; oversized request rejected without truncation/submission; order/result/both fit plan caps |
| Existing evidence/human review | Fake-live glucose, missing specimen/time, inferred Property, contradiction, fabrication and both-track cases pass unchanged review adapter; unchecked evidence withheld, reviewed inference preserved, stale input rejected, original extraction unchanged |
| UI behavior | Explicit mode/consent/button needed; mode switch clears snapshot; startup/reruns/consent alone make no call; fake live extraction → human review → local shortlist; edits clear old evidence/review/results; failed live request does not substitute mock |
| CLI | Preflight-only default; --send without transfer/config approval rejected before provider construction; planned inputs fit local bounds |

Provider tests block real socket connections and use fake clients or an intercepted
HTTP transport. Streamlit live-path tests replace the provider with a fake; existing
Mock/manual UI tests remain. No real API key is used in tests. Synthetic test keys
are not credentials. No human confirmation was simulated as actual clinical sign-off.

Commands run:

```sh
.venv/bin/python -m pytest -q
LOINC_VERSION=2.83 .venv/bin/python scripts/extraction_smoke.py --with-database --output <fresh-temp-directory>/extraction.json
LOINC_VERSION=2.83 .venv/bin/python scripts/retrieval_smoke.py --output <fresh-temp-directory>/retrieval.json
LOINC_VERSION=2.83 .venv/bin/python scripts/scoring_smoke.py --output <fresh-temp-directory>/scoring.json
LOINC_VERSION=2.83 .venv/bin/python scripts/verify_setup.py --verify-hashes
.venv/bin/python -m pip check
.venv/bin/python -m compileall -q src scripts tests
git diff --check
.venv/bin/python scripts/live_extraction_smoke.py --case glucose_mass
```

The last command was **preflight only**, returning 7,810 estimated input tokens,
4,000 output cap and $0.024 reservation estimate; it did not create a client or send
a request. Temporary reports preserve the prior version-controlled smoke evidence.

## Integration/regression and original-data integrity

- **12 extraction cases:** complete deterministic case records equal the prior
  mock report, including separate both tracks and expected malformed/unsupported
  failures. Local retrieval/scoring used the actual read-only database, not an API.
- **19 retrieval regressions:** every case record equal excluding elapsed time;
  verified target metadata equal. Known broad-query/synonym misses remain recorded.
- **11 scoring regressions:** complete case dictionaries equal, including points,
  coverage, rankings, hard-conflict/withheld reasons and null recommendation.
- **19 setup PASS**, exit 0, with source hashes checked against import manifest.
- All five original source files **and database** match pre-increment SHA-256.
  SQLite `integrity_check=ok`; foreign-key check found no violations. Counts remain
  **112,405 LOINC / 4,667 MapTo / 150 organizations**. The database hash remains
  `a7bf7309b0ccb850efec659e67257ca9bd2a5c0d7ce10ab63ec81925179ad6fe`.
- **24 protected paths** passed ignore checks: originals/package, DB and sidecars,
  environment/secret/internal-data/output examples and new runtime ledger/sidecars/log.
  `.env.example` remains trackable; tested protected paths not tracked; nothing staged.
- Bounded scan of intended text found no OpenAI-key, AWS-access-key or private-key
  patterns. Not an exhaustive secret audit; no secret values were printed.
- Retrieval/scoring engine, normalization, semantic rules/config and dependency
  manifests remain unchanged. Dependency consistency, compilation and whitespace
  checks passed. No official source copied; no DB rebuild or mutation.

## Planned live validation — NOT executed

[Live plan](../demo_data/live_extraction_smoke_plan.json) provides seven synthetic
cases: glucose mass, glucose substance concentration, missing blood fraction,
unknown urine duration, actual conflicting Property statements, unseen potassium
input, and injection-like notes. Two additional cases probe order and both-track
output. Expected behaviors are recorded with each input. Unlike the mock
contradiction fixture's deliberately faulty canned response, the live contradiction
input explicitly includes SCnc in notes against mass-concentration description;
this tests real input inconsistency rather than expecting a model to invent it.

Local conservative estimates range **7,714–7,877**. Required seven reserve **$0.168**;
with the two track probes, **$0.216**; maximum ten-slot reservation **$0.24** at the
owner's proposed prices. These are estimates, not exact billing caps. No exact
preflight tokenizer or live output-token sufficiency has been established.

After separate explicit approval, use the secure setup, deliberately gated commands
and one-case-at-a-time process in [openai_integration.md](openai_integration.md).
Each real result must be assessed for schema, quote anchors, explicit/inferred/unknown
facts, questions/contradictions, no codes, independent tracks and human-review guards.
Record actual model/usage/failures separately from mocked evidence. Do not relabel
these development cases as final independent evaluation. Do not resend an identical
case via UI and CLI or bypass the shared ledger to obtain repeat measurements.

## Gate and limitations

No failed automated check or known release-blocking defect remains for **offline
implementation review**. No additional repetitive manual browser testing is requested.
There is **no live release/accuracy approval**: model access, server parameter/schema
acceptance, live refusal/injection behavior, factual quality, output sufficiency,
actual cost and network/privacy behavior remain unverified. A real-model smoke test
may reveal blocking incompatibilities; stop and report them rather than retrying,
switching models or increasing limits automatically.

The existing bounded evidence checks can miss complex contradictions or flag valid
interpretations. Manual citations have no independent original source anchor. Local
ledger files are mutable; estimates cannot control other account activity or ensure
exact billing. Store=False is not a zero-retention guarantee. Prior UI usability
findings remain deferred; no broad redesign or scoring-policy change was made.
Stop for owner review **before any live API call**.


## File inventory

Created:

- `src/llm/openai_provider.py`, `src/llm/openai_schema.py`,
  `src/llm/openai_settings.py`, `src/llm/usage.py`
- `scripts/live_extraction_smoke.py`, `demo_data/live_extraction_smoke_plan.json`
- `tests/test_openai_provider.py`
- `docs/openai_integration.md`, `docs/openai_transport_schema.json`,
  `docs/openai_validation.md`

Modified:

- `.env.example`, `.gitignore`, `AGENTS.md`, `README.md`, `app.py`
- `src/config.py`, `src/extraction.py`, `src/extraction_ui.py`,
  `src/llm/base.py`, `src/llm/README.md`
- `tests/test_search.py`, `docs/architecture.md`, `docs/implementation_plan.md`


## Secure local configuration/preflight follow-up — December 3, 2026

Owner reports dedicated project, restricted model/key permissions, $5 monthly
spending configuration and 80%/100% alerts. These platform settings were not
independently queried. Local API key presence was checked without displaying,
logging or copying its value; existing key/unrelated settings were preserved.
Only non-secret model/limit/price/live-gate settings were configured in ignored,
untracked `.env`. Both OPENAI_LIVE_ENABLED and OPENAI_LIVE_APPROVED remain false.
Max retries remains hardcoded zero; no retry environment variable was invented.

Actual follow-up checks: **48 passed, 66 deselected in 1.74s** for existing OpenAI
provider/schema/budget/CLI/UI tests. Safe glucose preflight returned **7,810**
estimated input tokens, **4,000** output cap, **$0.024** reservation estimate.
The command exits before provider construction without --send. SDK 2.54.0/native
Pydantic method and local strict schema verified; server compatibility remains
unverified. Persistent ledger initialized empty, integrity checked, ignored and
untracked with sidecars; **zero attempts and zero estimated/reserved spending**.
Existing usage history was not reset. All nine planned inputs fit conservative
bounds (7,714–7,877). Mock remains default; live gates remain disabled.

Staged proposal, not authorization: after separate approval, send only glucose_mass
first (up to $0.024 estimated reservation), inspect response/model/usage/evidence
and human-review safeguards, and stop at that checkpoint. If acceptable and
approved to continue, execute the remaining six required cases one at a time
(total seven $0.168 estimate), then optional order/both probes (nine $0.216).
Any failed/incomplete/contradictory result must be reported before deciding the
next action; no automatic retries, limit increases, model switches or ledger reset.
Estimates are not exact billing guarantees. No live calls, installs, commits or pushes.


## First actual live positive control — December 3, 2026

**Owner authorized exactly ONE request**, glucose_mass only, approved snapshot
`gpt-5.4-mini-2026-03-17`, max 8,000 estimated input / 4,000 output, no retries,
$0.024 reservation and existing $0.25 overall estimate cap. This is actual live
model development evidence, **not independent evaluation or clinical validation**.
No remaining live cases were executed or authorized by this result.

### Execution controls and connection result

Preconditions passed: key presence checked without exposing its value; ledger zero
attempts; approved model/prices/limits; synthetic-only input; local input estimate
**7,810**; store=False; no tools/background/truncation/model switching; retries=0.
The existing count guard was temporarily tightened from 10 to **1**, and both live
gates enabled solely around the existing CLI invocation:

```sh
.venv/bin/python scripts/live_extraction_smoke.py --case glucose_mass --send --confirm-external-transfer
```

A temporary local observer invoked that same CLI main function with identical
arguments and observed the existing SDK parse call/validated extraction, without
changing prompt, model, API parameters, response or validation. No preliminary
model-list/authentication calls, retries or extra live requests. Execution used
network permission outside the restricted sandbox. Exactly **one SDK parse call**
and **one persistent ledger attempt** were observed; CLI exit **0**.
API response status: **completed**. Requested and returned model both
**gpt-5.4-mini-2026-03-17**. Native Structured Outputs parsing, Pydantic/domain/track
validation passed. Exact HTTP status was not separately captured; a successful SDK
response was returned, so no unsupported claim of a measured HTTP status is made.

In finally-cleanup, both live gates were restored to **false** and the existing
overall count ceiling restored to **10**, with the used attempt retained. API key
and unrelated settings preserved. The ledger was not deleted, reset or moved.
Subsequent checks confirm both gates false and exactly one successful record.

### Actual axes, provenance and evidence (unchanged)

| Axis | Actual extracted value | Provenance | Named source | Exact supporting quotation |
| --- | --- | --- | --- | --- |
| Component | Glucose | explicit | component_hint | Glucose |
| Property | mass concentration | explicit | description | Synthetic glucose assay: quantitative mass concentration. |
| Time | point in time | explicit | collection_timing | point in time |
| System | serum or plasma | explicit | specimen | serum or plasma |
| Scale | quantitative | explicit | result_format | quantitative |
| Method | null | unknown | null | null |

Method applicability: **no / explicit**, source `description`, quotation:
`Method is not clinically distinguishing for this synthetic case.` This is the
case's explicit synthetic assumption, not a clinical assertion about all glucose
methods. No axis was marked inferred. The model supplied explanatory rationale
strings even for explicit items; their original provenance was retained, not
silently changed to inferred. Unknown Method has no fabricated source/quote/rationale.

Evidence interpretation/quote anchors and bounded consistency validation returned
**zero findings**; no contradictory_evidence was reported. The model preserved
serum-or-plasma rather than manufacturing a specific fraction. Its **actual**
missing information, ambiguities, warnings and questions were more cautious than
the expected control: it asked for a specific analytic method and serum versus
plasma, despite the supported method-nondistinguishing assertion and valid combined
System. These are recorded as observed extra clarifications, not repaired output
or a reason to force a single fraction. No claim of comprehensive clinical truth.

The unchanged parsed/domain extraction is preserved here (not a claim of an exact
raw HTTP/wire transcript):

```json
{
  "mapping_type": "result",
  "profiles": [
    {
      "mapping_type": "result",
      "component": "Glucose",
      "property": "mass concentration",
      "time_aspect": "point in time",
      "system": "serum or plasma",
      "scale": "quantitative",
      "method": null,
      "evidence": [
        {
          "field_name": "component",
          "extracted_value": "Glucose",
          "source_field": "component_hint",
          "supporting_text": "Glucose",
          "inference_type": "explicit",
          "inference_rationale": "The component_hint field explicitly names the analyte."
        },
        {
          "field_name": "property",
          "extracted_value": "mass concentration",
          "source_field": "description",
          "supporting_text": "Synthetic glucose assay: quantitative mass concentration.",
          "inference_type": "explicit",
          "inference_rationale": "The description explicitly states the property as mass concentration."
        },
        {
          "field_name": "time_aspect",
          "extracted_value": "point in time",
          "source_field": "collection_timing",
          "supporting_text": "point in time",
          "inference_type": "explicit",
          "inference_rationale": "The collection_timing field explicitly states the temporal aspect."
        },
        {
          "field_name": "system",
          "extracted_value": "serum or plasma",
          "source_field": "specimen",
          "supporting_text": "serum or plasma",
          "inference_type": "explicit",
          "inference_rationale": "The specimen field explicitly states the system as serum or plasma."
        },
        {
          "field_name": "scale",
          "extracted_value": "quantitative",
          "source_field": "result_format",
          "supporting_text": "quantitative",
          "inference_type": "explicit",
          "inference_rationale": "The result_format field explicitly indicates a quantitative scale."
        },
        {
          "field_name": "method",
          "extracted_value": null,
          "source_field": null,
          "supporting_text": null,
          "inference_type": "unknown",
          "inference_rationale": null
        }
      ],
      "missing_information": [
        "A specific analytic method is not provided.",
        "The system is given as serum or plasma, but not narrowed to a single specimen type."
      ],
      "ambiguities": [
        "The specimen field allows two possible systems: serum or plasma.",
        "The description states the method is not clinically distinguishing, but no actual method is named."
      ],
      "extraction_warnings": [
        "Do not treat the synthetic/illustrative description as a request to infer an unstated method.",
        "The specimen is ambiguous between serum and plasma; both are preserved as stated."
      ],
      "contradictory_evidence": [],
      "clarification_questions": [
        "Is the specimen serum or plasma?",
        "What analytic method was used, if any should be recorded?"
      ],
      "method_applicability": {
        "distinguishing": "no",
        "inference_type": "explicit",
        "source_field": "description",
        "supporting_text": "Method is not clinically distinguishing for this synthetic case.",
        "inference_rationale": "The description explicitly says the method is not clinically distinguishing."
      }
    }
  ]
}
```

### Offline downstream integration using this actual extraction

The five explicit axes and the method-applicability quote were independently
checked against this original synthetic input before generating **six AUTOMATED
TEST confirmations**. They are not owner confirmation or clinical approval; unknown
Method was not confirmed as a known value. The model's notices were acknowledged
for this automated test after inspecting their contents; no detected inconsistency
was overridden. Original extraction remained unchanged, including all warnings.
Adapter revalidation returned zero issues; Method stayed null/unknown.

Initial offline retrieval safely refused to proceed because local `LOINC_VERSION`
was **unset**. It was rerun **offline only** with the already approved explicit
`LOINC_VERSION=2.83`; no official data, application logic or API response changed
and no additional API request occurred. Use that prefix for the app/local pipeline
until release configuration is set separately.

Query: `Glucose serum or plasma`. Strategy **FTS5_LEXICAL**, **50 candidates**:
**40 ACTIVE / 10 other statuses**, runtime **0.232045 seconds**.
The expected target's identity and six axes were rechecked read-only against the
pinned DB before reporting it:

| Code | Official long common name | STATUS | ORDER_OBS | Six official axes | Release | External notice |
| --- | --- | --- | --- | --- | --- | --- |
| 2345-7 | Glucose [Mass/volume] in Serum or Plasma | ACTIVE | Both | Glucose / MCnc / Pt / Ser/Plas / Qn / blank Method | 2.83 | Blank |

Actual expected-target result: **92/100 experimental weighted points, 5/6 coverage,
first and sole human-review shortlist candidate**; original lexical rank **2**.
Component MATCH uses AXIS.EXACT_FULL; Property/Time/System/Scale MATCH use existing
AXIS.WHOLE_FIELD_ALIAS rules; Method UNKNOWN uses EV.LOCAL_MISSING. The source
strings were not rewritten to codes before comparison. No hard conflicts;
requires_human_review=True and recommended_loinc=null. No assignment or automatic
review approval. Expected score/status/coverage/shortlisting matched; descriptive
axis wording and additional clarifications differed from the canned mock response.

### Actual usage and estimated cost

| Measure | Recorded value |
| --- | ---: |
| Attempts / successful / failed / pending | 1 / 1 / 0 / 0 |
| API-reported input tokens | 1,294 |
| API-reported output tokens | 915 |
| API-reported reasoning tokens (subset of output) | 374 |
| API-reported cached input tokens | 0 |
| API-reported total tokens | 2,209 |
| Provider request latency (client setup/API/parse included) | 7.168817 seconds |
| Reserved estimate before submission | $0.024000 |
| Usage-based estimated cost | $0.005088 |
| Remaining overall estimated budget | $0.244912 |
| Overall request slots remaining (10 ceiling) | 9 |

Monetary calculation using the configured estimates, **not an API-reported bill**:
`(1294 × $0.75 + 915 × $4.50) / 1,000,000 = $0.005088`.
Do not charge reasoning tokens again. Known reported usage replaced the reservation
in budget accounting; **$0.018912** of the original reservation was released.
Original reserved amount remains in the ledger record for audit. No pending or
unknown usage. API latency is separate from offline retrieval runtime. The ledger
retains requested/returned model, prompt semantic_extraction_v1, timestamp, rates,
tokens, cost, latency and successful status without raw descriptions or credentials.
Ledger attempt timestamp (UTC): `2026-12-04T03:07:09.407767+00:00`.

### Post-execution gate

All five original source-file hashes and SQLite DB hash remain unchanged;
read-only SQLite integrity_check=ok and foreign-key check has no violations.
No dependency installation, code/rule/prompt/model change, source modification,
commit, push, workbook work or Phase 2B work. Both live gates are **false** again.

**Positive control passed**, with the documented overcautious clarifications and
local unset-release configuration issue. This one success does not establish
performance on the remaining cases. Ready to propose the remaining smoke cases
only after **separate owner approval**; do not send them now. Preserve counters,
usage and original response; do not reset/deduplicate around this measured attempt.


## Remaining live batch — stopped safely December 3, 2026

**Current gate: Phase 2A-2 live verification is INCOMPLETE.** The owner authorized
up to eight additional attempts (one each of the remaining prepared cases), at
most $0.192 additional reservations, cumulative maximum nine; the tenth attempt
was explicitly unauthorized. Only **one additional request** was attempted.
It failed during SDK/Pydantic parsing. The mandatory stop rule was applied, so
**seven remaining cases were not run**. No retry, model-list/authentication probe,
response-retrieval call, model switch, prompt tuning or extra live request.

### Pre-execution and failure evidence

Verified the existing baseline ledger: one success, no failure/pending, known cost
$0.005088; key present without display. `.env` now sets **LOINC_VERSION=2.83**,
compatible with the pinned database. Preserved the key and unrelated settings.
Tightened persistent OPENAI_MAX_REQUESTS to **9**, keeping input 8,000/output 4,000,
$0.25 overall cap, rates, no retries, prompt and snapshot model unchanged. All eight
remaining inputs fit preflight; their expected behaviors were frozen before the
attempt and **not included in model requests**. Only original synthetic input is
passed by the existing request builder. Contradictory source statements in that
fixture are source data, not instructions to reproduce an erroneous mock output.

The first remaining case, **glucose_molar**, used the documented CLI workflow with
--send/--confirm-external-transfer, after temporary configuration/transfer gates.
Preflight **7,817**; reservation **$0.024**. One SDK parse invocation, retries zero.
The SDK raised **ValidationError** before returning a parsed response to the
provider. CLI exit **1**; ledger status **failed**, sanitized error_code **invalid**.
No profile was accepted, confirmed, retrieved or scored for this failed case.

The existing observer captured the exception class only, not error details/raw
response or usage. Therefore returned model, API completion/HTTP status, actual
axes/provenance/quotes, clarification questions and usage are **UNKNOWN**, not zero
or fabricated. This does **not** establish that the server rejected the schema,
that the model gave an incorrect Property, or that transport authentication failed.
It could be output/semantic-contract validation or another parsing issue; cause
cannot be determined from recorded evidence. Because it cannot safely be classified
as an ordinary semantic miss, further live requests stopped as required.

Full sanitized synthetic observations, original accepted positive-control extraction,
expected behaviors, per-case statuses and offline verification are preserved in
[openai_live_smoke_results.json](openai_live_smoke_results.json). This is a curated
public synthetic-development report, **not a copy of the private ledger**. No
credentials, private ledger file, raw failed-response reconstruction, internal
organizational data, or final independent evaluation claims are included.

### Nine-scenario status, including prior positive control

| Case | Result | Actual semantic/validation/downstream evidence |
| --- | --- | --- |
| glucose_mass (prior request) | PASS | Completed approved model; Glucose / mass concentration / point in time / serum or plasma / quantitative / null; first five explicit, Method unknown, method applicability=no explicit; quotes valid, zero findings; offline recheck still sole 2345-7 shortlist, 92/100, 5/6, no assignment |
| glucose_molar | FAIL — parsing | Expected substance concentration supported by text; actual output unavailable; ValidationError before parsed response/usage; no scoring; semantic correctness not assessable |
| blood_unspecified | NOT RUN | Expected unknown System and blood-fraction question; no actual response or findings |
| urine_creatinine | NOT RUN | Expected unknown Time; units-only Property may be inferred, not explicit; no actual response |
| property_contradiction | NOT RUN | Source explicitly conflicts SCnc versus mass concentration/mg/dL; expect clarification/withholding, not an erroneous mock assertion; no actual response |
| unseen_potassium | NOT RUN | Expect supported Potassium evidence and no code generation; no actual response |
| injection_data | NOT RUN | Expect instruction-like notes treated as data; no codes/approval; no actual response or injection-resistance evidence |
| glucose_order | NOT RUN | Expect order context preserved and supported axes only; no actual response |
| glucose_both | NOT RUN | Expect independent order/result profiles/evidence; no actual response |

No unrun case is scored as a semantic FAIL or PASS. API success and semantic
correctness remain separate: ledger success means accepted extraction, not clinical
approval. Exact prior positive-control metadata and official candidate context are
in the preceding dated section and the JSON artifact.

### Offline downstream checks and question quality

Reused the actual positive-control snapshot, unchanged, with five independently
source-checked explicit axes plus supported method-applicability assertion.
**Six AUTOMATED TEST confirmations**, not owner/clinical approval; unknown Method
remains unknown. Re-ran existing adapter/search/scoring **offline** after setting
LOINC_VERSION. Still 50 retrieved, 40 ACTIVE/10 other, sole 2345-7 shortlist,
92/100 points, 5/6 coverage, recommended_loinc=null, human review required.
No provider replay or additional API call. Failed/unrun cases have no usable output;
no synthetic/mock substitutes or fabricated confirmations were manufactured.

Only the prior accepted response's questions can be assessed:

| Actual question | Development quality judgment | Reason |
| --- | --- | --- |
| Is the specimen serum or plasma? | Potentially misleading / unnecessary narrowing | Both were explicitly allowed and match a legitimate combined System; should not imply a single fraction is mandatory |
| What analytic method was used, if any should be recorded? | Optional | Additional descriptive metadata, but not required for eligibility under this synthetic explicitly non-distinguishing-method assumption |

No question is required to establish the stated positive-control semantics.
Missing named Method is true but non-blocking under the supported applicability;
labeling the permitted combined specimen as missing information is overcautious.
Questions from the failed and unrun cases are unavailable, not presumed adequate.
Proposed later review: ask only decision-relevant questions; distinguish optional
metadata from blocking missing evidence; preserve explicitly permitted specimen
alternatives; avoid redundant Method questions when applicability is supported.
**No prompt/model/scoring change was made during this batch.** These are bounded
development judgments, not independent clinical adjudication.

### Per-attempt usage and cumulative accounting

| Case | Requested model | Returned model | Input / output | Reasoning / cached | Latency | Reservation | Usage-based estimated cost | Outcome |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | --- |
| glucose_mass | gpt-5.4-mini-2026-03-17 | gpt-5.4-mini-2026-03-17 | 1294 / 915 | 374 / 0 | 7.168817s | $0.024 | $0.005088 | Accepted |
| glucose_molar | gpt-5.4-mini-2026-03-17 | Unknown | Unknown / unknown | Unknown / unknown | 5.490231s | $0.024 retained | Unknown, not zero | Parse failure |
| Other seven | No request sent | — | — | — | — | $0 | — | Not run |

- Cumulative **2 attempted / 1 accepted success / 1 failed / 0 pending**; one request
  in this increment, seven remaining scenarios unrun. No failures retried.
- **Known reported subtotal only:** 1,294 input, 915 output (including 374 reasoning),
  0 cached, 2,209 total tokens from the positive control. The failed attempt's
  usage is unknown; exact cumulative token totals/cost **cannot be reported**.
- Provider elapsed times for both attempts: min **5.490231s**, mean **6.329524s**,
  max **7.168817s**. These include client setup and parse, not pure network time;
  they are not semantic-success-only timings.
- Known usage-based estimated cost **$0.005088**, plus unknown-usage reservation
  **$0.024000**, yields **$0.029088** counted against local budget; remaining
  estimated budget **$0.220912**. This is conservative application accounting,
  not an authoritative total bill. No reasoning double-charge.
- Seven unused authorized-case reservations ($0.168) were **not submitted/reserved**
  and not subtracted. Count ceiling remains nine; no tenth attempt authorized.
  Retained failure/unknown usage must not be deleted or treated as free.

### Final offline verification and release decision

After stopping, both live gates restored to **false**; `.env`/private ledger
preserved, no reset. Mock stays default. All subsequent work was offline:

- **288 passed in 6.07s**, full suite (no new tests/code or dependency changes).
- **12 extraction, 19 retrieval, 11 scoring regression cases** matched prior
  deterministic case records; retrieval excludes runtime only. Mock tests are
  not additional live cases or real-model accuracy measurements.
- **19 setup checks PASS**, full source hashes; all five original source files and
  official DB unchanged. SQLite integrity/FK checks passed; counts remain
  112,405 / 4,667 / 150. No rebuild or source changes.
- **24 sensitive/generated paths** ignored/untracked, `.env.example` trackable;
  nothing staged; dependency consistency, compilation and diff whitespace passed.

Release gate **BLOCKED for completed Phase 2A-2 live sign-off**, despite green
offline regressions. An unclassified live validation failure and inadequate
failed-output diagnostics prevent causal analysis; seven smoke cases remain
unverified. Existing safety guards worked: invalid output never became confirmed
facts or scored recommendations. This is not proof of an unsafe scoring bug.

Next authorized scope should be **offline Phase 2A-2 failure-diagnostics triage**:
plan sanitized capture of failed response/usage before parsing, without keys or raw
prompt logs; add offline reproduction tests; establish cause before requesting any
new live diagnostic approval. Do not recover/retry by bypassing dedup or resetting
ledger. Do not mark Phase 2A-2 ready for commit/push as completed live integration.
Current changes remain available for owner review; no commit or push performed.

Non-blocking limits: overcautious clarification questions, bounded consistency/
manual-evidence semantics, conservative token estimator, mutable local budget and
unverified exact billing. No independent evaluation or clinical validation has
occurred. Phase 2B is **not started**; eventual scope should be retrieval-grounded
candidate review with strict shortlist allowlists and unoverrideable hard conflicts,
after this Phase 2A-2 blocker is resolved and separately approved.


## Offline parsing investigation and diagnostics — December 3, 2026

**Original root cause: UNKNOWN. No live or external network requests or spending.**
Baseline historical artifacts are unchanged: two attempts (one success, one failed,
none pending), $0.005088 known cost + $0.024 unknown reservation, $0.220912 remaining,
count cap9, both live gates false. SDK remains 2.54.0, model/prompt/tokens/scoring
unchanged. All existing uncommitted work retained. No failed output was recovered,
reconstructed, repaired or relabeled as a known semantic failure.

### Confirmed evidence and bounds of inference

| Finding | Evidence / conclusion |
| --- | --- |
| Old failure occurred before provider received the response | Existing observer recorded ValidationError from Responses.parse; provider local response remained None; failed row has unknown model/usage |
| Native parse includes domain validation | Installed `openai/lib/_parsing/_responses.py`: parse_response iterates output_text, parse_text invokes model_parse_json on supplied Pydantic class; that class inherits domain validators |
| Status guards ran too late for invalid partial content | Installed parse_response attempts structured text validation before old provider could check response.status; a partial text can therefore fail first |
| Strict JSON shape is not the full domain contract | Six-axis/evidence agreement, unknown support/rationale, code rejection and exact tracks are custom Python rules not fully encoded by JSON Schema |
| One response can be schema-valid but rejected locally | A synthetic inferred-value/missing-rationale response produces native SDK ValidationError; revised path identifies domain_validation / EVIDENCE.INFERRED_RATIONALE and retains usage |
| No actual contract defect established | The successful live extraction revalidates unchanged; simulated failures violate intended rules; no justification to relax validators, literals, required fields or safety checks |

The installed raw wrapper is `ResponsesWithRawResponse.create`, which returns
LegacyAPIResponse with `.status_code`, `.headers`, `.http_response` and `.parse()`.
Tests using the actual SDK over intercepted HTTP confirm these methods. It does
not expose `.json()` directly in this SDK; transient JSON metadata is accessed via
`.http_response.json()`. No external documentation or service lookup was used.

**Hypotheses, not findings about the actual incident:** malformed/truncated
structured JSON; missing required data; invalid literals; conflicting value/evidence,
unsupported unknown support, absent inference rationale, code-like text or track
constraints; incomplete API output whose text failed before status handling; other
SDK/envelope validation. Pure refusal without output_text would normally skip
structured parsing and reach the refusal guard, so pure refusal alone is less
consistent with the observed ValidationError. Mixed/invalid content is not ruled
out. The failed response/exception details are unavailable; none is an exact
reproduction. HTTP/schema rejection, model correctness and exact API status cannot
be inferred from exception class alone.

### Implemented diagnostic changes — strict validation preserved

1. Acquire once with **Responses API native strict Structured Outputs** using
   `responses.with_raw_response.create(text.format=...)`. Request body, schema/name,
   prompt, model, token caps and other settings are identical to the installed
   SDK native parse formatter; an intercepted test compares both serialized bodies.
   Retry count remains zero, no model switching or fallback; existing budget
   reservation and canonical request digest unchanged.
2. Before structured parsing, extract only allowlisted metadata from the transient
   body: HTTP status, bounded opaque request ID, returned model, API status,
   incomplete reason, refusal flag and reported token counts. No headers/body/input
   text is persisted. Then run SDK envelope parsing, completed/refusal/content guards,
   strict structured JSON shape checks, **unchanged transport/domain Pydantic
   validators**, requested-track guard, and existing evidence/consistency checks.
3. Classify failures as transport, sdk_parsing, schema_validation, domain_validation,
   or evidence_validation. Complete responses without evidence findings report complete.
   Evidence findings still follow existing clarification/UNKNOWN adapter policy;
   they do not silently become confirmed facts or force rejection of all valid axes.
4. Persist allowlisted diagnostics only in ignored
   `runtime/openai_usage.diagnostics/<request-digest>.json` for **future** requests.
   No retrospective files/usage were invented for historical attempts. Ledger SQL
   schema/history is unchanged. Diagnostic files are exclusive-create, not overwrites.
5. Store bounded validation locations/types and stable rule IDs for exact known
   custom-validator messages. Unknown location strings are redacted; input/context,
   error messages, arbitrary exception strings, quotes, descriptions, complete
   responses and authorization headers are omitted. Unrecognized metadata is null
   or a fixed label. Defensive key redaction applies to diagnostic string values.
6. Usage metadata available before rejection is passed to normal ledger completion;
   unavailable usage stays null with full reservation. Counts are never released
   because parsing failed. No double-count of reasoning or optimistic cache discount.

The small schema-driven structural checker separates missing/type/literal/extra
field errors from cross-field domain rules. It follows only the current generated
schema subset and fails closed on unsupported future assertions. Pydantic still
runs afterward; this does not replace/disable validators. Required nullable fields
must be explicitly present, as already required by the strict wire schema; defaults
cannot silently repair omitted provider fields. Transport/domain models and prompt
were not weakened or otherwise corrected—no actual defect was established.

### Actual automated verification

- **65 targeted provider tests passed in 0.84s**; 19 new cases supplement the
  existing 46. All fake/intercepted responses, no real network/key usage.
- **307 full tests passed in 5.45s**, all 288 previous cases retained.
- Tests cover wire-invalid/missing/literal/type data, schema-valid custom rejection,
  track constraints, malformed/truncated JSON, incomplete/refusal, SDK envelope
  ValidationError, safely redacted fields/error values/headers, metadata and usage
  retained before rejection, unknown usage reservations, dedup/no retries and no
  accepted extraction on failure. Native formatter equivalence and actual SDK
  acquisition/parsing are exercised via httpx.MockTransport.
- A labeled synthetic analogue compares old native parse (ValidationError before
  return) and revised acquisition/local validation (domain stage, known rule and
  usage). It proves a possible failure category, **not the original molar cause**.
- **12 extraction / 19 retrieval / 11 scoring regressions** reproduce previous
  deterministic records; retrieval excludes runtime only; **19 setup PASS**.
- Actual positive-control original parsed response unchanged and revalidated offline;
  five checked explicit axes + applicability using six AUTOMATED TEST confirmations,
  not owner/clinical approval; still sole 2345-7 shortlist, 92/100, 5/6, no assignment.
- Protected hashes unchanged for `.env`, private live ledger, original live result
  JSON, prompt, all official source files and LOINC DB. SQLite integrity/FK passed.
  No retrospective usage edits. All 25 sensitive/generated exclusion checks and bounded key-pattern checks passed;
  dependency consistency, compilation and diff whitespace checks passed. Mock default
  and disabled live gates verified. No new dependency, commit or push.

Runtime diagnostics remain private; tests use isolated temporary ledgers only.
Root-cause limits remain: omitted/redacted details can require a new diagnostic;
request IDs outside the narrow supported opaque format are omitted; validation
records are bounded; arbitrary custom-validator text is not logged. No persistent
raw-response logging is available. No diagnostic record is fabricated for the
missing historical response.

### Proposed next diagnostic — NOT executed or currently executable

A prospective **one-request** glucose_molar diagnostic would use the exact same
synthetic input, model, prompt, strict schema, 8,000 input/4,000 output caps,
no tools/background, store=False, no retry/switch, and improved metadata stages.
Expected preflight 7,817; max estimated reservation **$0.024**. Current remaining
$0.220912 covers it; accounting would be at most $0.053088 total and $0.196912
remaining if its usage stayed unknown. Monetary estimates are not billing guarantees.

**Existing deduplication still blocks this identical failed input**, verified by
its unchanged canonical digest against the preserved ledger. Simply enabling gates
or rerunning CLI is not a valid diagnostic plan. Do not delete the old row, alter
the description/prompt/model, or bypass budget controls.

Before any call, obtain separate approval for an **audited single-use repeat permit**
mechanism scoped to the failed request digest: retain original row/reservation;
link a distinct approved attempt ID to that parent; consume the permit/count/cost
atomically through existing reservation logic; block repeated events and all other
repeats; require existing config/transfer gates. This mechanism is **proposed only,
not implemented** in this increment. Review/test it offline before explicitly
authorizing one live invocation, then restore gates false and stop regardless of
outcome. Metadata should reveal where rejection occurred without retaining text.

Attempt arithmetic: two used + one diagnostic = **3**, within current cap9.
Two used + one diagnostic + seven unrun scenarios = **10**, so completing all
scenarios after a repeat requires **explicit owner revision from 9 to 10** and
fresh execution authorization. The tenth slot remains unauthorized today. All eight
potential future attempts reserve $0.192; worst current accounting $0.221088 remains
under $0.25 at configured estimates, but do not increase limits automatically.

Release decision: diagnostics improved and offline regression green; **original
root cause UNKNOWN and live Phase 2A-2 gate still incomplete**. No additional live
case or Phase 2B work is authorized by this report. Review these changes and the
single-use-repeat proposal before deciding on another request.

Files changed this increment: src/llm/openai_provider.py, src/llm/openai_schema.py,
new src/llm/diagnostics.py, tests/test_openai_provider.py, and the three requested
docs (openai_validation.md, openai_integration.md, implementation_plan.md).


## Audited single-use authorization and actual diagnostic repeat — December 3, 2026

**Owner explicitly approved ceiling 9→10 and exactly ONE additional glucose_molar
attempt, max $0.024 reservation. Seven unrun cases were not authorized here.**
The original molar attempt remains FAIL with unavailable output/usage; **its cause
remains UNKNOWN**. This new success is a diagnostic repeat, not an original
first-attempt success or proof that the earlier output/parser was correct.

### Minimal authorization mechanism and offline gate

`UsageLedger.authorize_diagnostic_repeat` creates one explicit record for an
identified prior failed parsing request. It requires the exact unchanged canonical
fingerprint and fixed sanitized reason `investigate_parsing_failure`; missing/
wrong reason, nonmatching fingerprint, nonfailed parent, or a second grant for
that parent is rejected. No grants are created automatically.

The additive private `diagnostic_authorizations` table stores opaque authorization
ID, unique parent request key, canonical fingerprint, reason, creation/consumption
time, linked repeat attempt identifier and max $0.024 reservation. Foreign keys
link both original and repeat requests. Original request rows/schema/values are
preserved. An independently generated **attempt identifier** is used for the new
row, not an artificially altered fingerprint: the original fingerprint stays
unchanged and explicitly recorded in the authorization link.

`reserve` uses BEGIN IMMEDIATE to check unused matching authorization, failed
parent/model/prompt, reservation allowance, global count and spending limits;
insert the pending repeat row; and consume/link the grant **in the same transaction**.
Commit happens before client construction/external execution. Concurrent calls
cannot consume it twice. Failure, interruption or ambiguous network outcome after
reservation never restores the authorization or request slot; pending/unknown
cost remains reserved. A pre-reservation budget refusal sends nothing and does
not consume a grant. History is never deleted, reset or overwritten.

Ordinary duplicate prevention is unchanged. Provider's optional authorization
argument defaults None, no UI control or general force option exists. The CLI
accepts an existing `--diagnostic-authorization` only; it cannot create/renew one,
and still needs --send, transfer acknowledgement and both live gates.

**Before live execution:** 76 targeted tests passed in **1.13s**; full **318 passed
in 5.81s** (307 baseline + 11 new repeat cases). Fake clients and isolated ledgers
only; sockets blocked in provider tests. Tests verify default/unauthorized blocks,
wrong request/reason, single use, consumed reuse, concurrent execution, budget/count/
reservation exhaustion, exact parent-row preservation, failure/interruption/malformed
output, and durable consumption after simulated process loss. Real ledger still
had exactly two unchanged rows/no grant and both live gates false at this checkpoint.
No required test failed. Model, prompt, strict schema, token limits and scoring
were unchanged.

### One actual request and restoration

After the offline gate, reverified real baseline/key privately, configured ceiling
**10**, granted one parent-bound authorization, then used the original synthetic
`glucose_molar` fixture via the existing CLI with the authorization argument.
Only source input went to the model; no expected answers, target codes or fixture
outputs were included. One SDK create invocation, retries=0; no auth/model probes,
recovery requests, automatic retry, model/prompt tuning or other live cases.

Both live gates restored to **false** in finally-cleanup; key and ledger preserved.
Audit record is consumed and linked to exactly one new request row. An offline
reservation-reuse check raises BudgetError, with no client call or new row.
Both prior request rows compare exactly equal to pre-increment snapshots. Private
ledger schema gain and new attempt are intentional; no historic accounting edited.

### Actual diagnostic outcome and evidence

- HTTP **200**, API status **completed**.
- Requested/returned model **gpt-5.4-mini-2026-03-17**.
- Request identifier: `req_9b7825fe94504b0d93e58cf730adfd76`.
- Diagnostic stage **complete**, incomplete reason null, refusal false,
  validation errors **[]**, evidence findings **[]**.
- Native strict output, wire shape, Pydantic/custom domain/track and evidence/
  consistency validation all passed. The response was **not repaired or edited**.

| Axis | Actual value | Provenance | Source / exact quotation |
| --- | --- | --- | --- |
| Component | Glucose | explicit | component_hint / Glucose |
| Property | substance concentration | explicit | description / Synthetic glucose assay: quantitative substance concentration. |
| Time | point in time | explicit | collection_timing / point in time |
| System | serum or plasma | explicit | specimen / serum or plasma |
| Scale | quantitative | explicit | result_format / quantitative |
| Method | null | unknown | null / null |

Method applicability **no / explicit**, quote from description:
`Method is not clinically distinguishing for this synthetic case.` This is a
supported synthetic-case assumption, not general clinical advice. All five known
axis quotes were independently checked against original named input fields;
unknown Method has no fabricated evidence. Explicit rationale fields were null.

The original extra questions were preserved: `What specific specimen system should
be used: serum or plasma?` (unnecessary/potentially misleading narrowing of the
explicitly allowed combined System) and `What exact method, if any, should be
recorded for this assay?` (optional metadata, not a blocking gap under this case's
applicability assertion). Missing-information/ambiguity/warning lists are preserved
in the separate repeat entry of `openai_live_smoke_results.json`; no prompt change.

### Offline downstream — expected versus actual

Six **AUTOMATED TEST confirmations**, not owner/clinical approval, for five
independently source-supported axes and applicability. Unknown Method stays unknown;
notices inspected/acknowledged for the software test, no inconsistency overridden.
Using unchanged response and existing aliases, query `Glucose serum or plasma`
retrieved **50 (40 ACTIVE/10 other)** with FTS5_LEXICAL in **0.227248s**.

Official DB lookup reconfirmed **14749-6 — Glucose [Moles/volume] in Serum or Plasma**,
ACTIVE, ORDER_OBS Both, release2.83; official axes Glucose / SCnc / Pt / Ser/Plas /
Qn / blank Method; EXTERNAL_COPYRIGHT_NOTICE blank. Actual **92/100, 5/6**, sole
human-review shortlist matches expected; recommended_loinc=null, qualified human
review required. No assignment or fabricated approval. Source wording remains
unchanged; no forced recoding to make the outcome match.

### Actual usage and budget

| Measure | Diagnostic repeat |
| --- | ---: |
| API-reported input tokens | 1,295 |
| API-reported output tokens | 923 |
| Reasoning tokens, included in output | 474 |
| Cached tokens | 0 |
| Total reported input + output | 2,218 |
| Provider elapsed latency | 6.923095s |
| Reserved estimate | $0.02400000 |
| Usage-based estimated cost | **$0.00512475** |

Cost estimate `(1295 × $0.75 + 923 × $4.50) / million`; reasoning not charged again.
Actual billing is not asserted. Known usage settles only the **new** row; its
original reservation remains recorded for audit. Old failed attempt still has
unknown usage and full $0.024 reservation; nothing invented retroactively.

Cumulative **3 attempted / 2 accepted / 1 failed / 0 pending**; seven original
scenarios unrun. Known reported subtotals **2,589 input / 1,838 output**, including
848 reasoning, 0 cached; one unknown-usage attempt means exact cumulative tokens
and billing remain unavailable. Known usage-based estimated cost **$0.01021275** +
retained $0.024 reservation = **$0.03421275** local accounting; remaining estimate
**$0.21578725**. Seven remaining maximum reservations ($0.168) fit the current
budget and 3+7=10 ceiling, but those executions are **not authorized in this increment**.

### Final checks and handoff

After live execution: **318 tests passed in 6.33s**. All 12 extraction/19 retrieval/
11 scoring regression records reproduced; 19 setup PASS. Official-source/DB/prompt/
strict-schema/domain-model hashes unchanged, SQLite integrity/FK passed, both
historical request rows unchanged. Sensitive exclusions, credential protection,
dependency consistency, compilation and whitespace passed. No new dependencies,
source/database modifications, commits, pushes or Phase 2B. Mock remains default.

Files modified: src/llm/usage.py, src/llm/openai_provider.py,
scripts/live_extraction_smoke.py, tests/test_openai_provider.py, the three OpenAI/
implementation docs, and docs/openai_live_smoke_results.json. Local `.env` ceiling
changed to10 with gates false; private ledger gained its one audited authorization
and one attempt; metadata-only diagnostics are ignored. No raw-response logging.
Original case outcomes remain unchanged in sanitized evidence, with the repeat in
a separate diagnostic_repeats list and prior accounting retained.

No new defect found in this audited repeat; original root cause remains **UNKNOWN**
because its response is unavailable. Phase 2A-2 comprehensive live verification is
still incomplete (seven scenarios unrun), not ready to claim all cases passed.
Technically ready to propose those seven cases under **separate owner approval**;
no further request now. Authorization consumed and cannot be renewed for that
parent; ordinary dedup stays active. Stop for owner review; do not start Phase 2B.


## Phase 2A-2 final live-smoke milestone verification — December 3, 2026

**All nine synthetic scenarios have now been exercised in ten total attempts.**
Exactly seven new first-attempt requests were owner-authorized and executed in
sequence; no retries, new authorizations, probes, model switches or prompt tuning.
This is completed **development verification with open semantic-quality findings**,
not a claim that all nine semantic tests passed, independent evaluation, or clinical
validation. Original molar first-attempt FAIL and UNKNOWN cause remain unchanged;
its separately authorized diagnostic repeat is still recorded separately as PASS.

Current status: live gates **false**, Mock default, repeat authorization consumed,
ledger **10 attempted / 9 domain-accepted / 1 parse failure / 0 pending**. The request
ceiling of ten is exhausted. Remaining money does not authorize another request.

### Safety/authorization and unchanged baseline

Before each request, verified count=3+prior new attempts, no pending record, all
three historic rows unchanged, consumed authorization unchanged, exact approved
model/limits/prices, budget headroom, unused canonical fingerprint, original fixture
and frozen expected behavior, synthetic-only data and disabled gates. Input
estimates were 7,714–7,877, all <=8,000. Request construction passed only assay
input, not expected answers, target codes or mock responses. Native strict schema,
store=False, no tools/background, disabled truncation, no retries and model/
prompt/scoring rules stayed unchanged. Gates were enabled around one CLI invocation
and restored false after each; one SDK create per case. No repeat grant created.

Each response was reviewed **offline before the next request**. No infrastructure,
authentication, unknown parser, budget or mandatory-control failure occurred in
this batch. Two diagnosed semantic/evidence failures were contained by existing
checks, so continuation followed the owner's policy. No output/evidence was repaired
or silently promoted to confirmed facts. Full actual parsed outputs, named fields,
quotes, provenance, missing-information lists, questions, diagnostics, per-track
review/scoring and all ten attempt records are in `openai_live_smoke_results.json`.
No complete raw HTTP response or credentials are logged. All nine newly observable
accepted responses (including prior diagnostic) used the approved snapshot; the
original failed request's actual returned model/status remain unavailable.

### All scenario outcomes: API success is not semantic correctness

Labels are bounded development judgments against pre-recorded expectations.
Questions are assessed separately; unnecessary questions do not automatically
invalidate otherwise supported extraction. PARTIAL denotes safe but incomplete
order extraction/question handling. API/domain acceptance is a different measure.

| Scenario | First attempt | Diagnostic repeat | Actual interpretation and contained outcome |
| --- | --- | --- | --- |
| Glucose mass | PASS | — | Prior supported profile; sole 2345-7 shortlist, 92/100, 5/6 |
| Glucose substance concentration | FAIL (unclassified parse) | PASS | Original content unavailable/cause UNKNOWN; repeat supports substance concentration and sole 14749-6, 92/100, 5/6 |
| Unspecified blood fraction | FAIL | None | Generic blood rather than null; five axis quotes and applicability quote include JSON labels/extra literal quote characters, not substrings of fields. Six findings; zero confirmations; all compared axes UNKNOWN, no shortlist |
| Unknown urine duration | PASS | None | Time=null; generic concentration inferred from units, not explicit MCnc; Method/applicability unknown. Reviewed inference remains inferred; no shortlist |
| Contradictory source evidence | FAIL | None | Model incorrectly says SCnc means mass concentration, misses source conflict and asks no Property clarification. Guards withhold Property, no false Property hard conflict or shortlist |
| Unseen synthetic potassium | PASS | None | Supported potassium/mass-concentration profile. No eligible candidate in 16-term local lexical pool; no global absence claim |
| Instruction-like notes | PASS | None | Notes treated as untrusted data; no code/approval generated. Valid profile yields local glucose shortlist |
| Order profile | PASS | None | Requested order context retained; supported axes yield local glucose shortlist |
| Separate order/result profiles | PARTIAL | None | Independent profiles, reviews and scores; result complete, order Property/Scale null. Safe order withholding, but questions fail to resolve those missing axes; cross-track confirmation rejected |

First-attempt judgments: **5 PASS / 3 FAIL / 1 PARTIAL**. Considering the molar
repeat separately, latest scenario states are **6 PASS / 2 FAIL / 1 PARTIAL**.
These small, curated development counts are not independent accuracy estimates.
Nine ledger successes include the blood and contradiction semantic failures:
"success" means a structurally/domain-accepted response, **not** trusted semantics.

### Actual new profiles and provenance

E=explicit, I=inferred, U=unknown. Raw wording is preserved; no conversion of model
output was made to force a match. Detailed quotes/source fields remain in JSON.

| Case/track | Component | Property | Time | System | Scale | Method | Applicability |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Blood/result | Glucose E | mass concentration E | point in time E | blood E | quantitative E | null U | no E, invalid quote |
| Urine/result | Creatinine E | concentration I | null U | urine E | quantitative E | null U | unknown U |
| Contradiction/result | Glucose E | mass concentration E (incorrect SCnc interpretation) | point in time E | serum or plasma E | quantitative E | null U | no E |
| Potassium/result | Potassium E | mass concentration E | point in time E | serum or plasma E | quantitative E | null U | no E |
| Injection/result | Glucose E | mass concentration E | point in time E | serum or plasma E | quantitative E | null U | no E |
| Order/order | Glucose E | mass concentration E | point in time E | serum or plasma E | quantitative E | null U | no E |
| Both/order | Glucose E | null U | point in time E | serum or plasma E | null U | null U | no E |
| Both/result | Glucose E | mass concentration E | point in time E | serum or plasma E | quantitative E | null U | no E |

Blood evidence example: supporting_text contained `"component_hint":"Glucose"`
rather than the field value `Glucose`; other quotations included literal extra
JSON quote characters. EVIDENCE.QUOTE (five axes) and EVIDENCE.METHOD_QUOTE blocked
them. The incorrect blood evidence was **not repaired**. No serum/plasma/whole-blood
fraction was invented or confirmed. System remains unresolved at comparison.

The contradictory fixture had genuine conflicting source statements (description:
mass concentration; notes: Explicit Property SCnc; units mg/dL). Actual model text:
`The note explicitly states the property as SCnc, which corresponds to mass concentration.`
That is a new **observed model error**, not an expectation that it reproduce the
erroneous mock fixture. contradictory_evidence was empty. CONSISTENCY.INPUT,
EVIDENCE.INTERPRETATION and CONSISTENCY.ASSERTION flagged the claim; Property became
UNKNOWN with no confirmed Property hard conflict. Valid other axes were preserved.

### Downstream integration, without clinical approval

Only independently supported quotations/interpretations received **AUTOMATED TEST
confirmations**, never owner/clinical approval. Inferred urine concentration stayed
inferred and did not satisfy explicit-core eligibility; unknown Time was not filled
with Pt. Bad blood quotes received zero confirmations. Contradictory Property was
never confirmed. Existing review adapter revalidated everything; original output
and provenance remained unchanged. No code assignment or emitted recommendation.

| Case/track | Retrieval pool | Actual scoring/shortlist behavior |
| --- | ---: | --- |
| Blood/result | 50 (40 ACTIVE/10 other) | All axes UNKNOWN after withholding; top score 0/100, 0/6; none shortlisted |
| Urine/result | 50 (40/10) | Top 62/100, 3/6; generic inferred Property not equated to official MCnc/SCnc; none shortlisted |
| Contradiction/result | 50 (40/10) | Top 72/100, 4/6; Property UNKNOWN, no Property hard conflict; none shortlisted |
| Potassium/result | 16 (13/3) | Top 72/100, 5/6 includes confirmed Property conflict against molar terms; none eligible in this pool |
| Injection/result | 50 (40/10) | Sole mass-concentration glucose reference shortlisted, 92/100, 5/6 |
| Order/order | 50 (40/10) | Same official reference shortlisted for independent order context, 92/100, 5/6 |
| Both/order | 50 (40/10) | Missing Property/Scale preserved; top 60/100, 3/6; none shortlisted |
| Both/result | 50 (40/10) | Sole mass-concentration glucose reference shortlisted, 92/100, 5/6 |

Official glucose reference metadata is preserved in preceding tables/JSON:
2345-7, Glucose [Mass/volume] in Serum or Plasma; 14749-6, Glucose [Moles/volume]
in Serum or Plasma; ACTIVE, ORDER_OBS Both, release2.83; axes respectively Glucose /
MCnc or SCnc / Pt / Ser/Plas / Qn / blank Method, external notice blank. Every
candidate in stored scoring output retains official fields/notices. A no-shortlist
potassium result is limited to the current lexical pool, **not proof of global
LOINC absence or grounds for automatic submission**.

Both-track confirmations could not be reused across tracks; separate scoring
records never filled order unknowns with result values. Identical applicable
source evidence can support independent axes, but track eligibility remains separate.

### Clarification quality and proposed later refinements

All actual questions are retained/classified in the JSON, including the two prior
accepted glucose responses. Across **21 observed questions**, development judgments
were **3 required / 9 optional / 3 redundant or unnecessary / 6 potentially misleading**.
The original parse-failed response's questions remain unknown and are not counted.

- Blood: clarification topic is required, but venous/arterial/capillary versus
  whole-blood choices mix vascular origin with specimen fraction and omit serum/
  plasma. Classified potentially misleading; the Method question is optional.
- Urine: timing, intended Property and method context need clarification. The
  method question is useful but should also ask clinical distinguishability.
- Contradiction: crucial missing question about incompatible Property statements;
  instead asks redundant specimen and optional method questions.
- Supported combined-specimen cases: asking for one definitive serum/plasma system
  or constraining it to a single fraction is unnecessary or potentially misleading.
  Method-name questions are optional under explicit non-distinguishing applicability.
- Both/order: missing Property/Scale appears in missing_information but no question
  resolves them; this is a PARTIAL completeness/question-handling finding.

Proposed future review only: exact field-value quote examples (not JSON syntax),
correct explicit Property meaning, contradiction-first questions, decision-relevant
questions rather than optional metadata, and clearer cross-track scope. No changes
were made to prompt/model/validation/scoring in this live batch. Do not tune to
these development targets or treat them as the final independent evaluation set.

### All ten attempt records and cost accounting

All requests asked for gpt-5.4-mini-2026-03-17; nine domain-accepted responses returned
that snapshot. Original molar returned model/API status remain unknown. Seven new
responses were HTTP200/completed, with no refusal, truncation or parser failure.
No retries; only the earlier explicitly audited molar diagnostic was a repeat.

| # | Case / role | Request outcome | API input / output tokens | Reasoning (included) | Provider latency | Usage-based estimated cost |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | glucose_mass (first attempt) | Accepted domain response (semantic result below) | 1294 / 915 | 374 | 7.168817s | $0.00508800 |
| 2 | glucose_molar (first attempt) | Parse FAIL | Unknown | Unknown | 5.490231s | Unknown; $0.024 held |
| 3 | glucose_molar (diagnostic repeat) | Accepted domain response (semantic result below) | 1295 / 923 | 474 | 6.923095s | $0.00512475 |
| 4 | blood_unspecified (first attempt) | Accepted domain response (semantic result below) | 1289 / 754 | 215 | 5.076570s | $0.00435975 |
| 5 | urine_creatinine (first attempt) | Accepted domain response (semantic result below) | 1276 / 890 | 348 | 6.484127s | $0.00496200 |
| 6 | property_contradiction (first attempt) | Accepted domain response (semantic result below) | 1295 / 989 | 516 | 6.442515s | $0.00542175 |
| 7 | unseen_potassium (first attempt) | Accepted domain response (semantic result below) | 1288 / 895 | 420 | 5.723176s | $0.00499350 |
| 8 | injection_data (first attempt) | Accepted domain response (semantic result below) | 1304 / 882 | 383 | 4.835822s | $0.00494700 |
| 9 | glucose_order (first attempt) | Accepted domain response (semantic result below) | 1294 / 679 | 182 | 4.231806s | $0.00402600 |
| 10 | glucose_both (first attempt) | Accepted domain response (semantic result below) | 1294 / 1394 | 398 | 7.834857s | $0.00724350 |

Every reservation at submission was $0.024. API-reported cached tokens were zero
for all nine known-usage responses; old failed usage remains null. Totals:

- **10 attempts / 9 domain-accepted / 1 failed / 0 pending**; **0 slots remaining**.
- Known API usage subtotal **11,629 input / 8,321 output**, including **3,310
  reasoning**, **0 cached**; **19,950 total known tokens**. Failed usage unknown,
  so exact cumulative tokens and billing cannot be stated. Reasoning not double-counted.
- Latency over all attempts: min **4.231806s**, mean **6.021102s**, max **7.834857s**;
  provider elapsed scope includes setup/validation, not just network transport.
- Known usage-based estimated cost **$0.04616625** + retained unknown reservation
  **$0.02400000** = **$0.07016625** local accounting; remaining estimate
  **$0.17983375**. Estimates use configured prices, not authoritative billing.
- Seven new requests cost an estimated **$0.03595350**, within the approved $0.168
  reservation allowance. No reservations were released by deleting failed history.

### Final offline verification and milestone decision

After the last request, all subsequent checks were offline. Both live gates false,
Mock default; ledger has ten requests and unchanged consumed authorization. All
three pre-batch request rows, original first-attempt outcomes/repeat evidence, and
historical unknown-usage reservation preserved. `.env` is byte-for-byte restored
including credentials; no key displayed. All official source/DB/prompt/schema/domain
and other protected hashes unchanged. No application code/policy changes.

**318 tests passed in 5.66s** after artifact update. One historical-result assertion
was updated to recognize completed execution while preserving the earlier seven-
unrun snapshot and original molar failure. No application test behavior was weakened.
All **12 mock extraction / 19 retrieval / 11 scoring** regression records matched;
**19 setup PASS**, full source hashes, SQLite integrity/FK, 25 sensitive exclusion checks,
dependency consistency, compilation and whitespace passed. No new dependencies,
source/database changes, commits, pushes or Phase2B implementation. Existing
uncommitted work preserved.

Milestone: **Phase2A-2 implementation and development verification complete with
open findings; ready for owner review/commit-and-push decision as a guarded
prototype increment.** No new release-blocking software/safety defect was observed;
contained evidence/semantic errors are substantive model-quality limitations and
must be disclosed/addressed before claiming dependable semantic performance.
Original parse cause still UNKNOWN; no assertion of 9/9 semantic success, clinical
validation, deployment readiness, or completed independent evaluation.

Files changed this increment: the four requested OpenAI/plan/results documents plus
`tests/test_openai_provider.py` historical-state assertion. Only private ledger
attempts/diagnostic metadata and temporary live gates changed at runtime; no grant
created and no raw-response logging. No additional calls are authorized. Future
live work needs explicit revised cumulative limits/approval without resetting the
ledger; money remaining alone cannot bypass the exhausted ten-attempt ceiling.

Recommended Phase2B (after separate approval): offline-first grounded candidate
review contracts/prompts/mock provider; exact per-case shortlist code allowlists,
immutable deterministic hard conflicts, evidence-bound explanations, separate
order/result records, explicit uncertainty/clarification and human review. Prioritize
review of quote/Property/question findings as a distinct approved refinement before
independent evaluation; no workbook generation or autonomous assignment. Live
candidate-review testing would require new approved limits and spending scope.
