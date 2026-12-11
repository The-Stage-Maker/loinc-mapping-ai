"""Two decision-oriented workspaces; external execution is unavailable without new authority."""
import json
from dataclasses import asdict
import streamlit as st
from src.config import load_settings,APP_TITLE,DISCLAIMER,ATTRIBUTION
from . import service as svc
from src.capstone_scope import ranking
from src.evidence_lanes import presentation as rag_view
from src.extraction import fingerprint
from evaluation.live.authorization import readonly_rows
from src.capstone.demo import DemoProvider,data as demo_data
from src.human_decision import DecisionHistory,Outcome
from src.draft_readiness import ReadinessHistory,DraftFacts,InvestigationConfirmation,inspect_template,assess_readiness
from src.submission import DraftSession,DraftRequest,SubmissionError
from src.search import search_candidates
from src.capstone import presentation as view


def invalidate(*,clear_consent=True):
    for key in ('cap_analysis','cap_case','cap_decision','cap_decisions','cap_failure','cap_discovery','cap_pending','cap_active_review'):st.session_state.pop(key,None)
    h=st.session_state.get('cap_history')
    if h:
        for scope in list(h.contexts):h._stale(scope)
    if 'cap_drafts' in st.session_state:st.session_state['cap_drafts'].materials.clear()
    if clear_consent:st.session_state['cap_transfer_consent']=False


def field(kind,label,key,default='',options=None,**kwargs):
    values=st.session_state.setdefault('cap_data',{})
    widget='cap:'+key
    def changed():values[key]=st.session_state[widget];invalidate()
    value=values.get(key,default)
    if key=='scope' and st.session_state.get('cap_scope_label_revision')!='professional-scope-labels-v1':
        if value in options:st.session_state[widget]=value
        st.session_state['cap_scope_label_revision']='professional-scope-labels-v1'
    if kind in ('radio','selectbox'):
        return getattr(st,kind)(label,options,index=options.index(value) if value in options else 0,key=widget,on_change=changed,**kwargs)
    return getattr(st,kind)(label,value=value,key=widget,on_change=changed,**kwargs)


def runtime_for(settings):
    from .live import Runtime
    return Runtime(settings.project_root,settings.openai)


def provider_for(case,mode,settings):
    if mode=='Demo':return DemoProvider()
    return runtime_for(settings).provider(case,consent=st.session_state.get('cap_transfer_consent',False))


def official(item):
    c=getattr(item,'candidate',item)
    st.markdown(f'**[{c.loinc_num}](https://loinc.org/{c.loinc_num}/) — {c.long_common_name}**')
    st.caption(f'{c.status} · local LOINC {c.loinc_version}')
    if c.external_copyright_notice:st.text(c.external_copyright_notice)


def diagnostic(name,value):
    st.session_state.setdefault('cap_presentation_diagnostics',{})[name]=value


def scope_information(candidate,track):
    st.caption('Requested mapping: '+view.scope_label(track)+' · Official intended use: '+view.intended_use(candidate.order_obs))
    message=view.scope_assessment(track,candidate.order_obs)
    if candidate.order_obs not in ('Both',{'order':'Order','result':'Observation'}.get(track)):st.warning(message)
    else:st.caption(message)


def candidate(item,profile=None,*,details=False):
    official(item)
    if profile is not None:scope_information(item.candidate,profile.mapping_type)
    st.caption(f'Comparison points {item.weighted_score:g}/{item.score_max:g}; {item.compared_axes}/6 characteristics compared. Points are not clinical confidence or mapping approval.')
    st.dataframe(view.rows(item),hide_index=True)
    for message in view.limitations(item,profile):st.warning(message)
    if profile is not None and profile.method_distinguishing=='no' and profile.method.value is None:
        st.caption('Method identity is not supplied. The source states that Method is not clinically distinguishing; identity remains unknown.')
    selected_findings=rag_view.findings(st.session_state.get('cap_active_review'),item.candidate.loinc_num)
    if selected_findings:
        st.caption('Findings highlighted by AI review' if st.session_state['cap_active_review'].status=='complete' else 'Simulated Demo findings')
        for message in selected_findings[:3]:st.text(message)
    with st.expander('Evidence and comparison details'):
        for message in selected_findings[3:]:st.text(message)
        for c in item.comparisons:
            st.text(view.explanation(c,confirmed=any(h.axis==c.axis for h in item.hard_conflicts)))
            if c.local.supporting_text:st.caption('Source: “'+c.local.supporting_text+'”')
        st.caption('Values without an expansion retain official notation. Use the linked LOINC definition above for their meaning.')
        if profile is not None and profile.method_context_evidence:st.caption('Method applicability source: “'+profile.method_context_evidence+'”')
    diagnostic('candidate:'+item.candidate.loinc_num,item.model_dump(mode='json'))


def inputs(settings):
    st.header('Test Information')
    def demo():
        invalidate()
        values={**demo_data(),**{k:'' for k in svc.STRUCTURED},'mode':'Demo'}
        st.session_state['cap_data']=values
        # Set keyed widget state explicitly: deleting it changes backend defaults
        # but does not send set_value to an already-mounted browser widget.
        for key in set(values)|{k[4:] for k in st.session_state if k.startswith('cap:')}:
            st.session_state['cap:'+key]=values.get(key,'')
    with st.expander('Try a Sample Test (Demo)'):
        st.caption('Synthetic example for trying the workflow. It is not a Live AI result or a clinical validation case.')
        st.button('Load synthetic glucose example',on_click=demo)
    field('radio','Mapping objective','workflow','Find a LOINC Code',options=['Find a LOINC Code','Review an Existing Mapping'],horizontal=True)
    field('text_input','Test name','name')
    field('radio','Mapping scope','scope','result',options=['order','result','both'],format_func=view.scope_label,horizontal=True)
    if st.session_state['cap_data'].get('workflow')=='Review an Existing Mapping':
        if st.session_state['cap_data'].get('scope','result')=='both':
            field('text_input','Current Order Code','code_order')
            field('text_input','Current Component Code (Result)','code_result')
            st.caption('Enter each code for its own purpose, even if both purposes currently use the same code.')
        else:field('text_input','Current LOINC code','code')
    from src.web_sources.directory_policy import load_policy
    try:st.link_button('Open Test Directory',load_policy().homepage)
    except ValueError:st.caption('Directory link unavailable; manual information remains usable.')
    st.caption('Search for your test, open its detail page, and copy the link below.')
    field('text_input','Test Page Link (Optional)','link',placeholder='Paste the link to the test page here')
    st.info('Online import is currently unavailable. Please use Manual Entry below. The link is saved for reference only; the page has not been opened or checked.')
    field('text_area','Laboratory Test Directory Information','directory',height=130)
    with st.expander('Optional supporting information'):
        field('text_area','Reagent Package Insert (Optional)','insert',height=100)
        field('text_area','Additional Supporting Information (Optional)','extra',height=100)
    components=svc.component_options(st.session_state.get('cap_data',{}))
    if len(components)>1:
        field('selectbox','Select one resultable component','component','',options=['',*components])
        st.info('Choose the component you are mapping. Only its section will be analyzed. Include any shared information in that section only after checking that it applies.')
    with st.expander('Additional test characteristics (optional)'):
        for k in svc.STRUCTURED:field('text_input',view.LABELS.get(k,k.replace('_',' ').title()),k)
    mode=field('radio','Analysis mode','mode','Demo',options=['Demo','Live'],horizontal=True)
    if mode=='Demo':st.caption('Demo uses only the supplied sample. For your own test, approved Live analysis is needed; test-name search remains available.')
    ready=mode=='Demo'
    if mode=='Live':
        consent=st.checkbox('I consent to send the independent laboratory evidence and eligible official LOINC candidates to OpenAI for the separately permitted analysis requests.',key='cap_transfer_consent')
        try:
            from .live import Runtime,plan
            prepared=svc.prepare(st.session_state.get('cap_data',{}));p,local=plan(prepared,settings.openai)
            diagnostic('extraction_preflight',{'plan':p,'plan_binding':fingerprint(p),'baseline_30_sha256':fingerprint(readonly_rows(local.ledger_path)[:30])})
            runtime_for(settings).check(p,local,consent);ready=True
        except (ValueError,OSError):st.info('Live analysis is unavailable: approval is required or the permitted request has already been used. You can use the Demo sample or search by test name.')
    st.session_state['cap_data'].setdefault('mode',mode)
    if st.button('Analyze & Find LOINC Codes',key='cap_analyze',type='primary',disabled=not ready or bool(st.session_state.get('cap_analysis'))):
        phase='source'
        try:
            case=svc.prepare(st.session_state['cap_data'])
            phase='analysis'
            with st.status('Analyzing evidence and finding official candidates…'):
                analysis=svc.analyze(case,settings,provider_for(case,mode,settings))
            st.session_state['cap_case']=case;st.session_state['cap_analysis']=analysis;st.session_state['cap_next']='Mapping Results';st.rerun()
        except (ValueError,OSError) as exc:
            invalidate(clear_consent=False);st.session_state['cap_failure']=('Enter the current Order Code and current Component Code (Result) in their separate fields.' if phase=='source' and 'Order and Result separately' in str(exc) else view.source_error(exc)) if phase=='source' else view.ANALYSIS_FAILURE
            diagnostic('analysis_failure',{'stage':phase,'error_type':type(exc).__name__})
    if st.session_state.get('cap_failure'):st.error(st.session_state['cap_failure'])
    if st.button('Discover by test name only',key='cap_name_search'):
        try:st.session_state['cap_discovery']=search_candidates(settings,st.session_state['cap_data'].get('name',''),'result' if st.session_state['cap_data'].get('scope')=='both' else st.session_state['cap_data'].get('scope','result'))
        except (ValueError,OSError):st.info('Enter the test name or measured component. If search is unavailable, ask the project owner to check the LOINC data.')
    if st.session_state.get('cap_discovery'):
        st.info('Test-name search finds possible terms; it does not establish that their definitions fit your test. Review each definition. For Both scope, this limited search shows Result terms only.')
        pool=st.session_state['cap_discovery']
        for c in pool.candidates[:8]:
            official(c);scope_information(c,pool.mapping_type)
            with st.expander('LOINC characteristics — no test comparison performed'):
                st.dataframe([{'Characteristic':view.LABELS[a],'LOINC definition':view.value(a,getattr(c,a),official=True)} for a in svc.AXES],hide_index=True)
            diagnostic('name-only:'+c.loinc_num,c.model_dump(mode='json'))


def draft_workspace(case,analysis,settings,context,links,receipt):
    history=st.session_state['cap_history'];readiness=st.session_state.setdefault('cap_readiness',ReadinessHistory());session=st.session_state.setdefault('cap_drafts',DraftSession())
    st.caption('This draft is not approved for submission. The search may have missed suitable existing terms. Native Microsoft Excel compatibility has not been tested; overall compatibility is partial.')
    st.caption('Draft scope: '+view.scope_label(context.track))
    from src.scoring_models import ScoringReport
    preview=ScoringReport.model_validate_json(context.report_json)
    st.dataframe(view.draft_rows(preview.profile),hide_index=True)
    st.markdown('[Official LOINC axis definitions](https://loinc.org/kb/users-guide/major-parts-of-a-loinc-term) — unexplained values retain their original notation.')
    units=view.draft_units(case.assay,context.track)
    units=st.text_input('Units for draft (only if not already supplied)',value=units,key='cap_draft_units_'+analysis.binding+context.track)
    rationale=st.text_area('Why is a new-term investigation justified?',key='cap_draft_why_'+analysis.binding+context.track)
    checked=st.checkbox('I reviewed the search, closest terms and official MapTo information, and confirm that preparing a new-term draft is appropriate.',key='cap_draft_checked_'+analysis.binding+context.track)
    with st.expander('Direct MapTo evidence — review before draft approval'):
        st.text(f'{len(links.sources)} non-ACTIVE codes and {len(links.relationships)} official MapTo relationships were found. These are investigation leads, not automatic replacements.')
        for r in links.relationships:
            official(r.source);scope_information(r.source,context.track)
            st.text('Official MapTo target: '+r.target.loinc_num+' — '+r.target.long_common_name)
            st.text(r.official_fields.get('COMMENT',''))
        diagnostic('MapTo evidence',links.model_dump(mode='json'))
        for target in links.target_report.ranked_active+links.target_report.other_status:candidate(target,links.target_report.profile)
    facts=DraftFacts(local_name=case.assay.local_name,description=case.assay.description,units=units,typical_answers=case.assay.typical_answers,source='Supplied laboratory input adopted in explicit decision-level review; '+svc.VERSION)
    confirmation=InvestigationConfirmation(investigation_reviewed=checked,mapto_reviewed=checked,draft_appropriate=checked,rationale=rationale)
    try:
        template=inspect_template(settings.template_path)
        assessment=assess_readiness(context,history,links,facts,template,confirmation)
        for blocker in assessment.blockers:st.info(view.readiness_message(blocker))
        diagnostic('draft_requirements',assessment.model_dump(mode='json'))
        request=DraftRequest(settings,context,history,readiness,links,facts,template,confirmation)
        if st.button('Prepare DRAFT workbook',key='cap_generate',disabled=not assessment.draft_preparation_allowed):
            readiness.approve(context,history,links,facts,template,confirmation);session.generate(request)
        if context.scope in session.materials:
            item=session.available(request)
            st.success('Draft prepared for your review. Check the workbook and outstanding-information report before any submission.')
            # Retain original engine companion; new wrapper honestly labels machine-origin
            # fields adopted by a whole-decision receipt, without forged axis confirmations.
            companion=json.loads(item.companion);companion['decision_level_review']=asdict(receipt)
            companion['profile_origin']={'policy':svc.VERSION,'origin':'machine_validated_then_decision_level_human_reviewed','per_axis_confirmations':{}}
            for f in companion['fields']:
                if f['category']=='human_entered':f['category']='source_supplied_or_machine_validated_adopted_at_decision_level'
            st.download_button('Download DRAFT Excel workbook',item.workbook,file_name=item.filename,key='cap_download')
            st.download_button('Download evidence and outstanding-information report',json.dumps(companion,indent=2),file_name=item.filename+'.provenance.json',key='cap_provenance')
    except (ValueError,OSError):st.info('The draft cannot be prepared or downloaded yet. Resolve the outstanding evidence, investigation or template requirements first.')
    st.link_button('Official new-term request guidance','https://loinc.org/submit/')


def correction_workspace(case,analysis,settings,index):
    track=analysis.tracks[index][0].profile.mapping_type
    prefix='cap_correction_'+analysis.binding+track
    def pending():
        st.session_state['cap_pending']=True
        st.session_state.pop('cap_decision',None);st.session_state.pop('cap_decisions',None)
        history=st.session_state.get('cap_history')
        if history:
            for scope in list(history.contexts):history._stale(scope)
        if 'cap_drafts' in st.session_state:st.session_state['cap_drafts'].materials.clear()
    with st.expander('Correct an interpretation (optional)'):
        st.caption('Quote the original test information supporting your correction. Previous results and decisions will be withdrawn; applying the correction updates the comparison without another AI request.')
        axis=st.selectbox('Characteristic',list(svc.AXES)+['method_applicability'],format_func=lambda x:view.LABELS[x],key=prefix+'axis')
        value=st.text_input('Corrected meaning',key=prefix+'value',on_change=pending)
        state=st.selectbox('Correction state',['known','unknown','inferred'],format_func=lambda x:{'known':'Supported by the source','unknown':'Not established','inferred':'Inferred; needs confirmation'}[x],key=prefix+'state',on_change=pending)
        field=st.selectbox('Where the quotation appears',list(svc.AssayInput.model_fields),format_func=lambda x:view.LABELS.get(x,x.replace('_',' ').title()),index=2,key=prefix+'field',on_change=pending)
        quote=st.text_area('Literal quotation supporting correction',key=prefix+'quote',on_change=pending)
        why=st.text_input('Reason for correction',key=prefix+'why',on_change=pending)
        if st.button('Apply correction',key='cap_correct'):
            try:
                st.session_state['cap_analysis']=svc.correct(case,analysis,settings,track,axis,state=state,value=value,field=field,quote=quote,rationale=why)
                st.session_state['cap_pending']=False;st.rerun()
            except (ValueError,OSError):st.error('The correction could not be supported. Check the quoted passage and where it came from; uncertain characteristics will remain unresolved.')
        if st.session_state.get('cap_pending'):
            if st.button('Discard unapplied correction',key='cap_discard'):
                for k in list(st.session_state):
                    if k.startswith(prefix):st.session_state.pop(k,None)
                st.session_state['cap_pending']=False;st.rerun()


def resume_review(case,analysis,settings):
    if analysis.parent is not None and any(x.status=='pending' and x.context for x in analysis.reviews):
        st.caption('This saved extraction can be reviewed locally. Live AI analysis is unavailable. Review the saved results and limitations below.')


def results(settings):
    st.header('Mapping Results')
    analysis=st.session_state.get('cap_analysis');case=st.session_state.get('cap_case')
    if not analysis or not case:
        st.info('Not yet analyzed. Add your test information and choose Analyze & Find LOINC Codes.')
        return
    index=0
    if len(analysis.tracks)>1:index=st.radio('Track',['order','result'],format_func=view.scope_label,horizontal=True,key='cap_result_track')=='result'
    try:report,current,findings,notes,queries=svc.validate_current(case,analysis,settings,int(index))
    except (ValueError,OSError):invalidate();st.error('The information has changed or could not be checked. Return to Test Information and analyze again. Previous decisions and downloads are no longer available.');return
    correction_workspace(case,analysis,settings,int(index))
    if st.session_state.get('cap_pending'):
        st.warning('An interpretation correction has not been applied. Apply or discard it before using comparisons, decisions or downloads.');return
    state=analysis.reviews[int(index)]
    st.session_state['cap_active_review']=state
    diagnostic('candidate_review',asdict(state))
    if analysis.parent:diagnostic('extraction_receipt',asdict(analysis.parent))
    st.info(rag_view.MESSAGES[state.status])
    resume_review(case,analysis,settings)
    from .policy import decision_ready,reviewable_notes
    notes=reviewable_notes(case,analysis,int(index),report,current,findings,notes)
    blocked=not decision_ready(findings,notes)
    st.caption('Requested mapping: '+view.scope_label(case.assay.mapping_type)+' · Showing: '+view.scope_label(report.profile.mapping_type))
    st.caption('Provisional comparison · local LOINC '+report.loinc_version+' · your final review is required')
    diagnostic('extraction',{'provider':analysis.snapshot.provider,'prompt':analysis.snapshot.prompt_version,'profile':analysis.snapshot.response.model_dump(mode='json'),'queries':queries,'receipt':case.binding,'findings':findings,'notices':notes})
    if blocked:
        st.warning('Resolve the issue below before accepting a mapping or preparing a new-term draft. Supported characteristics remain available; you can record the need for information or further investigation.')
        for message in dict.fromkeys(view.finding_message(f) for f in findings):st.text(message)
        raw_profile=next(p for p in analysis.snapshot.response.profiles if p.track==report.profile.mapping_type)
        for conflict in svc.conflict_evidence(case.assay,raw_profile):
            values=list(dict.fromkeys(view.value(conflict['axis'],a['value']) for a in conflict['assertions']))
            st.warning(view.LABELS[conflict['axis']]+': conflicting source descriptions — '+', '.join(values)+'. Resolve these descriptions before selecting a code.')
            with st.expander('Evidence for the conflicting descriptions'):
                for assertion in conflict['assertions']:st.text(assertion['quote'])
        for n in notes:
            if n['approval_blocked']:
                st.text('A model comment remains unverified. It has not changed independently supported characteristics and cannot approve a mapping.' if not n['blocked_axes'] else view.concern_message(n))
                with st.expander('Full unresolved concern — check against the source'):
                    st.caption('This AI-raised concern is not a confirmed fact. Check it against the original test information.')
                    st.text(json.loads(n['evidence_json'])['notice'].get('detail') or 'The interpretation needs source clarification.')
    withheld={f['axis'] for f in findings}
    for n in notes:withheld.update(n['blocked_axes'])
    for axis in report.missing_information:
        if axis not in withheld and 'all' not in withheld:st.info(view.missing_message(axis))
    current_item=(current.ranked_active+current.other_status)[0] if current and (current.ranked_active or current.other_status) else None
    if case.code_for(report.profile.mapping_type):
        st.subheader('Current mapping')
        if not current_item:st.warning('This code was not found in the local LOINC release. Check the code before judging whether it fits the test.')
        else:
            if blocked and current_item.eligible_for_shortlist:st.info('The supported characteristics agree with this current code, but unresolved concerns prevent final approval. This is a provisional comparison, not an accepted mapping.')
            else:st.info(view.assessment(current_item,blocked=blocked))
            candidate(current_item,report.profile)
    all_alternatives=ranking.suitable(report,exclude=case.code_for(report.profile.mapping_type),limit=200)
    alternatives=all_alternatives[:report.config.shortlist_limit]
    st.caption('Equally supported candidates with the same points and coverage are ordered by intended-use alignment. This does not add codes to the search or change semantic suitability.')
    diagnostic('proposal ranking',{'condition':svc.VERSION,'policy':ranking.VERSION,'track':report.profile.mapping_type,'codes':[x.candidate.loinc_num for x in alternatives]})
    st.subheader('Best-supported candidate in this search' if not case.code_for(report.profile.mapping_type) else 'Supported alternatives')
    if alternatives:
        for i,item in enumerate(alternatives):
            if i==0:candidate(item,report.profile)
            else:
                with st.expander(item.candidate.loinc_num+' — other sufficiently supported candidate'):candidate(item,report.profile)
    elif not alternatives:st.info('No sufficiently supported alternative was identified in this search. Investigate the remaining terms or clarify the test information; a suitable LOINC code may still exist.')
    if len(all_alternatives)>len(alternatives):
        with st.expander('Other suitable candidates in this search'):
            for item in all_alternatives[len(alternatives):]:candidate(item,report.profile)
    with st.expander('Closest terms requiring clarification or unsuitable terms'):
        others=[x for x in report.ranked_active+report.other_status if not x.eligible_for_shortlist and x.candidate.loinc_num!=case.code_for(report.profile.mapping_type)]
        for item in others[:5]:candidate(item,report.profile)
        st.caption('Only a few close terms are shown here. The search is limited and may have missed other relevant codes.')
    informational=[n for n in notes if n['classification']=='source_supported_advisory']
    if state.result and rag_view.differences(state):
        with st.expander('Additional AI-selected comparison findings'):
            for message in rag_view.differences(state):st.text(message)
    if informational:
        with st.expander('Notes about specimen scope and Method'):
            if report.profile.system.value:st.text('Retain the specimen description exactly as supported by the source; do not narrow a combined specimen scope.')
            if report.profile.method_distinguishing=='no':st.text('The source states that Method is not clinically distinguishing. An unspecified Method identity must not be invented.')
    with st.expander('Original test information'):
        st.text(case.assay.description)
        st.caption('Test Page Link saved for reference only; the page has not been opened or checked.' if case.link else 'No Test Page Link supplied.')
    st.caption('You can correct an interpretation above or add information in Test Information. Changes withdraw previous decisions and downloads; another Live analysis needs approval.')
    if blocked:
        resolution_workspace(case,analysis,settings,int(index),report,current,findings,notes)
    pending=[n for n in notes if n['approval_blocked'] and n['final_review_available']] 
    if pending:
        st.info('Review these comments alongside the supplied evidence as part of your final decision. No repeated test information or separate characteristic confirmations are needed.')
        for n in pending:
            st.text(json.loads(n['evidence_json'])['notice'].get('detail') or 'Review the stated limitation.')
            for proof in n.get('source_proof',[]):
                if proof.get('text'):st.caption('Source: “'+proof['text']+'”')
        st.caption('If any comment raises an additional unresolved issue, continue investigation instead of accepting a code.')
    supported=list({x.candidate.loinc_num:x for x in ([current_item] if current_item and current_item.eligible_for_shortlist else [])+all_alternatives}.values())
    st.subheader('Your decision')
    choices=['Accept selected code'] if supported and not blocked else []
    choices+=['Request additional information','Continue investigation']
    if not blocked:choices+=['Consider a new LOINC term']
    attest_key='cap_attested_'+analysis.binding+str(index)
    def decision_changed():
        st.session_state[attest_key]=False
        st.session_state.pop('cap_decision',None)
        previous=st.session_state.get('cap_decisions',{}).pop(report.profile.mapping_type,None)
        if previous:
            _,old_context,_=previous
            st.session_state['cap_history']._stale(old_context.scope)
            if 'cap_drafts' in st.session_state:st.session_state['cap_drafts'].materials.pop(old_context.scope,None)
    action=st.selectbox('Decision',choices,key='cap_action_'+analysis.binding+str(index),on_change=decision_changed)
    selected=None
    if action=='Accept selected code':
        selected=st.selectbox('Selected mapping',[x.candidate.loinc_num for x in supported],format_func=lambda c:('Retain current mapping — ' if c==case.code_for(report.profile.mapping_type) else '')+c,key='cap_code_'+analysis.binding+str(index),on_change=decision_changed)
    rationale=st.text_area('Reason and next information needed',key='cap_rationale_'+analysis.binding+report.profile.mapping_type) if action!='Accept selected code' else ''
    attestation='I reviewed the selected outcome, official definition, evidence and limitations, and take responsibility for this decision.'
    if pending and action=='Accept selected code':attestation+=' I also checked the complete comments against the displayed sources: they restate the demonstrated constraints and raise no additional unresolved concern.'
    attested=st.checkbox(attestation,key=attest_key)
    if st.button('Record my decision',key='cap_decide',disabled=not attested):
        outcome={'Accept selected code':Outcome.ACCEPT_EXISTING_CANDIDATE,'Request additional information':Outcome.REQUEST_CLARIFICATION,'Continue investigation':Outcome.INVESTIGATE_FURTHER,'Consider a new LOINC term':Outcome.CONSIDER_NEW_TERM}[action]
        try:
            history=st.session_state.setdefault('cap_history',DecisionHistory())
            receipt,context,links=svc.decide(case,analysis,settings,int(index),history,outcome=outcome,code=selected,attested=attested,rationale=rationale)
            st.session_state['cap_decision']=(receipt,context,links)
            st.session_state.setdefault('cap_decisions',{})[context.track]=(receipt,context,links)
        except (ValueError,OSError):st.error('The decision could not be recorded. Resolve the missing evidence, incompatible characteristics or code-status issue before selecting a mapping.')
    if len(analysis.tracks)>1:
        summaries=[]
        for track in ('order','result'):
            saved=st.session_state.get('cap_decisions',{}).get(track)
            if saved and saved[0].analysis_binding==analysis.binding and st.session_state['cap_history'].current(saved[1]):
                receipt=saved[0]
                summaries.append({'Mapping scope':view.scope_label(track),'Your recorded decision':view.decision_message(receipt.outcome,receipt.selected_code,case.code_for(track))})
            else:summaries.append({'Mapping scope':view.scope_label(track),'Your recorded decision':'No decision recorded'})
        st.table(summaries)
    decision=st.session_state.get('cap_decisions',{}).get(report.profile.mapping_type)
    if decision and decision[0].analysis_binding==analysis.binding:
        receipt,context,links=decision
        if context.track!=report.profile.mapping_type:return
        if len(analysis.tracks)==1:st.success(view.decision_message(receipt.outcome,receipt.selected_code,case.code_for(report.profile.mapping_type)))
        diagnostic('decision',asdict(receipt))
        if receipt.outcome==Outcome.CONSIDER_NEW_TERM.value:
            draft_workspace(case,analysis,settings,context,links,receipt)



def resolution_workspace(case,analysis,settings,index,report,current,findings,notes):
    from src.semantic_extraction_v2_1.contracts import Known
    profile=next(p for p in analysis.snapshot.response.profiles if p.track==report.profile.mapping_type)
    unresolved=[n for n in notes if n['approval_blocked'] and not n['final_review_available']]
    if findings or any(n['integrity_failure'] for n in unresolved):
        st.info('Correct the affected source or interpretation before accepting a code. Reviewing a comment cannot remove conflicting or unsupported evidence.')
        return
    for n in unresolved:
        raw=profile.notices[n['notice_index']];m=profile.by_axis().get(raw.axis)
        if n['blocked_axes'] or not isinstance(m,Known) or m.provenance!='explicit':
            st.info('Additional evidence is needed for '+view.LABELS.get(raw.axis,'this test')+'. Use Test Information or Correct an interpretation; do not repeat information that is already supported.')
            continue
        with st.expander('Resolve a concern using the original evidence',expanded=True):
            st.text(raw.detail or 'Investigate whether the stated concern affects the mapping.')
            st.caption('Evidence already supplied: “'+m.evidence.text+'”')
            prefix='resolve_'+analysis.binding+report.profile.mapping_type+str(n['notice_index'])
            why=st.text_input('Explain how this evidence resolves the complete concern',key=prefix+'why')
            checked=st.checkbox('I investigated the full concern against this evidence; no material issue remains.',key=prefix+'checked')
            if st.button('Record this finding',key=prefix+'apply',disabled=not checked):
                try:
                    updated=svc.resolve_concern(case,analysis,settings,index,n['notice_index'],source_field=m.evidence.source_field,quote=m.evidence.text,rationale=why,attested=checked)
                    history=st.session_state.get('cap_history')
                    if history:
                        for scope in list(history.contexts):history._stale(scope)
                    st.session_state['cap_analysis']=updated
                    st.session_state.pop('cap_decision',None);st.session_state.pop('cap_decisions',None)
                    if 'cap_drafts' in st.session_state:st.session_state['cap_drafts'].materials.clear()
                    st.rerun()
                except (ValueError,OSError):st.error('The concern remains unresolved. Check the source explanation; missing, contradictory or unverified evidence cannot be waived here.')


def render():
    try:settings=load_settings()
    except (ValueError,OSError):
        st.error('The application settings could not be loaded. Ask the project owner to check setup before continuing. No analysis was started.');return
    import sys
    if '--replay-attempt31' in sys.argv and not st.session_state.get('lanes_offline_replay'):
        from .replay import load_attempt31
        try:
            c,a=load_attempt31(settings)
            st.session_state.update(cap_case=c,cap_analysis=a,cap_stage='Mapping Results',cap_transfer_consent=False,lanes_offline_replay=True)
        except (ValueError,OSError):st.error('The saved extraction could not be verified. No replay, request or approval was performed.');return
    st.session_state['cap_presentation_diagnostics']={}
    st.set_page_config(page_title=APP_TITLE,layout='wide');st.title(APP_TITLE);st.caption('Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation')
    st.caption('Educational prototype. '+DISCLAIMER+' Public/synthetic evidence only; no patient or proprietary information.')
    if 'cap_next' in st.session_state:st.session_state['cap_stage']=st.session_state.pop('cap_next')
    if st.session_state.get('lanes_offline_replay'):st.info('Development replay of saved extraction evidence; no new Live extraction. Review the current evidence and limitations below. AI review and decision status are shown separately.')
    stage=st.radio('Workspace',['Test Information','Mapping Results'],horizontal=True,key='cap_stage')
    if stage=='Test Information':inputs(settings)
    else:results(settings)
    with st.expander('Advanced Diagnostics and license'):
        st.caption('capstone-source-resolution-v5 / source-grounded-resolution-v1 / source-resolution-catalog-context-v1 / scope-suitable-tiebreak-v1; Demo default. Live requires exact new-condition authority; historical scopes remain closed. Grounded Candidate Review V2 uses a separate conditional one-use permission; comparison remains available without it. Session-only audit, not a production clinical audit trail.')
        st.json(st.session_state.get('cap_presentation_diagnostics',{}))
        st.text(ATTRIBUTION)
