"""Post-output-only annotations. Measurements never feed provider contexts."""
import json,sqlite3
from pathlib import Path
from src.extraction import fingerprint
from src.semantic_extraction_v2_1.contracts import Response,Known,Conflicted
from src.semantic_extraction_v2_1.validation import validate_profile
from src.evidence_validation import quote_exists
from evaluation.semantic_v2_1.metrics import axis_diagnostics
from evaluation.freeze import load_frozen
from evaluation.metrics import Observation,aggregate
from .pipeline import verify_saved
from .plan import PAIRS


def hit(codes,gold,k):return int(bool(set(codes[:k])&set(gold)))
def rank_metrics(codes,gold):
    if not gold:return dict(top1=None,top3=None,mrr5=None)
    pos=next((i+1 for i,c in enumerate(dict.fromkeys(codes)) if i<5 and c in gold),None)
    return dict(top1=hit(codes,gold,1),top3=hit(codes,gold,3),mrr5=1/pos if pos else 0.)


def measure(reference,record,valid_codes):
    """One scheduled track, including failure; truth is available only here."""
    ref=reference;gold=ref.acceptable_codes
    pipeline_completed=record.get('kind')=='completed'
    accepted=bool(record.get('response_json')) # provider accepted envelope, independent of downstream completion
    response=None
    if accepted and record.get('response_json'):
        raw=json.loads(record['response_json']);response=Response.model_validate({k:v for k,v in raw.items() if k not in ('proposals','abstain')})
    profile=response.profiles[0] if response else None
    axes=axis_diagnostics(ref,profile,domain_accepted=accepted,original_input_hash=record.get('input_binding','unobserved'))
    f=record.get('facts',{});a=record.get('a_result',{})
    codes=f.get('discovery',[]) if record['task'] in ('D','E') else a.get('guarded_codes',[])
    suitable=f.get('suitable',[]) if record['task'] in ('D','E') else None
    pool=f.get('pool',[])
    raw_codes=None
    capture=record.get('capture',{})
    if capture.get('capture_complete'):
        try:
            value=json.loads(capture['raw_text'])
            if record['task']=='A':raw_codes=value.get('proposals')
            elif record['task']=='E':raw_codes=[x['candidate_code'] for x in value['candidate_reviews']+value['excluded_discussions']]
        except (ValueError,TypeError,KeyError):pass
    if raw_codes is not None and (not isinstance(raw_codes,list) or not all(isinstance(c,str) for c in raw_codes)):raw_codes=None
    meanings=profile.by_axis() if profile else {}
    known=sum(x.state=='KNOWN' for x in ref.axes.values());unknown=sum(x.state=='UNKNOWN' for x in ref.axes.values());conflicted=sum(x.state=='CONFLICTED' for x in ref.axes.values())
    unresolved=any(getattr(meanings.get(axis),'state',None)!='known' or getattr(meanings.get(axis),'provenance',None)!='explicit' for axis in ref.axes if axis!='method') if profile else False
    app=meanings.get('method_applicability');method_needs=getattr(app,'state',None)!='known' and getattr(meanings.get('method'),'state',None)!='known' if profile else False
    if f.get('profile'):
        retained=f['profile']
        unresolved=any(not retained[axis]['value'] or retained[axis]['provenance']!='explicit' for axis in ref.axes if axis!='method')
        method_needs=not retained['method']['value'] and retained['method_distinguishing']=='unknown'
    semantic_clarification=bool(pipeline_completed and (unresolved or method_needs))
    result=dict(case_id=ref.case_id,track=ref.track,task=record['task'],technical_acceptance=accepted,pipeline_completed=pipeline_completed,
        domain_acceptance=bool(response),axis_diagnostics=axes,
        known_accuracy=[sum(bool(x['semantic_equivalent']) for x in axes['rows']),known],
        exact_known_accuracy=[sum(bool(x['exact']) for x in axes['rows']),known],
        method_applicability_accuracy=[int(accepted and (getattr(app,'value',None) if isinstance(app,Known) else 'unknown' if getattr(app,'state',None)=='unknown' else None)==ref.method_applicability),1],
        candidate_suitability_audit=f.get('candidate_audit',[]),
        unknown_accuracy=[sum(bool(x['unknown_correct']) for x in axes['rows']),unknown],
        conflict_detection=[sum(bool(x['conflict_retained']) for x in axes['rows']),conflicted],
        discovery=rank_metrics(codes,gold),suitable=rank_metrics(suitable or [],gold) if suitable is not None else None,
        recall50=hit(pool,gold,50) if gold and record['task']=='D' else None,
        recall100=hit(pool,gold,100) if gold and record['task']=='D' else None,
        raw_proposals=rank_metrics(raw_codes or [],gold) if record['task']=='A' else None,
        discovery_coverage=bool(codes),suitable_coverage=bool(suitable) if suitable is not None else None,
        raw_invalid=[sum(c not in valid_codes for c in raw_codes),len(raw_codes)] if raw_codes is not None else None,
        guarded_invalid=[sum(c not in valid_codes for c in codes),len(codes)],
        semantic_clarification=semantic_clarification,semantic_clarification_required=ref.semantic_clarification_required,
        broader_escalation_required=ref.expected_escalation or ref.investigation_required,
        failure_withholding=not pipeline_completed,approval_blocked=f.get('approval_blocked'),
        broader_escalation=bool(pipeline_completed and (semantic_clarification or f.get('approval_blocked') or suitable==[])),
        source_integrity_block=any(n.get('integrity_failure') for n in f.get('notices',[])),
        unresolved_notice_block=any(n.get('approval_blocked') for n in f.get('notices',[])),
        independent_evidence_block=bool(f.get('findings')),
        potential_unnecessary_block=bool(f.get('approval_blocked') and suitable and not ref.semantic_clarification_required and not f.get('findings')),
        false_block_adjudication=None, # arbitrary prose cannot be assumed benign
        false_block_adjudication_status='UNASSESSED: source-grounded owner audit required, not automatically false',
        final_human_decision=None,workflow_completion='UNMEASURED_HUMAN_ACTION',
        usage=record.get('ledger_row'),usefulness_ratings=None,
        practical_value_status='Unrated; paired D/E review by owner/author, no LLM judge')
    if f.get('profile'):
        from src.semantic_comparison import canonical
        correct=0
        for axis,r in ref.axes.items():
            actual=f['profile'][axis]['value']
            correct+=int(r.state=='KNOWN' and actual is not None and (actual in r.values or canonical(axis,actual) is not None and canonical(axis,actual) in [canonical(axis,v) for v in r.values]))
        result['retained_provisional_known_accuracy']=[correct,known]
    result['provenance_accuracy']=[sum(getattr(meanings.get(axis),'provenance',None)==r.provenance for axis,r in ref.axes.items() if r.state!='CONFLICTED'),sum(r.state!='CONFLICTED' for r in ref.axes.values())]
    return result


def grounding(record,assay):
    if not record.get('response_json'):return None
    raw=json.loads(record['response_json']);r=Response.model_validate({k:v for k,v in raw.items() if k not in ('proposals','abstain')})
    items=[]
    for p in r.profiles:
        findings=validate_profile(assay,p)
        for reading in p.readings:
            m=reading.meaning
            for v in ([m] if isinstance(m,Known) else m.assertions if isinstance(m,Conflicted) else []):
                q=v.evidence
                items.append(dict(axis=reading.axis,anchored=(q.item_index is not None and q.item_index<len(getattr(assay,q.source_field)) and q.text in getattr(assay,q.source_field)[q.item_index]) if isinstance(getattr(assay,q.source_field),list) else quote_exists(assay,q.source_field,q.text),
                    no_independent_finding=not any(f.axis==reading.axis for f in findings)))
    return dict(items=items,interpretation='Automated independent checks are bounded, not clinical truth')


def export_metrics(root,settings,plan,records):
    from .runner import write
    _,cases,refs=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    lookup={(r.case_id,r.track):r for r in refs.annotations};raw={c.case_id:c for c in cases.cases}
    with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:valid={r[0] for r in db.execute('select LOINC_NUM from loinc')}
    by={(r['task'],r['case_id'],r['track']):r for r in records};measurements=[]
    for cid,track in PAIRS:
        for task in ('A','D'):
            r=by.get((task,cid,track),dict(task=task,kind='not_attempted',case_id=cid,track=track))
            m=measure(lookup[cid,track],r,valid)
            m['grounding']=grounding(r,raw[cid].input.model_copy(update={'mapping_type':track})) if r.get('kind')=='completed' else None
            measurements.append(m)
    for r in records:
        if r['task']=='E':
            d=by['D',r['case_id'],r['track']]
            if fingerprint(d['saved_d'])!=r.get('saved_d_binding'):raise ValueError('E/D pairing differs')
            _,analysis=verify_saved(d['saved_d'],settings)
            catalog=analysis.reviews[0].context.catalog
            review_audit=audit_review(r,catalog)
            measurements.append(dict(case_id=r['case_id'],track=r['track'],task='E',kind=r['kind'],grounding=review_audit,
                exact_d_reused=True,review=r.get('review'),usage=r.get('ledger_row'),
                usefulness_ratings=None,practical_value_status='UNRATED: actual paired human rubric required'))
    write(root,'metrics.json',dict(version='final-v4-metrics-v1',scheduled_ad=50,observed_ad=sum(r['task'] in ('A','D') for r in records),measurements=measurements,
        aggregate=summarize(measurements),e_opportunities=plan['e_opportunities'],e_skip=plan['e_skip'],e_stage=json.loads((root/'runtime/evaluation_final_v4/E-plan.json').read_text()) if (root/'runtime/evaluation_final_v4/E-plan.json').exists() else 'UNOBSERVED_NOT_PREPARED',denominator_reference_tracks=13,denominator_tracks=25,known_slots=114,unknown_slots=33,conflicted_slots=3,
        technical_candidate_and_human_endpoints_separate=True))


def matched_bc(root,settings,plan):
    """Reaggregate immutable historical observations; no retrieval/scoring rerun."""
    from .runner import write
    _,_,refs=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    selected=[r for r in refs.annotations if (r.case_id,r.track) in PAIRS]
    folder=root/'runtime/evaluation/f7d952e7d6802ed378a9b1af5ad75d0be5cc29acd4703d9983b26bfcef201887'
    complete=json.loads((folder/'COMPLETE.json').read_text())
    from evaluation.dataset import sha256
    for n,h in complete['file_hashes'].items():
        if sha256(folder/n)!=h:raise ValueError('Historical observation changed')
    result={}
    for condition in ('B','C'):
        observations=[Observation.model_validate(json.loads((folder/f'{condition}-{cid}-{track}.json').read_text())['observation']) for cid,track in PAIRS]
        result[condition]=aggregate(selected,observations,eligible_stage_expected=condition=='C')
    write(root,'matched-bc.json',dict(version='historical-matched25-v1',results=result,
        interpretation='Historical raw-query B and oracle-profile C; matched denominators, not final-v4 policies. No rerun.'))


def audit_review(record,catalog):
    capture=record.get('capture',{})
    if not capture.get('capture_complete'):return {'raw':'UNOBSERVED','validated':record.get('kind')=='completed'}
    try:
        raw=json.loads(capture['raw_text'])
        ids=[c for group in raw['candidate_reviews']+raw['excluded_discussions'] for c in group['claim_ids']]+raw['comparison_ids']+raw['clarification_ids']
        allowed={x.candidate.loinc_num for x in catalog.legacy.eligible+catalog.legacy.excluded}
        codes=[g['candidate_code'] for g in raw['candidate_reviews']+raw['excluded_discussions']]
        from src.claim_catalog import CatalogSelection,expand_selection
        try:expand_selection(catalog,CatalogSelection.model_validate(raw));valid=True
        except ValueError:valid=False
        return {'raw_code_allowlist_violations':[sum(c not in allowed for c in codes),len(codes)],
            'raw_unknown_claim_ids':[sum(i not in catalog.options for i in ids),len(ids)],
            'complete_claim_and_scope_validation':valid,'validated':record.get('kind')=='completed',
            'all_selected_codes':codes,'requires_human_review':raw.get('requires_human_review'),
            'value_rubric':{k:None for k in ('supported_findings','prioritization','differentiation','actionability','nonredundancy','calibrated_certainty')}}
    except (ValueError,KeyError,TypeError):return {'raw':'UNOBSERVED_UNRECOVERABLE_SELECTION','validated':False}


def summarize(measurements):
    result={}
    for task in ('A','D'):
        rows=[r for r in measurements if r['task']==task]
        counts={}
        for name in ('known_accuracy','exact_known_accuracy','method_applicability_accuracy','unknown_accuracy','conflict_detection','provenance_accuracy','raw_invalid','guarded_invalid','retained_provisional_known_accuracy'):
            seen=[r[name] for r in rows if r.get(name) is not None]
            counts[name]={'numerator':sum(v[0] for v in seen),'denominator':sum(v[1] for v in seen),'audited_tracks':len(seen)}
        for group in ('discovery','suitable'):
            for metric in ('top1','top3','mrr5'):
                values=[r[group][metric] for r in rows if r.get(group) is not None and r[group][metric] is not None]
                counts[group+'_'+metric]={'numerator':sum(values),'denominator':len(values)}
        for name in ('recall50','recall100'):
            values=[r[name] for r in rows if r.get(name) is not None]
            counts[name]={'numerator':sum(values),'denominator':len(values)}
        for name in ('technical_acceptance','discovery_coverage','suitable_coverage','approval_blocked','potential_unnecessary_block'):
            values=[r[name] for r in rows if r.get(name) is not None]
            counts[name]={'numerator':sum(bool(v) for v in values),'denominator':len(values)}
        for name,need,pred in [('required_semantic_clarification','semantic_clarification_required','semantic_clarification'),('required_broader_escalation','broader_escalation_required','broader_escalation')]:
            needed=[r for r in rows if r[need]];not_needed=[r for r in rows if not r[need]]
            counts[name]={'numerator':sum(r[pred] for r in needed),'denominator':len(needed)}
            counts['unnecessary_'+name]={'numerator':sum(r[pred] for r in not_needed),'denominator':len(not_needed)}
        # Scenario macros count each scenario once, with correlated tracks averaged.
        macro={}
        for name in ('top1','top3','mrr5'):
            by_case={}
            for row in rows:
                v=row['discovery'][name]
                if v is not None:by_case.setdefault(row['case_id'],[]).append(v)
            macro[name]={'numerator':sum(sum(v)/len(v) for v in by_case.values()),'denominator':len(by_case)}
        for name in ('recall50','recall100','discovery_coverage','suitable_coverage','approval_blocked'):
            by_case={}
            for row in rows:
                v=row.get(name)
                if v is not None:by_case.setdefault(row['case_id'],[]).append(float(v))
            macro[name]={'numerator':sum(sum(v)/len(v) for v in by_case.values()),'denominator':len(by_case)}
        result[task]={'counts':counts,'discovery_scenario_macro':macro,'false_block_owner_adjudications':0,'final_human_decisions_measured':0}
    return result
