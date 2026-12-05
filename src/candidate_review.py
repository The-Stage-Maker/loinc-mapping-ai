"""Bounded RAG context, typed advisory claims, and deterministic grounding checks."""
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field
from src.extraction import fingerprint
from src.grounding_diagnostics import ReviewError, GroundingError
from src.llm.base import ProviderReply
from src.models import Axis, Track
from src.scoring_models import AXES, CORE_AXES, ComparisonProfile, ScoredCandidate, ScoringReport

PROMPT_PATH=Path(__file__).resolve().parents[1]/'prompts/candidate_review_v1.txt'
PROMPT_VERSION='candidate_review_v1'
MAX_CONTEXT_BYTES=128_000


class Strict(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)


class Reference(Strict):
    kind: Literal['profile','method','axis','points','coverage','exclusion','hard_conflict','unresolved','retrieval']
    mapping_type: Track
    candidate_code: str | None = None
    axis: Axis | None = None
    index: int | None = None


class ReviewContext(Strict):
    context_id: str
    mapping_type: Track
    loinc_version: str
    profile: ComparisonProfile
    profile_origin: Literal['extraction_review','manual_assertion','synthetic_test']
    eligible: list[ScoredCandidate] = Field(max_length=5)
    excluded: list[ScoredCandidate] = Field(max_length=3)
    references: dict[str,Reference]
    unresolved: dict[str,str]
    retrieval_query: str
    retrieval_strategy: str
    retrieval_limited: bool
    supplied_pool_count: int
    omitted_from_context_count: int
    limitations: list[str]
    scoring_version: str
    rules_version: str
    outcome: Literal['ELIGIBLE_FOR_HUMAN_REVIEW','INFORMATION_REQUIRED','NO_ELIGIBLE_IN_POOL']


class Claim(Strict):
    kind: Literal['AXIS_MATCH','AXIS_COMPATIBLE','AXIS_UNKNOWN','AXIS_CONFLICT','POINTS','COVERAGE','METHOD_OPTIONAL','EXCLUDED','HARD_CONFLICT']
    axis: Axis | None = None
    evidence_refs: list[str] = Field(min_length=1,max_length=1)


class CandidateExplanation(Strict):
    candidate_code: str
    claims: list[Claim] = Field(min_length=1,max_length=12)


class Difference(Strict):
    left_code: str
    right_code: str
    axis: Axis
    evidence_refs: list[str] = Field(min_length=2,max_length=2)


class Question(Strict):
    evidence_refs: list[str] = Field(min_length=1,max_length=1)


class CandidateReviewResponse(Strict):
    context_id: str
    mapping_type: Track
    outcome: Literal['ELIGIBLE_FOR_HUMAN_REVIEW','INFORMATION_REQUIRED','NO_ELIGIBLE_IN_POOL']
    candidate_reviews: list[CandidateExplanation] = Field(max_length=5)
    excluded_discussions: list[CandidateExplanation] = Field(max_length=3)
    comparisons: list[Difference] = Field(max_length=10)
    questions: list[Question] = Field(max_length=16)
    limitation_refs: list[str] = Field(min_length=1,max_length=1)
    requires_human_review: Literal[True] = True


class CandidateReviewProvider(Protocol):
    def review_candidates(self, context: ReviewContext) -> ProviderReply: ...


@dataclass(frozen=True)
class ContextSnapshot:
    context_json: str
    @property
    def context(self):return ReviewContext.model_validate_json(self.context_json)


def build_review_context(report: ScoringReport, *, profile_origin='manual_assertion', revision_token='') -> ContextSnapshot:
    """Use only controller-produced scoring records. No DB, key, ledger or raw assay access."""
    # Validate/clone to detach all mutable candidate models from caller state.
    report=ScoringReport.model_validate_json(report.model_dump_json())
    all_items=report.ranked_active+report.other_status
    codes=[x.candidate.loinc_num for x in all_items]
    if len(codes)!=len(set(codes)) or len(all_items)>200:raise ReviewError('Invalid or unbounded scoring pool.')
    by_code={x.candidate.loinc_num:x for x in all_items}
    for item in report.shortlist:
        if item.candidate.loinc_num not in by_code or item!=by_code[item.candidate.loinc_num] or not item.eligible_for_shortlist or item.hard_conflicts or item.candidate.status!='ACTIVE':
            raise ReviewError('Shortlist is inconsistent with deterministic eligibility.')
    if len({x.candidate.loinc_num for x in report.shortlist})!=len(report.shortlist):raise ReviewError('Duplicate shortlist entry.')
    if any(x.candidate.loinc_version!=report.loinc_version for x in all_items):raise ReviewError('Release mismatch.')
    if any([x.axis for x in item.comparisons]!=list(AXES) for item in all_items):raise ReviewError('Six-axis comparisons required.')
    identifier=fingerprint([report.model_dump(mode='json'),profile_origin,revision_token])
    prefix=report.profile.mapping_type+':'+identifier[:32]+':'
    references={}
    def ref(label,kind,code=None,axis=None,index=None):
        key=prefix+label
        references[key]=Reference(kind=kind,mapping_type=report.profile.mapping_type,candidate_code=code,axis=axis,index=index)
        return key
    for axis in AXES:ref('profile:'+axis,'profile',axis=axis)
    ref('method','method');ref('retrieval','retrieval')
    eligible=list(report.shortlist)
    excluded=sorted([item for item in all_items if not item.eligible_for_shortlist],
                    key=lambda item:(-item.weighted_score,not bool(item.hard_conflicts),item.retrieval_rank,item.candidate.loinc_num))[:3]
    for item in eligible+excluded:
        code=item.candidate.loinc_num
        for axis in AXES:ref(code+':'+axis,'axis',code,axis)
        ref(code+':points','points',code);ref(code+':coverage','coverage',code)
        if item in excluded:
            ref(code+':excluded','exclusion',code)
            for i,conflict in enumerate(item.hard_conflicts):ref(code+':hard:'+str(i),'hard_conflict',code,conflict.axis,i)
    unresolved={}
    for axis in CORE_AXES:
        evidence=getattr(report.profile,axis)
        if evidence.provenance!='explicit':
            key=ref('unresolved:'+axis,'unresolved',axis=axis)
            unresolved[key]=f'Clarify/confirm {axis}: current provenance is {evidence.provenance}; it is not established explicit core evidence.'
    if report.profile.method_distinguishing=='unknown' or (report.profile.method_distinguishing=='yes' and report.profile.method.value is None):
        key=ref('unresolved:method','unresolved',axis='method')
        unresolved[key]='Clarify whether Method is clinically distinguishing and, if so, its supported identity.'
    if report.profile.complex_panel:
        key=ref('unresolved:panel','unresolved')
        unresolved[key]='Obtain expert panel/component-membership evidence; current imported data cannot establish membership.'
    if not eligible:
        unknown_axes={c.axis for item in all_items for c in item.comparisons if c.state=='UNKNOWN'}
        # An absent non-distinguishing Method is intentionally allowed, not a new missing fact.
        if report.profile.method_distinguishing=='no' and report.profile.method.value is None:unknown_axes.discard('method')
        for axis in AXES:
            if axis in unknown_axes and not any(references[key].axis==axis for key in unresolved):
                key=ref('unresolved:relationship:'+axis,'unresolved',axis=axis)
                unresolved[key]=f'Seek expert review of unresolved {axis} relationships in this pool; do not assume missing evidence is a mismatch.'
    outcome='ELIGIBLE_FOR_HUMAN_REVIEW' if eligible else 'INFORMATION_REQUIRED' if unresolved else 'NO_ELIGIBLE_IN_POOL'
    context=ReviewContext(context_id=identifier,mapping_type=report.profile.mapping_type,loinc_version=report.loinc_version,
        profile=report.profile,profile_origin=profile_origin,eligible=eligible,excluded=excluded,references=references,
        unresolved=unresolved,retrieval_query=report.retrieval_query,retrieval_strategy=report.retrieval_strategy,
        retrieval_limited=report.retrieval_limited,supplied_pool_count=len(all_items),
        omitted_from_context_count=len(all_items)-len(eligible)-len(excluded),limitations=report.limitations,
        scoring_version=report.config.version,rules_version=report.rules_version,outcome=outcome)
    text=context.model_dump_json()
    if len(text.encode())>MAX_CONTEXT_BYTES:raise ReviewError('Review context exceeds the offline size bound; no content was truncated or generated.')
    if re.search(r'sk-(?:proj-)?[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',text):
        raise ReviewError('Possible credential-like content: review context withheld.')
    return ContextSnapshot(text)


def _items(context):return {x.candidate.loinc_num:x for x in context.eligible+context.excluded}


def validate_review(context: ReviewContext, response: CandidateReviewResponse) -> None:
    """Fail closed at first violation, with bounded diagnostic metadata only."""
    def fail(rule,loc,**metadata):raise GroundingError(rule,context,loc,**metadata)
    if response.context_id!=context.context_id:fail('CONTEXT_ID',['context_id'],expected='current_context',observed='different_context')
    if response.mapping_type!=context.mapping_type:fail('TRACK',['mapping_type'],expected=context.mapping_type,observed=response.mapping_type)
    if response.outcome!=context.outcome:fail('OUTCOME',['outcome'],expected=context.outcome,observed=response.outcome)
    eligible={x.candidate.loinc_num for x in context.eligible};excluded={x.candidate.loinc_num for x in context.excluded};items=_items(context)
    def source(key,kind,loc,code=None,axis=None,claim=None):
        ref=context.references.get(key)
        meta=dict(code=code,reference=key,claim=claim)
        if ref is None:fail('REFERENCE_UNKNOWN',loc,expected='present',observed='absent',**meta)
        for rule,expected,observed in [('REFERENCE_TRACK',context.mapping_type,ref.mapping_type),
            ('REFERENCE_KIND',kind,ref.kind),('REFERENCE_CANDIDATE',code,ref.candidate_code),('REFERENCE_AXIS',axis,ref.axis)]:
            if expected!=observed:
                # Candidate identities are separately bounded, never unrestricted controlled values.
                if rule=='REFERENCE_CANDIDATE':expected='supported';observed='unsupported'
                fail(rule,loc,expected=expected,observed=observed,**meta)
        return ref
    def discussions(values,allowed,is_excluded,field):
        codes=[x.candidate_code for x in values]
        seen_codes=set()
        for i,discussion in enumerate(values):
            code=discussion.candidate_code;loc=[field,i,'candidate_code']
            if code in seen_codes:fail('CANDIDATE_DUPLICATE',loc,code=code,expected='unique',observed='duplicate')
            seen_codes.add(code)
            if code not in allowed:fail('CANDIDATE_ALLOWLIST',loc,code=code,expected='excluded' if is_excluded else 'eligible',observed='excluded' if code in excluded else 'unapproved')
        if not is_excluded and set(codes)!=eligible:fail('ELIGIBLE_COVERAGE',[field],expected='complete',observed='incomplete')
        for i,discussion in enumerate(values):
            item=items[discussion.candidate_code];code=item.candidate.loinc_num
            seen=set()
            for j,claim in enumerate(discussion.claims):
                loc=[field,i,'claims',j];meta=dict(code=code,claim=claim.kind)
                token=claim.model_dump_json()
                if token in seen:fail('CLAIM_DUPLICATE',loc,expected='unique',observed='duplicate',**meta)
                seen.add(token);key=claim.evidence_refs[0];ref_loc=loc+['evidence_refs',0]
                if claim.kind.startswith('AXIS_'):
                    source(key,'axis',ref_loc,code,claim.axis,claim.kind)
                    if is_excluded and claim.kind!='AXIS_CONFLICT':fail('EXCLUDED_AXIS',loc,expected='AXIS_CONFLICT',observed=claim.kind,reference=key,**meta)
                    actual=next((c for c in item.comparisons if c.axis==claim.axis),None)
                    if actual is None:fail('CONTEXT_AXIS',loc+['axis'],reference=key,expected='present',observed='absent',**meta)
                    if actual.state!=claim.kind.removeprefix('AXIS_'):fail('COMPARISON_STATE',loc+['kind'],expected=actual.state,observed=claim.kind.removeprefix('AXIS_'),reference=key,**meta)
                elif claim.kind in {'POINTS','COVERAGE'}:
                    if is_excluded:fail('EXCLUDED_SCORE',loc,expected='excluded',observed=claim.kind,reference=key,**meta)
                    source(key,claim.kind.casefold(),ref_loc,code,claim=claim.kind)
                    if claim.axis is not None:fail('UNEXPECTED_AXIS',loc+['axis'],observed=claim.axis,reference=key,**meta)
                elif claim.kind=='METHOD_OPTIONAL':
                    source(key,'method',ref_loc,claim=claim.kind)
                    if (is_excluded or claim.axis is not None or context.profile.method_distinguishing!='no'
                            or context.profile.method.value is not None or (item.candidate.method or '').strip()):fail('METHOD_OPTIONAL',loc,expected='supported',observed='unsupported',reference=key,**meta)
                elif claim.kind=='EXCLUDED':
                    source(key,'exclusion',ref_loc,code,claim=claim.kind)
                    if not is_excluded or claim.axis is not None or item.eligible_for_shortlist:fail('EXCLUSION',loc,expected='excluded',observed='unsupported',reference=key,**meta)
                elif claim.kind=='HARD_CONFLICT':
                    ref=source(key,'hard_conflict',ref_loc,code,claim.axis,claim.kind)
                    if (not is_excluded or ref.index is None or not 0<=ref.index<len(item.hard_conflicts)
                            or item.hard_conflicts[ref.index].axis!=claim.axis):fail('HARD_CONFLICT',loc,expected='supported',observed='unsupported',reference=key,**meta)
    discussions(response.candidate_reviews,eligible,False,'candidate_reviews')
    discussions(response.excluded_discussions,excluded,True,'excluded_discussions')
    for i,difference in enumerate(response.comparisons):
        loc=['comparisons',i]
        if difference.left_code not in eligible or difference.right_code not in eligible or difference.left_code==difference.right_code:fail('PAIR_ALLOWLIST',loc,expected='eligible',observed='unsupported')
        for j,(key,code) in enumerate(zip(difference.evidence_refs,[difference.left_code,difference.right_code])):source(key,'axis',loc+['evidence_refs',j],code,difference.axis)
        if getattr(items[difference.left_code].candidate,difference.axis)==getattr(items[difference.right_code].candidate,difference.axis):fail('PAIR_DIFFERENCE',loc+['axis'],expected='supported',observed='unsupported')
    questions=[q.evidence_refs[0] for q in response.questions]
    if len(questions)!=len(set(questions)):fail('QUESTION_SET',['questions'],expected='unique',observed='duplicate')
    for i,key in enumerate(questions):
        if key not in context.unresolved:fail('QUESTION_SET',['questions',i,'evidence_refs',0],reference=key,expected='unresolved',observed='unsupported')
    if set(questions)!=set(context.unresolved):fail('QUESTION_SET',['questions'],expected='complete',observed='incomplete')
    for i,key in enumerate(questions):source(key,'unresolved',['questions',i,'evidence_refs',0],axis=context.references[key].axis)
    source(response.limitation_refs[0],'retrieval',['limitation_refs',0])


def review_request(context: ReviewContext):
    return {'prompt_version':PROMPT_VERSION,'messages':[{'role':'system','content':PROMPT_PATH.read_text()},
             {'role':'user','content':context.model_dump_json()}],'response_schema':CandidateReviewResponse.model_json_schema()}


@dataclass(frozen=True)
class ValidatedReview:
    context_id: str
    response_json: str
    provider_name: str
    mode: str
    prompt_version: str
    metadata_json: str | None = None


def run_review(snapshot: ContextSnapshot, provider: CandidateReviewProvider, *, allow_live=False) -> ValidatedReview:
    context=snapshot.context
    try:
        if not context.eligible:
            # No code recommendation request is needed for an empty shortlist.
            response=CandidateReviewResponse(context_id=context.context_id,mapping_type=context.mapping_type,outcome=context.outcome,
                candidate_reviews=[],excluded_discussions=[],comparisons=[],questions=[Question(evidence_refs=[key]) for key in context.unresolved],
                limitation_refs=[key for key,ref in context.references.items() if ref.kind=='retrieval'])
            excluded=[]
            for item in context.excluded:
                code=item.candidate.loinc_num
                claims=[]
                for key,ref in context.references.items():
                    if ref.candidate_code==code and ref.kind=='exclusion':claims.append(Claim(kind='EXCLUDED',evidence_refs=[key]))
                    if ref.candidate_code==code and ref.kind=='hard_conflict':claims.append(Claim(kind='HARD_CONFLICT',axis=ref.axis,evidence_refs=[key]))
                excluded.append(CandidateExplanation(candidate_code=code,claims=claims))
            response=response.model_copy(update={'excluded_discussions':excluded})
            name='Deterministic empty-shortlist summary';mode='deterministic'
        else:
            if getattr(provider,'mode',None)=='live' and not allow_live:raise ReviewError('Live review requires explicit task authorization.')
            reply=provider.review_candidates(snapshot.context)  # detached copy; provider cannot mutate validation source
            if reply.mode not in ({'mock','live'} if allow_live else {'mock'}) or reply.prompt_version!=PROMPT_VERSION:raise ReviewError('Review mode or prompt version not authorized.')
            response=CandidateReviewResponse.model_validate_json(reply.content);name=reply.provider_name;mode=reply.mode
        validate_review(context,response)
    except GroundingError:
        raise
    except Exception:
        raise ReviewError('Candidate review failed grounding/shape validation or provider execution. No recommendation or fallback was produced.') from None
    return ValidatedReview(context.context_id,response.model_dump_json(),name,mode,PROMPT_VERSION,
                           reply.metadata_json if context.eligible else None)
