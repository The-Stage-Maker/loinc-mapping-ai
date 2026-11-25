# Phase 1B development retrieval validation

Application: **AI-Assisted LOINC Mapping System**

Subtitle: Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation

These are development smoke searches, **not the independent final evaluation**.
Expected targets are lexical retrieval checks, not clinically adjudicated mappings
for underspecified input. No accuracy percentage is claimed. Original target codes
and their six axes were programmatically checked against the validated official
local database before the targets were recorded in the smoke script.

## Verified development targets

Axes are Component / Property / Time / System / Scale / Method. No target below has
a populated external copyright notice. The original notice field is retained in
the JSON evidence, along with official DisplayName and LONG_COMMON_NAME.

| Code | Official LONG_COMMON_NAME | Six axes | STATUS | ORDER_OBS | Release |
| --- | --- | --- | --- | --- | --- |
| 2345-7 | Glucose [Mass/volume] in Serum or Plasma | Glucose / MCnc / Pt / Ser/Plas / Qn / (blank) | ACTIVE | Both | 2.83 |
| 14749-6 | Glucose [Moles/volume] in Serum or Plasma | Glucose / SCnc / Pt / Ser/Plas / Qn / (blank) | ACTIVE | Both | 2.83 |
| 2951-2 | Sodium [Moles/volume] in Serum or Plasma | Sodium / SCnc / Pt / Ser/Plas / Qn / (blank) | ACTIVE | Both | 2.83 |
| 718-7 | Hemoglobin [Mass/volume] in Blood | Hemoglobin / MCnc / Pt / Bld / Qn / (blank) | ACTIVE | Both | 2.83 |

## Actual searches

Measurements include normalization, database quick validation, SQL execution and
candidate conversion. They use this laptop's warm local disk cache; they are not
production latency guarantees. Counts are retrieved counts, not total matching
terms. All cases use result context; automated tests separately verify that order
and result contexts remain distinct and ORDER_OBS never filters either pool.

| Query | Strategy | ACTIVE / other | Expected target present / pool rank | Runtime ms |
| --- | --- | ---: | --- | ---: |
| `2345-7` | EXACT_CODE | 1 / 0 | Yes / 1 | 217.43 |
| `glucose` | FTS5_LEXICAL | 40 / 10 | No / — | 218.56 |
| `glucose serum plasma` | FTS5_LEXICAL | 40 / 10 | Yes / 2 | 228.24 |
| `glucose serum plasma mass volume` | FTS5_LEXICAL | 40 / 10 | Yes / 1 | 229.36 |
| `glucose serum plasma moles volume` | FTS5_LEXICAL | 48 / 2 | Yes / 1 | 220.26 |
| `sodium serum plasma` | FTS5_LEXICAL | 19 / 1 | Yes / 1 | 218.88 |
| `Na+ serum/plasma` | FTS5_LEXICAL | 21 / 2 | Yes / 1 | 220.07 |
| `hemoglobin blood` | FTS5_LEXICAL | 40 / 10 | Yes / 3 | 219.40 |
| `Hgb blood` | FTS5_LEXICAL | 40 / 10 | Yes / 3 | 218.50 |
| `Haemoglobin blood` | FTS5_LEXICAL | 40 / 10 | Yes / 3 | 220.25 |
| `dextrose serum plasma` | FTS5_LEXICAL | 0 / 0 | No / — | 221.78 |
| `"glucose" + serum/plasma` | FTS5_LEXICAL | 40 / 10 | Yes / 2 | 223.47 |
| `blood glucose` | FTS5_LEXICAL | 40 / 10 | — / — | 219.44 |
| `NEAR(glucose, serum) OR *` | FTS5_LEXICAL | 0 / 0 | — / — | 218.70 |
| `(empty)` | EMPTY_QUERY | 0 / 0 | — / — | 0.01 |
| `%_*!()` | EMPTY_QUERY | 0 / 0 | — / — | 0.00 |
| `zzznosuchsyntheticterm` | FTS5_LEXICAL | 0 / 0 | — / — | 218.75 |
| `glucose serum plasma mass volume` | LIKE_FALLBACK | 40 / 10 | Yes / 1 | 311.91 |
| `lucos` | LIKE_FALLBACK | 40 / 10 | — / — | 327.35 |

For the 17 nonempty search calls, mean runtime was
**232.49 ms**, range
**217.43–327.35 ms**.
Empty/symbol-only queries short-circuit without opening the database.

Full measured results, verified official fields, top ACTIVE/other-status records,
expansions, configured limits, UTC timestamp, source release, and before/after DB
hashes are in [retrieval_smoke_results.json](retrieval_smoke_results.json).
This file includes the required LOINC attribution and retained notices.

## Observed limitations

- Broad “glucose” retrieves 50 terms but misses the ordinary serum/plasma glucose
  development target in this bounded pool. Adding specimen/property wording brings
  the target into the pool. Neither query alone establishes a correct mapping.
- “dextrose serum plasma” returns zero: the current five search fields and small
  query alias map do not supply that lexical bridge. No semantic equivalence or
  absence conclusion is inferred.
- Default total cap is 50, including up to 10 reserved other-status slots. This
  intentionally preserves inactive examples but reduces ACTIVE slots when capped.
  Exact-code lookup bypasses that partition budget and returns at most one term.
- Multiword search requires every query token group. No typo correction, stemming,
  stopword removal, implicit prefix search, or automatic OR relaxation is performed.
- FTS5 uses whole-token matching, a lexical component-name tier, BM25 and code ties.
  Substring fallback uses the same tier, then name length and code; it can retrieve
  more partial words and has ASCII-only case folding. Its pool/order need not equal
  FTS5. It remains bounded and reproducible for the same database/settings.
- Punctuation is treated as separation, so user-supplied “OR”/“NEAR” are literal
  words, not advanced search syntax. Bracket/charge distinctions are lost in lexical
  search; later semantic review must preserve their clinical significance.
- A built database without FTS and a simulated unavailable runtime are tested.
  A second physical Python installation compiled without FTS5 was not exercised.

## Reproducibility and checks

- Original database is opened read-only; no schema changes/rebuilds are required.
- `scripts/retrieval_smoke.py` verifies target axes before running, reports misses,
  checks the database hash, and refuses to overwrite an existing report.
- This record remains outside evaluation/golden_cases.json. Future independent
  evaluation must not silently reuse development targets as a held-out test set.
- Test, source-integrity and Git-exclusion results are recorded in the implementation
  plan's Phase 1B completion section after final verification.
