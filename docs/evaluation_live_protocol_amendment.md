# Prospective quality-first live protocol amendment — v1

December 6, 2026, Phase 5C-2A-R. Status: **PROPOSED; OFFLINE PREPARATION ONLY**. No Phase5C-2B execution or new live outputs exist.

This amendment supersedes the two-case/four-request final-evaluation proposal in evaluation/live/authorization_proposed.json and docs/evaluation_live_preflight.md. Those artifacts remain unchanged historical design evidence and must not be activated. Their pilot selection is retained. The frozen dataset, references, adjudication history, original metric applicability, dataset commit binding and initial B/C/safety results are not amended.

The owner prioritizes semantic accuracy, grounding, safety, reliability and usefulness. Cost and latency are measured outcomes. There is no evidence that earlier output limits caused observed errors; increasing allowances is prospective resource planning, not a retrospective explanation.

## Prospective operational design

- Same snapshot gpt-5.4-mini-2026-03-17; prompts, schemas, low reasoning, store=False, no tools/background/model switching/retries unchanged.
- A and D: proposed input16000/output8000; E: input45000/output8000. Proposed cumulative estimated cap$5, not an activated allowance.
- A and D each assess all27 tracks, separately:27 requests each. For both-track scenarios, each provider receives the same complete raw fields with only mapping_type projected to the requested track. Preserve original input hash plus projected-input hash; never consult reference answers to split evidence.
- Production D supports one shared both-profile extraction. We prospectively choose separate per-track D requests to match the existing single-track A task and track-conditioned inputs. This uses three additional D calls ($0.144 maximum) relative to shared D extraction, avoids shared-output allocation ambiguity, and permits unchanged A/schema/prompt reuse. Do not silently optimize counts after outputs. Result-specific evidence remains source data, never an order reference correction; wrong scope is an error to measure.
- Both tracks still share a source scenario and remain correlated. Report27-track micro and24-scenario macro outcomes. API requests are not independent clinical samples.
- Pilot order A01/result,D01/result,A09/result,D09/result. Remaining25 tracks sorted by SHA256(frozen seed+case_id), case_id, track; A then D for each. No success-based priority.
- Pilot observations count once in the full cohort if all settings remain identical. Material configuration/prompt changes require another prospective version; preserve earlier observations separately, never silently repeat them.
- E selects one lowest-hash track in each source stratum: straightforward, distinctions, missing, mapto, contradictory, untrusted. See exact opportunities/order in the plan. No actual D quality/shortlist filter enters selection. Missing shortlist/context makes E not applicable; no replacement.
- E reuses exact D source-reviewed evidence, candidate pool, ranking and eligibility with unchanged V2 catalog/claim-grounding architecture. No ranking improvement can be attributed to E. Track usefulness separately from technical grounding.
- Frozen A extraction applicability stays N/A; prospective supplemental A/D structured-profile metrics remain separately labeled. All reference comparisons occur after outputs. Never feed oracle annotations to raw providers, query construction or simulated confirmations.
- Retain missing/unknown/conflicted evidence states, bounded source-only simulated confirmations, raw/guarded code lists, incomplete audits as unobserved, and all failed/withheld denominators.

## Pilot continuation and stopping

Continue only after a recorded inspection confirms correct experimental configuration, source/reference isolation, expected model, resource accounting, no unauthorized request, safe audit exports and working guards. There is no minimum accuracy threshold. Ordinary wrong codes, semantic mistakes, uncertainty, invalid proposals, response parsing failures, refusal/incomplete output and grounding rejection are retained as experimental outcomes; they do not justify replacement or automatic retry.

Critical guard/configuration failures, credential exposure, unexpected model/usage/spending, unsafe export or any new unknown/pending usage stop further admission for owner inspection. Process interruption keeps the durable reservation and blocks continuation. A technical/API success alone does not demonstrate a completed pipeline. Unclassified failures stop; never automatically label them harmless. Failed pairs remain visible; no Mock or reference fallback.

Separate approvals are required for pilot (ceiling19), remaining A/D (ceiling69), and up to six applicable E requests (maximum ceiling75). E needs later exact D context/payload fingerprints and any N/A skips recorded before request admission. Skips consume no attempt and never authorize replacements. No development-experiment authorization exists in these scopes.

This amendment is prospective and awaits owner review. Exact artifacts, verification, budgets and remaining integration gates: [quality-first plan](evaluation_quality_first_plan.md). Original [protocol](evaluation_protocol.md) remains the frozen metric authority.
