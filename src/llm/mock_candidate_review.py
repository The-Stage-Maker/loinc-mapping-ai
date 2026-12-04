"""Deterministic structured-claim selection, explicitly simulated; no AI/API calls."""
from src.candidate_review import (CandidateReviewResponse,CandidateExplanation,Claim,Difference,Question,
                                  ReviewContext,PROMPT_VERSION)
from src.llm.base import ProviderReply


class MockCandidateReviewProvider:
    identity='mock_candidate_review_v1'

    def review_candidates(self,context: ReviewContext) -> ProviderReply:
        def ref(kind,code=None,axis=None,index=None):
            return next(key for key,item in context.references.items()
                        if (item.kind,item.candidate_code,item.axis,item.index)==(kind,code,axis,index))
        candidates=[];excluded=[];differences=[]
        for item in context.eligible:
            code=item.candidate.loinc_num
            claims=[Claim(kind='AXIS_'+c.state,axis=c.axis,evidence_refs=[ref('axis',code,c.axis)]) for c in item.comparisons]
            claims.extend([Claim(kind='POINTS',evidence_refs=[ref('points',code)]),Claim(kind='COVERAGE',evidence_refs=[ref('coverage',code)])])
            if context.profile.method_distinguishing=='no' and context.profile.method.value is None and not (item.candidate.method or '').strip():
                claims.append(Claim(kind='METHOD_OPTIONAL',evidence_refs=[ref('method')]))
            candidates.append(CandidateExplanation(candidate_code=code,claims=claims))
        for item in context.excluded:
            code=item.candidate.loinc_num
            claims=[Claim(kind='EXCLUDED',evidence_refs=[ref('exclusion',code)])]
            claims.extend(Claim(kind='HARD_CONFLICT',axis=c.axis,evidence_refs=[ref('hard_conflict',code,c.axis,index)]) for index,c in enumerate(item.hard_conflicts))
            excluded.append(CandidateExplanation(candidate_code=code,claims=claims))
        for i,left in enumerate(context.eligible):
            for right in context.eligible[i+1:]:
                for axis in ['component','property','time_aspect','system','scale','method']:
                    if getattr(left.candidate,axis)!=getattr(right.candidate,axis):
                        differences.append(Difference(left_code=left.candidate.loinc_num,right_code=right.candidate.loinc_num,
                            axis=axis,evidence_refs=[ref('axis',left.candidate.loinc_num,axis),ref('axis',right.candidate.loinc_num,axis)]))
                        break
        response=CandidateReviewResponse(context_id=context.context_id,mapping_type=context.mapping_type,outcome=context.outcome,
            candidate_reviews=candidates,excluded_discussions=excluded,comparisons=differences,
            questions=[Question(evidence_refs=[key]) for key in context.unresolved],limitation_refs=[ref('retrieval')])
        return ProviderReply(response.model_dump_json(),'Mock Candidate Review (simulated claim selection)','mock',PROMPT_VERSION)
