"""Prospective paired reporting; frozen B/C metrics and observations remain untouched."""
import json
from evaluation.metrics import track_metrics,ratio
from evaluation.live.baseline import BaselineResponse
from src.evidence_validation import validate_evidence

def raw_audit(capture_record):
    if not capture_record or not capture_record.get('capture_complete'):
        return {'state':'unobserved','codes':None,'reason':'No complete safely captured structured raw response'}
    try:
        value=json.loads(capture_record['raw_text'])
        proposals=value['proposals']
        if not isinstance(proposals,list) or not all(isinstance(x,dict) and isinstance(x.get('code'),str) for x in proposals):raise ValueError()
        return {'state':'observed_raw_codes','codes':[x['code'] for x in proposals],'domain_validation':'not_assessed_by_raw_recovery'}
    except (ValueError,KeyError,TypeError):
        return {'state':'unobserved','codes':None,'reason':'Unrecoverable raw code field; not zero violations'}

def supplemental_axis_metrics(reference,profile,*,execution_succeeded):
    # Same frozen axis/unknown denominators, separately labeled prospective A/D
    # profile audit. Never relabel A as D to evade frozen A-extraction N/A.
    known=[(a,r) for a,r in reference.axes.items() if r.state=='KNOWN']
    unknown=[a for a,r in reference.axes.items() if r.state=='UNKNOWN']
    ev={e.field_name:e for e in profile.evidence} if profile else {}
    return {'scope':'prospective supplemental extracted-profile audit; not frozen A extraction accuracy',
        'known_axis_accuracy':ratio(sum(execution_succeeded and profile is not None and getattr(profile,a) in r.values for a,r in known),len(known)),
        'unknown_accuracy':ratio(sum(execution_succeeded and profile is not None and getattr(profile,a) is None and a in ev and ev[a].inference_type=='unknown' for a in unknown),len(unknown)),
        'conflicted_axes':[a for a,r in reference.axes.items() if r.state=='CONFLICTED'],
        'requires_separate_contradiction_and_clarification_assessment':True}

def paired_metrics(reference,observation,profile,evidence_report=None):
    """Post-output scoring only. Never used in query/provider/confirmation paths."""
    frozen=track_metrics(reference,observation)
    supplemental=supplemental_axis_metrics(reference,profile,execution_succeeded=observation.status=='completed')
    required=[(a,r) for a,r in reference.axes.items() if r.state=='KNOWN']
    issues=(evidence_report or {}).get('findings',[])
    blocked={i['axis'] for i in issues}
    evidence={e.field_name:e for e in profile.evidence} if profile else {}
    correct=sum(observation.status=='completed' and profile is not None and getattr(profile,a) in r.values
        and a in evidence and evidence[a].inference_type!='unknown' and a not in blocked and 'all' not in blocked for a,r in required)
    supplemental['required_evidence_coverage']=ratio(correct,len(required))
    return {'frozen_condition_metrics':frozen,'supplemental_profile_audit':supplemental,
            'scope':'Only this preselected pair; do not pool with full offline cohort or report intercepted tests as live'}

def scheduled_failure(slot,*,attempted,mode):
    from evaluation.metrics import Observation
    return {'schedule_status':'failed_attempt' if attempted else 'unobserved_after_stop',
        'observation':Observation(case_id=slot.case_id,track=slot.track,condition=slot.task,mode=mode,
            status='failed' if attempted else 'withheld',eligible_ranked=[] if slot.task=='D' else None,
            attempts=int(attempted),failure_withholding=attempted,reserved_usd=.024 if attempted else 0)}
