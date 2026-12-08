"""Finite notice codes; model severity never grants clearance."""
import json
from dataclasses import dataclass
from src.extraction import fingerprint
from src.semantic_comparison import canonical
from .contracts import Known,Unknown,Absence
from .validation import validate_profile,AXES

VERSION='semantic-notice-policy-v2.0'


@dataclass(frozen=True)
class Disposition:
    notice_index: int
    axis: str
    stage: str
    severity: str
    rule: str
    blocked_axes: tuple[str,...]
    proof: str
    evidence_json: str
    input_binding: str
    profile_binding: str
    reviewer: str = 'DETERMINISTIC SOURCE CHECK; not human approval'


def dispose(assay,profile):
    findings=validate_profile(assay,profile)
    blocked={f.axis for f in findings}
    meanings=profile.by_axis()
    source=fingerprint(assay);versioned=fingerprint([VERSION,profile.model_dump(mode='json')])
    result=[]
    for index,n in enumerate(profile.notices):
        rule='NOTICE.UNCLASSIFIED';severity='blocking';axes=tuple(AXES) if n.axis=='all' else (n.axis,)
        proof='';evidence_json='[]'
        # No free-form assertion is auto-cleared. These codes render controlled,
        # bounded messages only; any extra detail remains unresolved.
        if not n.detail and not any(a in blocked for a in ('all',n.axis)):
            if n.code=='preserve_specimen_scope' and n.axis=='system':
                m=meanings['system']
                if isinstance(m,Known) and m.provenance=='explicit' and canonical('system',m.value)=='Ser/Plas':
                    rule='NOTICE.VERIFIED_COMBINED_SYSTEM';severity='advisory';axes=()
                    proof=fingerprint(m.evidence)
                    evidence_json=json.dumps([m.evidence.model_dump(mode='json')],sort_keys=True)
            if n.code in ('method_identity_unspecified','do_not_infer_method') and n.axis=='method':
                method=meanings['method'];app=meanings['method_applicability']
                if (isinstance(method,Unknown) and assay.method in (None,'') and isinstance(app,Known)
                        and app.value=='no' and app.provenance=='explicit'
                        and not any(a in blocked for a in ('all','method_applicability'))):
                    rule='NOTICE.VERIFIED_OPTIONAL_METHOD';severity='informational';axes=()
                    evidence_json=json.dumps([app.evidence.model_dump(mode='json'),{'kind':'observed_absence','source_field':'method','observed':assay.method,'track':profile.track}],sort_keys=True)
                    proof=fingerprint(json.loads(evidence_json))
        if n.code in ('unclassified','global_integrity'):
            axes=tuple(AXES);rule='NOTICE.GLOBAL_UNRESOLVED';severity='blocking';proof='';evidence_json='[]'
        if n.code=='material_contradiction':
            rule='NOTICE.CONTRADICTION_UNRESOLVED';severity='blocking';proof='';evidence_json='[]'
        if n.code in ('unresolved_value','eligibility_uncertainty'):
            rule='NOTICE.MEANING_UNRESOLVED';severity='blocking';proof='';evidence_json='[]'
        if rule=='NOTICE.UNCLASSIFIED':axes=tuple(AXES)
        if n.code=='material_contradiction' and n.axis=='method':axes=('method','method_applicability')
        # Every disposition is input/profile/policy-bound. Merely changing model
        # category, severity or acknowledgement cannot bypass source checks.
        result.append(Disposition(index,n.axis,n.stage,severity,rule,axes,proof,evidence_json,source,versioned))
    return findings,result
