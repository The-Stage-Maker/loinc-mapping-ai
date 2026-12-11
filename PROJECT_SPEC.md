You are my lead software engineer and AI application architect.
Help me build a complete, working capstone project named:
AI-Assisted LOINC Mapping System
Subtitle:
Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation
============================================================
1. PROJECT CONTEXT
============================================================
I must submit this project by December 18.
The required deliverables are:
1. A functional application with clear user interaction
2. An 8–10 minute recorded demonstration
3. A 4–6 page technical report
4. A clean and reproducible GitHub repository
5. A README with setup and execution instructions
6. No hardcoded secrets
7. Meaningful integration of at least three generative-AI techniques
I am developing this prototype on my personal laptop using ChatGPT Codex.
This is a classroom prototype, not a production clinical system.
The project must not contain:
- Patient information
- PHI
- Company test codes or mnemonics
- Internal company LOINC mappings
- Internal SOPs
- Internal SharePoint or Teams content
- Company credentials
- Millennium or Bedrock exports
- Client requests
- Production data
Use only:
- Official public LOINC release files
- Official public LOINC documentation
- The public LOINC laboratory submission template
- Synthetic laboratory tests created specifically for this project
Do not use the name of my employer in application data, screenshots, synthetic examples, code comments, documentation, or demo output.
============================================================
2. PROBLEM STATEMENT
============================================================
LOINC mapping is not simple name matching.
A laboratory test must be interpreted using six semantic dimensions:
1. Component
2. Property
3. Time
4. System
5. Scale
6. Method
Method may be blank when it is not a clinically distinguishing characteristic.
The user may need:
- An order-level LOINC
- A result/observation-level LOINC
- Both, analyzed as separate mapping tracks
The official LOINC ORDER_OBS field is supporting metadata. It must not be treated as a definitive rule by itself.
The application must help a user:
1. Enter information about a laboratory test
2. Convert the information into a structured semantic profile
3. Search real codes from the official LOINC release
4. Compare candidates across the six semantic dimensions
5. Explain why candidates match or conflict
6. Recommend human review rather than claiming autonomous approval
7. Detect when no defensible match exists
8. Prepare a draft new-LOINC submission workbook when necessary
The application must never invent a LOINC code.
All displayed LOINC codes must come from the local official LOINC dataset.
============================================================
3. CORE ENGINEERING PRINCIPLE
============================================================
Use code for retrieval.
Use generative AI for semantic interpretation and explanation.
Use humans for final approval.
The application must not send the entire LOINC database to the language model.
Use this pipeline:
Laboratory test information
    ->
Structured six-axis extraction
    ->
Local candidate retrieval
    ->
Deterministic filtering and scoring
    ->
Top 3–5 candidates
    ->
LLM semantic review and explanation
    ->
Human-review result
Possible final outcomes:
1. DEFENSIBLE_CANDIDATE
2. REVIEW_REQUIRED
3. INSUFFICIENT_INFORMATION
4. NO_DEFENSIBLE_MATCH
5. SUBMISSION_DRAFT_READY
Do not use a percentage confidence score unless it is derived from a documented deterministic formula.
Prefer explainable labels such as:
- Strong semantic candidate
- Potential candidate requiring review
- Insufficient evidence
- Semantic conflict
- No defensible match
============================================================
4. REQUIRED AI TECHNIQUES
============================================================
The application must clearly demonstrate at least these techniques:
A. Structured output
Use a Pydantic model so the LLM converts test information into validated JSON.
B. Retrieval
Search the official local LOINC release rather than asking the model to recall codes.
C. Prompt engineering
Use separate, focused prompts for semantic extraction and candidate review.
D. Workflow orchestration
Implement a clear multi-step workflow. It may be represented as service classes or lightweight agents. Do not add a complex agent framework unless it is genuinely necessary.
E. Document generation
Generate a review-ready new-LOINC request workbook from the public submission template when no defensible candidate exists.
Optional:
F. Small RAG knowledge base
Use only a short public mapping guide that we write from official LOINC documentation. Do not use any internal company document.
============================================================
5. TECHNOLOGY STACK
============================================================
Use:
- Python 3.11 or later
- Streamlit
- Pydantic
- pandas
- openpyxl
- SQLite with FTS5 if available
- RapidFuzz for lexical similarity
- pytest
- python-dotenv
- OpenAI Python SDK for optional LLM calls
Do not use a large framework unless needed.
The first implementation should remain understandable to a technical student and reproducible on a personal laptop.
The application must continue to provide deterministic search results if the LLM API is unavailable.
Create an LLM provider abstraction so the provider can later be replaced.
Example:
class LLMProvider(Protocol):
    def extract_semantics(self, assay_input: AssayInput) -> AssaySemanticProfile:
        ...
    def review_candidates(
        self,
        assay: AssaySemanticProfile,
        candidates: list[Candidate]
    ) -> CandidateReview:
        ...
    def draft_submission(
        self,
        assay: AssaySemanticProfile,
        search_record: SearchRecord
    ) -> SubmissionNarrative:
        ...
Implement:
1. OpenAIProvider
2. MockLLMProvider
MockLLMProvider must allow the app and automated tests to run without an API key.
============================================================
6. LOCAL FILES
============================================================
I will place these public files on my laptop:
data/loinc/Loinc.csv
data/loinc/MapTo.csv
data/loinc/SourceOrganization.csv
data/loinc/license.txt
I will also place the public submission template here:
templates/LoincLabSubmissionTemplate.xlsx
The code must detect missing files and display clear setup instructions.
Do not commit Loinc.csv to GitHub because it is large.
Include setup instructions telling users to download the current official LOINC release and place the required files in data/loinc/.
The application should detect or configure the LOINC release version.
If automatic detection is unreliable, support:
LOINC_VERSION=2.83
in the .env file.
============================================================
7. IMPORTANT LOINC.CSV FIELDS
============================================================
The official Loinc.csv contains fields including:
- LOINC_NUM
- COMPONENT
- PROPERTY
- TIME_ASPCT
- SYSTEM
- SCALE_TYP
- METHOD_TYP
- CLASS
- VersionLastChanged
- STATUS
- RELATEDNAMES2
- SHORTNAME
- ORDER_OBS
- EXAMPLE_UNITS
- LONG_COMMON_NAME
- EXAMPLE_UCUM_UNITS
- STATUS_REASON
- STATUS_TEXT
- COMMON_TEST_RANK
- COMMON_ORDER_RANK
- VersionFirstReleased
- DisplayName
- EXTERNAL_COPYRIGHT_NOTICE
Preserve official field names.
Never modify the meaning of LOINC fields.
Every displayed result must include:
- LOINC number
- Long common name or DisplayName
- Status
- Six semantic fields
- ORDER_OBS as informational context
- LOINC release version
If EXTERNAL_COPYRIGHT_NOTICE is populated, display a warning and retain the notice.
============================================================
8. MAPTO HANDLING
============================================================
MapTo.csv must be used to identify possible replacement codes for inactive or discouraged terms.
Do not automatically replace a code simply because a MapTo relationship exists.
A source code may map to more than one target based on semantic distinctions.
Display:
- Source code
- Target code or codes
- MapTo comment
- Target status
- Differences in Property, Time, System, Scale, and Method
- Human-review warning
============================================================
9. DATA MODEL
============================================================
Create Pydantic models similar to the following.
AssayInput:
- local_name: str
- mapping_type: Literal["order", "result", "both"]
- description: str
- component_hint: str | None
- specimen: str | None
- units: str | None
- result_format: str | None
- collection_timing: str | None
- method: str | None
- instrument: str | None
- reagent_kit: str | None
- typical_answers: list[str]
- supporting_notes: str | None
AssaySemanticProfile:
- component: str | None
- property: str | None
- time_aspect: str | None
- system: str | None
- scale: str | None
- method: str | None
- mapping_type: Literal["order", "result"]
- evidence: list[EvidenceItem]
- missing_information: list[str]
- ambiguities: list[str]
- extraction_warnings: list[str]
EvidenceItem:
- field_name
- extracted_value
- source_field
- supporting_text
- inference_type: Literal["explicit", "inferred", "unknown"]
Candidate:
- loinc_num
- long_common_name
- display_name
- component
- property
- time_aspect
- system
- scale
- method
- status
- order_obs
- class_name
- short_name
- related_names
- example_units
- version_first_released
- version_last_changed
- external_copyright_notice
- lexical_score
- semantic_score
- axis_results
- rejection_reasons
AxisComparison:
- axis_name
- local_value
- candidate_value
- result: Literal["match", "compatible", "conflict", "unknown"]
- explanation
CandidateReview:
- outcome
- recommended_loinc: str | None
- reviewer_summary
- candidates
- unresolved_questions
- requires_human_review: bool
- submission_may_be_needed: bool
============================================================
10. DETERMINISTIC SEARCH
============================================================
Build a local SQLite database from Loinc.csv.
Provide a CLI command such as:
python scripts/build_loinc_db.py
The script should:
1. Validate the required columns
2. Import the necessary LOINC fields
3. Create indexes
4. Create an FTS5 search table if supported
5. Record the LOINC release/version
6. Print row counts and validation results
7. Avoid loading the entire CSV into memory if unnecessary
Search should occur in stages.
Stage A: Broad lexical retrieval
Search:
- COMPONENT
- LONG_COMMON_NAME
- DisplayName
- SHORTNAME
- RELATEDNAMES2
Return approximately 50 candidates.
Stage B: Eligibility checks
Prefer ACTIVE terms.
Do not silently remove TRIAL, DISCOURAGED, or DEPRECATED terms. Put them in a separate review section if relevant.
Use ORDER_OBS only as a contextual preference.
Stage C: Six-axis scoring
Compare:
- Component
- Property
- Time
- System
- Scale
- Method
Suggested initial weights:
- Component: 30
- Property: 20
- System: 20
- Scale: 12
- Time: 10
- Method: 8
These weights must be configurable.
A clinically meaningful hard conflict should be able to disqualify a candidate even if the lexical score is high.
Initial hard-conflict rules:
- Different Component with no validated synonym relationship
- Quantitative versus ordinal/nominal mismatch
- Point-in-time versus 24-hour or other explicit interval mismatch
- Clearly incompatible specimen/system
- Mass concentration versus substance concentration mismatch
- Clinically meaningful method conflict
- Order-only versus observation-only conflict when the use context requires the opposite
Do not treat blank Method as a mismatch automatically.
Stage D: Candidate shortlist
Return the best 3–5 candidates for AI review.
Store why excluded candidates were rejected.
============================================================
11. SEMANTIC NORMALIZATION
============================================================
Create transparent normalization maps for common concepts, for example:
Specimens:
- serum -> Ser
- plasma -> Plas
- serum or plasma -> Ser/Plas
- cerebrospinal fluid -> CSF
- whole blood -> Bld
- urine -> Urine
Result format:
- numeric -> Qn
- detected/not detected -> Ord, often associated with PrThr
- positive/negative -> Ord, often associated with PrThr
- free text -> Nar
- unordered category -> Nom
- graded category -> Ord
Time:
- spot/random -> Pt, unless test evidence indicates otherwise
- 24-hour -> 24H
Property clues:
- mg/dL, mg/L -> possible MCnc
- mmol/L, mol/L -> possible SCnc
- detected/not detected -> possible PrThr
These are candidate-generation heuristics, not final mapping rules.
All such inferences must be labeled as inferred rather than explicit.
Do not falsely claim that units uniquely determine Property.
============================================================
12. AI PROMPT: SEMANTIC EXTRACTION
============================================================
Create a version-controlled prompt file:
prompts/semantic_extraction_v1.txt
The extraction prompt must tell the model:
- Return only schema-valid structured data
- Never generate or recommend a LOINC code
- Extract only the six semantic dimensions and supporting evidence
- Distinguish explicit facts from inferences
- Mark unknown fields as null
- List missing information
- Treat Method as optional
- Do not infer serum from the generic word blood
- Do not equate test name similarity with semantic equivalence
- Do not merge order-level and result-level meanings
- If mapping_type is both, create separate semantic profiles
- Identify conflicts between specimen, units, result format, timing, and method
- Ask for clarification rather than inventing missing information
Use low temperature or the most deterministic supported setting.
============================================================
13. AI PROMPT: CANDIDATE REVIEW
============================================================
Create:
prompts/candidate_review_v1.txt
The reviewer prompt receives only:
- The assay semantic profile
- Evidence
- The top 3–5 real retrieved candidates
- Deterministic comparison results
It must:
- Compare candidates axis by axis
- Respect deterministic hard conflicts
- Never introduce a code not present in the candidate list
- Explain why rejected candidates were rejected
- Clearly separate facts from interpretation
- Prefer escalation over forced matching
- Return structured output
- State that the result requires human approval
The model must not override a hard conflict unless it explicitly marks the case as REVIEW_REQUIRED and explains the reason.
============================================================
14. APPLICATION USER INTERFACE
============================================================
Build a Streamlit application with these pages or tabs.
A. New Mapping Case
Inputs:
- Mapping type: Order, Result, Both
- Test name
- Test description
- Component hint
- Specimen
- Units
- Result format
- Collection timing
- Method
- Instrument
- Reagent kit
- Typical answers
- Supporting notes
Add buttons:
- Load Demo Case
- Analyze Semantics
- Find Candidates
- Reset
B. Semantic Profile
Show:
- Component
- Property
- Time
- System
- Scale
- Method
- Explicit versus inferred evidence
- Missing information
- Ambiguities
- User-editable corrections before searching
C. Candidate Comparison
Show 3–5 candidates.
For each candidate display:
- LOINC code
- Name
- Status
- Six axes
- Order/Observation context
- Overall deterministic score
- Per-axis match, compatible, conflict, or unknown
- Rejection reasons
- AI explanation
D. Decision
Show one of:
- Defensible candidate ready for human review
- Potential candidate requiring expert review
- Insufficient information
- No defensible match
Always display:
This tool provides decision support only. Final LOINC assignment requires qualified human review.
E. New LOINC Request
Enable only when:
- No defensible match exists, or
- The user manually chooses to prepare a draft after reviewing warnings
Show:
- Missing submission information
- Candidate search summary
- Rejection reasons
- Draft request narrative
- Download button for completed Excel draft
F. About and License
Show:
- Project purpose
- Data source/version
- LOINC disclaimer
- Required LOINC attribution
- Privacy statement
- Prototype limitation
============================================================
15. NEW LOINC SUBMISSION WORKBOOK
============================================================
Use the public template:
templates/LoincLabSubmissionTemplate.xlsx
Never overwrite the original template.
Generate a new dated file under:
output/
Preserve:
- Worksheet names
- Existing headings
- Cell formatting
- Example sheet
- Formula and workbook structure when possible
Populate fields only when supported by user input or explicit derived evidence.
Do not invent:
- Submitter identity
- Organization
- Contact information
- Instrument details
- Reagent details
- Reference ranges
- Supporting references
- Example reports
Highlight:
- User-provided fields in light green
- AI-inferred fields in light blue
- Missing required fields in yellow
Add a reviewer summary sheet only if doing so does not alter the official submission sheets.
The reviewer summary should include:
- Prototype status: DRAFT
- LOINC release searched
- Search date
- Search strategy
- Candidate codes reviewed
- Rejection reasons
- Missing information
- Human-review requirement
- No patient data statement
Do not automatically submit anything to LOINC or Regenstrief.
============================================================
16. SYNTHETIC DATASET
============================================================
Create 15–20 synthetic cases.
Do not use company test numbers, mnemonics, descriptions, or internal examples.
Include:
5 straightforward matches:
- Serum/plasma quantitative glucose in mass concentration
- Serum/plasma glucose in molar concentration
- Sodium in serum/plasma
- Hemoglobin in blood
- A simple qualitative antibody test
5 ambiguous cases:
- “Blood glucose” with unspecified blood fraction
- Urine creatinine with unknown collection duration
- Antibody result with no specimen
- Molecular assay with unclear target
- Method with unclear clinical significance
3 order/result distinction cases:
- A metabolic panel order with individual analyte results
- A two-component antibody order
- A synthetic respiratory pathogen panel
3 no-match or submission cases:
- New synthetic biomarker without a defensible existing concept
- An unusual specimen and method combination
- A novel ratio interpretation
At least 2 invalid/conflicting cases:
- Units imply MCnc but user states SCnc
- Result format says numeric but scale is entered as ordinal
For known-match cases, expected LOINC codes must come from Loinc.csv.
Do not hardcode a claimed correct LOINC until the code and six axes have been programmatically verified against Loinc.csv.
============================================================
17. EVALUATION
============================================================
Create evaluation/golden_cases.json.
Implement:
python evaluation/evaluate.py
Measure:
- Structured-output schema validity
- Top-1 accuracy
- Top-3 recall
- Correct escalation rate
- Correct no-match handling
- Hard-conflict detection
- Hallucinated-code rate
- Average runtime
- LLM calls per case
Critical metric:
hallucinated_code_rate = 0
A hallucinated code means any code returned by the AI that was not retrieved from Loinc.csv for that case.
Save evaluation results to:
evaluation/results.json
evaluation/results.csv
Create one simple summary chart if helpful, but do not over-invest in visualization.
============================================================
18. SECURITY AND PRIVACY
============================================================
Implement these safeguards:
- No patient fields in the UI
- No PHI examples
- No upload of actual patient reports for the MVP
- No internal-company source files
- API keys loaded only from environment variables
- .env in .gitignore
- data_internal/ in .gitignore
- output/ in .gitignore if it may contain user-entered information
- No keys in logs, screenshots, or exceptions
- No raw prompt logging by default
- Clear warning that users should not enter patient data
Include:
.env.example
with placeholders only.
============================================================
19. LICENSING
============================================================
Include the required LOINC attribution in:
- README
- App About page
- LICENSE_NOTICES.md
Use this notice:
“This material contains content from LOINC (http://loinc.org).
LOINC is copyright © Regenstrief Institute, Inc. and the Logical
Observation Identifiers Names and Codes (LOINC) Committee and is
available at no cost under the license at http://loinc.org/license.
LOINC® is a registered United States trademark of Regenstrief
Institute, Inc.”
When displaying a LOINC code, include a corresponding display name.
Display term status and release version.
Retain applicable EXTERNAL_COPYRIGHT_NOTICE values.
Do not suggest that Regenstrief Institute or the LOINC Committee endorses this application.
Do not translate or modify official LOINC field names or official content.
============================================================
20. REPOSITORY STRUCTURE
============================================================
Create:
loinc-mapping-copilot/
├── app.py
├── README.md
├── LICENSE_NOTICES.md
├── requirements.txt
├── .env.example
├── .gitignore
├── pyproject.toml
├── prompts/
│   ├── semantic_extraction_v1.txt
│   ├── candidate_review_v1.txt
│   └── submission_draft_v1.txt
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── models.py
│   ├── loinc_loader.py
│   ├── loinc_db.py
│   ├── normalization.py
│   ├── search.py
│   ├── scoring.py
│   ├── mapto.py
│   ├── workflow.py
│   ├── submission.py
│   └── llm/
│       ├── __init__.py
│       ├── base.py
│       ├── mock_provider.py
│       └── openai_provider.py
├── scripts/
│   ├── build_loinc_db.py
│   └── verify_setup.py
├── data/
│   └── loinc/
│       └── README.md
├── demo_data/
│   └── synthetic_cases.json
├── templates/
│   └── README.md
├── evaluation/
│   ├── golden_cases.json
│   └── evaluate.py
├── tests/
│   ├── test_models.py
│   ├── test_loader.py
│   ├── test_search.py
│   ├── test_scoring.py
│   ├── test_mapto.py
│   ├── test_workflow.py
│   └── test_submission.py
├── output/
│   └── .gitkeep
└── docs/
    ├── architecture.md
    ├── report_outline.md
    └── demo_script.md
============================================================
21. TEST REQUIREMENTS
============================================================
Write tests for:
- Required Loinc.csv columns
- CSV import
- SQLite creation
- Candidate lexical retrieval
- ACTIVE status preference
- Component conflict
- MCnc versus SCnc conflict
- Pt versus 24H conflict
- System/specimen conflict
- Qn versus Ord conflict
- Blank Method handling
- ORDER_OBS informational behavior
- MapTo with one target
- MapTo with multiple targets
- LLM cannot return a code outside retrieved candidates
- Mock provider behavior
- Submission workbook generation
- Original template remains unchanged
- Missing public files produce useful errors
Aim for meaningful coverage rather than an arbitrary percentage.
============================================================
22. WORKING SCHEDULE
============================================================
Use this deadline plan:
By November 30:
- Repository setup
- CSV importer
- SQLite database
- Deterministic candidate search
- Basic Streamlit screen
By December 4:
- Structured AI extraction
- Candidate shortlist
- AI semantic comparison
- End-to-end happy path
By December 7:
- Human-review workflow
- Uncertainty and no-match handling
- MapTo handling
By December 10:
- New LOINC request draft
- Excel template population
- Download function
By December 12:
- Synthetic evaluation
- Metrics
- Defect fixes
December 13:
- Feature freeze
December 14–15:
- Technical report
- README finalization
December 16:
- Demo rehearsal
December 17:
- Final recording
- Fresh-install test
- Final ZIP
December 18:
- Submission only
Do not add these features before December 18:
- Production deployment
- Company data integration
- Millennium integration
- Bedrock integration
- SharePoint integration
- POB integration
- SNOMED integration
- LOINC Ontology
- Monthly release automation
- Automatic submission to Regenstrief
- Multi-user authentication
- Complex autonomous agent framework
Put them in Future Work.
============================================================
23. CURRENT TASK
============================================================
Start with Phase 0 and Phase 1 only.
Do not attempt to implement the entire system in one response.
First:
1. Inspect the current working directory.
2. Determine whether a repository already exists.
3. Create the repository structure.
4. Create a virtual environment setup plan.
5. Create requirements.txt and pyproject.toml.
6. Create .gitignore and .env.example.
7. Create the Pydantic data models.
8. Create scripts/verify_setup.py.
9. Create scripts/build_loinc_db.py.
10. Create tests for the data models and CSV column validation.
11. Create a minimal Streamlit app that verifies whether the required LOINC files are present.
12. Run the tests.
13. Report exactly what was created, which tests passed, and what remains for Phase 1.
Before making major architectural changes, explain the proposed change briefly.
Do not stop after showing code snippets. Create the actual files in the repository and run the available tests.
If an expected file is missing, do not fabricate it. Create a clear placeholder README and tell me exactly where I should place the file.
Use clean, typed, modular Python.
When you complete the current task, give me:
- A concise completion summary
- File tree
- Commands to run
- Test results
- Any blockers
- The exact next prompt I should give you to continue with Phase 1

Codex 실행 전에 권장 폴더
Plain Text
Projects/
├── loinc-source-files/
│ ├── Loinc.csv
│ ├── MapTo.csv
│ ├── SourceOrganization.csv
│ ├── LoincLicense_5.8.txt
│ └── LoincLabSubmissionTemplate.xlsx
│
└── loinc-mapping-copilot/
Codex가 repository structure를 생성한 후 직접 다음 위치로 복사하면 됩니다.
Plain Text
loinc-mapping-copilot/
├── data/loinc/
│ ├── Loinc.csv
│ ├── MapTo.csv
│ ├── SourceOrganization.csv
│ └── license.txt
└── templates/
└── LoincLabSubmissionTemplate.xlsx

이 프롬프트 사용 방법
1.	빈 프로젝트 폴더를 만듭니다.
2.	해당 폴더에서 Codex를 실행합니다.
3.	위 Master Prompt 전체를 붙여넣습니다.
4.	Codex가 Phase 0과 Phase 1의 초기 구조를 생성하게 합니다.
5.	작업이 끝나면 Codex가 제공하는 next prompt를 사용해 계속 진행합니다.
6.	한 번에 전체 앱을 만들라고 하지 말고, 테스트가 통과하는 작은 단계로 진행합니다.


============================================================
24. PERMANENT PROFESSIONAL COMMUNICATION REQUIREMENT
============================================================

## Professional user communication standard
- Write every user-facing feature for laboratory terminology mapping professionals, not software developers. Explain what the result means, why it matters and what action is needed. LOINC terminology is appropriate; software implementation terminology is not.
- Keep recommendations, meaningful differences, material uncertainty/incompatibility and safety limitations visible in the primary workflow. Never soften UNKNOWN into compatibility or hide a confirmed conflict.
- Use the shared professional presentation helpers to explain actual validated facts and comparison outcomes. Never directly render raw internal comparison, validation, eligibility or readiness messages in the primary interface. No case-specific scripted clinical explanations.
- Use optional supporting details for original source quotations and expanded comparisons. Keep rule IDs/descriptions, alias tables, JSON, fingerprints, provider metadata and implementation details exclusively in Advanced Diagnostics. Generated internal decision summaries are not professional explanations.
- Audit all affected screens and add presentation-contract tests for supported/current/alternative candidates, unknowns, contradictions, failures and new-term preparation whenever user-facing features change. Test semantic distinctions and safety information as well as absence of developer-language leaks. This standard applies to all new user-facing work; preserve historical reproducibility.

- Expand reviewed official LOINC notations into readable descriptions while preserving the complete raw value/modifiers; use official local resources or authoritative documentation, and link unexplained values rather than guessing. Show requested scope, official intended use and their alignment without implying unimplemented scope-based ranking. Distinguish absent source evidence, contradictions, confirmed incompatibility and relationships the system cannot establish despite both values being present. Request clarification only when additional information could meaningfully change the decision; never ask users to re-enter information solely to compensate for a comparison limitation.


## Approved final-product intended-use ranking refinement
For capstone-scope-workflow-v2 only, scope-suitable-tiebreak-v1 orders fully suitable candidates by unchanged semantic points and compared-axis coverage before preferring Order/Both for Order or Observation/Both for Result. ORDER_OBS alone never excludes a candidate or establishes a hard conflict; missing/unsupported values remain unchanged. This supersedes the original intended-use hard-conflict suggestion in Section 10. Preserve historical evaluation conditions and reports. Both uses independent current-code inputs, comparisons and human decisions. This ranking-only refinement makes no retrieval-coverage claim. See docs/phase6d_scope_prioritization.md.


## Permanent evidence / notice / approval separation
Under evidence-notice-lanes-v1, independently validated semantic facts must not be erased solely because model notice prose is unfamiliar. Preserve original provenance/quotes and separate localized evidence withholding, controlled source-proven advisories, unresolved material/unclassified concerns and genuine response-wide integrity failures. Unverified prose cannot add facts or approve a mapping; unresolved concerns block final acceptance/draft authority independently of provisional scores/discovery. A bounded advisory catalog may carry current suitable candidates and all unresolved concerns without clearing them. Preserve fail-closed whole-envelope/source integrity and all clinical/eligibility/human safeguards. Do not regress to phrase-specific vocabulary expansion or conflate a blocked approval with missing supplied evidence. Regression-test captured real development failures alongside contrasting safety cases; offline replay is not new Live or independent evaluation success. See docs/phase7b1r_notice_disposition.md.


## Separately versioned Phase8A usability condition
`capstone-source-resolution-v5` (`app_capstone_resolution.py`) adds source/comparison-bound notice resolution without altering frozen final-v4. Adequately supported cases require information entry, recommendation/difference review and one deliberate final mapping decision, with no per-axis confirmations or routine written rationale. Automatically resolve only demonstrably satisfied complete constraints; never infer harmlessness from prose wording, model confidence or absence of errors. Preserve unresolved arbitrary prose for actual source-grounded human review, reuse existing quotations and record exceptional focused findings separately. Evidence failures, contradictions, unknowns, clinical eligibility and response-wide integrity remain substantive safeguards. Distinguish recording a need for information/investigation from mapping acceptance or new-term authority. Preserve all historical/frozen results; development replays and synthetic interaction checks are not independent evaluation or measured professional productivity.
