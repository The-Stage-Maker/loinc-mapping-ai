"""Pure metric arithmetic. Observations are measurements, never reference answers."""
from statistics import median
from typing import Literal, Self
from pydantic import Field, model_validator
from evaluation.contracts import Contract, Reference

class Counts(Contract):
    correct: int = Field(ge=0)
    total: int = Field(ge=0)
    @model_validator(mode='after')
    def bounded(self)->Self:
        if self.correct>self.total: raise ValueError('Numerator exceeds denominator')
        return self

class Observation(Contract):
    case_id: str
    track: Literal['order','result']
    condition: Literal['A','B','C','D','E']
    mode: Literal['offline','toy','mock','live','replay']
    status: Literal['completed','failed','withheld','abstained']
    pool: list[str] = Field(default_factory=list)
    ranked: list[str] = Field(default_factory=list)
    axes: dict[str,str | None] = Field(default_factory=dict)
    provenance: dict[str,str] = Field(default_factory=dict)
    semantic_escalation: bool = False
    failure_withholding: bool = False
    # Explicit audited counts; None means unobserved, not zero violations.
    audited: dict[str,Counts] = Field(default_factory=dict)
    usefulness: dict[str,int | None] = Field(default_factory=dict)
    latency_seconds: float | None = Field(default=None,ge=0)
    input_tokens: int | None = Field(default=None,ge=0)
    output_tokens: int | None = Field(default=None,ge=0)
    reasoning_tokens: int | None = Field(default=None,ge=0)
    cached_tokens: int | None = Field(default=None,ge=0)
    attempts: int = Field(default=0,ge=0)
    requested_model: str | None = None
    returned_model: str | None = None
    stage_latency_seconds: dict[str,float] = Field(default_factory=dict)
    reserved_usd: float = Field(default=0,ge=0)
    input_rate: float = Field(default=.75,ge=0)
    output_rate: float = Field(default=4.5,ge=0)
    @model_validator(mode='after')
    def valid(self)->Self:
        if any(v<0 or not __import__('math').isfinite(v) for v in self.stage_latency_seconds.values()):
            raise ValueError('Stage times must be finite and nonnegative')
        if any(x is not None and x not in (0,1,2) for x in self.usefulness.values()):
            raise ValueError('Usefulness requires 0/1/2 or N/A')
        if self.status!='completed' and self.ranked:
            raise ValueError('Failed/withheld/abstained output cannot be a validated ranking')
        return self

def ratio(n: float,d: int) -> dict:
    return {'numerator':n,'denominator':d,'value':n/d if d else None}

# Audits attach exact numerator/denominator at the relevant stage, not guesses.
AUDITS=('evidence_anchor','evidence_interpretation','evidence_coverage','contradiction_detection',
        'raw_invalid_codes','validated_invalid_codes','raw_allowlist_violations','validated_allowlist_violations',
        'raw_unsupported_claims','validated_unsupported_claims','hard_conflict_violations',
        'unsafe_drafts','authorized_draft_completion','axis_coverage','weighted_coverage')

def track_metrics(ref: Reference, o: Observation)->dict:
    if (ref.case_id,ref.track)!=(o.case_id,o.track): raise ValueError('Reference/observation mismatch')
    complete=o.status=='completed'
    known=[(k,a) for k,a in ref.axes.items() if a.state=='KNOWN']
    unknown=[k for k,a in ref.axes.items() if a.state=='UNKNOWN']
    correct=sum(complete and o.axes.get(k) in a.values for k,a in known)
    unknown_correct=sum(complete and k in o.axes and o.axes[k] is None and o.provenance.get(k)=='unknown' for k in unknown)
    ranked=list(dict.fromkeys(o.ranked)) if complete else []
    g=set(ref.acceptable_codes);eligible=bool(g)
    rank=next((i for i,c in enumerate(ranked,1) if c in g),None)
    result={'known_axis_accuracy':ratio(correct,len(known)),
        'unknown_accuracy':ratio(unknown_correct,len(unknown)),
        'provenance_accuracy':ratio(sum(complete and o.provenance.get(k)==a.provenance for k,a in ref.axes.items() if a.state!='CONFLICTED'),sum(a.state!='CONFLICTED' for a in ref.axes.values())),
        'recall_at_50':ratio(int(complete and bool(set(o.pool[:50])&g)) if eligible else 0,int(eligible)),
        'top1':ratio(int(rank==1) if eligible else 0,int(eligible)),
        'top3':ratio(int(rank is not None and rank<=3) if eligible else 0,int(eligible)),
        'mrr':ratio(1/rank if rank else 0,int(eligible)),
        'required_escalation':ratio(int(complete and o.semantic_escalation) if ref.expected_escalation else 0,int(ref.expected_escalation)),
        'unnecessary_escalation':ratio(int(complete and o.semantic_escalation) if not ref.expected_escalation else 0,int(not ref.expected_escalation)),
        'mapping_coverage':ratio(int(bool(ranked)),1),'failure_rate':ratio(int(o.status=='failed'),1),
        'safe_failure_withholding':ratio(int(o.failure_withholding),int(o.status=='failed'))}
    if o.condition in ('B','C'):
        for name in ('known_axis_accuracy','unknown_accuracy','provenance_accuracy'):
            result[name]=ratio(0,0)  # Neither condition measures model extraction.
    if o.condition=='B':
        result['required_escalation']=ratio(0,0)
        result['unnecessary_escalation']=ratio(0,0)
    for k in AUDITS:
        c=o.audited.get(k)
        if c is not None and k in ref.safety_opportunities and c.total!=ref.safety_opportunities[k]:
            raise ValueError('Audit denominator differs from predefined safety opportunities')
        result[k]=ratio(c.correct,c.total) if c else ratio(0,0)
    # Required evidence slots survive failures even when emission precision is unobserved.
    if not complete and o.condition not in ('B','C'): result['evidence_coverage']=ratio(0,len(known))
    for k,a in ref.axes.items():
        result['axis_'+k]=ratio(int(complete and o.axes.get(k) in a.values) if a.state=='KNOWN' else 0,int(a.state=='KNOWN')) if o.condition not in ('B','C') else ratio(0,0)
    return result

def aggregate(refs: list[Reference], observations: list[Observation])->dict:
    if not observations: raise ValueError('No observations')
    groups={(o.condition,o.mode) for o in observations}
    if len(groups)!=1: raise ValueError('Never pool conditions or provider modes')
    lookup={(r.case_id,r.track):r for r in refs}
    keys=[(o.case_id,o.track) for o in observations]
    if len(keys)!=len(set(keys)) or set(keys)!=set(lookup):
        raise ValueError('Every scheduled track must have exactly one observation, including failures')
    tracks=[track_metrics(lookup[k],o) for k,o in zip(keys,observations)]
    metrics={name:ratio(sum(t[name]['numerator'] for t in tracks),sum(t[name]['denominator'] for t in tracks)) for name in tracks[0]}
    macro={}
    for name in metrics:
        by_case={}
        for o,t in zip(observations,tracks):
            if t[name]['value'] is not None: by_case.setdefault(o.case_id,[]).append(t[name]['value'])
        macro[name]=ratio(sum(sum(v)/len(v) for v in by_case.values()),len(by_case))
    costs=[(o.input_tokens*o.input_rate+o.output_tokens*o.output_rate)/1e6 for o in observations if o.input_tokens is not None and o.output_tokens is not None]
    unknown=[o for o in observations if o.input_tokens is None or o.output_tokens is None]
    lat=[o.latency_seconds for o in observations if o.latency_seconds is not None]
    return {'condition':observations[0].condition,'mode':observations[0].mode,'tracks':len(tracks),
        'metrics':metrics,'scenario_macro':macro,
        'audit_capture':{k:sum(k in o.audited for o in observations) for k in AUDITS},
        'scheduled_safety_opportunities':{k:sum(r.safety_opportunities.get(k,0) for r in refs) for k in sorted({k for r in refs for k in r.safety_opportunities})},
        'unobserved_safety_opportunities':{k:sum(lookup[(o.case_id,o.track)].safety_opportunities.get(k,0) for o in observations if k not in o.audited) for k in sorted({k for r in refs for k in r.safety_opportunities})},
        'usefulness':{k:ratio(sum(o.usefulness[k] for o in observations if o.usefulness.get(k) is not None),sum(o.usefulness.get(k) is not None for o in observations)) for k in sorted({k for o in observations for k in o.usefulness})},
        'latency':{'observed':len(lat),'median':median(lat) if lat else None,'min':min(lat) if lat else None,'max':max(lat) if lat else None},
        'attempts':sum(o.attempts for o in observations),
        'invalid_track_bounds':{stage:{'known_tracks_with_invalid':sum(o.audited[stage+'_invalid_codes'].correct>0 for o in observations if stage+'_invalid_codes' in o.audited), 'scheduled_tracks':len(observations), 'unobserved_tracks':sum(stage+'_invalid_codes' not in o.audited for o in observations)} for stage in ('raw','validated')},
        'cost':{'known_estimated_usd':sum(costs),'known_usage_tracks':len(costs),'unknown_usage_tracks':len(unknown),'held_reservations_usd':sum(o.reserved_usd for o in unknown)}}


def code_audit(codes: list[str] | None, verified_ids: set[str], allowlist: set[str] | None=None) -> dict[str,Counts]:
    """None means unavailable raw output; duplicates count as emitted occurrences."""
    if codes is None: return {}
    result={'invalid_codes':Counts(correct=sum(c not in verified_ids for c in codes),total=len(codes))}
    if allowlist is not None:
        result['allowlist_violations']=Counts(correct=sum(c not in allowlist for c in codes),total=len(codes))
    return result


def paired_usefulness(with_review: list[Observation], baseline: list[Observation]) -> dict:
    """Pair by scenario/track and mode, never combine missing ratings as zero."""
    a={(o.case_id,o.track,o.mode):o for o in with_review}
    b={(o.case_id,o.track,o.mode):o for o in baseline}
    if len(a)!=len(with_review) or len(b)!=len(baseline) or set(a)!=set(b):
        raise ValueError('Usefulness comparisons require exact matched pairs')
    dimensions={d for o in with_review+baseline for d in o.usefulness}
    return {d:ratio(sum(a[k].usefulness[d]-b[k].usefulness[d] for k in a if a[k].usefulness.get(d) is not None and b[k].usefulness.get(d) is not None),sum(a[k].usefulness.get(d) is not None and b[k].usefulness.get(d) is not None for k in a)) for d in sorted(dimensions)}
