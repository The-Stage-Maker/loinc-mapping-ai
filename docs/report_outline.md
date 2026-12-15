> **Historical planning document.** The original content below does not represent the final application or evaluation status. See the [current README](../README.md) and [consolidated evaluation report](phase7c3r2_ad_evaluation_results.md) for the final implementation and frozen evaluation results.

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


## Phase5C-2A prospective live evaluation preparation

Cite evaluation_live_preflight.md and separate original B/C results from the two prospective A/D pairs01/result and09/result. OptionalE01 remains disabled. Describe source-only hash selection, fair evaluation-only A contract, raw/guarded outputs, D's unchanged raw query and AUTOMATED SIMULATED evidence confirmations. No actual expert approval or provider results exist for these pairs. Frozen A extraction N/A remains; prospective supplemental A/D profile metrics are separately labeled.

764 tests establish offline implementation checks, not endpoint acceptance or model accuracy. Four reservations$0.096 fit remaining estimate$0.14708350, but optional review$0.05175 is not guaranteed. D input headroom20/47 is narrow. Proposal19 is inactive, actual15/false gates/ledger unchanged; separate exact live approval required. Preserve frozen results and native Excel NOT TESTED/overallPARTIAL disclosure. No Phase5D remediation.


## Phase5C-2A-R prospective quality-first amendment

Supersede earlier two-case final-evaluation plan as historical evidence; preserve pilot01/09. Cite evaluation_quality_first_plan.md and evaluation_live_protocol_amendment.md. Plan27 A+27 D requests plus up to6 source-selected E reviews; separate track-specific both-scenario inputs remain correlated, report scenario macro and track micro. Same raw evidence, no reference corrections; E reuses exact D rankings and measures usefulness separately. Ordinary model errors are outcomes, critical safety/accounting failures stop. No causal claim that earlier caps caused errors.

Proposed resources A/D16000/8000,E45000/8000,$5 estimated cumulative cap, all inactive. Full A/D sizes7254–8389 fit; exactE unobserved. Maximum new$3.0105 and cumulative$3.11341650 leave$1.88658350. Separate pilot19/remaining69/review75 ceilings require exact owner scopes; actual15/$0.25/falsegates/ledger unchanged.797 tests are implementation evidence, not model accuracy; no new live results. Keep original B/C results and all methodological/native Excel limitations. Token-budget sensitivity remains a separate optional development design, never repeated final-cohort observations called independent validation.


## Phase5C-2B-1 actual pilot evidence

Cite evaluation_quality_first_pilot_results.md and sanitized summary. Four actual requests, allHTTP200/completed, onlyoneacceptedprofile/threeevidence-domainfailures. Distinguish APIconnection/JSONcompletion from usablepipelineoutcomes and clinicalcorrectness. RawAreferencecodes2/2 are diagnostic recoveries from rejected profiles; acceptedA ranking0/2. DTop1/Top3=0/2, Recall50=1/2, eligible0/2; originalB/C unchanged, never pooltwo pilotswith27offline tracks. Dknownaxis1/10 exact-value metric is representation-sensitive, not proofnaturalphrasesareclinicallywrong. Preserve failed denominators and AextractionN/A/supplemental distinction.

Measured5000input/3193output/840reasoning included/0cached; costestimate$0.01811850, not bill. Eachrequestfitsoldlimits, so no controlled evidence of resource-driven qualitygain. Ledger19/13success/6failed/0pending, historicalunknown$0.024held; approved5remaining$4.878965. Gatesfalse/Mockdefault/closedscope/noadditionalcalls.808tests and protectedhashchecks are softwareverification, notclinicalvalidation. Include one-timepilot reuseonlyunderunchangedconditions; ownerreview before remaining50, no Phase5D changes. Retain nativeExcel NOTTESTED/overallPARTIAL limitation.


## Semantic Extraction V2 remediation and prospective condition

Cite semantic_extraction_v2_design.md/validation.md. Known support, unknown explanations/observed absence and conflicting assertions are distinct; Method identity/applicability separate. Typed deterministic notice dispositions replace evaluation blanket suppression only in the new opt-in component; no invented human acknowledgement or whole-envelope salvage. Original V1 results and default workflow preserved. Candidate Review V2 is a different component.

868 tests (60 new),48 historical cases/nine preserved review replays/19setup/hash-integrity checks are offline software evidence, not new model accuracy. Exposed original pilot replays unchanged; remaining25-track A-v2/D-v2 condition has new schema/prompt/evidence/notice/metric versions and separate exact/approved-alias diagnostics. Do not pool with V1 pilots or claim wholly unseen/external clinical validation. Three fresh supplementary validation source labels await owner review. Both-track unproven source scope remains a limitation. No live results, spending, config/ledger changes or automatic authorization. Partial recovery deferred. Retain Phase4 native Excel NOT TESTED/overall PARTIAL disclosure.


## Phase5C-2R-F supplementary adjudication and offline controller readiness

Cite semantic_extraction_v2_live_preflight.md and separate approved supplementary manifest from original frozen references. FV2-01 discoverygold14334-7 only; B12/Copper conditional codes excluded from complete-reference denominators. Preserve naming uncertainty and contradictory Property assertions; owner labels are project adjudication, not external clinical validation.

903 tests (35 new) establish offline transport/controller verification, not endpoint acceptance or model quality. Six proposed A-v2/D-v2 slots with exact pins/size bounds fit16000; reservation$0.048each/$0.288combined, ceiling25 is inactive. Realledger19/known$0.097035/unknownheld$0.024 unchanged; gatesfalse/Mockdefault/no new calls. Separate first-pair operational checkpoint from quality judgments; preserve ordinary failures and denominator applicability.

Streamlit remains extractionV1. Production-capable V2 controller is available but unactivated; final version/mode/evidence/notice/human-confirmation/stale-state/review/MapTo/draft integration and end-to-end tests remain. Do not report V2 experiments as final UI behavior, pool with V1 pilots or imply remaining25/E authority. Local source/database/history preservation verified, no clinical-validation claim; Phase4 nativeExcel NOT TESTED/overallPARTIAL unchanged.


## Phase5C-2R-L actual supplementary V2 observations

Cite semantic_extraction_v2_live_results.md and sanitized summary. Six exact authorized calls,6HTTP200/completed/exactsnapshot/wire/domainaccepted,0eligiblemappings. V2unknown explanations accepted and CopperAconflictretained; globalnoticewithholdingstillerasedsupportedfacts, LithiumDaxesinaccurate/CopperDomittedopposition. Independentguardsblockedunsafecomparison; noassignment/newtermdraft. Aexactinvalidstrings6/8, noremovalofprefixes/repair.

OnlyLithiumgold: AguardedTop1/3=1/1(noteligibility),DTop1/3=0/1,Recall50=1/1,eligible0/1. B12/CopperrankingN/A. Known-axis exact/equivalence A3/13,13/13;D2/13,11/13 beforewithholding, notclinicaltruth. Document pinnedunknown/UNKNOWNapplicabilitymetricdefect;originalflagsintact,separatetypedstateaudit. Retainallfailures,nocontrolledV1/V2gainclaim, differentinputs.

10926input/5049output/2008reasoningincluded/3072cachedincluded,37.5921stransportlatency,newestimated$0.030915(notbill);actualeachfitsoldcaps,noqualitycausality. Ledger25/19success/6failed/0pending,unknown$0.024held,remainingapproved5$4.848050. Closed/falsegates/Mockdefault/noextraallowance.903posttests and historical/integrity checksPASS. Recommendownerreviewbefore25remaining;V2endpointacceptanceobservedbutStreamlitstillV1/integrationpending. No clinicalvalidation;Phase4nativeExcelNOTTESTED/PARTIALunchanged.


## V2.1 offline utility and actual application integration

Cite semantic_extraction_v2_1_remediation.md and exposed replays. Separate actual six V2 live outcomes from V2.1 policy-only projections; unchanged envelopes fail newversion, originalcompletevalidprofilesare explicitly compatibilityrevalidated,notresponse repair/liveV2.1.24positiveaxisvalues survive versus0oldpolicy, LithiumA92/5, but Dspecificity/missingconflict/rawidentifierfailuresretained. No controlled modelgainclaim.

Currententryapp_v2_1.py explicitlyV2.1/Mockdefault;historicalapp.py/V1/V2pinnedfilespreserved. Sharedsource/notice/confirmation/comparison semantics inUI/evaluation;rawquery unchanged,unknown/inferred/conflictednotpromoted,discoverynoteligibility. StrictJSONeditingandconservativeNLPscope remainusability/coverage limits. Currentgeneralapp8000/4000/$0.25/ceiling15 not evaluation16000/8000/$5.

941tests/38new incl actualAppTestsandV2.1syntheticdownstreamworkbookguard;48historicalcases/ninepreservedreplays/19setup/hashchecksPASS. All425protectedfilesunchangedbeforestatusdocs;realledger25/19success/6failed/0pending,known$0.127950/unknown$0.024held/remainingapproved5$4.848050 unchanged,falsegates/noextraallowance.50remainingwiresonlyserialized,pinned114/within16k. Recommendboundedfour-call developmentverificationonlyafterseparateapproval;retainordinaryfailures/reportlimitsinsteadofperfectaccuracycycles. NoAPI/spending/finalcohort/E/commit/push;nativeExcelNOTTESTED/overallPARTIAL remains.


## Actual bounded V2.1 development observations

Cite semantic_extraction_v2_1_live_verification.md/summary separately from V1,V2 and exposedpolicyreplays. FouractualHTTP200/completed/exactsnapshot/strictschema/domainaccepted,0eligiblemapping. Normal core meanings correct; Avalid5763-8/DRecall50=1/1 at30,eligible0/1. Missingstatescorrect; contradictionomittedby model but independentlyblocked. Sixglobalnotices/oneverifiedcombinedscope explainzero survivingcomparisonfacts; do not equate API/model shape with appusefulness. Knownaxis18/18equivalence excludesexpectedconflict failure0/1;sourceanchors22/22 notclinicaltruth. No post-output repair or controlledV1/V2gainclaim.

Newcostestimate$0.01873875,7975input/2835output/916reasoningincluded,latency23.6606s,0cached;notinvoice. Ledger29/23success/6failed/0pending,old25rowsunchanged,unknown$0.024held,remainingapproved5=$4.82931125. Closed/falsegates/Mockdefault/generalappsettingsunchanged;955tests incl offlineAppTests and14bindingguardsPASS. Sharedbackendexecution isnotnativeinteractiveLiveUItesting.125newpins/historypreserved, no newliveallowance.

Report boundednotice-recognition/omittedconflict/manualrecovery limitations transparently;holdremaining25forownerreview, unchangeddescriptivecohortonlyifseparatelyauthorized. OwnerUIrefinementbacklog recorded(rawdescription/packageinsertprimary,optionaladvanced,lessscrolling/technicalnoise,structurededitor,discoveryversuseligible,accessibility,safety),notimplemented;newinputcontracts/payloadbehaviorwouldchangecomparabilityandneedversioning. No clinicalvalidation;nativeExcelNOTTESTED/overallPARTIAL unchanged.


## Phase6A final expert-review application and separate evaluation tracks

Cite phase6a_final_application.md/replays/resourceproposal and evaluation/final_application_plan.json. Currentapp_final.py retainsV21extractionbutnew final-human-review-v1 separatesprose/facts/concerncontrols. No whitelisttuning/newLLMadjudicator;independentfactsvisiblefordiscovery,source-backedhumaninvestigationrequiredforapproval. Actualglobalintegrity/conflictscannotbewaived. Formalhumanjudgmentisnotclinicalproof/authenticatedexpertise;retains boundedlimitations/session-onlyhistory.

978fulltests+23targetedfinalchecks/actualStreamlitanddownstreamsyntheticworkbookguards passed. ExposedoriginalZinc snapshots with explicitTESTactions demonstrate supervisedworkflow,notmodelimprovementorownerassessment. Originaloutputs/metrics/freeze unchanged. Automatedevaluation remains pinned25track/50callV21condition;newexpertworkflowassessmentseparate(fivetasks,actualactions/corrections/unresolved/outcomes/timeifmeasured). No human-corrected automatedaccuracy/productivitygainclaim. Ownerobservations empty;noneexecutedfinalcohort/E.

Ledger29/23success/6failed/0pending,known$0.14668875+unknown$0.024held,remainingapproved5$4.82931125;falsegates/Mockdefault/generalapp15/.25/8000/4000 unchanged. FinalinteractiveLivepolicyprospective16k/8k+45k/8k/5,twocallmaxreservation$0.11775/ceiling31requiresseparateapproval+scopedadapter/contextpins. NoAPI/spending/install/commit/push. Preserve nativeExcelNOTTESTED/overallPARTIAL limitation.
