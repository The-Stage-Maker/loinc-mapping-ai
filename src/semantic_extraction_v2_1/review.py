"""Production and evaluation adapters share evidence/notice policy; approval stays human."""
from dataclasses import dataclass,asdict
from src.extraction import fingerprint
from src.scoring_models import ComparisonProfile,SemanticValue,AXES
from .contracts import Response,Known
from .notices import dispose,VERSION as NOTICE_VERSION
from .validation import conflict_evidence


@dataclass(frozen=True)
class Snapshot:
    input_json: str
    response_json: str
    provider: str
    mode: str
    prompt_version: str
    original_input_json: str | None = None
    original_response_json: str | None = None

    @property
    def assay(self):
        from src.models import AssayInput
        return AssayInput.model_validate_json(self.input_json)

    @property
    def source_assay(self):
        from src.models import AssayInput
        source=AssayInput.model_validate_json(self.original_input_json) if self.original_input_json else self.assay
        if source.model_dump(exclude={'mapping_type'})!=self.assay.model_dump(exclude={'mapping_type'}):
            raise ValueError('Original source and requested-track input differ')
        if source.mapping_type not in (self.assay.mapping_type,'both'):
            raise ValueError('Original source scope differs')
        return source

    @property
    def response(self):
        return Response.model_validate_json(self.response_json)


def confirmation(snapshot,profile,axis):
    return fingerprint([snapshot.input_json,snapshot.response_json,snapshot.original_input_json,snapshot.original_response_json,profile.model_dump(mode='json'),axis,NOTICE_VERSION])


def comparison(snapshot,current_input,track,confirmations,*,origin):
    """No V1 envelope repair. Whole V2 response must still validate here."""
    if fingerprint(current_input)!=fingerprint(snapshot.assay):
        raise ValueError('Source changed; invalidate confirmations')
    response=snapshot.response
    if response.mapping_type!=current_input.mapping_type:
        raise ValueError('Requested tracks differ')
    profile=next((p for p in response.profiles if p.track==track),None)
    if profile is None:raise ValueError('Track unavailable')
    if origin not in ('human_review','automated_simulated'):
        raise ValueError('Explicit reviewer origin required')
    for axis,token in confirmations.items():
        if axis not in (*AXES,'method_applicability') or token!=confirmation(snapshot,profile,axis):
            raise ValueError('Stale or invalid confirmation')
    findings,dispositions=dispose(snapshot.source_assay,profile)
    blocked={f.axis for f in findings}
    blocked.update(a for d in dispositions for a in d.blocked_axes)
    if 'all' in blocked:blocked.update((*AXES,'method_applicability'))
    if 'method' in {f.axis for f in findings}:blocked.add('method_applicability')
    if 'method_applicability' in blocked:blocked.add('method')
    meanings=profile.by_axis();values={}
    actions=[]
    label='AUTOMATED SIMULATED source verification; not human approval' if origin=='automated_simulated' else 'Explicit human review action'
    for axis in AXES:
        m=meanings[axis]
        if axis not in blocked and axis in confirmations and isinstance(m,Known):
            values[axis]=SemanticValue(value=m.value,provenance=m.provenance,
                source=f'{label}: {m.evidence.source_field}',supporting_text=m.evidence.text)
            action='PRESERVED_KNOWN_'+m.provenance.upper()
        else:
            values[axis]=SemanticValue();action='WITHHELD_OR_UNKNOWN'
        actions.append({'axis':axis,'action':action,'origin':label})
    app=meanings['method_applicability']
    applicability='unknown';support=''
    if ('method_applicability' not in blocked and 'method_applicability' in confirmations
            and isinstance(app,Known) and app.provenance=='explicit'):
        applicability=app.value;support=f'{label}: {app.evidence.text}'
    result=ComparisonProfile(mapping_type=track,**values,method_distinguishing=applicability,
                             method_context_evidence=support)
    return result,{'policy_version':NOTICE_VERSION,'findings':[asdict(f) for f in findings],
        'notice_dispositions':[asdict(d) for d in dispositions],'actions':actions,
        'blocked_axes':sorted(blocked),'independent_conflicts':conflict_evidence(snapshot.source_assay,profile),
        'clarifications':clarification_items(profile,blocked,findings),
        'requires_human_review':True,'assigned_code':None}


def source_only_comparison(snapshot,track):
    """Evaluation-only simulated checks; never affirm every assertion blindly."""
    profile=next(p for p in snapshot.response.profiles if p.track==track)
    findings,dispositions=dispose(snapshot.source_assay,profile)
    blocked={f.axis for f in findings}|{a for d in dispositions for a in d.blocked_axes}
    if 'all' in blocked:blocked.update(profile.by_axis())
    tokens={axis:confirmation(snapshot,profile,axis) for axis,m in profile.by_axis().items()
            if axis not in blocked and isinstance(m,Known)}
    return comparison(snapshot,snapshot.assay,track,tokens,origin='automated_simulated')


def decision_context(snapshot,current_input,track,confirmations,report):
    """Explicit production human-review handoff; never records/accepts a decision."""
    from src.human_decision import context_for,ProfileProvenance
    checked,audit=comparison(snapshot,current_input,track,confirmations,origin='human_review')
    if checked!=report.profile:
        raise ValueError('Scoring report differs from current reviewed V2 comparison')
    provenance=ProfileProvenance(kind='reviewed_live_extraction' if snapshot.mode=='live' else 'reviewed_mock_extraction',
        provider=snapshot.provider,prompt_version=snapshot.prompt_version,
        input_fingerprint=fingerprint(current_input),extraction_fingerprint=fingerprint(Response.model_validate_json(snapshot.original_response_json) if snapshot.original_response_json else snapshot.response),
        confirmation_references=confirmations)
    return context_for(report,origin='extraction_review',
        evidence_binding=fingerprint([snapshot.input_json,snapshot.original_input_json,snapshot.original_response_json,audit]),
        profile_provenance=provenance)


def clarification_items(profile,blocked,findings):
    instructions={'component':'Identify the measured substance/entity only; separate quantity and specimen words.',
      'property':'Specify the intended quantity (for example mass or substance concentration) from source protocol, not units alone.',
      'time_aspect':'Specify point-in-time or an explicit collection duration.',
      'system':'Specify the actual specimen or explicitly combined specimen scope.',
      'scale':'Specify the reported result scale.',
      'method':'Provide the analytical Method identity if relevant; absence does not prove applicability.',
      'method_applicability':'Clarify whether Method is clinically distinguishing with supporting source evidence; do not infer no from absence.'}
    return [f'Clarify {axis}: '+instructions[axis]+(' Opposing original source assertions must be reconciled.' if any(f.axis==axis and f.rule.startswith(('CONSISTENCY.','CONFLICT.')) for f in findings) else '')
      for axis,m in profile.by_axis().items() if axis in blocked or (axis!='method' and m.state!='known')]
