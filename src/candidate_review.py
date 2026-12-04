"""Bounded RAG context, typed advisory claims, and deterministic grounding checks."""
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field
from src.extraction import fingerprint
from src.llm.base import ProviderReply
from src.models import Axis, Track
from src.scoring_models import AXES, CORE_AXES, ComparisonProfile, ScoredCandidate, ScoringReport

PROMPT_PATH=Path(__file__).resolve().parents[1]/'prompts/candidate_review_v1.txt'
PROMPT_VERSION='candidate_review_v1'
MAX_CONTEXT_BYTES=128_000


class ReviewError(ValueError):
    pass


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
    if (response.context_id,response.mapping_type,response.outcome)!=(context.context_id,context.mapping_type,context.outcome):raise ReviewError('Review context, track or outcome mismatch.')
    eligible={x.candidate.loinc_num for x in context.eligible};excluded={x.candidate.loinc_num for x in context.excluded};items=_items(context)
    def source(key,kind,code=None,axis=None):
        ref=context.references.get(key)
        if ref is None or (ref.mapping_type,ref.kind,ref.candidate_code,ref.axis)!=(context.mapping_type,kind,code,axis):raise ReviewError('Evidence reference does not support this claim identity.')
        return ref
    def discussions(values,allowed,is_excluded):
        codes=[x.candidate_code for x in values]
        if len(codes)!=len(set(codes)) or set(codes)-allowed:raise ReviewError('Candidate outside supplied allowlist or duplicate review.')
        if not is_excluded and set(codes)!=eligible:raise ReviewError('Eligible review coverage mismatch.')
        for discussion in values:
            item=items[discussion.candidate_code];code=item.candidate.loinc_num
            seen=set()
            for claim in discussion.claims:
                token=claim.model_dump_json()
                if token in seen:raise ReviewError('Duplicate claim.')
                seen.add(token);key=claim.evidence_refs[0]
                if claim.kind.startswith('AXIS_'):
                    source(key,'axis',code,claim.axis)
                    if is_excluded and claim.kind!='AXIS_CONFLICT':raise ReviewError('Excluded discussion must remain conflict/withholding context.')
                    actual=next(c for c in item.comparisons if c.axis==claim.axis)
                    if actual.state!=claim.kind.removeprefix('AXIS_'):raise ReviewError('Structured claim contradicts comparison.')
                elif claim.kind in {'POINTS','COVERAGE'}:
                    if is_excluded:raise ReviewError('Excluded candidates cannot be promoted by a score claim.')
                    source(key,claim.kind.casefold(),code)
                    if claim.axis is not None:raise ReviewError('Unexpected axis.')
                elif claim.kind=='METHOD_OPTIONAL':
                    source(key,'method')
                    if (is_excluded or claim.axis is not None or context.profile.method_distinguishing!='no'
                            or context.profile.method.value is not None or (item.candidate.method or '').strip()):raise ReviewError('Method exemption unsupported.')
                elif claim.kind=='EXCLUDED':
                    source(key,'exclusion',code)
                    if not is_excluded or claim.axis is not None or item.eligible_for_shortlist:raise ReviewError('Exclusion claim unsupported.')
                elif claim.kind=='HARD_CONFLICT':
                    ref=source(key,'hard_conflict',code,claim.axis)
                    if not is_excluded or ref.index is None or item.hard_conflicts[ref.index].axis!=claim.axis:raise ReviewError('Hard conflict claim unsupported.')
    discussions(response.candidate_reviews,eligible,False);discussions(response.excluded_discussions,excluded,True)
    for difference in response.comparisons:
        if difference.left_code not in eligible or difference.right_code not in eligible or difference.left_code==difference.right_code:raise ReviewError('Comparison outside eligible shortlist.')
        for key,code in zip(difference.evidence_refs,[difference.left_code,difference.right_code]):source(key,'axis',code,difference.axis)
        if getattr(items[difference.left_code].candidate,difference.axis)==getattr(items[difference.right_code].candidate,difference.axis):raise ReviewError('Claimed difference is absent.')
    questions=[q.evidence_refs[0] for q in response.questions]
    if len(questions)!=len(set(questions)) or set(questions)!=set(context.unresolved):raise ReviewError('Clarification must cover only supplied unresolved information.')
    for key in questions:source(key,'unresolved',axis=context.references[key].axis)
    source(response.limitation_refs[0],'retrieval')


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


def run_review(snapshot: ContextSnapshot, provider: CandidateReviewProvider) -> ValidatedReview:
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
            reply=provider.review_candidates(snapshot.context)  # detached copy; provider cannot mutate validation source
            if reply.mode!='mock' or reply.prompt_version!=PROMPT_VERSION:raise ReviewError('Only offline mock review is enabled in Phase 2B-1.')
            response=CandidateReviewResponse.model_validate_json(reply.content);name=reply.provider_name;mode=reply.mode
        validate_review(context,response)
    except Exception:
        raise ReviewError('Candidate review failed grounding/shape validation or provider execution. No recommendation or fallback was produced.') from None
    return ValidatedReview(context.context_id,response.model_dump_json(),name,mode,PROMPT_VERSION)
