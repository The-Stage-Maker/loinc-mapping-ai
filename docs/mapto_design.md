# Official direct MapTo review — Phase 3B

December 5, 2026. AI-Assisted LOINC Mapping System. Educational decision support, not clinical validation.

## Local evidence and limits of interpretation

The available official local files are Loinc.csv, MapTo.csv, SourceOrganization.csv, the supplied license and laboratory submission template. No local release notes, Users' Guide or MapTo data dictionary accompanies them. No network lookup was performed under this offline authorization. MapTo has exactly LOINC, MAP_TO and COMMENT. The column direction, joined official records and project specification support displaying a direct source LOINC → MAP_TO target relationship for possible replacement investigation. They do **not** establish exact equivalence, a universal clinically approved replacement, reversibility, transitivity or a relationship-strength classification. Normative publisher semantics beyond the available local evidence remain unverified.

Observed release 2.83 has4,667 direct rows: DEPRECATED→ACTIVE3,694, DEPRECATED→DISCOURAGED75, DEPRECATED→TRIAL4, DISCOURAGED→ACTIVE893, DISCOURAGED→DISCOURAGED1. The presence of non-ACTIVE targets is a reason to retain independent status gates. Empty comments remain blank. A missing direct relationship is only a missing row for that source in this release, not proof that no alternative term exists.

The supplied local license was inspected. Raw field names/content remain unchanged; global attribution is retained and populated external copyright notices are retained/displayed. Licensed originals, the template and derived database remain local and ignored. No artifact redistribution, new license grant, RELMA Community Mapping access or endorsement is claimed.

## Architecture and bounds

`src/mapto.py` uses configured existing source/database paths and a parameterized SQLite read-only/query-only transaction. It validates the current import manifest/schema/release and source records. It inspects all relevant non-ACTIVE candidates in the already bounded original pool, with at most200 source candidates and200 total direct relationships. An over-bound result fails closed rather than silently truncating an investigation. No chains are followed. Multiple sources pointing to the same target produce separate raw relationships but one independently scored target record. Stable binary identifier ordering makes repeated results reproducible.

MapToReview preserves raw relationship fields (including future supplied columns), complete source/target official rows, candidate names/axes/status/release/ORDER_OBS/notices, imported source hashes, original-pool membership and source identifiers with no direct relationship. The local manifest/hash is provenance, not publisher authentication. Targets are evaluated as a separate OFFICIAL_DIRECT_MAPTO pool through the unchanged `score_pool`, confirmed profile, scoring configuration and rules. No source score, eligibility or ranking is inherited.

The relationship UI shows direct rows, source/target status, independently computed target points/coverage, hard conflicts, official axis differences and uncertainties. Eligible targets have a separate Human Mapping Review scope; they never silently enter the ordinary retrieval shortlist. Acceptance reuses the exact same independent report validation, ACTIVE-only shortlist restriction, rationale and deliberate confirmation. No AI provider is involved.

Original decisions bind the MapTo evidence fingerprint; target decisions also bind the relationship packet. Detached raw relationship snapshots are retained with human audit records. Parent profile/query/pool/release/policy or relationship changes invalidate affected decisions. Empty/unavailable lookups are distinguishable; unavailable/incomplete lookup blocks readiness. Manual acceptance of an otherwise eligible ordinary candidate remains possible when the extra lookup is unavailable, with that condition bound into the context.

## Actual potassium investigation

The preserved synthetic result profile is Potassium / MCnc / Pt / Ser/Plas / Qn, unknown Method and explicit supported non-distinguishing applicability. It was reused unchanged with recorded query `Potassium serum or plasma` and the actual local database. The ordinary pool has16 candidates, no eligible shortlist; this is not an exhaustive terminology search.

| Official record | Status | Axes (Component / Property / Time / System / Scale / Method) | Independent points / coverage | Eligibility |
| --- | --- | --- | --- | --- |
| 22760-3 — Potassium [Mass/volume] in Serum or Plasma | DISCOURAGED | Potassium / MCnc / Pt / Ser/Plas / Qn / blank |92/100;5/6 | Withheld by status |
| 2823-3 — Potassium [Moles/volume] in Serum or Plasma | ACTIVE | Potassium / SCnc / Pt / Ser/Plas / Qn / blank |72/100;5/6 | Withheld by PROP.MCNC_SCNC |

Actual direct row: LOINC=22760-3, MAP_TO=2823-3, COMMENT=''. Target already exists in the original pool. Source STATUS_REASON is blank; STATUS_TEXT says “No units are associated with this term - cannot verify validity”. Target STATUS_REASON/TEXT are blank. ORDER_OBS is Both for both; both external copyright notices are blank. Target re-evaluation: Component/Time/System/Scale MATCH; Property CONFLICT; Method UNKNOWN. No target is eligible and no replacement/assignment occurred. Source92 points were not inherited by target72. The relationship cannot override the confirmed Property conflict. Readiness also requires resolving other ordinary candidate uncertainties, completing bounded investigation and explicit human review; this result alone is not approval for a new term.

Actual normalized evidence: [potassium investigation](potassium_mapto_investigation.json). Reproduce using a NEW JSON path:

```sh
.venv/bin/python scripts/mapto_smoke.py --output /tmp/potassium-mapto-review.json
```

The script refuses existing outputs and source-directory writes; it checks database hashes and validates the relationship/scoring bindings. Development smoke evidence remains separate from independent evaluation.
