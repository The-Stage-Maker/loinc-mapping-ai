"""Freshly authorized, package-preserving DRAFT materials. No API or submission action."""
from dataclasses import dataclass
from datetime import datetime,timezone
from hashlib import sha256
import json,re
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo
from src.config import ATTRIBUTION,Settings
from src.extraction import fingerprint
from src.draft_readiness import (DraftPreparationPacket,DraftFacts,InvestigationConfirmation,
    ReadinessHistory,TemplateInspection)
from src.human_decision import DecisionContext,DecisionHistory
from src.mapto import MapToReview
from src.ooxml import inspect_package,apply_probe,verify_probe,ProbeError

TEMPLATE_SHA256='7e13ef990d6dd821dd657625d20fd2f6e43ce76a16dd935f6eadfcf894a63d98'
# Independently checked against actual headers; no translation of supplied semantic values.
FIELD_HEADERS={'F':'Local Test Name','J':'Test Description','K':'Local Units Of Measure','N':'Answers',
    'V':'Analyte/Component ','W':'Property','X':'Timing','Y':'System/Specimen','Z':'Scale','AA':'Method'}
STATUS_HEADER='General Comments'
HEADERS=tuple(FIELD_HEADERS.values())+(STATUS_HEADER,)
AXIS_COLUMNS={'V':'component','W':'property','X':'time_aspect','Y':'system','Z':'scale','AA':'method'}
STATUS_TEXT='DRAFT - NOT APPROVED FOR SUBMISSION. Educational prototype. Qualified human review required. No automatic code assignment or submission.'
NAME=re.compile(r'^LOINC_New_Term_DRAFT_\d{8}_\d{6}_[a-f0-9]{12}\.xlsx$')
VERSION='protected_workbook_v1'


class SubmissionError(ValueError):
    """Bounded safe diagnostic: never include arbitrary exception text or user inputs."""


@dataclass(frozen=True)
class DraftRequest:
    settings: Settings
    context: DecisionContext
    decisions: DecisionHistory
    readiness: ReadinessHistory
    mapto: MapToReview
    facts: DraftFacts
    template: TemplateInspection
    confirmation: InvestigationConfirmation


@dataclass(frozen=True)
class GeneratedDraft:
    scope: str
    key: str
    packet_json: str
    filename: str
    workbook: bytes
    companion: bytes
    workbook_sha256: str
    companion_sha256: str


def authorize(request:DraftRequest,supplied_packet:DraftPreparationPacket|None=None) -> DraftPreparationPacket:
    try:
        if sha256(request.settings.template_path.read_bytes()).hexdigest()!=TEMPLATE_SHA256:raise ValueError('Unreviewed or changed template.')
        packet=request.readiness.for_draft(request.context,request.decisions,request.mapto,
            request.facts,request.template,request.confirmation,settings=request.settings)
        packet=DraftPreparationPacket.model_validate_json(packet.model_dump_json())
        if supplied_packet is not None and supplied_packet!=packet:raise ValueError('Packet differs.')
        if packet.template_sha256!=TEMPLATE_SHA256:raise ValueError('Unreviewed template.')
        return packet
    except (ValueError,OSError,KeyError,TypeError) as exc:
        raise SubmissionError('DRAFT.AUTHORIZATION_FAILED: review current readiness, evidence and template.') from exc


def plan(packet:DraftPreparationPacket,context:DecisionContext):
    fields={f.template_column:f for f in packet.fields}
    if len(fields)!=len(packet.fields) or set(fields)!=set(FIELD_HEADERS):raise SubmissionError('DRAFT.FIELD_CONTRACT_INVALID')
    edits={};rows=[];profile=json.loads(packet.original_report_json)['profile'];provenance=context.profile_provenance
    for col,title in FIELD_HEADERS.items():
        f=fields[col];axis=AXIS_COLUMNS.get(col)
        category='human_entered' if f.value is not None else 'missing_or_unsupported'
        confirmation_ref=packet.decision_id
        if f.provenance=='inferred':category='inferred_not_confirmed_as_fact'
        if axis and provenance and provenance.kind!='manual' and f.value is not None:
            confirmation_ref=provenance.confirmation_references.get(axis,'')
            if not re.fullmatch(r'[a-f0-9]{64}',confirmation_ref) or not provenance.provider or not provenance.prompt_version:
                raise SubmissionError('DRAFT.PROVENANCE_BINDING_INVALID')
            if f.provenance=='explicit':category='human_confirmed_live_ai_extracted' if provenance.kind=='reviewed_live_extraction' else 'human_confirmed_mock_fixture'
        elif axis and context.scope.startswith('extraction_review:') and provenance is None:
            category='reviewed_extraction_origin_unrecorded' if f.value is not None else category
        if axis=='method' and f.value is None and profile['method_distinguishing']=='no':category='intentionally_unknown_non_distinguishing'
        if f.value is not None:edits[col+'2']=f.value
        rows.append({'cell':col+'2','template_field':title,'value':f.value,'category':category,
            'evidence_provenance':f.provenance,'source':f.source,'supporting_evidence':f.supporting_text,
            'confirmation_reference':confirmation_ref,'populated':f.value is not None})
    # A verified General Comments field carries application status, not clinical narrative.
    edits['AB2']=STATUS_TEXT
    rows.append({'cell':'AB2','template_field':STATUS_HEADER,'value':STATUS_TEXT,'category':'deterministic',
        'source':'Application safety label '+VERSION,'supporting_evidence':'Current guarded packet is draft_only=true and submission_ready=false.',
        'confirmation_reference':packet.approval_id,'populated':True,'evidence_provenance':'derived'})
    return edits,rows


def template_bytes(request:DraftRequest,packet:DraftPreparationPacket):
    original=request.settings.template_path.read_bytes()
    if sha256(original).hexdigest()!=TEMPLATE_SHA256 or packet.template_sha256!=TEMPLATE_SHA256:raise SubmissionError('DRAFT.TEMPLATE_CHANGED')
    package=inspect_package(original,TEMPLATE_SHA256,headers=HEADERS)
    expected={title:col+'2' for col,title in FIELD_HEADERS.items()}|{STATUS_HEADER:'AB2'}
    if package.allowed!=expected:raise SubmissionError('DRAFT.HEADER_MAPPING_CHANGED')
    return original


def cache_key(packet):return fingerprint([VERSION,packet.model_dump(mode='json')])


def report_for(request,packet,rows,verification,workbook_hash,filename,created):
    populated={r['cell'] for r in rows if r['populated']}
    outstanding=[{'cell':col+'2','template_field':name,'reason':'Not supplied or not supported by the current guarded packet; human input if applicable.'}
        for col,name in request.template.submission_headers.items() if col+'2' not in populated]
    outstanding += [{'cell':'Submitter Information!B'+ref[1:],'template_field':name,'reason':'Human input required before actual submission; never inferred.'}
        for ref,name in request.template.submitter_fields.items() if ref.startswith('A') and ref not in {'A1','A13'}]
    return {'status':'DRAFT - NOT APPROVED FOR SUBMISSION','official_template_report':False,
        'notice':'Application-generated companion, not part of the official LOINC submission template.',
        'synthetic_demonstration':request.context.scope.startswith('synthetic_demo:'),
        'reviewer_notice':'AUTOMATED SIMULATED reviewer actions; not owner/clinical approval.' if request.context.scope.startswith('synthetic_demo:') else 'Local human attestations; reviewer identity/clinical credentials not authenticated.',
        'generated_at_utc':created,'track':packet.track,'configured_loinc_release':packet.release,
        'approval_id':packet.approval_id,'decision_id':packet.decision_id,'context_fingerprint':packet.context_fingerprint,
        'guarded_packet_fingerprint':fingerprint(packet.model_dump(mode='json')),'template_sha256':packet.template_sha256,
        'filename':filename,'workbook_sha256':workbook_hash,'submission_ready':False,'native_excel_verified':False,
        'overall_compatibility':'PARTIAL','fields':rows,'outstanding_fields':outstanding,
        'remaining_submission_information':list(packet.remaining_submission_information),
        'units_non_applicability_evidence':request.facts.units_explanation if request.facts.units_not_applicable else None,
        'profile_origin':request.context.profile_provenance.model_dump() if request.context.profile_provenance else None,
        'bounded_search_notice':'This investigation does not establish global terminology absence.',
        'approval_rationale':request.confirmation.rationale,'attribution':ATTRIBUTION,
        'verification':verification,'scoring_and_evidence':json.loads(packet.original_report_json),'mapto_evidence':json.loads(packet.mapto_json)}


class DraftSession:
    """Per-session immutable bytes; no automatic generation or disk writes."""
    def __init__(self):self.materials:dict[str,GeneratedDraft]={}

    def synchronize(self,decisions,readiness):
        for scope,item in list(self.materials.items()):
            packet=DraftPreparationPacket.model_validate_json(item.packet_json)
            context=decisions.contexts.get(scope);current=decisions.current(context) if context else None
            if not current or current.decision_id!=packet.decision_id or not any(r.state=='current' and r.approval_id==packet.approval_id for r in readiness.records):
                self.materials.pop(scope,None)

    def generate(self,request:DraftRequest,supplied_packet=None) -> GeneratedDraft:
        scope=request.context.scope
        try:
            packet=authorize(request,supplied_packet);key=cache_key(packet)
            old=self.materials.get(scope)
            if old and old.key==key:return self.available(request)
            self.materials.pop(scope,None)
            original=template_bytes(request,packet);edits,rows=plan(packet,request.context)
            output,verification=apply_probe(original,TEMPLATE_SHA256,edits,headers=HEADERS)
            if sha256(request.settings.template_path.read_bytes()).hexdigest()!=TEMPLATE_SHA256:raise SubmissionError('DRAFT.TEMPLATE_CHANGED')
            # Recheck authorization after processing; no stale request is published.
            if authorize(request)!=packet:raise SubmissionError('DRAFT.CONTEXT_CHANGED')
            now=datetime.now(timezone.utc);filename='LOINC_New_Term_DRAFT_'+now.astimezone(ZoneInfo('America/Denver')).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:12]+'.xlsx'
            verification.pop('patch_spans',None)
            digest=sha256(output).hexdigest();report=report_for(request,packet,rows,verification,digest,filename,now.isoformat())
            companion=json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False).encode()
            item=GeneratedDraft(scope,key,packet.model_dump_json(),filename,output,companion,digest,sha256(companion).hexdigest())
            # Independent verification also runs on actual retained bytes before availability.
            self._verify(request,packet,item);self.materials[scope]=item;return item
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.materials.pop(scope,None)
            if isinstance(exc,SubmissionError):raise
            raise SubmissionError('DRAFT.GENERATION_WITHHELD: authorization, value or verification failed.') from exc

    def _verify(self,request,packet,item):
        if item.key!=cache_key(packet) or item.packet_json!=packet.model_dump_json() or not NAME.fullmatch(item.filename):raise SubmissionError('DRAFT.BINDING_INVALID')
        if sha256(item.workbook).hexdigest()!=item.workbook_sha256 or sha256(item.companion).hexdigest()!=item.companion_sha256:raise SubmissionError('DRAFT.MATERIAL_CHANGED')
        original=template_bytes(request,packet);edits,rows=plan(packet,request.context)
        verification=verify_probe(original,item.workbook,TEMPLATE_SHA256,edits,headers=HEADERS)
        report=json.loads(item.companion)
        expected=report_for(request,packet,rows,verification,item.workbook_sha256,item.filename,report['generated_at_utc'])
        if report!=expected or report['verification']['entry_hashes']!=verification['entry_hashes'] or report['verification']['cells']!=verification['cells']:
            raise SubmissionError('DRAFT.COMPANION_CHANGED')
        if sha256(request.settings.template_path.read_bytes()).hexdigest()!=TEMPLATE_SHA256:raise SubmissionError('DRAFT.TEMPLATE_CHANGED')
        if authorize(request)!=packet:raise SubmissionError('DRAFT.CONTEXT_CHANGED')

    def available(self,request:DraftRequest) -> GeneratedDraft:
        scope=request.context.scope
        try:
            packet=authorize(request);item=self.materials.get(scope)
            if item is None:raise SubmissionError('DRAFT.NOT_AVAILABLE')
            self._verify(request,packet,item);return item
        except (ValueError,OSError,KeyError,TypeError) as exc:
            self.materials.pop(scope,None)
            if isinstance(exc,SubmissionError):raise
            raise SubmissionError('DRAFT.DOWNLOAD_WITHHELD: current validation failed.') from exc


def save_demonstration(item:GeneratedDraft,request:DraftRequest,session:DraftSession) -> tuple[Path,Path]:
    """The sole disk-output path, for one explicitly authorized synthetic owner-review example."""
    if not request.context.scope.startswith('synthetic_demo:') or session.available(request)!=item:raise SubmissionError('DRAFT.DEMO_NOT_AUTHORIZED')
    root=request.settings.project_root.resolve();runtime=root/'runtime';base=runtime/'demonstrations'
    if runtime.resolve()!=runtime or base.resolve()!=base or base.is_relative_to(request.settings.source_dir):raise SubmissionError('DRAFT.UNSAFE_OUTPUT')
    base.mkdir(parents=True,exist_ok=True)
    folder=base/('phase4b_'+uuid4().hex);folder.mkdir(exist_ok=False)
    workbook=folder/item.filename;companion=folder/(item.filename[:-5]+'.provenance.json')
    try:
        with workbook.open('xb') as f:f.write(item.workbook)
        with companion.open('xb') as f:f.write(item.companion)
        if sha256(workbook.read_bytes()).hexdigest()!=item.workbook_sha256 or sha256(companion.read_bytes()).hexdigest()!=item.companion_sha256:raise SubmissionError('DRAFT.DEMO_WRITE_FAILED')
    except Exception:
        # Only paths created in this new dedicated folder; never touch originals.
        workbook.unlink(missing_ok=True);companion.unlink(missing_ok=True);folder.rmdir();raise
    return workbook,companion
