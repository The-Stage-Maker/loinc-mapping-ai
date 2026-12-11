"""Evidence controls facts. Untrusted notice prose controls neither facts nor approval."""
from dataclasses import dataclass,asdict
import json
from src.semantic_extraction_v2_1.validation import validate_profile
from src.semantic_extraction_v2_1.contracts import AXES,Known,Unknown,Conflicted
from src.semantic_comparison import canonical
from src.extraction import fingerprint

VERSION='evidence-notice-lanes-v1'

@dataclass(frozen=True)
class Disposition:
    notice_index:int
    axis:str
    stage:str
    severity:str
    rule:str
    blocked_axes:tuple[str,...]
    approval_blocked:bool
    integrity_failure:bool
    classification:str
    untrusted_detail:bool
    proof:str
    evidence_json:str
    input_binding:str
    profile_binding:str
    reviewer:str='INDEPENDENT SOURCE CHECK; not human approval'


def dispose(assay,profile):
    findings=validate_profile(assay,profile);bad={f.axis for f in findings};m=profile.by_axis();out=[]
    for i,n in enumerate(profile.notices):
        # All prose is retained, never interpreted through a phrase/word whitelist.
        # A source proof establishes only the finite controlled caution, not every
        # extra assertion in a model comment. Unclassified content stays unresolved.
        proof_values=[];kind='unresolved_material_concern';axes=();approval=True;integrity=False
        if n.code=='global_integrity':
            kind='response_integrity_failure';axes=tuple(AXES);integrity=True
        elif n.axis in m:
            value=m[n.axis]
            if n.code=='preserve_specimen_scope' and n.axis=='system' and 'system' not in bad and isinstance(value,Known) and value.provenance=='explicit' and canonical('system',value.value)=='Ser/Plas':
                kind='source_supported_advisory';proof_values=[value.evidence.model_dump(mode='json')];approval=bool(n.detail and n.detail.strip())
            elif n.code in ('method_identity_unspecified','do_not_infer_method') and n.axis in ('method','method_applicability') and isinstance(m['method'],Unknown) and assay.method in (None,'') and 'method' not in bad and 'method_applicability' not in bad and isinstance(m['method_applicability'],Known) and m['method_applicability'].value=='no' and m['method_applicability'].provenance=='explicit':
                kind='source_supported_advisory';proof_values=[{'observed_method_absence':True},m['method_applicability'].evidence.model_dump(mode='json')];approval=bool(n.detail and n.detail.strip())
            elif isinstance(value,Conflicted) or n.axis in bad:
                kind='axis_contradiction' if isinstance(value,Conflicted) or any(f.axis==n.axis and ('CONFLICT' in f.rule or 'CONSISTENCY' in f.rule or 'CONTRADICTION' in f.rule) for f in findings) else 'axis_evidence_failure'
                axes=(n.axis,)
            elif isinstance(value,Unknown):kind='axis_uncertainty';axes=(n.axis,)
            else:kind='unresolved_axis_concern'
        if n.code=='unclassified':kind='unresolved_material_concern';approval=True
        # No claim in prose can withhold a separately proven Known reading. Only
        # the typed unknown/conflict/evidence findings above or integrity do that.
        if 'method' in axes:axes=tuple(dict.fromkeys((*axes,'method_applicability')))
        ev=json.dumps({'notice':n.model_dump(mode='json'),'source_checks':[asdict(f) for f in findings],'controlled_caution_proof':proof_values,'detail_is_unverified':bool(n.detail)},sort_keys=True)
        out.append(Disposition(i,n.axis,n.stage,'blocking' if approval else 'advisory',
            'LANES.'+kind.upper(),axes,approval,integrity,kind,bool(n.detail),fingerprint([VERSION,assay.model_dump(mode='json'),profile.model_dump(mode='json'),ev]),ev,fingerprint(assay),fingerprint([VERSION,profile.model_dump(mode='json')])))
    return findings,out
