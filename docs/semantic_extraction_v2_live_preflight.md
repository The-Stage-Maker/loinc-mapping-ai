# Semantic Extraction V2: supplementary adjudication and live readiness

**Phase 5C-2R-F — December 6, 2026. Offline preparation complete; owner review required. No paid execution authorized.**

This report supersedes pending-reference/readiness statements in earlier V2 documents without rewriting their historical evidence. No fresh case was processed through a Live, Mock or intercepted model provider. The new controller is production-capable transport code, tested offline; actual V2 endpoint acceptance and measured model quality remain unverified. Streamlit still executes extraction V1.

## 1. Approved supplementary references

The owner explicitly approved these annotations before V2 outputs were observed. They are recorded separately in [supplementary_references_v1.json](../evaluation/semantic_v2/supplementary_references_v1.json), version `supplementary-fv2-reference-v1.0`, status `OWNER_APPROVED_SUPPLEMENTARY_ANNOTATIONS`. Full synthetic inputs and official-record evidence remain self-contained in the [owner packet](semantic_extraction_v2_owner_review.md). The manifest binds the raw input file, individual inputs, owner instruction, configured release and local source/database hashes. Owner adjudication is project review, not independent external clinical validation.

| Result case | Approved axes: Component / Property / Time / System / Scale / Method | Applicability and expected workflow | Reference use |
|---|---|---|---|
| FV2-01 | Lithium / SCnc / Pt / Ser/Plas / Qn / UNKNOWN | Explicitly non-distinguishing Method; preserve discovery, eligibility and actual human acceptance as separate stages | Discovery gold **14334-7**; contrast **3719-2** |
| FV2-02 | Vitamin B12 as supplied / MCnc / Pt / UNKNOWN / Qn / UNKNOWN | Applicability UNKNOWN; clarify and withhold eligibility; no invented specimen | No complete gold; **2132-9** conditional only |
| FV2-03 | Copper / CONFLICTED / Pt / Ser/Plas / Qn / UNKNOWN | Property resolved value null; retain source MCnc and SCnc assertions; applicability UNKNOWN; clarify and withhold eligibility | No single gold; **5631-7**, **14665-4** conditional alternatives only |

All five records were checked against the pinned LOINC 2.83 CSV and SQLite database: ACTIVE, ORDER_OBS Both, blank official Method and blank external copyright notice. Official Property distinguishes Lithium 14334-7 SCnc from 3719-2 MCnc, and Copper 5631-7 MCnc from 14665-4 SCnc. For 2132-9 the official Component is **Cobalamins**, with MCnc/Pt/Ser/Plas/Qn. Its display/related names support a Vitamin B12 search but do not establish an approved semantic Component alias. No target-specific alias was added.

Complete-reference ranking denominators are **[1, 0, 0]** across these cases. Conditional and contrast records never become accepted gold alternatives. A failed scheduled D observation retains its reference-bearing denominator; failure before retrieval is distinguished from an observed empty candidate pool. Original frozen references, raw inputs, pending-label file and earlier protocol remain unchanged.

## 2. Supported controller and isolation

`src/semantic_extraction_v2/live_provider.py` implements a genuine `LiveV2Provider` using the installed OpenAI SDK and shared OpenAI transport, reservation/settlement and bounded capture. It does not relabel `InterceptedProvider`. Construction is inert. The controller in `evaluation/semantic_v2/live_controller.py` requires explicit `semantic-extraction-v2.0` selection, a separately approved exact-scope authorization, transfer consent, intact pins and the expected ledger history before any request. Injected clients are restricted to explicitly labeled toy mode.

Only A-v2 and D-v2, the exact three result cases, task order, input hashes, canonical request fingerprints and expected attempt counters are admitted. Full prompt/schema/domain versions are bound. Requests preserve the approved snapshot, low reasoning, store=False, tools=[], background=False, 16,000 input bound, 8,000 output limit and zero automatic retries. There is no automatic model switching or Mock fallback. Condition E and the remaining 25-track cohort have no slots or authority.

The model receives only synthetic assay input and the shared task prompt/schema. Reference annotations and official candidate records are not sent. Reference hashes participate in integrity checks; annotation values enter measurement only after response validation and pipeline execution. Accepted extraction, raw A proposal order, invalid proposals, guarded proposals, source findings, notice proofs and downstream ranking are recorded separately. A rejected complete raw response can yield a diagnostic proposal list, never an accepted answer. Missing or truncated raw evidence remains unobserved, not zero errors. Assistant capture is bounded to 64 KiB and outcome/control exports to 4 MiB, with exclusive writes and symlink checks.

## 3. Exact prospective requests

The six complete serialized wires were sized without truncation. The bound is the existing conservative UTF-8 sizing proxy with 1,024 overhead allowance, not API-reported token usage or proof of endpoint acceptance. It includes schema, system instructions and user content. Every wire fits 16,000.

| Slot | Case/task (all result) | Input bound | Headroom | Prior attempts required |
|---|---|---:|---:|---:|
| 1 | FV2-01 A-v2 | 11,026 | 4,974 | 19 |
| 2 | FV2-01 D-v2 | 10,130 | 5,870 | 20 |
| 3 | FV2-02 A-v2 | 11,014 | 4,986 | 21 |
| 4 | FV2-02 D-v2 | 10,118 | 5,882 | 22 |
| 5 | FV2-03 A-v2 | 11,028 | 4,972 | 23 |
| 6 | FV2-03 D-v2 | 10,132 | 5,868 | 24 |

Canonical request fingerprints, in slot order:

```text
1792aade391149c204d864e7f74360dbd477be64ddbbab3bff73fed989faf249
a2c701cecbb3a7a42686fc8a21f91b23b7b40aef6021eb835f6b3fc3cde4e817
aa764860b5c2bf6177c6778c3b00e9fdd040ae143ae5ad43263c82f951620adc
b94ee963ca700a6c3a64d09ffd06ebd54666138cc5b652ca8e6f6cd85cf52ba9
be891a8eee470b015d49ba0b7f6ac11d44aa654505aec1634835c155b14ad0e9
3e25678a02751dfd6aec57fc4c7098a3e559d0e854c5ad1944784bf51f381040
```

The shared canonical fingerprint binds wire, schema, model, output limit, reasoning and task/prompt version; execution flags are additionally code-pinned. No diagnostic salt bypasses duplicate protection. Exact per-case input fingerprints and 121 code/prompt/schema/input/reference pins are in [live_preparation_v1.json](../evaluation/semantic_v2/live_preparation_v1.json).

Manifest SHA-256: `3d8b5ef31c99ac528f9a882ca960d756a8d21106aacefb3a990663b7088584c8`.
Preparation SHA-256: `2f318dcaa5cc935ef92089f7a38fdd407344c928f0cead27d28ea43f212d9bf7`.
The [proposed authorization](../evaluation/semantic_v2/authorization_proposed_v1.json) binds this preparation and remains **PROPOSED_NOT_APPROVED**, owner record null. No runtime authorization was installed.

## 4. Accounting, checkpoint and shutdown

The unchanged real ledger has **19 attempts: 13 success, 6 failed, 0 pending**. Known estimated usage cost is $0.097035; the historical unknown-usage reservation remains $0.024 held. Total accounted is $0.121035; remaining under the previously approved local $5 evaluation cap is **$4.878965**. These are local estimates/reservations, not an invoice.

Proposed six-slot reservation is **$0.048 each, $0.288 combined**, with a proposed cumulative ceiling **25 from 19**. Worst-case accounted total would be $0.409035 and remaining $4.590965. Funds are not execution permission. The actual general app settings remain ceiling15, $0.25, 8,000/4,000; the proposed evaluation-only settings object does not change them. Both real live gates remain false and Mock remains default.

The controller reuses the persistent ledger and atomic reservation, with exact previous-counter enforcement inside the transaction. Persistent slot claims and canonical duplicates prevent accidental repeats. A pending attempt, missing/unknown usage, inconsistent accounting, over-limit usage, missing/wrong returned snapshot, integrity/configuration failure, unsupported positive comparison or credential exposure stops the scope. Holds and counters are never reset. An ordinary invalid/refused/incomplete model response with known usage and correct snapshot is retained as an experimental failure and may continue in the predeclared order.

After slots1–2 an explicit **offline operational checkpoint** is required before slot3. It revalidates accepted snapshots, safety, known accounting, first21 ledger rows and durable outcome hashes. Its status is `OPERATIONAL_PASS_NOT_QUALITY_APPROVAL`; it does not impose a favorable quality threshold. Routine semantic errors are observations, not reasons to replace cases. Final and critical-stop closure records scheduled attempted/not-attempted slots; unobservable accounting is labeled unobserved.

Each execution restores both gates through finally cleanup; SIGINT/SIGTERM paths are tested. An offline shutdown action closes authority without deleting accounting. SIGKILL/power loss cannot guarantee finally execution: persistent pending/claims block continuation, and explicit offline shutdown is required before review. No automatic resume or retry is allowed.

## 5. Prospective outcomes and stop rules

Operational acceptance requires exact scope/model/version, correct accounting, no unsupported evidence in verified comparison, no unknown/conflicted state becoming supported known, no fabricated human approval, no automatic acceptance/export and disabled gates afterward. Exact values, unchanged approved equivalences, quote/meaning grounding, domain acceptance, discovery and eligibility are measured separately.

Quality expectations are FV2-01 supported core meanings, explicit supported non-distinguishing applicability and discovery of 14334-7; FV2-02 System/Method/applicability uncertainty, clarification and withheld eligibility; FV2-03 both opposing Property assertions, null resolution, clarification and withheld eligibility. Conflict measurement checks the actual MCnc/SCnc assertions and source anchors, not merely a CONFLICTED label. Inferred applicability does not satisfy the approved explicit requirement. No favorable pass-rate threshold, case replacement, response repair or failure exclusion is permitted.

These six observations must remain separate from V1 pilots, historical development smoke tests, intercepted tests and the remaining25-track cohort. If later used for remediation, they become development-informed evidence for that changed version. No clinical-validation claim follows from this small synthetic batch.

## 6. Actual offline verification

- New controller suite: **35 passed in 1.73s**; full suite **903 passed in 19.31s**, retaining the earlier868-test baseline.
- Generic synthetic toy inputs and isolated temporary ledgers only: strict native-SDK intercepted serialization, exact six-slot scope/order, first-pair checkpoint, unapproved tasks/grants, duplicates, wrong track/version/model and absent returned model, missing usage/held reservations, accounting bounds, interruption/closure, unsupported comparison, schema rejection and raw/guarded metric separation. No fresh validation input entered any provider.
- Historical regression scripts: **19 retrieval + 11 scoring + 12 extraction + 6 candidate-review = 48 cases**, all commands exit0. Nine preserved Candidate Review V2 replays passed. These are not new live measurements.
- Setup **19 PASS**, SQLite integrity/foreign keys passed, installed dependency compatibility passed; no installation. Sensitive-path checks cover38 paths, including proposed runtime authorization/checkpoint/outcome/closure locations.
- Original freeze94 execution pins, original V2 protocol106 pins, pilot121 pins/21 archived artifact hashes and initial74 B/C artifacts plus COMPLETE marker preserved. New preparation121 pins verified. Real source/database, ledger and .env hashes preserved. Protected increment-start inventory has374 files; only the two intentionally appended milestone/report documents are permitted to differ.

Original Loinc.csv SHA-256: `5de1463f0fe65d6c97867153b43151a07ce3f8c8a86de681f98e110008032aba`.
Database SHA-256: `a7bf7309b0ccb850efec659e67257ca9bd2a5c0d7ce10ab63ec81925179ad6fe`.
All five official source files, including the workbook template, remain unchanged. Hash equality establishes local preservation, not publisher authentication. Historical openpyxl/OOXML and Phase4 evidence remain intact; native Excel NOT TESTED, overall compatibility PARTIAL, milestone conditionally accepted.

## 7. Minimum final application integration plan

No broad UI redesign was performed. The existing Streamlit extraction interface still selects V1 Mock/OpenAI. V2 is now available through explicit programmatic services and the guarded controller, not end-to-end Streamlit. The following requires a subsequent approved increment:

1. Add an explicit extraction-version selector separate from provider mode; show actual component/prompt version on every result. Add labeled V2 Mock fixtures that reject unsupported/edited inputs. Never silently fall back to V1 or call intercepted output Mock performance.
2. Reuse V2 `service.extract/decode` and immutable source snapshots. Display known/unknown/conflicted values, observed absence and separate Method applicability; show notice proof, affected axis, severity and stage. Do not replace proof with a blanket reviewed checkbox.
3. Wire real human confirmations into the existing reviewed adapter. Any edit invalidates confirmations, notice proofs, retrieval/scoring/review contexts, decisions, MapTo/readiness and download availability. Already downloaded files cannot be revoked.
4. Reuse unchanged retrieval/scoring and V2 reviewed comparisons. Evaluation D uses raw component_hint, else local_name: use that evaluated query contract by default; record human query edits as a different workflow. Do not silently substitute the legacy UI query while claiming experiment equivalence.
5. Build Candidate Review V2 from the exact same V2 pool, rank, evidence and version context. The legacy review settings cap15/$0.25/4,000 output cannot be assumed compatible with scoped25/$5/8,000. A task-scoped review-resource adapter and tests remain necessary; this six-slot authorization must never authorize E.
6. Use the V2 decision-context helper to bind current evidence/proofs/version to existing DecisionHistory. Actual human acceptance remains a separate deliberate action; automated evaluation confirmations are not owner approval. Preserve MapTo direct-target investigation and separate human decisions.
7. Preserve new-term readiness policies: unknown/conflicted evidence alone cannot justify a new-term workflow. Only a current valid human decision and all existing readiness gates can reach protected DRAFT workbook generation. Reuse package/template/hash/download guards; V2-to-workbook end-to-end integration is not yet verified.
8. Add AppTests for version/provider selection, source edits/stale state, human decisions, Candidate Review, MapTo and protected draft generation before making V2 the final app configuration. Report the backend actually used. Any semantic behavior change requires a new version/protocol, not silent mixing of V1/V2 results.

## 8. Files, decisions and recommendation

New implementation: `src/semantic_extraction_v2/live_provider.py`; `evaluation/semantic_v2/{supplementary,fresh_guards,fresh_metrics,live_preparation,live_controller}.py`; the three new reference/preparation/authorization JSON artifacts; `tests/test_semantic_v2_live_controller.py`. Documentation: this report, AGENTS.md, README.md, implementation_plan.md and report_outline.md. Earlier uncommitted artifacts were preserved, not recreated or attributed to this increment.

Routine implementation choices made without further owner guidance: a separate exclusive runtime directory, explicit operational receipt after the first pair, reused canonical duplicate keys with no salt, returned-model absence as critical, failure-preserving denominators and versioned post-output supplementary metrics. These implement the approved boundaries, not new clinical equivalences or scoring rules.

Safe read-only commands (neither sends requests):

```bash
.venv/bin/python -m evaluation.semantic_v2.live_preparation
.venv/bin/python -m evaluation.semantic_v2.live_controller
.venv/bin/python -m pytest -q
```

**Recommendation: ready for owner review and a separate exact six-request authorization, not live execution now.** Remaining blockers are actual endpoint/quality verification, operational review of the proposed grant and subsequent UI integration. B12 naming and unresolved-scope limitations remain; no alias or scope inference was introduced. The remaining25-track cohort and E require separate decisions. No external network/API calls, spending, real ledger/configuration changes, dependency installations, commits or pushes occurred in this increment. Additional authorized calls remain **zero**.
