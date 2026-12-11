"""Compact information design over unchanged source-resolution-v5 services."""
import json
from dataclasses import asdict
import streamlit as st
from src.config import load_settings,APP_TITLE,DISCLAIMER,ATTRIBUTION
from src.workflow_resolution import service as svc
from src.workflow_resolution import ui as prior
from src.workflow_resolution.policy import decision_ready,reviewable_notes
from src.capstone_scope import ranking
from src.evidence_lanes import presentation as rag_view
from src.capstone import presentation as view
from src.capstone.demo import DemoProvider,data as demo_data
from src.search import search_candidates
from src.human_decision import DecisionHistory,Outcome
from src.draft_readiness import ReadinessHistory,DraftFacts,InvestigationConfirmation,inspect_template,assess_readiness
from src.submission import DraftSession,DraftRequest,SubmissionError
from . import presentation as design

invalidate=prior.invalidate
field=prior.field
official=prior.official
diagnostic=prior.diagnostic
runtime_for=prior.runtime_for
provider_for=prior.provider_for
resolution_workspace=prior.resolution_workspace


def scope_information(candidate,track):
    st.caption(view.scope_label(track)+' · Official use: '+view.intended_use(candidate.order_obs))
    if candidate.order_obs not in ('Both',{'order':'Order','result':'Observation'}.get(track)):
        st.warning(view.scope_assessment(track,candidate.order_obs))


def candidate(item,profile=None,*,details=False):
    """Compact official comparison, reused by optional MapTo/draft investigations."""
    official(item)
    if profile is not None:scope_information(item.candidate,profile.mapping_type)
    st.dataframe(view.rows(item),hide_index=True)
    for line in design.differences(item,profile):st.text(line)
    diagnostic('candidate:'+item.candidate.loinc_num,item.model_dump(mode='json'))


def inputs(settings):
    st.header('Test Information')
    def demo():
        invalidate();values={**demo_data(),**{k:'' for k in svc.STRUCTURED},'mode':'Demo'}
        st.session_state['cap_data']=values
        for key in set(values)|{k[4:] for k in st.session_state if k.startswith('cap:')}:st.session_state['cap:'+key]=values.get(key,'')
    with st.expander('Try a Sample Test (Demo)'):
        st.caption('Synthetic sample; not Live AI output or clinical validation.')
        st.button('Load synthetic glucose example',on_click=demo)
    field('radio','Mapping objective','workflow','Find a LOINC Code',options=['Find a LOINC Code','Review an Existing Mapping'],horizontal=True)
    field('text_input','Test name','name')
    scope=field('radio','Mapping scope','scope','result',options=['order','result','both'],format_func=view.scope_label,horizontal=True)
    if st.session_state['cap_data'].get('workflow')=='Review an Existing Mapping':
        if scope=='both':
            field('text_input','Current Order Code','code_order');field('text_input','Current Component Code (Result)','code_result')
        else:field('text_input','Current LOINC code','code')
    with st.expander('Test Directory link (optional)'):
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
    components=svc.component_options(st.session_state['cap_data'])
    if len(components)>1:
        field('selectbox','Select one resultable component','component','',options=['',*components])
        st.info('Choose the component you are mapping. Shared information must be checked for applicability before including it in that component.')
    with st.expander('Additional test characteristics (optional)'):
        for k in svc.STRUCTURED:field('text_input',view.LABELS.get(k,k.replace('_',' ').title()),k)
    data=st.session_state['cap_data'];discovery_only=design.name_only(data,svc.STRUCTURED)
    ready=discovery_only;mode=data.get('mode','Demo')
    if discovery_only:
        st.caption('With a name only, this searches official terms locally. Add laboratory evidence to assess whether a code fits.')
    else:
        with st.expander('Analysis settings',expanded=mode=='Live'):
            mode=field('radio','Analysis mode','mode','Demo',options=['Demo','Live'],horizontal=True)
            if mode=='Demo':st.caption('Demo supports only the supplied sample. Other evidence needs separately approved Live analysis.')
            ready=mode=='Demo'
            if mode=='Live':
                st.checkbox('I consent to send the independent laboratory evidence to OpenAI for the separately permitted analysis request.',key='cap_transfer_consent')
                # Historical attempt83 is consumed. A new presentation binding has
                # no remote authority; source-backed local search remains available.
                st.info('Live analysis is unavailable. A separately approved request bound to this application is required.')
                ready=False
    if st.button('Analyze & Find LOINC Codes',key='cap_analyze',type='primary',disabled=not ready or bool(st.session_state.get('cap_analysis'))):
        phase='source'
        try:
            if discovery_only:
                st.session_state['cap_discovery']=search_candidates(settings,data['name'],'result' if scope=='both' else scope)
                st.session_state['cap_next']='Mapping Results';st.rerun()
            case=svc.prepare(data);phase='analysis'
            with st.status('Analyzing evidence and finding official candidates…'):analysis=svc.analyze(case,settings,provider_for(case,mode,settings))
            st.session_state.update(cap_case=case,cap_analysis=analysis,cap_next='Mapping Results');st.rerun()
        except (ValueError,OSError) as exc:
            invalidate(clear_consent=False)
            st.session_state['cap_failure']=view.source_error(exc) if phase=='source' else 'Analysis could not be completed. Check the evidence; Demo supports the supplied sample only. Other evidence needs separately approved Live analysis. No retry or substitute result was used.'
            diagnostic('analysis_failure',{'stage':phase,'type':type(exc).__name__})
    if st.session_state.get('cap_failure'):st.error(st.session_state['cap_failure'])


def discovery_results():
    pool=st.session_state.get('cap_discovery')
    if not pool:return
    st.subheader('Possible terms — evidence needed')
    st.info('Name-only search does not establish suitability. Add independent laboratory information before making a mapping decision. No AI request was made.')
    scope=st.session_state.get('cap_data',{}).get('scope','result')
    if scope=='both':st.warning('This limited name-only search shows Result terms only. It does not assess the Order mapping.')
    data=st.session_state.get('cap_data',{})
    if data.get('workflow')=='Review an Existing Mapping':st.caption('The current mapping is a review subject. Name similarity cannot confirm or replace it.')
    if not pool.candidates:st.info('No candidates were found by this search. A suitable LOINC term may still exist.')
    for c in pool.candidates[:8]:
        with st.expander(c.loinc_num+' — '+c.long_common_name):
            official(c);scope_information(c,pool.mapping_type)
            st.dataframe([{'Characteristic':view.LABELS[a],'LOINC definition':view.value(a,getattr(c,a),official=True)} for a in svc.AXES],hide_index=True)
    diagnostic('name-only search',{'query':pool.original_query,'normalized':pool.normalized_query,'strategy':pool.strategy,'release':pool.loinc_version,'limit':pool.limit,'limited':pool.limited,'runtime_seconds':pool.runtime_seconds})


def evidence_workspace(case,analysis,report,findings,notes,state):
    material_indices={n['notice_index'] for n in notes if n['approval_blocked'] and not n['final_review_available']}
    with st.expander('Evidence and review notes'):
        rows=design.evidence_rows(analysis,report.profile.mapping_type,findings,notes)
        if rows:st.table(rows)
        # Full original notice content is shown once here, except material issues
        # already exposed in Action required. No untrusted comment is suppressed.
        for n in notes:
            if n['notice_index'] in material_indices:continue
            detail=json.loads(n['evidence_json'])['notice'].get('detail') or view.concern_message(n)
            st.markdown('**'+view.LABELS.get(n['axis'],'Test information')+' — '+('included in final review' if n['approval_blocked'] else 'source check or recorded review satisfied')+'**')
            st.text(detail)
        if material_indices:st.caption('Unresolved material concerns are shown in Action required.')
        if state.result:
            # Axis findings, points and coverage are already shown in the comparison.
            # Keep AI-selected cross-candidate differences; full selections stay in diagnostics.
            messages=rag_view.differences(state)
            for text in dict.fromkeys(messages):st.text(text)
        diagnostic('notice/evidence audit',{'findings':findings,'notes':notes})


def action_required(case,analysis,settings,index,report,findings,notes):
    unresolved=[n for n in notes if n['approval_blocked'] and not n['final_review_available']]
    if not findings and not unresolved and not report.missing_information:return
    st.subheader('Action required')
    raw=next(p for p in analysis.snapshot.response.profiles if p.track==report.profile.mapping_type)
    conflicts=svc.conflict_evidence(case.assay,raw);conflict_axes={c['axis'] for c in conflicts}
    for c in conflicts:
        values=list(dict.fromkeys(view.value(c['axis'],a['value']) for a in c['assertions']))
        st.warning(view.LABELS[c['axis']]+': conflicting source descriptions — '+', '.join(values)+'. Correct the source or interpretation before accepting a code.')
    for text in dict.fromkeys(view.finding_message(f) for f in findings if f['axis'] not in conflict_axes):st.warning(text)
    withheld={f['axis'] for f in findings}
    for n in unresolved:withheld.update(n['blocked_axes'])
    for axis in report.missing_information:
        if axis not in withheld and 'all' not in withheld:st.info(view.missing_message(axis))
    if findings or any(n['integrity_failure'] for n in unresolved):
        for n in unresolved:st.warning(json.loads(n['evidence_json'])['notice'].get('detail') or view.concern_message(n))
        st.caption('Notice review cannot remove independent evidence or integrity failures. Use the optional correction section or supply corrected source information.')
    else:
        raw_meanings=raw.by_axis()
        # Reuse unchanged focused investigation controls. For non-resolvable
        # unknown axes also show the full original comment in the primary flow.
        for n in unresolved:
            m=raw_meanings.get(n['axis'])
            if n['blocked_axes'] or getattr(m,'state',None)!='known' or getattr(m,'provenance',None)!='explicit':st.warning(json.loads(n['evidence_json'])['notice'].get('detail') or view.concern_message(n))
        if unresolved:resolution_workspace(case,analysis,settings,index,report,None,findings,notes)


def other_candidates(report,profile,primary,current,all_supported):
    remaining=[x for x in all_supported if (not primary or x.candidate.loinc_num!=primary.candidate.loinc_num) and (not current or x.candidate.loinc_num!=current.candidate.loinc_num)]
    if current and (not primary or current.candidate.loinc_num!=primary.candidate.loinc_num):
        st.subheader('Current mapping')
        official(current);st.text(view.assessment(current))
        for line in design.differences(current,profile,primary):st.text(line)
        with st.expander('Current mapping comparison'):candidate(current,profile)
    if remaining or any(not x.eligible_for_shortlist for x in report.ranked_active+report.other_status):
        with st.expander('Other candidates'):
            for item in remaining:
                official(item)
                for line in design.differences(item,profile,primary):st.text(line)
                with st.expander('Full comparison — '+item.candidate.loinc_num):candidate(item,profile)
            excluded=[x for x in report.ranked_active+report.other_status if not x.eligible_for_shortlist and (not current or x.candidate.loinc_num!=current.candidate.loinc_num)]
            for item in excluded[:5]:
                official(item)
                for line in design.differences(item,profile,primary):st.text(line)
                with st.expander('Full comparison — '+item.candidate.loinc_num):candidate(item,profile)
            st.caption('This is a bounded search. Other relevant codes may exist; an unresolved relationship is not a confirmed conflict.')


def results(settings):
    st.header('Mapping Results')
    analysis=st.session_state.get('cap_analysis');case=st.session_state.get('cap_case')
    if not analysis or not case:
        if st.session_state.get('cap_discovery'):discovery_results()
        else:st.info('Add test information and choose Analyze & Find LOINC Codes.')
        return
    index=0
    if len(analysis.tracks)>1:index=int(st.radio('Mapping track',['order','result'],format_func=view.scope_label,horizontal=True,key='cap_result_track')=='result')
    try:report,current,findings,raw_notes,queries=svc.validate_current(case,analysis,settings,index)
    except (ValueError,OSError):invalidate();st.error('The evidence changed or could not be verified. Previous decisions and downloads are unavailable. Return to Test Information to continue.');return
    notes=reviewable_notes(case,analysis,index,report,current,findings,raw_notes)
    blocked=not decision_ready(findings,notes);pending=[n for n in notes if n['approval_blocked'] and n['final_review_available']]
    if st.session_state.get('cap_pending'):
        st.warning('An interpretation edit is unapplied. Apply or discard it before using comparisons or recording a decision.')
        correction_workspace(case,analysis,settings,index);return
    state=analysis.reviews[index];st.session_state['cap_active_review']=state
    diagnostic('execution',{'provider':analysis.snapshot.provider,'mode':analysis.snapshot.mode,'candidate_review':asdict(state),'parent':asdict(analysis.parent) if analysis.parent else None})
    diagnostic('extraction',{'profile':analysis.snapshot.response.model_dump(mode='json'),'queries':queries,'receipt':case.binding,'findings':findings,'notes':notes})
    diagnostic('ranking',{'policy':ranking.VERSION,'track':report.profile.mapping_type})
    current_code=case.code_for(report.profile.mapping_type)
    current_item=(current.ranked_active+current.other_status)[0] if current and current.ranked_active+current.other_status else None
    alternatives=ranking.suitable(report,exclude=current_code,limit=200)
    supported=list({x.candidate.loinc_num:x for x in ([current_item] if current_item and current_item.eligible_for_shortlist else [])+alternatives}.values())
    primary=current_item if current_item and current_item.eligible_for_shortlist else alternatives[0] if alternatives else None
    st.session_state['info_primary_code']=primary.candidate.loinc_num if primary else ''
    if primary:
        st.subheader('Current mapping supported' if current_code==primary.candidate.loinc_num else 'Recommended for your review')
        official(primary);st.text(design.summary(primary,blocked=blocked,retaining=current_code==primary.candidate.loinc_num))
        scope_information(primary.candidate,report.profile.mapping_type)
        st.dataframe(view.rows(primary),hide_index=True)
        if report.profile.method_distinguishing=='no':st.caption('The supplied evidence states that Method is not clinically distinguishing for this test; Method identity remains as shown above.')
        st.caption(f'{primary.weighted_score:g}/{primary.score_max:g} experimental points · {primary.compared_axes}/6 characteristics compared. Points are not clinical confidence or approval.')
        # MATCH facts are already explained by the table; retain material UNKNOWN,
        # COMPATIBLE and conflict limitations rather than repeating every match.
        for line in view.limitations(primary,report.profile):st.warning(line)
    else:
        st.subheader('No sufficiently supported recommendation in this search')
        st.info('Review the issues below. This does not establish that no suitable LOINC term exists.')
        if current_code and not current_item:st.warning('The current code was not found in the local release. Check it before judging the mapping.')
    if blocked or report.missing_information:action_required(case,analysis,settings,index,report,findings,notes)
    if pending:st.info(f'Review {len(pending)} source-linked comment'+('s' if len(pending)!=1 else '')+' in Evidence and review notes before your final confirmation.')
    evidence_workspace(case,analysis,report,findings,notes,state)
    other_candidates(report,report.profile,primary,current_item,supported)
    decision_workspace(case,analysis,settings,index,report,current_item,supported,primary,notes,blocked)
    with st.expander('Original test information'):
        st.text(case.assay.description)
        for name in svc.STRUCTURED:
            value=getattr(case.assay,name)
            if value:st.text(view.LABELS.get(name,name)+': '+value)
        if case.link:st.caption('Test Page Link saved for reference only; the page has not been opened or checked.')
    correction_workspace(case,analysis,settings,index)


def draft_workspace(case,analysis,settings,context,links,receipt):
    history=st.session_state['cap_history'];readiness=st.session_state.setdefault('cap_readiness',ReadinessHistory());session=st.session_state.setdefault('cap_drafts',DraftSession())
    st.caption('This draft is not approved for submission. The search may have missed suitable existing terms. Native Microsoft Excel compatibility has not been tested; overall compatibility is partial.')
    st.caption('Draft scope: '+view.scope_label(context.track))
    from src.scoring_models import ScoringReport
    preview=ScoringReport.model_validate_json(context.report_json)
    st.dataframe(view.draft_rows(preview.profile),hide_index=True)
    st.markdown('[Official LOINC axis definitions](https://loinc.org/kb/users-guide/major-parts-of-a-loinc-term) — unexplained values retain their original notation.')
    units=view.draft_units(case.assay,context.track)
    if units:st.caption('Supplied units: '+units)
    else:units=st.text_input('Units for draft (not supplied)',key='cap_draft_units_'+analysis.binding+context.track)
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
        st.caption('Corrections update this comparison locally. New laboratory information belongs in Test Information; another Live analysis needs separate approval.')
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



def decision_workspace(case,analysis,settings,index,report,current_item,supported,primary,notes,blocked):
    pending=[n for n in notes if n['approval_blocked'] and n['final_review_available']]
    st.subheader('Your decision')
    accept_label='Retain current mapping' if primary and primary.candidate.loinc_num==case.code_for(report.profile.mapping_type) else 'Accept recommendation'
    choices=[accept_label] if primary and not blocked else []
    others=[x for x in supported if not primary or x.candidate.loinc_num!=primary.candidate.loinc_num]
    if others and not blocked:choices+=['Choose another supported code']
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
    accepting=action in (accept_label,'Choose another supported code')
    if action==accept_label:selected=primary.candidate.loinc_num
    elif action=='Choose another supported code':
        selected=st.selectbox('Alternative mapping',[x.candidate.loinc_num for x in others],key='cap_code_'+analysis.binding+str(index),on_change=decision_changed)
    rationale=st.text_area('Reason and next information needed',key='cap_rationale_'+analysis.binding+report.profile.mapping_type) if not accepting else ''
    attestation='I reviewed the selected outcome, official definition, evidence and limitations, and take responsibility for this decision.'
    if pending and accepting:attestation+=' I also checked the complete comments against the displayed sources: they restate the demonstrated constraints and raise no additional unresolved concern.'
    attested=st.checkbox(attestation,key=attest_key)
    if st.button('Record my decision',key='cap_decide',disabled=not attested):
        outcome=Outcome.ACCEPT_EXISTING_CANDIDATE if accepting else {'Request additional information':Outcome.REQUEST_CLARIFICATION,'Continue investigation':Outcome.INVESTIGATE_FURTHER,'Consider a new LOINC term':Outcome.CONSIDER_NEW_TERM}[action]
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


def render():
    try:settings=load_settings()
    except (ValueError,OSError):
        st.error('Application setup is unavailable. Ask the project owner to check settings. No analysis was started.');return
    st.session_state['cap_presentation_diagnostics']={}
    st.set_page_config(page_title=APP_TITLE,layout='wide');st.title(APP_TITLE)
    st.caption('Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation')
    st.caption('Educational prototype. '+DISCLAIMER+' Public/synthetic evidence only; no patient or proprietary information.')
    if 'cap_next' in st.session_state:st.session_state['cap_stage']=st.session_state.pop('cap_next')
    stage=st.radio('Workspace',['Test Information','Mapping Results'],horizontal=True,key='cap_stage')
    if stage=='Test Information':inputs(settings)
    else:results(settings)
    with st.expander('Advanced Diagnostics and license'):
        st.caption(design.VERSION+'; unchanged source-resolution-v5 evidence and decision policies. Historical Live permissions are closed; this presentation has no new execution authority.')
        st.json(st.session_state.get('cap_presentation_diagnostics',{}));st.text(ATTRIBUTION)
