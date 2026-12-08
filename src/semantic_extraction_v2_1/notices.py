"""Source-proven localized cautions; unknown global impact remains fail-closed."""
import json,re
from dataclasses import dataclass
from src.extraction import fingerprint
from src.semantic_comparison import canonical
from .contracts import Known,Unknown,AXES
from .validation import validate_profile
from src.consistency import observations,incompatible

VERSION='semantic-notice-policy-v2.1'

@dataclass(frozen=True)
class Disposition:
    notice_index:int
    axis:str
    stage:str
    severity:str
    rule:str
    blocked_axes:tuple[str,...]
    proof:str
    evidence_json:str
    input_binding:str
    profile_binding:str
    reviewer:str='DETERMINISTIC SOURCE CHECK; not human approval'

# Finite vocabulary for cautions about combined scope/absence only. Unrecognized
# claims are not discarded or treated as clinically safe because of their code.
COMMON=set('the a an is are as and or only to from of in it its this that be not no do should must rather than preserve stated supplied provided specified unavailable unspecified unknown absence absent infer inferred identity analytical distinguishing clinically information combined scope single type matrix specimen serum plasma method applicability value narrow narrowed narrowing one cannot does without concern caution keep remain result'.split())
def detail_bounded(detail):
    if not detail:return True
    if len(detail)>400 or re.search(r'\d|[<>={}\[\]]',detail):return False
    return set(re.findall(r'[a-z]+',detail.casefold()))<=COMMON


def detail_supported(detail,code,meanings):
    if not detail:return True
    if not detail_bounded(detail):return False
    # Vocabulary alone is not proof: reject negated scope and assertions that
    # contradict, or cannot be established from, the independently checked reading.
    if re.search(r"(?:specimen|scope|matrix)\s+(?:is|are)\s+(?:not|unknown|unspecified)",detail,re.I):return False
    checked_detail=re.sub(r'\bnot(?=\s+(?:be\s+)?narrow)', '', detail, flags=re.I)
    for axis in ('system','method_applicability'):
        for signal in observations(axis,checked_detail,'notice_detail'):
            m=meanings[axis]
            if not isinstance(m,Known) or signal.possible:return False
            actual=m.value if axis=='method_applicability' else canonical(axis,m.value)
            if actual!=signal.value:return False
    return True


def dispose(assay,profile):
    findings=validate_profile(assay,profile);bad={f.axis for f in findings}
    meanings=profile.by_axis();out=[]
    for i,n in enumerate(profile.notices):
        axes=tuple(AXES);severity='blocking';rule='NOTICE.GLOBAL_UNRESOLVED'
        evidence={'notice':n.model_dump(mode='json'),'source_checks':[vars(f) for f in findings],'readings':{}}
        if n.axis!='all' and detail_supported(n.detail,n.code,meanings):
            m=meanings[n.axis];evidence['readings'][n.axis]=m.model_dump(mode='json')
            if n.code=='preserve_specimen_scope' and n.axis=='system':
                if 'system' not in bad and isinstance(m,Known) and m.provenance=='explicit' and canonical('system',m.value)=='Ser/Plas':
                    axes=();severity='advisory';rule='NOTICE.VERIFIED_COMBINED_SYSTEM'
                elif isinstance(m,Unknown):
                    axes=('system',);rule='NOTICE.SYSTEM_CLARIFICATION'
            elif n.code in ('method_identity_unspecified','do_not_infer_method') and n.axis in ('method','method_applicability'):
                identity=meanings['method'];app=meanings['method_applicability']
                evidence['readings'].update({a:meanings[a].model_dump(mode='json') for a in ('method','method_applicability')})
                evidence['observed_method_field']=assay.method
                if isinstance(identity,Unknown) and assay.method in (None,'') and 'method' not in bad:
                    if isinstance(app,Known) and app.value=='no' and app.provenance=='explicit' and 'method_applicability' not in bad:
                        axes=();severity='informational';rule='NOTICE.VERIFIED_OPTIONAL_METHOD'
                    elif isinstance(app,Unknown):
                        axes=('method_applicability',);rule='NOTICE.APPLICABILITY_UNRESOLVED'
            elif n.code in ('unresolved_value','eligibility_uncertainty'):
                if m.state!='known' or n.axis in bad:
                    axes=(n.axis,);rule='NOTICE.AXIS_UNRESOLVED'
            elif n.code=='material_contradiction' and n.axis in bad:
                axes=(n.axis,);rule='NOTICE.CONTRADICTION_UNRESOLVED'
        # Actual scope/provenance/anchor failures cannot be cleared by a notice.
        if n.code in ('unclassified','global_integrity') or n.axis=='all':
            axes=tuple(AXES);rule='NOTICE.GLOBAL_UNRESOLVED';severity='blocking'
        if n.axis=='method' and axes:axes=tuple(dict.fromkeys((*axes,'method_applicability')))
        ev=json.dumps(evidence,sort_keys=True)
        out.append(Disposition(i,n.axis,n.stage,severity,rule,axes,fingerprint([VERSION,assay.model_dump(mode='json'),profile.model_dump(mode='json'),ev]),ev,
            fingerprint(assay),fingerprint([VERSION,profile.model_dump(mode='json')])))
    # Scope, provenance and citation identity risks are material regardless of model notices.
    if any(f.rule.startswith(('TRACK.','SOURCE.','QUOTE.ANCHOR')) for f in findings):
        ev=json.dumps([vars(f) for f in findings],sort_keys=True)
        out.append(Disposition(-1,'all','evidence','blocking','NOTICE.INTEGRITY',tuple(AXES),
            fingerprint([VERSION,assay.model_dump(mode='json'),profile.model_dump(mode='json'),ev]),ev,fingerprint(assay),fingerprint([VERSION,profile.model_dump(mode='json')])))
    return findings,out
