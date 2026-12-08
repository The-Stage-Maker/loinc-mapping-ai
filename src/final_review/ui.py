"""Four-step English workflow. Production confirmations are deliberate UI actions."""
import json
import streamlit as st
from src.models import AssayInput
from src.extraction import fingerprint
from src.semantic_extraction_v2_1.providers import development_cases,MockProvider
from src.semantic_extraction_v2_1.service import extract
from src.semantic_extraction_v2_1.contracts import Known
from src.search_ui import _render_result
from src.scoring_ui import render_scoring_report
from . import service as svc


def invalidate():
    for k in list(st.session_state):
        if k.startswith('final_result_') or k.startswith('final_action_'):st.session_state.pop(k,None)
    st.session_state['final_generation']=st.session_state.get('final_generation',0)+1


def edited(prefix,axis):
    st.session_state[prefix+axis+'_confirmed']=False
    for key in list(st.session_state):
        if key.startswith('final_result_'):st.session_state.pop(key,None)


def render(settings,*,database_ready):
    pending=st.session_state.pop('final_pending_input',None)
    if pending:
        for name,value in pending.items():st.session_state['final_input_'+name]='\n'.join(value) if name=='typical_answers' else value or ''
        st.session_state['final_source']=fingerprint([pending,st.session_state.get('final_mode')])
    st.subheader('1. Enter laboratory information')
    with st.expander('Development examples and mode'):
        selected=st.selectbox('Synthetic example',['normal','missing','contradictory'],key='final_case')
        if st.button('Load example',key='final_load'):
            c=next(c for c in development_cases() if c['id']==selected)
            for name,value in c['assay'].model_dump(mode='json').items():st.session_state['final_input_'+name]='\n'.join(value) if name=='typical_answers' else value or ''
            st.session_state.pop('final_review',None);invalidate()
        st.selectbox('Provider mode',['Mock — fixture playback','Live — locked'],key='final_mode')
        st.caption('Final human-review policy v1 over preserved V2.1 extraction. Mock is synthetic playback, not measured AI performance. Live is not activated.')
    st.caption('Mode: '+st.session_state.get('final_mode','Mock — fixture playback')+' | human-review policy v1; final decisions are yours.')
    name=st.text_input('Test name',key='final_input_local_name')
    track=st.selectbox('Mapping track',['result','order','both'],key='final_input_mapping_type')
    description=st.text_area('Laboratory description',key='final_input_description',height=110)
    notes=st.text_area('Supporting excerpt / reagent package-insert text (public or synthetic only)',key='final_input_supporting_notes',height=100)
    fields={'local_name':name,'mapping_type':track,'description':description,'supporting_notes':notes or None}
    with st.expander('Optional structured details'):
        for field in ('component_hint','specimen','units','result_format','collection_timing','method','instrument','reagent_kit'):
            fields[field]=st.text_input(field.replace('_',' ').title(),key='final_input_'+field) or None
        fields['typical_answers']=st.text_area('Typical answers (one per line)',key='final_input_typical_answers').splitlines()
    try:assay=AssayInput.model_validate(fields)
    except ValueError:
        st.info('Enter a name and description or load an example. Manual search is also available.');st.session_state.pop('final_review',None);return
    mode=st.session_state.get('final_mode');source=fingerprint([assay.model_dump(mode='json'),mode])
    if st.session_state.get('final_source')!=source:
        prior=st.session_state.get('final_review')
        if prior:st.session_state.setdefault('final_source_history',[]).append(prior)
        st.session_state.pop('final_review',None);invalidate();st.session_state['final_source']=source
    left,right=st.columns(2)
    if left.button('Extract semantics',key='final_extract',disabled=mode!='Mock — fixture playback'):
        invalidate();st.session_state.pop('final_review',None)
        try:st.session_state['final_review']=svc.start(extract(MockProvider(selected),assay))
        except (ValueError,OSError):st.error('Extraction failed or this edited input is unsupported by Mock. No hidden fallback. Use manual recovery below.')
    if right.button('Start manual profile recovery',key='final_manual'):
        prior=st.session_state.get('final_review');blank=svc.manual_snapshot(assay)
        if prior:
            # Recovery is not a way to delete unresolved model concerns on the
            # SAME source. Preserve them with the original extraction.
            data=blank.response.model_dump(mode='json')
            for p in data['profiles']:
                previous=next(q for q in prior.current.response.profiles if q.track==p['track'])
                p['notices']=[n.model_dump(mode='json') for n in previous.notices]
            from dataclasses import replace
            blank=replace(blank,response_json=svc.Response.model_validate(data).model_dump_json())
            fresh=svc.Review(prior.original,blank,(),prior.source_history,'Manual recovery explicitly chosen; original response and concerns retained.',True)
        else:fresh=svc.start(blank,manual=True)
        invalidate();st.session_state['final_review']=fresh
    review=st.session_state.get('final_review')
    if review is None:return
    st.subheader('2. Review meanings and source evidence')
    if review.source_history:
        st.info('Active source is new human-provided evidence. Original assertions and explanations are retained below; all confirmations must be fresh.')
        for old_profile in review.original.response.profiles:
            for n in old_profile.notices:st.write('Prior untrusted model explanation (previous source): '+(n.detail or n.code))
    with st.expander('Previous source revisions (session-only history)'):
        for prior in st.session_state.get('final_source_history',[]):st.json({'input':prior.current.assay.model_dump(mode='json'),'original_response':prior.original.response.model_dump(mode='json')})
    st.caption('Confirm only facts you checked. Inferences remain inferred. Unknowns may remain unresolved. No code is assigned by these actions.')
    for profile in review.current.response.profiles:
        track=profile.track;prefix='final_'+review.binding[:12]+'_'+track+'_'+str(st.session_state.get('final_generation',0))
        st.markdown('**'+track.title()+' track**')
        p,findings,blocked,global_failure=svc.evidence(review,track)
        conflicts=svc.conflict_evidence(review.current.source_assay,p)
        if conflicts:
            st.warning('Opposing original source assertions need reconciliation; unrelated valid facts can still support discovery.')
            for conflict in conflicts:
                for a in conflict['assertions']:st.write(f"{conflict['axis']}: {a['value']} — {a['source_field']}: {a['quote']}")
                st.caption('Model state: '+conflict['model_state']+'; independent detection is not model extraction.')
        confirmations={};pending_edits=False
        original_profile=next((q for q in review.original.response.profiles if q.track==track),None)
        for axis,m in profile.by_axis().items():
            label={'time_aspect':'Time','method_applicability':'Method applicability'}.get(axis,axis.title())
            st.markdown('**'+label+'**')
            ai=original_profile.by_axis()[axis] if original_profile else None
            st.caption(('AI-extracted: ' if review.original.mode=='live' else 'Mock fixture proposal: ' if review.original.mode=='mock' else 'Manual initial reading: ')+str(ai.value if ai else None)+f' | current {m.state} / {m.provenance}')
            st.write('Reviewed value: '+str(m.value if m.value is not None else 'Unknown / unresolved')+(' — human correction' if track+':'+axis in review.edits or review.manual else ' — original '+('AI proposal' if review.original.mode=='live' else 'Mock/manual proposal')))
            if isinstance(m,Known):st.write(f'{m.evidence.source_field}: “{m.evidence.text}”')
            elif hasattr(m,'assertions'):
                for assertion in m.assertions:st.write(f'{assertion.value} — {assertion.evidence.source_field}: {assertion.evidence.text}')
            elif getattr(m,'explanation',None):
                explanation=m.explanation
                if explanation.kind=='absence':st.caption('Observed absence in '+explanation.source_field+'; this does not establish a known value or Method applicability.')
                else:st.write('Uncertainty explanation (not positive support): '+explanation.evidence.source_field+': '+explanation.evidence.text)
            elif not isinstance(m,Known):st.caption('No known-value support supplied; remains unresolved.')
            relevant=[f for f in findings if f.axis==axis]
            if relevant:st.info('Clarification required: '+', '.join(f.rule for f in relevant))
            with st.expander('Review or correct '+label.lower()):
                state=st.selectbox('Reviewed state',['unknown','known','inferred'],index=0 if m.state not in ('known',) else 2 if m.provenance=='inferred' else 1,key=prefix+axis+'_state',on_change=edited,args=(prefix,axis))
                value=st.text_input('Reviewed value',value=m.value or '',key=prefix+axis+'_value',on_change=edited,args=(prefix,axis)) if axis!='method_applicability' else st.selectbox('Clinically distinguishing?',['unknown','no','yes'],index=['unknown','no','yes'].index(m.value if isinstance(m,Known) else 'unknown'),key=prefix+axis+'_value',on_change=edited,args=(prefix,axis))
                source_field=st.selectbox('Original source field',list(AssayInput.model_fields),index=list(AssayInput.model_fields).index(m.evidence.source_field) if isinstance(m,Known) else list(AssayInput.model_fields).index('description'),key=prefix+axis+'_field',on_change=edited,args=(prefix,axis))
                quote=st.text_area('Exact supporting quote',value=m.evidence.text if isinstance(m,Known) else '',key=prefix+axis+'_quote',on_change=edited,args=(prefix,axis))
                rationale=st.text_input('Correction / inference rationale',key=prefix+axis+'_rationale',on_change=edited,args=(prefix,axis))
                defaults=('unknown' if not isinstance(m,Known) else 'inferred' if m.provenance=='inferred' else 'known',m.value or ('unknown' if axis=='method_applicability' else ''),m.evidence.source_field if isinstance(m,Known) else 'description',m.evidence.text if isinstance(m,Known) else '', '')
                pending_edits=pending_edits or (state,value,source_field,quote,rationale)!=defaults
                if st.button('Apply '+label.lower()+' correction',key=prefix+axis+'_apply'):
                    try:
                        st.session_state['final_review']=svc.edit(review,track,axis,state=state,value=value,source_field=source_field,quote=quote,rationale=rationale)
                        invalidate();st.rerun()
                    except ValueError:st.error('Correction needs a valid value and anchored source evidence; inferred values also need a rationale. No override was applied.')
            if isinstance(m,Known) and st.checkbox('I checked '+label.lower()+' and its source evidence',key=prefix+axis+'_confirmed'):
                confirmations[axis]=svc.token(review,track,axis)
        if pending_edits:
            st.info('Unapplied profile/evidence edits: comparison, approvals and downloads withdrawn. Apply the correction or restore the original controls.')
            continue
        actions={}
        st.markdown('**Model explanations and unresolved concerns**')
        if not p.notices:st.caption('No model notices. Independent checks still apply.')
        for i,n in enumerate(p.notices):
            st.write(f'{n.code} (model-proposed {n.axis}): {n.detail or "No explanatory text supplied"}')
            st.caption('Untrusted model explanation; it cannot change a fact, score or approval.')
            proof=svc.caution_proof(review,track,i)
            key='final_action_'+prefix+str(i)
            with st.expander('Investigate concern '+str(i+1)):
                if proof:
                    st.write('Independently checked caution evidence:');st.json(proof)
                    rationale=st.text_area('Full-text investigation and source-review rationale',key=key+'_why')
                    field=st.selectbox('Investigation source',list(AssayInput.model_fields),index=list(AssayInput.model_fields).index('specimen' if n.code=='preserve_specimen_scope' else 'method'),key=key+'_field')
                    quote=st.text_input('Investigation quote (leave blank only for observed method absence)',key=key+'_quote')
                    material=st.selectbox('Any additional unresolved material concern in the full explanation?',['Not assessed','Yes or unclear','No — only the independently established caution'],key=key+'_material')
                    attested=st.checkbox('I completed the full-text and source investigation; this is my human judgment.',key=key+'_attested')
                    if st.button('Record source-backed investigation',key=key+'_save'):
                        try:st.session_state[key]=svc.investigate(review,track,i,rationale=rationale,source_field=field,quote=quote,human_investigation_confirmed=attested,other_material_concern=material!='No — only the independently established caution')
                        except ValueError:st.session_state.pop(key,None);st.error('Concern remains unresolved: source-backed investigation required.')
                else:st.info('Cannot establish a safe localized disposition. Investigate or provide reconciled source evidence; acceptance/export remain blocked.')
            if key in st.session_state:
                saved_action=st.session_state[key]
                if not attested or material!='No — only the independently established caution' or (saved_action.rationale,saved_action.source_field,saved_action.quote)!=(rationale,field,quote):st.session_state.pop(key,None)
                else:
                    actions[i]=saved_action;st.caption('Recorded source-backed investigation: '+saved_action.rationale)
        current,audit=svc.comparison(review,track,confirmations,actions)
        if audit['approval_blocked']:st.info('Unresolved concern or integrity finding: discovery remains available; final review/acceptance/export is blocked.')
        with st.expander('Provide reconciled or new human source evidence'):
            revised_desc=st.text_area('Reconciled description',value=review.current.assay.description,key=prefix+'_newdesc')
            revised_notes=st.text_area('Reconciled supporting excerpt',value=review.current.assay.supporting_notes or '',key=prefix+'_newnotes')
            rationale=st.text_area('What changed, and why is this now authoritative?',key=prefix+'_reconcile')
            quote=st.text_input('Exact authoritative quotation in the revised description',key=prefix+'_authoritative')
            if st.button('Validate new evidence and start fresh manual review',key=prefix+'_revise'):
                try:
                    new=review.current.assay.model_copy(update={'description':revised_desc,'supporting_notes':revised_notes or None})
                    st.session_state['final_review']=svc.revise_source(review,new,rationale,'description',quote)
                    st.session_state['final_pending_input']=new.model_dump(mode='json')
                    invalidate();st.rerun()
                except ValueError:st.error('New evidence must change the source, cite its authoritative text and resolve recognizable contradictions. Existing blockers remain.')
        with st.expander('Technical provenance / original response / revision history'):
            st.caption(review.current.provider+'; '+review.current.mode+'; '+review.current.prompt_version+'; '+svc.VERSION)
            st.json({'original':review.original.response.model_dump(mode='json'),'audit':audit})
        st.subheader('3. Search and compare official candidates')
        query=st.text_input('Search wording',value=review.current.assay.component_hint or review.current.assay.local_name,key=prefix+'_query')
        search_mode=st.selectbox('Search mode for this case',['text','code'],format_func=lambda x:'Text search' if x=='text' else 'Exact LOINC code',key=prefix+'_searchmode')
        signature=fingerprint([review.binding,search_mode,confirmations,{str(k):v.model_dump() for k,v in actions.items()},query,settings.loinc_version,settings.db_path.stat().st_mtime_ns if database_ready else None])
        result_key='final_result_'+track
        if st.button('Find candidates',key=prefix+'_search',disabled=not database_ready):
            try:st.session_state[result_key]=(signature,svc.search(review,settings,track,confirmations,actions,query,mode=search_mode))
            except (ValueError,OSError):st.error('Comparison unavailable; no approval made.')
        saved=st.session_state.get(result_key)
        if not saved:continue
        if saved[0]!=signature:
            st.session_state.pop(result_key,None);st.info('Review changed; compare again. Previous decisions/downloads are withdrawn.');continue
        result=saved[1];report=result['report']
        with st.expander('Official lexical search records and release metadata'):_render_result(result['pool'])
        verified=any(getattr(report.profile,a).value is not None for a in svc.AXES)
        st.caption('Only current independently checked, human-confirmed readings contribute points. Points are not clinical confidence.')
        for heading,items in [('Eligible for human review',report.shortlist if not audit['approval_blocked'] else []),('Discovery / clarification / conflict / non-ACTIVE investigation',report.ranked_active+report.other_status)]:
            st.markdown('**'+heading+'**')
            st.dataframe([{'LOINC':z.candidate.loinc_num,'Official name':z.candidate.long_common_name,'Status':z.candidate.status,'Release':z.candidate.loinc_version,'Category':'confirmed hard conflict' if z.hard_conflicts else 'non-ACTIVE / MapTo' if z.candidate.status!='ACTIVE' else 'unverified lexical result' if not verified else 'withheld: unresolved concern' if audit['approval_blocked'] else 'eligible' if z.eligible_for_shortlist else 'supported discovery / clarification','Points':z.weighted_score if verified else None,'Coverage':z.compared_axes} for z in items],hide_index=True)
        with st.expander('Official direct MapTo investigation (never automatic replacement)'):
            try:
                from src.mapto import direct_review
                links=direct_review(settings,report)
                for link in links.relationships:
                    st.write(f'{link.source.loinc_num} → {link.target.loinc_num}: '+link.target.long_common_name)
                    st.json(link.model_dump(mode='json'))
                if not links.relationships:st.caption('No direct relationship in this bounded investigation; not proof of global terminology absence.')
            except (ValueError,OSError):st.info('MapTo lookup unavailable; readiness remains blocked by existing guards.')
        st.subheader('4. Make a human decision')
        if audit['approval_blocked']:
            st.warning('Investigate unresolved concerns before Candidate Review, acceptance or draft preparation. No global LOINC-absence conclusion.')
            continue
        try:ready,_=svc.for_downstream(result)
        except ValueError:st.error('Stale or unresolved review; final actions unavailable.');continue
        render_scoring_report(ready,clarification_required=bool(audit['blocked_axes']),profile_origin='manual_assertion' if review.manual or review.edits else 'extraction_review',revision_token=signature,evidence_binding=fingerprint(audit),draft_assay=review.current.assay,profile_provenance=svc.provenance(result))
