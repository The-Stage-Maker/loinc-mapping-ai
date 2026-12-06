"""Protected DRAFT preparation gate. Never creates a workbook or approves submission."""
from datetime import datetime,timezone
from typing import Literal
from uuid import uuid4
from pathlib import Path
from pydantic import Field,model_validator
from openpyxl import load_workbook
from src.extraction import fingerprint
from src.consistency import manual_consistency_issues
from src.human_decision import DecisionContext,DecisionHistory,Outcome,checked_report
from src.loinc_db import sha256_file
from src.mapto import MapToReview,validate_binding
from src.models import Track
from src.scoring_models import Contract,ScoringReport,CORE_AXES


class DraftFacts(Contract):
    local_name: str = Field(default='',max_length=500)
    description: str = Field(default='',max_length=8000)
    units: str = Field(default='',max_length=300)
    units_not_applicable: bool = False
    units_explanation: str = Field(default='',max_length=1000)
    typical_answers: list[str] = Field(default_factory=list,max_length=30)
    source: str = 'Human-entered synthetic draft information'


class InvestigationConfirmation(Contract):
    investigation_reviewed: bool = False
    mapto_reviewed: bool = False
    draft_appropriate: bool = False
    rationale: str = Field(default='',max_length=4000)

    @property
    def meaningful(self):
        return len(self.rationale.split())>=3 and sum(c.isalnum() for c in self.rationale)>=12


class TemplateInspection(Contract):
    sha256: str
    sheets: list[str]
    submission_headers: dict[str,str]
    header_comments: dict[str,str]
    submitter_fields: dict[str,str]
    named_ranges: dict[str,str]
    formula_cells: list[str]


def inspect_template(path: Path) -> TemplateInspection:
    """Read only; header coordinates verified, not inferred from the example row."""
    before=sha256_file(path)
    book=load_workbook(path,read_only=False,data_only=False)
    try:
        if not {'Submitter Information','Submission','Example Submission'}<=set(book.sheetnames):
            raise ValueError('Unsupported official template layout.')
        sheet=book['Submission'];headers={c.column_letter:str(c.value) for c in sheet[1] if c.value is not None}
        expected={'F':'Local Test Name','J':'Test Description','K':'Local Units Of Measure',
            'V':'Analyte/Component ','W':'Property','X':'Timing','Y':'System/Specimen','Z':'Scale','AA':'Method'}
        if any(headers.get(k)!=v for k,v in expected.items()):raise ValueError('Template headers changed; review field mapping.')
        result=TemplateInspection(sha256=before,sheets=book.sheetnames,submission_headers=headers,
            header_comments={c.column_letter:c.comment.text for c in sheet[1] if c.comment},
            submitter_fields={c.coordinate:str(c.value) for row in book['Submitter Information'] for c in row if c.value},
            named_ranges={k:v.attr_text for k,v in book.defined_names.items()},
            formula_cells=[sh.title+'!'+c.coordinate for sh in book for row in sh for c in row if c.data_type=='f'])
    finally:book.close()
    if sha256_file(path)!=before:raise ValueError('Template changed during inspection.')
    return result


class ReadinessAssessment(Contract):
    assessed: Literal[True] = True
    track: Track
    context_fingerprint: str
    assessment_fingerprint: str
    blockers: list[str]
    draft_preparation_allowed: bool
    submission_ready: Literal[False] = False
    limitations: tuple[str,...] = ('Bounded local investigation, not exhaustive terminology absence.',
        'Draft preparation only; actual submission requires additional review and missing information.')

    @model_validator(mode='after')
    def consistent_gate(self):
        if self.draft_preparation_allowed != (not self.blockers):
            raise ValueError('Draft permission must agree with all readiness blockers.')
        return self


def assess_readiness(context: DecisionContext, history: DecisionHistory, review: MapToReview | None,
                     facts: DraftFacts, template: TemplateInspection | None,
                     confirmation: InvestigationConfirmation) -> ReadinessAssessment:
    report=checked_report(ScoringReport.model_validate_json(context.report_json));block=[]
    if report.profile.mapping_type!=context.track:raise ValueError('Readiness track differs.')
    current=history.current(context)
    if current is None or current.request.outcome!=Outcome.CONSIDER_NEW_TERM:
        block.append('HUMAN_REVIEW_REQUIRED: record current provisional CONSIDER_NEW_TERM disposition.')
    essential=[a for a in CORE_AXES if getattr(report.profile,a).provenance!='explicit']
    if not facts.local_name.strip():essential.append('local test name (template F)')
    if not facts.description.strip():essential.append('test description (template J)')
    p=report.profile
    if p.method_distinguishing=='unknown' or (p.method_distinguishing=='yes' and p.method.provenance!='explicit'):
        essential.append('supported Method applicability/identity')
    if p.method.provenance=='inferred':essential.append('confirm inferred Method')
    if p.complex_panel:essential.append('independent panel membership investigation')
    if (p.scale.value or '').strip().casefold() in {'qn','quantitative'} and not facts.units.strip() and not (facts.units_not_applicable and len(facts.units_explanation.split())>=3):
        essential.append('units or explicit supported non-applicability (template K)')
    if facts.units.strip() and facts.units_not_applicable:essential.append('resolve contradictory units applicability')
    property_evidence=p.property.model_copy(update={'supporting_text':p.property.supporting_text+' '+facts.units})
    if manual_consistency_issues(p.model_copy(update={'property':property_evidence})):
        essential.append('resolve draft units/profile evidence inconsistency')
    if essential:block.append('ESSENTIAL_INFORMATION_MISSING: '+', '.join(essential))
    if any(x.eligible_for_shortlist for x in report.ranked_active):
        block.append('EXISTING_ELIGIBLE_CANDIDATE: review existing ordinary candidates.')
    unresolved_ordinary=[]
    for item in report.ranked_active:
        optional=(not (item.candidate.method or '').strip() and p.method_distinguishing=='no' and p.method.value is None)
        if not item.eligible_for_shortlist and not item.hard_conflicts and any(c.state=='UNKNOWN' and not(c.axis=='method' and optional) for c in item.comparisons):
            unresolved_ordinary.append(item.candidate.loinc_num)
    if unresolved_ordinary:block.append('INVESTIGATION_REQUIRED: unresolved ordinary candidate relationships '+', '.join(unresolved_ordinary))
    if review is None:
        block.append('MAPTO_REVIEW_REQUIRED: official direct lookup unavailable/unperformed.')
    else:
        validate_binding(report,review)
        if context.related_evidence_fingerprint!=review.evidence_fingerprint:
            raise ValueError('Decision is not bound to this current MapTo evidence.')
        if any(x.eligible_for_shortlist for x in review.target_report.ranked_active):
            block.append('EXISTING_ELIGIBLE_CANDIDATE: independently evaluated MapTo target available.')
        unresolved=[]
        for item in review.target_report.ranked_active+review.target_report.other_status:
            # A confirmed conflict resolves rejection, never grants replacement eligibility.
            if item.hard_conflicts:continue
            optional=(not (item.candidate.method or '').strip() and p.method_distinguishing=='no' and p.method.value is None)
            if item.candidate.status!='ACTIVE' or any(c.state=='UNKNOWN' and not(c.axis=='method' and optional) for c in item.comparisons) or any('Panel/' in x for x in item.review_reasons):
                unresolved.append(item.candidate.loinc_num)
        if unresolved:block.append('MAPTO_REVIEW_REQUIRED: unresolved direct targets '+', '.join(unresolved))
        if review.sources and not confirmation.mapto_reviewed:
            block.append('MAPTO_REVIEW_REQUIRED: explicitly review direct rows, empty results and comparisons.')
    if not confirmation.investigation_reviewed:
        block.append('INVESTIGATION_REQUIRED: review bounded searches and remaining alternatives.')
    if not confirmation.draft_appropriate or not confirmation.meaningful:
        block.append('HUMAN_REVIEW_REQUIRED: explicit draft approval and meaningful rationale required.')
    if template is None:block.append('TEMPLATE_REVIEW_REQUIRED: official template inspection unavailable.')
    digest=fingerprint([context.model_dump(),current.decision_id if current else None,
        review.model_dump(mode='json') if review else None,facts.model_dump(),template.model_dump() if template else None,confirmation.model_dump()])
    return ReadinessAssessment(track=context.track,context_fingerprint=context.context_fingerprint,
        assessment_fingerprint=digest,blockers=block,draft_preparation_allowed=not block)


class ReadinessApproval(Contract):
    approval_id: str
    recorded_at_utc: str
    scope: str
    decision_id: str
    assessment: ReadinessAssessment
    confirmation: InvestigationConfirmation
    state: Literal['current','stale','superseded'] = 'current'
    prior_approval_id: str | None = None


class DraftField(Contract):
    template_column: str
    value: str | None
    provenance: Literal['explicit','inferred','unknown']
    source: str
    supporting_text: str


class DraftPreparationPacket(Contract):
    """Narrow in-memory Phase 4 input; obtainable only through the current approval guard."""
    approval_id: str
    decision_id: str
    track: Track
    release: str
    context_fingerprint: str
    template_sha256: str
    fields: list[DraftField]
    original_report_json: str
    mapto_json: str
    remaining_submission_information: tuple[str,...] = ('Submitter identity and contact details',
        'Synthetic local/battery codes if applicable','Normal range, references, instrument/reagent details if applicable',
        'Public or synthetic example report; never patient data','Final qualified human review and permission to submit')
    draft_only: Literal[True] = True
    submission_ready: Literal[False] = False


class ReadinessHistory:
    """Session-only approvals. No filesystem writes, workbook generation or API clients."""
    def __init__(self):self.records: list[ReadinessApproval]=[]

    def invalidate(self,scope: str,assessment_fingerprint: str | None=None):
        self.records=[r.model_copy(update={'state':'stale'}) if r.scope==scope and r.state=='current'
            and r.assessment.assessment_fingerprint!=assessment_fingerprint else r for r in self.records]

    def synchronize(self,history: DecisionHistory):
        for r in self.records:
            if r.state!='current':continue
            context=history.contexts.get(r.scope)
            current=history.current(context) if context else None
            if not current or current.decision_id!=r.decision_id:self.invalidate(r.scope)

    def approve(self,context,history,review,facts,template,confirmation):
        assessment=assess_readiness(context,history,review,facts,template,confirmation)
        self.invalidate(context.scope,assessment.assessment_fingerprint)
        if not assessment.draft_preparation_allowed:raise ValueError('Draft readiness is blocked.')
        old=next((r for r in reversed(self.records) if r.scope==context.scope),None)
        if old and old.state=='current' and old.assessment==assessment:return old
        current=history.current(context)
        record=ReadinessApproval(approval_id=str(uuid4()),recorded_at_utc=datetime.now(timezone.utc).isoformat(),
            scope=context.scope,decision_id=current.decision_id,assessment=assessment,confirmation=confirmation,
            prior_approval_id=old.approval_id if old else None)
        self.records.append(record);return record

    def for_draft(self,context,history,review,facts,template,confirmation,*,settings) -> DraftPreparationPacket:
        assessment=assess_readiness(context,history,review,facts,template,confirmation)
        self.invalidate(context.scope,assessment.assessment_fingerprint);self.synchronize(history)
        approval=next((r for r in reversed(self.records) if r.scope==context.scope and r.state=='current'
            and r.assessment==assessment),None)
        if not approval or not assessment.draft_preparation_allowed:raise ValueError('No current human-approved draft readiness.')
        from src.mapto import direct_review
        from src.scoring import load_scoring_config
        report=checked_report(ScoringReport.model_validate_json(context.report_json))
        try:
            fresh=direct_review(settings,report)
            current_template=inspect_template(settings.template_path)
            if fresh!=review or current_template!=template or load_scoring_config(settings.scoring_config_path)!=report.config:
                raise ValueError('Current source evidence differs.')
        except (ValueError,OSError) as exc:
            self.invalidate(context.scope)
            raise ValueError('Official relationships/template/policy unavailable or changed; review again.') from exc
        fields=[DraftField(template_column=column,value=value or None,provenance='explicit' if value else 'unknown',
            source=facts.source,supporting_text=value) for column,value in [('F',facts.local_name),('J',facts.description),('K',facts.units),('N','; '.join(facts.typical_answers))]]
        for axis,column in [('component','V'),('property','W'),('time_aspect','X'),('system','Y'),('scale','Z'),('method','AA')]:
            evidence=getattr(report.profile,axis)
            fields.append(DraftField(template_column=column,value=evidence.value,provenance=evidence.provenance,
                source=evidence.source,supporting_text=evidence.supporting_text))
        return DraftPreparationPacket(approval_id=approval.approval_id,decision_id=approval.decision_id,
            track=context.track,release=report.loinc_version,context_fingerprint=context.context_fingerprint,
            template_sha256=template.sha256,fields=fields,original_report_json=context.report_json,mapto_json=review.model_dump_json())
