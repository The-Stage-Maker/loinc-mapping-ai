# Technical report outline (planned)

4–6 pages: problem and boundaries; architecture and AI techniques; official-data provenance; evaluation design and measured results; limitations, privacy, licensing, and future work. Independent evaluation results are not yet available; Phase5A provides a proposed protocol only.


## Required Phase4 limitation disclosure

The final technical report must state that Phase4 was **CONDITIONALLY ACCEPTED for the educational capstone**: programmatic workbook verification PASS (existing673-test baseline), owner-reported Apple Numbers opening and visible Submission-field review PASS, native Microsoft Excel compatibility NOT TESTED, overall compatibility PARTIAL. No additional manual spreadsheet testing is required for this milestone.

The owner observed the intended visible field placement and DRAFT notice; Component text was clipped. Screenshots did not establish complete cell contents, all worksheet structures, comments, print layout or native Excel compatibility. Distinguish these limited owner observations from independent programmatic OOXML checks and from clinical validation. The accepted limitation remains disclosed; do not upgrade compatibility to PASS or imply submission approval. Source record: docs/workbook_validation.md. This is a reporting requirement, not Phase5 implementation or independent evaluation evidence.


## Planned evaluation section (Phase5A design)

Follow [evaluation_protocol.md](evaluation_protocol.md), pending owner review. Within the4–6-page limit, allocate approximately one page to design/results and half a page to limitations; detailed definitions and artifacts remain linked in the repository.

- State RQs and the24-scenario/27-track proposed cohort, annotation review status, source verification, leakage controls and frozen manifest. Report actual final counts if later approved construction changes them.
- Separate oracle-profile B/R0 component results from raw-input A/C results; describe terminology access and source-only simulated confirmations. Never call simulations expert review or combine Mock/replay/history with live accuracy.
- Report axis/evidence metrics, Recall@50, Top1/Top3/MRR with multiple-reference rules, raw/guarded code/claim violations, escalation and safety opportunities, failures and N/A denominators. Pair review usefulness with C-minus-review; grounding acceptance alone is not added usefulness.
- Give model/version, token usage, timing, estimated cost and unknown reservations. Current15-attempt ceiling is exhausted; live evaluation is unapproved and may remain NOT MEASURED. A requires a new guarded task. Do not invent a three-way live comparison.
- Preserve limited incremental development RAG usefulness, small synthetic-sample/annotation limitations, session-local history and the Phase4 compatibility disclosure below. Existing673 passing tests are implementation verification, not independent clinical validation.

Keep initial frozen results separate from any later fixes/reruns. No independent dataset or experiment was created/executed in Phase5A.


## Phase5B preparation update (no final results)

Use owner-approved A–E names: A raw LLM-only, B deterministic raw lexical, C reference-profile component scoring, D Hybrid without review, E Hybrid with review. Report the actual24-scenario/27-track candidate allocation; references are author-verified,21 tracks await adjudication. Describe27 direct official-record checks/5 relationships as annotation verification, not retrieval performance. Keep construction leakage checks and toy arithmetic separate from final accuracy. Cite evaluation_construction.md and candidate manifest. No final evaluation has run; do not populate a results table from regression tests. Owner adjudication is project-owner review, not external clinical validation. The small live design remains unapproved and the15-attempt ceiling exhausted. Preserve Phase4 conditional acceptance/native Excel disclosure and session-local history limitations.


## Current Phase5B adjudicated preparation

Use revision0.2 and the authoritative A–E/applicability protocol. Report24 scenarios/27 tracks,15 semantic-reference tracks,12 without established codes and0 multiple-reference tracks (prospectively approved deviation). References are author-verified and project-owner-adjudicated before outputs, not independent external clinical validation.09/12 distinguish semantic discovery from eligible acceptance. Original0.1 history/leakage corrections are preserved.14 future safety specifications are not measured results. Preparation is FREEZE-READY pending actual owner commit/binding; no final evaluation run or live performance figure exists. Preserve source/unknown/method-policy distinctions, paired review usefulness limits, native ExcelPARTIAL and session-local history limitations.


## Initial offline evidence now available — Phase5C-1

Use docs/evaluation_offline_results.md and sanitized evaluation_offline_summary.json. Bound baseline4c7e944f0214f4a5d672527f9db4a0e4aede35a8 and separately hash-pinned uncommitted wiring/freeze provenance. Report24 scenarios/27 tracks,15 reference-bearing;B/C27 each, no failures. Both Recall@50=11/15; B Top1/Top3=1/15 andMRR@5=.08; C oracle discovery11/15, eligible9/15. C has privileged structured inputs, so no causal reranking or AI-extraction claim. Four reference misses from both-track raw-name queries, expected09/12 clarification withholding, source clarification10/10 and broader escalation15/16; all14 guard episodes passed. Include raw numerators/denominators, scenario macro, candidate versus assignment distinction, no live-model results/usefulness measurements and native ExcelPARTIAL.735 tests are implementation evidence, not model accuracy. Preserve initial misses/wording/MapTo endpoint limits; no post-result tuning or Phase5D remediation performed.
