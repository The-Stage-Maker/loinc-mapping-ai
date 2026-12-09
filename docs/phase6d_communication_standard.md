# System-wide professional communication standard

December8,2026. Presentation-only update to `app_capstone.py`'s rendering services. No new workflow, clinical rule, model, prompt or scoring change.

## Application-wide audit and corrections

| Area | Finding | Correction |
| --- | --- | --- |
| Test Information and source validation | Fixture/playback, provenance and implementation-oriented instructions; generic source failures | Plain Demo instructions, actionable name/component/source/link guidance, and optional specialist labels |
| Analysis status and failures | Authorization internals and generic developer language | Explain approval/unavailable/already-used states, what failed and the available next actions; preserve no automatic retry |
| Recommended candidates | Raw alias-table/comparison messages and repeated explanations | Shared fact-driven explanations, compact six-characteristic table, and optional quotations/expanded comparisons |
| Existing mapping | Mixed generic retention/conflict/unknown messaging | Separate supported retention, confirmed differences, insufficient agreement and non-ACTIVE status, using existing classification |
| Alternatives and unsuitable terms | Raw eligibility/rejection strings and repeated warnings | Show relevant unresolved characteristics, confirmed conflicts, Method requirements and code status in professional language; retain full internal records in diagnostics |
| Missing information and contradictions | Internal field names and raw validation labels | Name the affected characteristic, show contradictory source meanings, explain why selection is blocked and what evidence must be resolved |
| Final decisions | Internal outcome enums and generated fingerprint-heavy summaries | Describe the actual recorded selection/retention or investigation decision; keep the original receipt/summary in diagnostics |
| New-term preparation/download | Readiness identifiers exposed directly | Translate each blocker into an evidence, investigation, MapTo, decision or template action; keep generation disabled under the same conditions |
| Evidence and diagnostics | Original sources, model metadata and JSON mixed together | Distinct optional evidence/details and Advanced Diagnostics; internal records remain available rather than being deleted |

`src/capstone/presentation.py` is the shared display-only layer, extending the existing presentation classification utility. Ordinary candidates and official MapTo target comparisons use it. No raw `comparison.explanation`, `review_reasons`, validation identifier or readiness blocker is directly displayed as a primary explanation.

The primary view retains official code/name/status/release, experimental points and their limits, material uncertainty, confirmed incompatibility, Method identity versus applicability, source-based inference labels and final human responsibility. The comparison labels remain distinct: **Same meaning / Compatible / Not established / Disagrees**. “Compatible” explicitly does not mean identical; missing information does not become a conflict or a reason to request a new term. Confirmed conflicts and non-ACTIVE status remain exclusionary under the unchanged services. The optional evidence section includes the exact supplied quotations; the table shows official axis values with display-only wording expansions where useful. No official stored value is altered and no case-specific recommendation text is scripted.

Primary material warnings identify unresolved source interpretation/scope, unknown characteristics and actual conflicting source meanings. Full unresolved AI concern text is available as unverified supporting detail; it cannot grant eligibility. Developer-only rule descriptions, aliases, raw comparisons/findings, provider/prompt metadata, JSON, fingerprints and generated internal decision summaries are under Advanced Diagnostics. Generic professional fallbacks explain unresolved requirements rather than exposing an unknown internal identifier or inventing its meaning.

## Permanent product requirement

AGENTS.md and PROJECT_SPEC.md now require professional language for laboratory terminology mapping users, result/implication/action explanations, separation of primary information/supporting evidence/developer diagnostics, visible material uncertainty and safety limitations, shared fact-driven presentation helpers and presentation-contract tests for future user-facing features. Existing historical applications and their reproducibility evidence are preserved.

## Actual regression evidence

**46 targeted and affected tests passed in30.55seconds**:

```sh
.venv/bin/python -m pytest tests/test_professional_presentation.py tests/test_capstone_app.py tests/test_capstone_demo_loading.py tests/test_capstone_interactions.py tests/test_capstone_live.py -q
```

The23 new presentation-contract cases cover all four comparison states, a non-Glucose component, supported candidates, existing retention/disagreement and alternatives, non-ACTIVE status, unknown Property, contradictory source values, source/analysis/setup failures, every readiness-blocker family, and the actual new-term workspace with generation still blocked until substantive checks pass. The tests traverse primary rendered content separately from evidence expanders and Advanced Diagnostics, reject developer-language leaks/JSON outside diagnostics, and verify that clinically important distinctions remain visible. Existing affected regressions cover the sample-loader client-state fix, successful decisions, stale-state/correction withdrawal, protected draft download, interaction accounting and prospective Live controls. Presentation-related assertion text was updated to the new professional wording; safety assertions were retained.

The full suite was not repeated, as requested. These are Streamlit AppTests and offline contract checks, not actual browser/accessibility certification, clinical validation or a productivity study. Previous full-suite and Demo-fix results remain historical evidence, not new full-suite results.

## Preservation and scope

The rendering layer changed; `src/capstone/live.py` only adds the new presentation file to its execution-binding file list. No authorization, reservation, retry or transport logic changed. This mechanical manifest extension ensures future exact permissions cover the presentation dependency. The [new presentation binding](phase6d_communication_binding.json) and [verification record](phase6d_communication_verification.json) preserve rather than replace historical bindings;192files are pinned. All179historical pins and original data/runtime hashes pass.

The real ledger remains30attempts/24success/6failed/0pending, known estimated$0.15110625 plus$0.024historical hold, remaining$4.82489375. Both Live gates remain false; no active grants, new requests or spending. Official data/database, scoring/semantic services, historical applications, frozen evaluation and attempt30 records are unchanged. No dependencies, commits or pushes.

Remaining limitations: professional explanations can only describe the existing validated relationships; they do not establish new clinical equivalences. Unrecognized requirements remain blocked with an actionable generic explanation and technical detail available separately. Original evidence and unverified AI concern prose may contain technical words, but are explicitly quoted supporting material, not application-authored recommendations. Detailed developer records intentionally retain technical terminology inside Advanced Diagnostics. Actual browser visual/accessibility assessment was not performed. No further owner technical debugging or repeated wording audit is requested. Stop for owner review.
