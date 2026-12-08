# Semantic Extraction V2 — actual offline validation

Phase5C-2R, December6,2026. **Offline only. No API/network call, spending, real ledger/configuration change or live authorization.** See [design](semantic_extraction_v2_design.md) for intentional V2 changes and [original diagnosis](evaluation_pilot_root_cause_analysis.md) for preserved V1 findings.

## Automated checks actually run

- New V2 suite: **60 passed in0.62s**.
- Full suite: **868 passed in18.58s**; original808 tests retained, including human-decision, MapTo/readiness and workbook protections.
- Historical development smokes:19 retrieval,11 scoring,12 Mock extraction with database verification,6 candidate review = **48 PASS**.
- Nine preserved Candidate Review V2 replays **PASS**, not new model observations.
- Setup with original source hashes: **19 PASS**.
- Strict SDK schema serialization and intercepted HTTP/shared-transport/local-ledger tests **PASS**. They are not actual endpoint-acceptance evidence.
- Full verification includes original failed-domain/no-retry, duplicate, spending, scope and safety regressions. No general partial-response recovery was enabled.

Reproduce: .venv/bin/python -m pytest tests/test_semantic_extraction_v2.py -q and .venv/bin/python -m pytest -q. The exposed replay check uses local protected pilot captures and explicitly skips when unavailable; it never fabricates replacements. They are intentionally not distributed as ordinary test fixtures.

## Fresh development regressions

Fresh Synthetic Analyte Delta inputs and clearly labeled synthetic candidates exercise actual services without using pilot answers or pretending to be official rows. Tests cover:

| Area | Actual tested behavior |
| --- | --- |
| Known/null | Explicit null and placeholder-known values rejected |
| Unknown | No-support unknown passes; anchored uncertainty remains unknown |
| Absence | Actual null/empty referenced structurally; fabricated quote property forbidden; false absence blocked |
| Applicability | Unknown applicability preserves core discovery information, blocks eligible shortlist |
| Contradiction | Both assertions preserved; conflicted axis withheld; no confirmed candidate conflict manufactured |
| Anchors | Invalid field enums, wrapped/composite/fabricated quotes, unsupported interpretation, omitted modifiers and negation safeguards |
| Scope | Wrong citation track rejects envelope; cross-track/unverified both scope withheld; original source metadata cannot be altered silently; explicit other-track assertions do not poison a scoped meaning, while unscoped opposition still blocks |
| Notices | Supported controlled advisories retain facts with recorded proof; material axis issues retain unrelated facts; global/unclassified/unsupported notices block |
| Provenance | Inferences remain inferred and cannot satisfy explicit core eligibility; stale tokens/source changes rejected |
| Review boundary | Production explicit confirmations required; V2 decision context rechecks report/provenance; no automatic acceptance or submission |
| Whole envelope | Invalid response produces bounded diagnostics but no comparison projection; strict snapshot types do not coerce malformed indices |
| Evaluation | A post-generation raw order/invalid codes retained without backfill; D uses unchanged raw query; exact versus approved-alias metrics separate |
| SDK | Native strict schema and8000-output request serialized on intercepted transport; temporary ledger only |

A synthetic-only fully supported case with legitimate unknown Method and verified applicability=no yields92 experimental points and a human-review shortlist through unchanged scoring. A fresh unknown-applicability case retains92 core points but has no eligible shortlist. These are software regressions, not official mapping recommendations, clinical validity or live-model accuracy.

## Original pilot replay — exposed evidence, no repair

All four archived raw outputs were read unchanged and revalidated under their original V1 contracts:

| Original task | Replayed V1 outcome | V2 interpretation of unchanged bytes |
| --- | --- | --- |
| EVAL-01/A | Same domain rejection: explicit/null Method | Rejected as old-format envelope; no migration |
| EVAL-01/D | Same domain acceptance | Rejected as old-format envelope; no migration |
| EVAL-09/A | Same UNKNOWN-support domain rejection | Rejected as old-format envelope; no migration |
| EVAL-09/D | Same UNKNOWN-support domain rejection | Rejected as old-format envelope; no migration |

The new version deliberately requires a new typed shape. These replays do not demonstrate V2 model improvement or clear the genuine source/quote defects in old captures. Analogous behavior changes are tested on fresh synthetic inputs, not silently transformed pilot outputs. Original four observations, accepted/failed statuses, raw proposals and metrics are unchanged.

## Prospective experimental readiness

evaluation/semantic_v2/protocol.json declares A-v2/D-v2, prompt/schema/validator/notice/metric versions,106 implementation pins, original freeze ID/binding, remaining25 tracks in exact predetermined order and separate fresh validation inputs/labels. No expected answer enters a provider request or simulated confirmation.

Only serialization/sizing occurred for the fifty remaining A-v2/D-v2 requests:

| Task | Complete conservative input bounds | Minimum headroom under16000 |
| --- | ---: | ---: |
| A-v2 |11,164–11,410 |4,590 |
| D-v2 |10,268–10,514 |5,486 |

The complete visible request includes instructions, original evidence, strict schemas and other wire fields plus1024 framing. All fit locally without truncation; exact tokenizer/server behavior is unmeasured. Output8000/low reasoning/snapshot unchanged. No final case was run through a live, Mock or intercepted provider. The three supplementary validation cases were only predeclared, not executed.

Protocol is prepared for owner review, not active authorization. V2 must remain separate from the exposed V1 pilot. Labels for fresh validation need review; candidate mapping-code references have not been invented. Both-track scope may remain unverified for unstructured prose and must not be cleared by a model category. A future reviewed live wrapper must bind these new hashes/conditions and persistent budget before any call; the V1 scope is closed.

## Preservation and completion checks

Original source/template/database, V1 prompts/contracts/schema/metrics, frozen references/history, initial B/C and14 safety episodes, historical Candidate Review evidence, real usage ledger and unknown$0.024 hold remain unchanged. Original94 execution pins,121 pilot pins and21 archived pilot files are rechecked; no historical result overwrite. Current ledger remains19 attempts/13success/6failed/0pending, known estimate$0.097035 plus$0.024 held; approved$5 remaining$4.878965. Both live gates false; Mock remains default. General application settings unchanged.

Final checks PASS: SQLite integrity/foreign keys;34 sensitive exclusions/untracked secrets; no broken dependencies; whitespace. All307 preexisting protected hashes matched before milestone updates; only implementation_plan.md/report_outline.md are subsequently amended intentionally. Original94 execution pins,121 pilot pins,21 pilot archive hashes,74 initial hashes and106 new protocol pins pass. Real ledger and .env/source/database hashes unchanged. Documentation/milestone updates are separate from protected implementation/evaluation evidence.

## Files and decisions

New production package: src/semantic_extraction_v2/ (__init__, contracts, validation, notices, review, service). New shared prompt: prompts/semantic_extraction_v2.txt. New evaluation package: evaluation/semantic_v2/ (A prompt, metrics, pipeline, preparation script, prospective protocol, separate validation inputs/source labels and two schemas). New tests: tests/test_semantic_extraction_v2.py. Created this validation document and semantic_extraction_v2_design.md; updated AGENTS, README, implementation plan and report outline.

Decisions within approved scope: parallel opt-in component instead of replacing V1; typed seven-reading union; finite controlled advisory codes; original-source scope preserved with fail-closed bounded parsing; mandatory new confirmation bindings; exact/equivalence diagnostics kept separate; partial salvage deferred; three supplementary source-fact cases pending owner review. No target-specific alias, scoring/retrieval tuning or fabricated human approval.

**Next action:** owner reviews V2 implementation, prospective protocol, scope limits and fresh source labels. Then separately authorize bounded V2 live verification with exact task/case/attempt grants. No V2 live calls, remaining-cohort/E execution, dependency installation, commits or pushes in this increment.
