"""Evidence-backed review with separate discovery and approval authority. No prose parser."""
import json
from dataclasses import dataclass,asdict
from pydantic import BaseModel,ConfigDict
from src.extraction import fingerprint
from src.models import AssayInput
from src.scoring_models import AXES,ComparisonProfile,SemanticValue
from src.semantic_extraction_v2_1.contracts import Response,Profile,Known,Unknown,Reading,Quote
from src.semantic_extraction_v2_1.review import Snapshot
from src.semantic_extraction_v2_1.validation import validate_profile,conflict_evidence
from src.semantic_comparison import canonical
from src.evidence_validation import quote_exists
from src.search import search_candidates
from src.scoring import score_pool,load_scoring_config
from src.human_decision import context_for,ProfileProvenance

VERSION='final-human-review-v1'
ALL=(*AXES,'method_applicability')

class BoundAction(BaseModel):
    model_config=ConfigDict(frozen=True,extra='forbid',strict=True)
    binding:str
    rationale:str
    source_field:str
    quote:str
    human_investigation_confirmed:bool
    other_material_concern:bool

@dataclass(frozen=True)
class Review:
    original:Snapshot
    current:Snapshot
    edits:tuple[str,...]=()
    source_history:tuple[str,...]=()
    revision_note:str=''
    manual:bool=False

    @property
    def binding(self):return fingerprint([VERSION,self.original.__dict__,self.current.__dict__,self.edits,self.source_history,self.revision_note,self.manual])


def start(snapshot,*,manual=False):
    # COMPLETE envelope boundary first. Never recover an invalid model envelope.
    snapshot.source_assay;snapshot.response
    if snapshot.response.mapping_type!=snapshot.assay.mapping_type:raise ValueError('Track mismatch')
    return Review(snapshot,snapshot,manual=manual)


def revise_source(review,new_input,rationale,authoritative_field,authoritative_quote):
    """New human-provided evidence, never an override of contradictory unchanged input."""
    if len(''.join(c for c in rationale if c.isalnum()))<12:raise ValueError('Reconciliation rationale required')
    if not quote_exists(new_input,authoritative_field,authoritative_quote):raise ValueError('New authoritative quotation must be anchored')
    if fingerprint(new_input)==fingerprint(review.current.assay):raise ValueError('New evidence must actually change source')
    from src.consistency import global_input_issues
    if global_input_issues(new_input):raise ValueError('Revised input still has opposing assertions; reconcile first')
    snap=manual_snapshot(new_input)
    return Review(review.original,snap,(),(*review.source_history,review.current.input_json),rationale,True)


def manual_snapshot(assay):
    profiles=[Profile(track=t,readings=[Reading(axis=a,meaning=Unknown(state='unknown')) for a in ALL],notices=[]) for t in (('order','result') if assay.mapping_type=='both' else (assay.mapping_type,))]
    response=Response(component_version='semantic-extraction-v2.1',mapping_type=assay.mapping_type,profiles=profiles)
    return Snapshot(assay.model_dump_json(),response.model_dump_json(),'Human-entered recovery; no AI extraction','manual',VERSION,assay.model_dump_json(),response.model_dump_json())


def edit(review,track,axis,*,state,value='',provenance='explicit',source_field='description',quote='',rationale=''):
    """User edits are separate from original extraction and must pass source checks."""
    if axis not in ALL:raise ValueError('Unknown axis')
    data=review.current.response.model_dump(mode='json');profile=next(p for p in data['profiles'] if p['track']==track)
    if state=='unknown':meaning=Unknown(state='unknown')
    elif state in ('known','inferred'):
        meaning=Known(state='known',value=value,provenance='inferred' if state=='inferred' else provenance,
            evidence=Quote(track=track,source_field=source_field,text=quote),rationale=rationale or None)
    else:raise ValueError('Keep existing conflict or provide known/unknown correction')
    next(r for r in profile['readings'] if r['axis']==axis)['meaning']=meaning.model_dump(mode='json')
    response=Response.model_validate(data)
    from dataclasses import replace
    snap=replace(review.current,response_json=response.model_dump_json())
    return Review(review.original,snap,tuple(dict.fromkeys((*review.edits,track+':'+axis))),review.source_history,review.revision_note,review.manual)


def evidence(review,track):
    p=next(p for p in review.current.response.profiles if p.track==track)
    findings=validate_profile(review.current.source_assay,p)
    global_failure=any(f.rule.startswith(('TRACK.','SOURCE.','QUOTE.ANCHOR')) for f in findings)
    blocked=set(ALL) if global_failure else {f.axis for f in findings}
    if 'method' in blocked:blocked.add('method_applicability')
    return p,findings,blocked,global_failure


def caution_proof(review,track,index):
    """Code is a hypothesis; source/reading checks establish the bounded caution."""
    p,findings,blocked,global_failure=evidence(review,track);n=p.notices[index];m=p.by_axis()
    if global_failure:return None
    if n.code=='preserve_specimen_scope' and n.axis=='system' and 'system' not in blocked:
        v=m['system']
        if isinstance(v,Known) and v.provenance=='explicit' and canonical('system',v.value)=='Ser/Plas':return [v.evidence.model_dump(mode='json')]
    if n.code in ('method_identity_unspecified','do_not_infer_method') and n.axis in ('method','method_applicability'):
        if isinstance(m['method'],Unknown) and review.current.assay.method in (None,'') and 'method' not in blocked:
            proof=[{'observed_absence':'method','track':track}]
            app=m['method_applicability']
            if isinstance(app,Known) and app.provenance=='explicit' and app.value=='no' and 'method_applicability' not in blocked:proof.append(app.evidence.model_dump(mode='json'))
            return proof # Unknown applicability is NOT converted to no.
    return None


def token(review,track,kind):return fingerprint([review.binding,track,kind])


def investigate(review,track,index,*,rationale,source_field,quote,human_investigation_confirmed=False,other_material_concern=True):
    # A recorded expert judgment about the FULL text, supported by an independent
    # caution proof and a current literal source. Not automatic NLP clearance.
    if len(''.join(c for c in rationale if c.isalnum()))<12:raise ValueError('Investigation rationale required')
    if type(human_investigation_confirmed) is not bool or type(other_material_concern) is not bool or not human_investigation_confirmed or other_material_concern:raise ValueError('Unassessed or material concern requires further investigation')
    proof=caution_proof(review,track,index)
    if not proof:raise ValueError('Concern cannot safely be resolved here; supply new source evidence or investigate further')
    absence=(source_field=='method' and quote=='' and review.current.assay.method in (None,'') and any(x.get('observed_absence')=='method' for x in proof))
    if not absence and not quote_exists(review.current.assay,source_field,quote):raise ValueError('Investigation quote not anchored')
    p,_,_,_=evidence(review,track);n=p.notices[index]
    allowed={x.get('source_field') for x in proof if x.get('source_field')}
    if n.code=='preserve_specimen_scope' and source_field not in allowed:raise ValueError('Cite actual System evidence')
    if n.code!='preserve_specimen_scope' and not absence and not any(x.get('source_field')==source_field and x.get('text','') and x['text'] in quote for x in proof):raise ValueError('Cite actual Method applicability proof or observed method absence')
    return BoundAction(binding=token(review,track,'notice:'+str(index)),rationale=rationale,source_field=source_field,quote=quote,human_investigation_confirmed=True,other_material_concern=False)


def comparison(review,track,confirmations,investigations):
    p,findings,blocked,global_failure=evidence(review,track);m=p.by_axis()
    if set(confirmations)-set(ALL):raise ValueError('Invalid confirmation axis')
    for axis,value in confirmations.items():
        if value!=token(review,track,axis):raise ValueError('Stale confirmation')
    unresolved=[];records=[]
    if set(investigations)-set(range(len(p.notices))):raise ValueError('Unknown concern')
    for i,n in enumerate(p.notices):
        action=investigations.get(i);proof=caution_proof(review,track,i)
        resolved=False
        if action:
            checked=investigate(review,track,i,rationale=action.rationale,source_field=action.source_field,quote=action.quote,human_investigation_confirmed=action.human_investigation_confirmed,other_material_concern=action.other_material_concern)
            if action!=checked:raise ValueError('Stale concern action')
            resolved=True
        if not resolved:unresolved.append(i)
        records.append({'index':i,'original_notice':n.model_dump(mode='json'),'text_is_untrusted':True,'source_caution_proof':proof,
            'human_investigation':action.model_dump() if action else None,'resolved_by_human_source_review':resolved,
            'binding':token(review,track,'notice:'+str(i)),'policy':VERSION})
    label='Human-entered correction' if review.manual else 'Human-reviewed '+('AI extraction' if review.current.mode=='live' else 'Mock fixture')
    values={a:SemanticValue(value=m[a].value,provenance=m[a].provenance,source=f'{"Human-entered correction" if review.manual or track+":"+a in review.edits else label}: {m[a].evidence.source_field}',supporting_text=m[a].evidence.text)
        if a not in blocked and a in confirmations and isinstance(m[a],Known) else SemanticValue() for a in AXES}
    app=m['method_applicability'];app_value='unknown';app_support=''
    if 'method_applicability' not in blocked and 'method_applicability' in confirmations and isinstance(app,Known) and app.provenance=='explicit':
        app_value=app.value;app_support=app.evidence.text
    profile=ComparisonProfile(mapping_type=track,**values,method_distinguishing=app_value,method_context_evidence=app_support)
    audit={'policy':VERSION,'binding':review.binding,'findings':[asdict(f) for f in findings],'blocked_axes':sorted(blocked),'global_failure':global_failure,
        'notices':records,'unresolved_concerns':unresolved,'independent_conflicts':conflict_evidence(review.current.source_assay,p),
        'edited_axes':list(review.edits),'source_history':list(review.source_history),'new_human_evidence':review.revision_note,
        'approval_blocked':bool(unresolved or global_failure),'human_actions_only':True,'assigned_code':None}
    return profile,audit


def search(review,settings,track,confirmations,investigations,query=None,*,mode='text'):
    profile,audit=comparison(review,track,confirmations,investigations)
    pool=search_candidates(settings,query if query is not None else review.current.assay.component_hint or review.current.assay.local_name,track,mode=mode)
    report=score_pool(profile,pool,load_scoring_config(settings.scoring_config_path))
    return {'review':review,'report':report,'pool':pool,'audit':audit,'confirmations':dict(confirmations),'investigations':dict(investigations),'assigned_code':None}


def for_downstream(result):
    profile,audit=comparison(result['review'],result['report'].profile.mapping_type,result['confirmations'],result['investigations'])
    if audit['approval_blocked'] or profile!=result['report'].profile:raise ValueError('Unresolved concern or stale review blocks downstream acceptance/export')
    from src.human_decision import checked_report
    checked_report(result['report'])
    return result['report'],audit


def provenance(result):
    r=result['review']
    if r.manual or r.edits:return ProfileProvenance(kind='manual')
    return ProfileProvenance(kind='reviewed_live_extraction' if r.current.mode=='live' else 'reviewed_mock_extraction',provider=r.current.provider,
        prompt_version=r.current.prompt_version+' / '+VERSION,input_fingerprint=fingerprint(r.current.assay),
        extraction_fingerprint=fingerprint(r.original.response),confirmation_references=dict(result['confirmations']))
