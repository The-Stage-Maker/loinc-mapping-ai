# Phase 1C comparison and scoring rules

Application: **AI-Assisted LOINC Mapping System**

Rules version: `conservative-v1`. Scoring configuration: `experimental-v1`.
Reviewed November 27, 2026. This is a classroom decision-support policy requiring
qualified human review, not an official LOINC mapping algorithm or clinical validation.

## Responsibilities

Retrieval finds a bounded possible pool. `semantic_comparison.py` compares axis
meanings; `hard_conflicts.py` identifies supported disqualifications; `scoring.py`
computes points and ranks without changing retrieval. `scoring_models.py` holds
typed audit records. Neither a score nor shortlist assigns/recommends a code.
The raw candidate, retrieval rank and original lexical score remain separate.
Phase 1B exposes no numeric BM25 score, so an unavailable lexical score stays null.

## Official basis versus project decisions

The following public documents were read for this phase:

| Source | Basis used here | Project implementation choice |
| --- | --- | --- |
| [Major parts](https://loinc.org/kb/users-guide/major-parts-of-a-loinc-term) | Six axes, optional Method, full axis identity | Full-field comparisons; dash/placeholders do not establish equivalence |
| [Structure FAQ](https://loinc.org/kb/faq/structure) | Component subparts include challenge/adjustment; System and Scale definitions | Preserve punctuation/modifiers; use a small bounded vocabulary and explicit incompatibility tables |
| [Mapping FAQ](https://loinc.org/kb/faq/mapping) | Methodless terms and method-specific reporting depend on clinical significance | Require explicit applicability evidence; limit distinct-method conflicts to a listed pair |
| [Property examples](https://loinc.org/kb/users-guide/examples-for-loinc-property-matching) | Property distinctions include concentration, rates, ratios and fractions | Only MCnc/SCnc is a coded property conflict in this initial catalog; units alone do not determine Property |
| [Time](https://loinc.org/kb/users-guide/major-parts-of-a-loinc-term/time) | Point versus interval semantics; actual collection duration need not uniquely identify a code | Compare confirmed semantic time codes, not clocks; never default missing Time to Pt |

Definitions have official backing. Specific alias/conflict tables, eligibility
policy, score weights, multipliers, coverage definition and tie-breaking are
**experimental project choices**. They are not official rules or exhaustive
terminology reasoning. The mapping FAQ's discussion of clinical source messages
does not authorize patient/internal data in this project; only synthetic cases
and official public data are used.

The version-controlled implementation table is `src/semantic_rules.json`.
Whole-name spelling alias Haemoglobin → Hemoglobin was also verified against the
official local 2.83 RELATEDNAMES2 for the previously verified Hemoglobin blood
record. Its complete name, axes, status and release are recorded in the Phase 1B
smoke evidence. Retrieval abbreviations such as Glu are not reused as semantic synonyms.

## Input evidence and comparison states

Each axis has a raw local value, explicit/inferred/unknown provenance, source and
supporting text. Unknown evidence has a null value. An inferred value needs a
rationale, not just its inferred conclusion. Manually entered explicit values are
reviewer assertions, not independently authenticated facts. Official candidate
values are never normalized in storage or overwritten in returned records.

| State | Meaning |
| --- | --- |
| MATCH | Complete identical axis value or a supported whole-field alias |
| COMPATIBLE | A specifically documented directional relationship applies |
| CONFLICT | Explicit evidence and a bounded rule establish incompatible meanings |
| UNKNOWN | Missing evidence or no supported relationship; neither equivalence nor incompatibility assumed |

Every comparison records its local evidence object, unmodified official value,
state, explanation, rule ID, rule-source references, policy basis and official
release/code/axis provenance. A potential incompatibility based on inferred local
evidence is UNKNOWN with an `INFERRED.UNCONFIRMED.*` rule, not a hard conflict.
Inferred equal values can earn points but stay visible and require confirmation.

## Rule catalog

| Rule family | Decision and limits |
| --- | --- |
| `EV.LOCAL_MISSING`, `EV.PLACEHOLDER` | Missing values, dash, XXX and unknown markers remain UNKNOWN; XXX is never a wildcard |
| `AXIS.EXACT_FULL` | Complete values must agree; preserve modifiers, ratios, fractions, challenge details and punctuation |
| `AXIS.WHOLE_FIELD_ALIAS` | Map complete values only, using the catalog; no substring/fuzzy match or suffix removal |
| `COMP.KNOWN_DIFFERENT` | Different simple components in the small catalog conflict only with explicit local evidence; unrecognized synonyms/modified components remain UNKNOWN |
| `PROP.MCNC_SCNC` | Confirmed mass/substance concentration mismatch is a conflict; no automatic conversion or inference from units |
| `TIME.DISTINCT_CODED` | Explicit Pt versus interval or distinct numeric coded intervals conflict. Actual 23-hour collection is not automatically recoded versus a 24H protocol |
| `SYS.UNSPECIFIED_BLOOD` | Generic blood is UNKNOWN, including against Bld; only explicit whole blood maps to Bld |
| `SYS.SER_PLAS` | Local Ser or Plas is COMPATIBLE with official Ser/Plas. The reverse cannot establish a fraction |
| `SYS.DISJOINT` | Listed whole-blood/fraction, urine, and CSF incompatibilities conflict. Serum versus plasma alone is conservatively UNKNOWN |
| `SCALE.DISJOINT` | Listed Qn/Ord, Qn/Nom and Ord/Nom pairs conflict. Numeric and positive/negative wording are not automatically converted into scales |
| `METHOD.METHODLESS_COMPATIBLE` | A recognized local method or explicit method-independent assertion can be compatible with blank official Method when explicit evidence says method is not distinguishing |
| `METHOD.REQUIRES_SPECIFIC` | A recognized explicit local method plus explicit clinically-distinguishing evidence blocks a methodless candidate |
| `METHOD.DISTINGUISHING_PAIR` | Initial distinct pair is PCR/Culture, conditional on explicit clinical-significance evidence. Other unequal method names are UNKNOWN |
| `METHOD.METHODLESS_UNRESOLVED`, `REL.UNESTABLISHED` | No safe rule available: clarify or require expert review |

All hard rules are bounded by the catalog and explicit evidence; unknown
relationships do not become hard conflicts. ORDER_OBS is not an axis gate.
Exact unchanged complex values can agree, but their internal substructure is not
parsed or simplified. Panels and dash-valued panel axes require separate expert
membership review because the needed membership evidence is not imported.

Official blank Method means methodless terminology, not a corrupt/missing field.
Missing local Method stays UNKNOWN even against that blank. It earns no points.
It may remain on a human-review shortlist only when explicit applicability
support says a method name is not required and all core axes are established.
An unknown **named** method does not receive that missing-name exemption.

## Score and coverage

For axes a, compute **weighted points = Σ weight[a] × multiplier[state[a]]**.
Maximum points are **Σ weights**. Defaults:

| Component | Property | Time | System | Scale | Method |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 30 | 20 | 10 | 20 | 12 | 8 |

MATCH = 1.0; COMPATIBLE = 0.75; CONFLICT = 0; UNKNOWN = 0.
These are provisional project design choices, not official LOINC rules.

Unknown axes are not dropped from the maximum, so sparse evidence cannot inflate
its score by shrinking the denominator. Report **compared axes / 6** separately:
MATCH, COMPATIBLE and established CONFLICT count as compared; UNKNOWN does not.
Coverage includes conflicts and therefore is not evidence of correctness.
Explicit/inferred compared-axis counts are also reported separately.

`config/scoring.json`, selected with SCORING_CONFIG_PATH, controls weights,
multipliers and a 3–5 item shortlist limit. Six finite nonnegative weights with
positive finite total are required. MATCH remains 1; CONFLICT/UNKNOWN remain 0.
No probability conversion or automatic approval cutoff exists. Changing maximum
weights can produce points out of a total other than 100.

## Eligibility, ranking and review

All scores are retained. The active pool is sorted by descending weighted points,
then compared-axis count, then original retrieval rank and code. Other statuses
are sorted separately. The shortlist contains up to five ACTIVE candidates with:

- No confirmed conflict, prior rejection or unresolved/inferred core axis;
- Five core axes explicitly MATCH/COMPATIBLE;
- An established Method relationship, or the supported missing-name exemption;
- No inferred method or unresolved panel/membership limitation.

There is **no score threshold**. Eligibility is a set of evidence conditions.
A high-scoring conflict remains excluded. A shortlist is for human review only;
`recommended_loinc` is always null, and human review is always required.

Rejected/withheld candidates retain their score and reasons. Non-ACTIVE terms
never enter the active shortlist. Identical search words can yield identical
lexical pools across order/result tracks, but profile and scoring records cannot
cross tracks. No eligible candidate in this pool does not establish that no
appropriate LOINC exists. Known Phase 1B retrieval misses remain unchanged.
