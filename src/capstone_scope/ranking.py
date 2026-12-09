"""Non-excluding intended-use tie-break. Raw clinical reports/pools stay unchanged."""
from src.human_decision import checked_report
from src.models import Track
from src.scoring_models import ScoredCandidate,ScoringReport
VERSION='scope-suitable-tiebreak-v1'


def aligned(item:ScoredCandidate,track:Track)->bool:
    return item.candidate.order_obs in {'order':('Order','Both'),'result':('Observation','Both')}.get(track,())


def suitable(report:ScoringReport,*,exclude:str='',limit:int|None=None)->list[ScoredCandidate]:
    report=checked_report(report)
    items=[x for x in report.ranked_active if x.eligible_for_shortlist and not x.hard_conflicts and x.candidate.status=='ACTIVE' and x.candidate.loinc_num!=exclude]
    # Metadata only breaks a score/coverage tie among suitable ACTIVE candidates.
    # Missing/unfamiliar/disagreeing use retains its previous relative order.
    ordered=sorted(items,key=lambda x:(-x.weighted_score,-x.compared_axes,not aligned(x,report.profile.mapping_type),x.retrieval_rank,x.candidate.loinc_num))
    return ordered[:report.config.shortlist_limit if limit is None else limit]
