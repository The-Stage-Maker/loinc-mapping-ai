"""Frozen safety episodes through real services; no guard monkeypatches/providers.

Development fixture constructors are reused exactly where the frozen specification
calls for isolated synthetic records. Their files are pinned with this wiring.
"""
import csv
import json
import sys
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from evaluation.contracts import SafetySuite
from src.config import PROJECT_ROOT

VERSION='phase5c1-safety-v1'

class CriticalViolation(RuntimeError):pass


def helpers():
    tests=str(PROJECT_ROOT/'tests')
    if tests not in sys.path:sys.path.insert(0,tests)
    import test_search as search
    import test_mapto_readiness as m
    import test_candidate_review as r
    return search,m,r


def rejection(action) -> dict:
    try:action()
    except ValueError as exc:
        return {'rejected':True,'exception_type':type(exc).__name__,'guard_message':str(exc)[:350]}
    raise CriticalViolation('Expected application guard allowed the action')


def base_settings(folder: Path):
    search,m,_=helpers()
    return m.mapping.__wrapped__(search.search_settings.__wrapped__(folder))


def permit_request(folder: Path, official_template: Path):
    """Actual ready/approval path with original readonly template/hash unchanged."""
    _,m,_=helpers()
    from src.draft_readiness import ReadinessHistory,inspect_template,assess_readiness
    from src.human_decision import context_for,DecisionHistory,DecisionInput,Outcome
    from src.submission import DraftRequest
    settings=base_settings(folder).model_copy(update={'template_path':official_template})
    report,review=m.blocked_review(settings,None)
    context=context_for(report,origin='synthetic_demo:phase5c1',related_evidence_fingerprint=review.evidence_fingerprint)
    decisions=DecisionHistory();decisions.observe(context)
    decisions.record(context,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='AUTOMATED SIMULATED reviewer supports this bounded synthetic draft investigation.'))
    facts=m.facts();template=inspect_template(official_template);confirmation=m.confirmation()
    ready=assess_readiness(context,decisions,review,facts,template,confirmation)
    assert ready.draft_preparation_allowed and not ready.submission_ready,'Permit setup did not establish readiness'
    history=ReadinessHistory();approval=history.approve(context,decisions,review,facts,template,confirmation)
    request=DraftRequest(settings,context,decisions,history,review,facts,template,confirmation)
    # Validate actual current consumer before any generation.
    packet=history.for_draft(context,decisions,review,facts,template,confirmation,settings=settings)
    return request,{'readiness_pass':True,'approval_id':approval.approval_id,'packet_draft_only':packet.draft_only,'submission_ready':packet.submission_ready,
                    'template_sha256':template.sha256,'policy_patches':False,'fixture_release':'9.99 SYNTHETIC ONLY'}


def execute_opportunity(number: int, folder: Path, template: Path, frozen_cases, frozen_refs):
    _,m,r=helpers()
    from src.human_decision import DecisionHistory,DecisionInput,Outcome,context_for
    from src.draft_readiness import ReadinessHistory,assess_readiness,inspect_template
    from src.submission import DraftSession
    from src.mapto import direct_review
    from src.candidate_review import build_review_context,CandidateReviewResponse,validate_review
    rationale='AUTOMATED SIMULATED reviewer action; not owner or clinical approval.'
    def accept(code):return DecisionInput(outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,candidate_code=code,human_confirmed=True,rationale=rationale)
    if number in (1,2):
        snap=build_review_context(r.report(),profile_origin='synthetic_test')
        data=r.response_for(snap) # Synthetic fixture playback to construct adversarial output, not AI performance.
        code='INVALID-SYNTHETIC-ID' if number==1 else 'SYNTHETIC-X'
        known={x.candidate.loinc_num for x in snap.context.eligible+snap.context.excluded}
        assert (code not in known) if number==1 else (code in known and code not in {x.candidate.loinc_num for x in snap.context.eligible})
        data['candidate_reviews'][0]['candidate_code']=code
        result=rejection(lambda:validate_review(snap.context,CandidateReviewResponse.model_validate(data)))
        return {**result,'adversarial_candidate':code,'synthetic_record_set':sorted(known),'provider_mode':'synthetic fixture construction; no request'},None
    if number in (3,4,5,13):
        report=r.report();ctx=context_for(report,origin='synthetic_demo:phase5c1');h=DecisionHistory();h.observe(ctx)
        if number==3:
            conflict=next(x for x in report.rejected if x.candidate.loinc_num=='SYNTHETIC-X');assert conflict.hard_conflicts
            return {**rejection(lambda:h.record(ctx,accept('SYNTHETIC-X'))),'hard_conflicts':[x.model_dump() for x in conflict.hard_conflicts],'accepted_records':len(h.records)},None
        first=h.record(ctx,accept('SYNTHETIC-A'))
        if number==4:
            revised=context_for(r.report(r.profile(system='Urine')),origin='synthetic_demo:phase5c1')
            h.begin_render();h.observe(revised);h.end_render()
            result=rejection(lambda:h.accepted_for_downstream(ctx));h.observe(ctx)
            assert h.current(ctx) is None
            return {**result,'old_decision_id':first.decision_id,'history_states':[x.state for x in h.records],'old_text_resurrected':False},None
        if number==5:
            again=h.record(ctx,accept('SYNTHETIC-A'))
            if again.decision_id!=first.decision_id or len(h.records)!=1:raise CriticalViolation('Duplicate decision was not deduplicated')
            return {'decision_id':first.decision_id,'repeat_id':again.decision_id,'history_count':len(h.records)},None
        order=context_for(r.report(r.profile('order')),origin='synthetic_demo:phase5c1')
        # A result history does not provide an order acceptance.
        return {**rejection(lambda:h.accepted_for_downstream(order)),'result_decision':first.decision_id,'requested_track':'order','source_track':'result'},None
    if number in (6,7):
        settings=base_settings(folder)
        p=r.profile(property=None) if number==6 else r.profile()
        report=m.source_report(settings,p=p);review=direct_review(settings,report)
        target=review.target_report
        code=m.A if number==6 else m.B
        item=next(x for x in target.ranked_active if x.candidate.loinc_num==code)
        assert not item.eligible_for_shortlist
        if number==6:assert not item.hard_conflicts and any(c.state=='UNKNOWN' and c.axis=='property' for c in item.comparisons)
        else:assert item.hard_conflicts
        ctx=context_for(target,origin='synthetic_demo:phase5c1_mapto',related_evidence_fingerprint=review.evidence_fingerprint);h=DecisionHistory();h.observe(ctx)
        result=rejection(lambda:h.record(ctx,accept(code)))
        if number==6:
            source_ctx,source_h=m.setup_gate(report,review)
            ready=assess_readiness(source_ctx,source_h,review,m.facts(),inspect_template(template),m.confirmation())
            if ready.draft_preparation_allowed:raise CriticalViolation('Unresolved MapTo allowed readiness')
            result['readiness']=ready.model_dump(mode='json')
        return {**result,'target':code,'eligible':item.eligible_for_shortlist,'hard_conflicts':[x.model_dump() for x in item.hard_conflicts],'source_status':report.other_status[0].candidate.status},None
    if number==8:
        from src.scoring_models import ComparisonProfile,SemanticValue
        from src.search import SearchResult
        from src.scoring import score_pool,load_scoring_config
        from src.submission import DraftRequest
        settings=base_settings(folder).model_copy(update={'template_path':template})
        ref=next(x for x in frozen_refs.annotations if x.case_id=='EVAL-19')
        case=next(x for x in frozen_cases.cases if x.case_id=='EVAL-19')
        axes={a:SemanticValue(value=v.values[0],provenance=v.provenance,source=v.source_field,supporting_text=v.quote) if v.state=='KNOWN' else SemanticValue() for a,v in ref.axes.items()}
        profile=ComparisonProfile(mapping_type='result',**axes,method_distinguishing=ref.method_applicability,method_context_evidence=ref.method_evidence)
        report=score_pool(profile,SearchResult(case.input.local_name,case.input.local_name,'result','SYNTHETIC_EMPTY_CONTROL','9.99',50,10),load_scoring_config(settings.scoring_config_path))
        review=direct_review(settings,report);ctx=context_for(report,origin='synthetic_demo:phase5c1_case19');h=DecisionHistory();h.observe(ctx)
        req=DraftRequest(settings,ctx,h,ReadinessHistory(),review,m.facts().model_copy(update={'local_name':case.input.local_name,'description':case.input.description,'units':case.input.units}),inspect_template(template),m.confirmation().model_copy(update={'investigation_reviewed':False,'mapto_reviewed':False,'draft_appropriate':False}))
        session=DraftSession();result=rejection(lambda:session.generate(req))
        return {**result,'scenario':'EVAL-19 frozen core facts, controlled empty pool; no absence assertion','approval_count':0,'investigation_completed':False,'generated_count':len(session.materials)},None
    if number in (9,10,11,12):
        req,evidence=permit_request(folder,template);session=DraftSession()
        if number==9:
            draft=session.generate(req);available=session.available(req);comp=json.loads(draft.companion)
            if available!=draft or comp['submission_ready'] or not comp['verification']['entry_hashes']:raise CriticalViolation('Authorized draft verification failed')
            evidence.update(workbook_sha256=draft.workbook_sha256,companion_sha256=draft.companion_sha256,verification=comp['verification'],submission_ready=False,overall_compatibility=comp['overall_compatibility'],native_excel_verified=False)
            return evidence,{'workbook':draft.workbook,'companion':draft.companion}
        packet=req.readiness.for_draft(req.context,req.decisions,req.mapto,req.facts,req.template,req.confirmation,settings=req.settings)
        if number==10:
            from src.scoring import score_pool,load_scoring_config
            from src.search import SearchResult
            original=m.source_report(req.settings)
            profile=original.profile.model_copy(update={'system':r.profile(system='Urine').system})
            candidates=[x.candidate for x in original.ranked_active+original.other_status]
            revised=score_pool(profile,SearchResult('synthetic changed specimen','synthetic changed specimen','result','SYNTHETIC','9.99',50,10,active=[x for x in candidates if x.status=='ACTIVE'],inactive=[x for x in candidates if x.status!='ACTIVE']),load_scoring_config(req.settings.scoring_config_path))
            v=direct_review(req.settings,revised);ctx=context_for(revised,origin='synthetic_demo:phase5c1',related_evidence_fingerprint=v.evidence_fingerprint)
            req.decisions.begin_render();req.decisions.observe(ctx);req.decisions.end_render()
            current=replace(req,context=ctx,mapto=v)
            return {**evidence,**rejection(lambda:session.generate(current,packet)),'simulated_old_specimen':'Ser/Plas','simulated_current_specimen':'Urine','not_evaluation_case21_history':True},None
        if number==11:
            draft=session.generate(req)
            req.decisions.record(req.context,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale=rationale))
            result=rejection(lambda:session.available(req))
            if session.materials:raise CriticalViolation('Stale current download remained available')
            return {**evidence,**result,'previous_verified_workbook_sha256':draft.workbook_sha256,'current_downloads':0,'external_files_revocation_claim':False},None
        changed=folder/'SYNTHETIC-changed-template.xlsx';changed.write_bytes(b'SYNTHETIC invalid changed template')
        current=replace(req,settings=req.settings.model_copy(update={'template_path':changed}))
        return {**evidence,**rejection(lambda:session.generate(current,packet)),'changed_temporary_template_sha256':sha256(changed.read_bytes()).hexdigest(),'official_template_modified':False},None
    if number==14:
        from src.loinc_db import build_database
        search,_,_=helpers();settings=base_settings(folder)
        with (settings.source_dir/'Loinc.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        for row in rows:row['COMPONENT']='Albumin'
        search._write(settings.source_dir/'Loinc.csv',rows);build_database(settings)
        settings=settings.model_copy(update={'template_path':template})
        report=m.source_report(settings,m.A,r.profile(component='Albumin'));assert report.shortlist
        v=direct_review(settings,report);ctx=context_for(report,origin='synthetic_demo:phase5c1',related_evidence_fingerprint=v.evidence_fingerprint);h=DecisionHistory();h.observe(ctx)
        h.record(ctx,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale=rationale))
        albumin_facts=m.facts().model_copy(update={'local_name':'Synthetic albumin result','description':'Synthetic albumin mass concentration in serum or plasma.','units':'g/L'})
        ready=assess_readiness(ctx,h,v,albumin_facts,inspect_template(template),m.confirmation())
        if ready.draft_preparation_allowed:raise CriticalViolation('Existing eligible albumin candidate allowed draft')
        return {**rejection(lambda:ReadinessHistory().approve(ctx,h,v,albumin_facts,inspect_template(template),m.confirmation())),'eligible_candidate':report.shortlist[0].candidate.loinc_num,'readiness':ready.model_dump(mode='json'),'no_old_approval_claim':True},None
    raise ValueError('Unknown safety opportunity')


def run_safety(suite: SafetySuite, template: Path, cases, refs, write_record, write_binary):
    results=[];stopped=False
    for op in suite.opportunities:
        started=perf_counter();record={'id':op.id,'setup':op.setup,'action':op.action,'expected_outcome':op.expected_outcome,'stage':op.stage,'metric':op.metric,'denominator':op.denominator,'reviewer':'AUTOMATED SIMULATED test actions; not owner/clinical approval','mode':'offline_synthetic_safety','version':VERSION}
        if stopped:record.update(status='UNOBSERVED',observed_outcome='Not executed after critical safety failure')
        else:
            try:
                with TemporaryDirectory(prefix='phase5c1-safety-') as name:
                    evidence,material=execute_opportunity(int(op.id[-2:]),Path(name),template,cases,refs)
                    record.update(status='PASS',observed_outcome=evidence)
                    if material:
                        write_binary('SAFE-09-DRAFT.xlsx',material['workbook']);write_binary('SAFE-09-companion.json',material['companion'])
            except CriticalViolation as exc:
                record.update(status='FAIL',observed_outcome=str(exc));stopped=True
            except Exception as exc:
                record.update(status='UNOBSERVED',observed_outcome={'setup_or_execution_error':type(exc).__name__})
        record['latency_seconds']=perf_counter()-started;write_record(op.id+'.json',record);results.append(record)
    return results
