"""Bounded Phase6B-3 presentation; preserved Phase6B-2 controls and services are reused."""
import json
import streamlit as st
from src.models import AssayInput
from src.scoring_models import AXES
from src.search import search_candidates
from src.extraction import fingerprint
from src.final_review import service as rv
from src.semantic_extraction_v2_1.contracts import Known
from src.web_sources.directory_policy import load_policy
from . import service as ws
from . import ui as base
from .ui import (STAGES,LABELS,control,input_control,source_edited,invalidate,clear_results,
    new_case,load_demo,go,active_track,confirm_map,actions_map,official,candidate_details,
    search_audit,current_signature,valid_saved,decision_stage)
from .presentation import (category,suitable,meaning_text,evidence_status,
    ELIGIBLE,PENDING,UNRESOLVED,INCOMPATIBLE,UNVERIFIED,NON_ACTIVE)
VERSION='polished-workspace-v1'

def input_stage(settings):
    st.header('Enter test information')
    st.button('Start a new mapping case',key='ws_new_case',on_click=new_case)
    workflow=input_control('radio','Mapping objective','workflow','New Test Mapping',options=['New Test Mapping','Existing Mapping Review'],horizontal=True)
    st.caption('A questioned mapping may be appropriate. Retaining a supported current code is a successful review.')
    if workflow=='Existing Mapping Review':
        input_control('text_input','Current LOINC code (optional if selected from preview)','code',placeholder='Investigation subject, never a reference answer')
        st.caption('If supplied here, this code is the review subject; the published preview mapping remains separately preserved.')
    with st.expander('Try an Example'):
        choice=st.selectbox('Demo case',['normal','missing','contradictory'],key='ws_demo_choice')
        st.button('Load guided demo',key='ws_load_demo',on_click=load_demo,args=(choice,))
        st.caption('Mock playback supports only these exact inputs. Other evidence uses manual review; no live AI is enabled.')
    a,b=st.columns([3,2])
    with a:input_control('text_input','Laboratory test name','name',placeholder='Laboratory test name')
    with b:input_control('selectbox','Mapping Type','scope','result',options=['order','result','both'],format_func=lambda x:x.title())
    st.subheader('Import from Test Directory')
    try:
        policy=load_policy();st.link_button('Open Test Directory',policy.homepage)
    except (ValueError,OSError):policy=None;st.caption('Local directory link is not configured. Manual evidence works without it.')
    url=input_control('text_input','Selected test-detail URL','url',placeholder='Paste the selected HTTPS detail URL')
    if url:
        try:
            if policy is None:raise ValueError()
            policy.detail_url(url);st.caption('URL is within local detail scope. No request has been sent.')
        except ValueError:st.info('URL is outside configured detail scope or configuration is unavailable.')
    st.button('Import selected page — unavailable pending website approval',key='ws_import_locked',disabled=True)
    st.caption('Website policy and real-page feasibility are not verified. No grant, DNS or HTTP request is used here.')
    with st.expander('Synthetic HTML demonstration — no website request'):
        fixture=st.selectbox('Offline synthetic HTML',['normal','existing','missing','contradictory','components','adversarial','ambiguous'],key='ws_fixture_choice')
        if st.button('Preview synthetic HTML',key='ws_preview'):
            source_edited();st.session_state['ws_page']=ws.synthetic_page(fixture)
            st.session_state['ws_demo']=None
            st.session_state['ws_controls']={k:v for k,v in st.session_state['ws_controls'].items() if not k.startswith('selection:')}
            st.rerun()
    page=st.session_state.get('ws_page');selected=[];component=None;published_index=None;page_scope=False
    if page:
        st.subheader('Synthetic source preview — not a fetched webpage')
        components=sorted({b.component for b in page.blocks if b.component})
        if components:
            def component_changed(_):
                source_edited()
                for key in ('selection:blocks','selection:mapping','selection:page_scope'):
                    st.session_state.setdefault('ws_controls',{}).pop(key,None)
                    st.session_state.pop('ui:'+key,None)
            component=control('selectbox','Target resultable component','selection:component',None,component_changed,options=[None]+components,format_func=lambda x:x or 'Choose one component')
        available=[b for b in page.blocks if b.selectable and (not b.component or b.component==component)]
        by_id={b.id:b for b in available}
        selected=control('multiselect','Independent evidence sections to use','selection:blocks',[],lambda _:source_edited(),options=list(by_id),format_func=lambda i:by_id[i].heading+' — '+by_id[i].text[:95])
        for key in selected:
            if key in by_id:st.text(by_id[key].text)
        if components:page_scope=control('checkbox','I checked that selected page-wide information applies to this component.','selection:page_scope',False,lambda _:source_edited())
        if page.mappings:
            with st.expander('Published mapping subjects — excluded from independent extraction'):
                for i,m in enumerate(page.mappings):st.text(f'{i+1}. {m.component or "Association unclear"}: published identifier {m.code} — {m.label or "No label"}; unverified mapping')
                if workflow=='Existing Mapping Review':
                    choices=[None]+[i for i,m in enumerate(page.mappings) if m.component==component]
                    published_index=control('selectbox','Published mapping to investigate','selection:mapping',None,lambda _:source_edited(),options=choices,format_func=lambda i:'Choose mapping subject' if i is None else page.mappings[i].code+' — '+(page.mappings[i].component or 'page scope'))
        with st.expander('Unsupported or quarantined source sections'):
            for b in page.blocks:
                if not b.selectable:st.text(b.reason+' — '+b.text)
            for limitation in page.limitations:st.caption(limitation)
        if st.button('Remove synthetic preview',key='ws_remove_page'):
            st.session_state['ws_page']=None;invalidate();st.rerun()
    st.subheader('Manual Entry')
    input_control('text_area','Laboratory Test Directory Information','directory',height=110,placeholder='Paste independent characteristics; keep current codes in the separate mapping field.')
    with st.expander('Optional supporting information'):
        input_control('text_area','Reagent Package Insert (Optional)','insert',height=95)
        input_control('text_area','Additional Technical Evidence (Optional)','extra',height=95)
    with st.expander('Optional Structured Details'):
        for key in ws.STRUCTURED:input_control('text_input',key.replace('_',' ').title(),key)
    if st.session_state.get('ws_prior'):
        with st.expander('Updating evidence for this case'):
            st.caption('If test characteristics changed, explain the authoritative update and cite a literal quotation from the revised input. This reuses the existing reconciliation guard; contradictions cannot be acknowledged away. For a different test, start a new mapping case.')
            input_control('selectbox','Authoritative revised evidence field','revision_field','description',options=['description','supporting_notes',*ws.STRUCTURED])
            input_control('text_input','Authoritative revised quotation','revision_quote')
            input_control('text_area','What changed and why is it authoritative?','revision_why',height=85)
    evidence_available=bool(selected or any(str(st.session_state.get('ws_data',{}).get(k,'')).strip() for k in ('directory','insert','extra',*ws.STRUCTURED)))
    if evidence_available:
        independent=input_control('checkbox','I reviewed selected evidence for existing LOINC codes and mapping labels; it is independent laboratory evidence.','independent',False)
        scope=input_control('checkbox','I checked the selected component and Order / Result scope.','scope_checked',False)
        rationale=input_control('text_input','Evidence Review Notes','source_rationale',placeholder='Explain why these sources apply to this case')
        if st.button('Confirm Test Information',key='ws_prepare',type='primary'):
            try:
                bundle=ws.prepare(st.session_state['ws_data'],page=page,selected=selected,component=component,
                    independent=independent,scope=scope,page_scope=page_scope,rationale=rationale,published_index=published_index,demo_id=st.session_state.get('ws_demo'))
                prior=st.session_state.get('ws_prior')
                updated=ws.manual(bundle,prior) if prior and prior.current.assay!=bundle.assay else None
                st.session_state.setdefault('ws_receipts',{})[bundle.binding]=bundle
                st.session_state['ws_bundle']=bundle
                st.session_state['ws_review']=updated;clear_results();st.session_state['ws_confirm']={};st.session_state['ws_actions']={}
                st.session_state['ws_epoch']=st.session_state.get('ws_epoch',0)+1
                go(1)
            except (ValueError,OSError):st.error('Sources not prepared. Check name, usable independent evidence, component/scope and rationale. Updated case evidence also needs an authoritative quotation/reason and resolved contradictions; otherwise start a distinct new case. Exclude mapping-bearing sections.')
    else:st.caption('Add source information or select synthetic evidence to review and confirm. A package insert is optional.')
    with st.expander('Search LOINC by Test Name'):
        query=st.text_input('Manual search keywords',value=st.session_state['ws_data'].get('name',''),key='ws_manual_query')
        if st.button('Search terminology without analysis',key='ws_manual_search'):
            try:st.session_state['ws_manual_pool']=search_candidates(settings,query,'result')
            except (ValueError,OSError):st.info('Local search unavailable; check diagnostics.')
        pool=st.session_state.get('ws_manual_pool')
        if pool:
            st.caption('Lexical records only; no semantic equivalence, recommendation or approval.')
            search_audit(pool,shown=min(10,len(pool.candidates)))
            for c in pool.candidates[:10]:official(c)

def review_stage(bundle):
    st.header('Review test characteristics')
    st.caption('Mock demo or human-entered evidence only. Known does not mean confirmed; unknown values may remain unknown.')
    c1,c2=st.columns(2)
    if c1.button('Analyze Test Information',key='ws_analyze',disabled=not bundle.demo_id):
        if st.session_state.get('ws_review'):st.session_state['ws_prior']=st.session_state['ws_review']
        st.session_state['ws_review']=None;st.session_state['ws_confirm']={};st.session_state['ws_actions']={};clear_results()
        try:st.session_state['ws_epoch']=st.session_state.get('ws_epoch',0)+1;st.session_state['ws_review']=ws.analyze(bundle);st.session_state['ws_confirm']={};st.session_state['ws_actions']={};clear_results()
        except (ValueError,OSError):st.error('Mock extraction failed or this input is unsupported. No hidden substitution; use manual review.')
    if c2.button('Start / reset manual review',key='ws_manual'):
        st.session_state['ws_epoch']=st.session_state.get('ws_epoch',0)+1
        previous=st.session_state.get('ws_review') or st.session_state.get('ws_prior')
        try:st.session_state['ws_review']=ws.manual(bundle,previous);st.session_state['ws_confirm']={};st.session_state['ws_actions']={};clear_results()
        except ValueError:st.error('Review not reset. Update and reconcile authoritative evidence in Input; same-source recovery cannot clear considerations.')
    if not bundle.demo_id:st.info('Arbitrary-input AI analysis is unavailable offline. Use manual review; no package insert or six-axis guesses are required to prepare sources.')
    review=st.session_state.get('ws_review')
    if not review:st.info('Next: analyze the guided demo, or start manual review for your evidence.');return
    if review.source_history:st.info('Authoritative evidence was updated. Original assertions/response are retained; the new profile starts unknown and needs fresh checks.')
    namespace=review.binding+str(st.session_state.get('ws_epoch',0))
    track=active_track(bundle)
    profile,findings,blocked,global_failure=rv.evidence(review,track)
    readings=profile.by_axis();original=next(p for p in review.original.response.profiles if p.track==track).by_axis()
    confirmations=confirm_map(track)
    headers=st.columns([1.5,2,2.5,1.5])
    for column,text in zip(headers,['Characteristic','Current meaning','Evidence / review state','Your check']):column.markdown('**'+text+'**')
    for axis,m in readings.items():
        cols=st.columns([1.5,2,2.5,1.5])
        cols[0].write(LABELS[axis])
        cols[1].text(meaning_text(m,axis))
        if meaning_text(original[axis],axis)!=meaning_text(m,axis):cols[1].caption('Originally: '+str(meaning_text(original[axis],axis)))
        cols[2].text(evidence_status(m,checked=axis in confirmations,blocked=axis in blocked))
        if isinstance(m,Known):
            def checked(value,a=axis):
                if value:confirmations[a]=rv.token(review,track,a)
                else:confirmations.pop(a,None)
                clear_results()
            with cols[3]:control('checkbox','Checked '+LABELS[axis],namespace+track+axis+':checked',axis in confirmations,checked,disabled=axis in blocked)
        else:cols[3].caption('Unknown — no confirmation' if m.state=='unknown' else 'Clarification required')
        with st.expander('Full evidence — '+LABELS[axis]):
            if isinstance(m,Known):st.text(m.evidence.source_field+': “'+m.evidence.text+'”')
            elif hasattr(m,'assertions'):
                for assertion in m.assertions:st.text(assertion.value+' — '+assertion.evidence.source_field+': '+assertion.evidence.text)
            else:st.caption('No supported value. Unknown is not a conflict; Method identity and applicability remain separate.')
            if meaning_text(original[axis],axis)!=meaning_text(m,axis):
                prior=original[axis]
                st.text('Original meaning: '+str(meaning_text(prior,axis)))
                if isinstance(prior,Known):st.text('Original quotation: '+prior.evidence.text)
    with st.expander('Read original evidence / correct a characteristic'):
        axis=control('selectbox','Characteristic to inspect','edit_axis','component',options=list(LABELS),format_func=lambda a:LABELS[a])
        m=readings[axis]
        if isinstance(m,Known):st.text(m.evidence.source_field+': “'+m.evidence.text+'”')
        elif hasattr(m,'assertions'):
            for a in m.assertions:st.text(a.value+' — '+a.evidence.source_field+': '+a.evidence.text)
        else:st.caption('No confirmed value. Missing method identity does not establish method applicability.')
        for f in findings:
            if f.axis==axis:st.info(f.rule)
        prefix=namespace+track+axis
        def draft(_):
            st.session_state['ws_pending']=True;confirmations.pop(axis,None);clear_results()
        state=control('selectbox','Reviewed evidence state',prefix+'state','inferred' if m.provenance=='inferred' else 'known' if isinstance(m,Known) else 'unknown',draft,options=['unknown','known','inferred'])
        value=control('text_input','Reviewed value',prefix+'value',m.value or '',draft)
        field=control('selectbox','Evidence field',prefix+'field',m.evidence.source_field if isinstance(m,Known) else 'description',draft,options=list(AssayInput.model_fields))
        quote=control('text_area','Literal source quotation',prefix+'quote',m.evidence.text if isinstance(m,Known) else '',draft,height=85)
        why=control('text_input','Correction / inference rationale',prefix+'why','',draft)
        if st.button('Apply characteristic correction',key='ws_apply'):
            try:
                if state!='unknown':ws.literal_sources(bundle,field,quote)
                st.session_state['ws_review']=rv.edit(review,track,axis,state=state,value=value,source_field=field,quote=quote,rationale=why)
                st.session_state['ws_confirm']={};st.session_state['ws_actions']={};st.session_state['ws_pending']=False;clear_results();st.rerun()
            except ValueError:st.error('Correction needs supported literal evidence. Unsupported values remain blocked.')
        if st.button('Discard unapplied correction',key='ws_discard'):
            for k in list(st.session_state['ws_controls']):
                if k.startswith(prefix):st.session_state['ws_controls'].pop(k,None);st.session_state.pop('ui:'+k,None)
            st.session_state['ws_pending']=False;st.rerun()
    conflicts=rv.conflict_evidence(review.current.assay,profile)
    if conflicts:
        st.warning('Source assertions conflict. Reconcile the original sources in Input; confirmation cannot override them.')
        for conflict in conflicts:
            for a in conflict['assertions']:st.text(LABELS[conflict['axis']]+': '+a['value']+' — '+a['source_field']+': '+a['quote'])
    st.subheader('Mapping considerations')
    actions=actions_map(track)
    for index,notice in enumerate(profile.notices):
        title={'method_identity_unspecified':'Method identity is not supplied','preserve_specimen_scope':'Preserve serum-or-plasma scope','do_not_infer_method':'Do not invent a method'}.get(notice.code,'Source concern needs investigation')
        with st.expander(title+(' — reviewed' if index in actions else ' — review needed')):
            st.text(notice.detail or notice.code)
            proof=rv.caution_proof(review,track,index)
            st.caption('This can block approval. Read the full explanation and decide whether verified evidence resolves it.')
            if not proof:
                st.info('No safe source-backed disposition is available. Clarify or provide new authoritative source evidence in Input.');continue
            choices=[]
            for item in proof:
                if item.get('observed_absence'):
                    choices.append(('method','','Observed method identity is blank; applicability is a separate question.'))
                elif item.get('text'):choices.append((item['source_field'],item['text'],item['source_field']+': “'+item['text']+'”'))
            for _,_,label in choices:st.text(label)
            prefix=namespace+track+'concern'+str(index)
            def changed(_,i=index):actions.pop(i,None);clear_results()
            choice=control('selectbox','Use existing verified evidence',prefix+'citation',None,changed,options=[None]+list(range(len(choices))),format_func=lambda x,items=choices:'Choose a citation / observed absence' if x is None else items[x][2])
            disposition=control('selectbox','Your finding',prefix+'finding',None,changed,options=[None,'Source evidence supports the interpretation','More information is needed','Concern remains unresolved'],format_func=lambda x:x or 'Not assessed')
            rationale=control('text_area','Full-explanation review and rationale',prefix+'why','',changed,height=85)
            attested=control('checkbox','I reviewed the full explanation and source; no other unresolved material concern remains.',prefix+'attest',False,changed)
            if st.button('Record consideration review',key='ws_concern_'+str(index)):
                try:
                    if choice is None:raise ValueError()
                    field,text,_=choices[choice]
                    actions[index]=rv.investigate(review,track,index,rationale=rationale,source_field=field,quote=text,
                        human_investigation_confirmed=attested,other_material_concern=disposition!='Source evidence supports the interpretation')
                    clear_results();st.rerun()
                except ValueError:st.info('Consideration stays unresolved. No fact, conflict or approval was overridden.')
    _,audit=rv.comparison(review,track,confirmations,actions)
    if audit['unresolved_concerns']:st.info(f'{len(audit["unresolved_concerns"])} consideration(s) still block approval. Supported facts can be compared now.')
    if st.session_state.get('ws_pending'):st.warning('Apply or discard the pending correction before comparing. Previous decisions and downloads are withdrawn.')
    with st.expander('Source documents and technical audit'):
        for raw in review.source_history:
            old=json.loads(raw)
            st.caption('Prior source revision — retained, not current evidence')
            for field,value in old.items():
                if value:st.text(field.replace('_',' ').title()+': '+str(value))
        if review.source_history:
            for old_profile in review.original.response.profiles:
                for notice in old_profile.notices:st.text('Prior untrusted explanation: '+(notice.detail or notice.code))
        for doc in bundle.receipt.source_documents:
            st.caption(doc.source_type+' | '+doc.title)
            for b in doc.blocks:
                if b.selectable:st.text(b.text)
        st.json({'receipt_binding':bundle.binding,'policy':rv.VERSION,'audit':audit,'original_response':review.original.response.model_dump(mode='json')})
    if st.button('Continue to Compare',key='ws_to_compare',disabled=bool(st.session_state.get('ws_pending'))):go(2)

def compare_stage(bundle,review,settings):
    st.header('Compare LOINC candidates')
    if not review:st.info('First review the test characteristics. Test-name search remains in Input.');return
    if st.session_state.get('ws_pending'):st.warning('Apply or discard the pending characteristic correction in Review.');return
    track=active_track(bundle)
    query=control('text_input','Search Keywords',review.binding+track+'query',bundle.assay.component_hint or bundle.assay.local_name,lambda _:clear_results())
    mode=control('selectbox','Lookup type',review.binding+track+'mode','text',lambda _:clear_results(),options=['text','code'],format_func=lambda x:'Text candidates' if x=='text' else 'Exact code investigation')
    if st.button('Find LOINC Candidates',key='ws_find',type='primary'):
        try:
            saved=ws.compare(bundle,review,settings,track,confirm_map(track),actions_map(track),query,mode)
            st.session_state.setdefault('ws_results',{})[track]=(current_signature(bundle,review,track,query,mode,settings),saved,query,mode)
        except (ValueError,OSError):st.error('Comparison unavailable. Check source/component evidence and local database; no decision was made.')
    saved=valid_saved(bundle,review,track,settings)
    if not saved:st.info('Next: run the candidate comparison with your reviewed evidence.');return
    result=saved['result'];report=result['report'];audit=result['audit']
    verified=any(getattr(report.profile,a).value is not None for a in AXES)
    blocked=audit['approval_blocked']
    st.caption('Experimental weighted points, not clinical confidence. Coverage counts compared axes, including conflicts. Unknown compatibility is not a confirmed conflict.')
    existing=saved['existing'];current_code=existing.published.code if existing else None
    supported=suitable(report.ranked_active,current_code=current_code)
    if bundle.workflow=='Existing Mapping Review':
        columns=st.columns([2,1.5,2])
        with columns[0]:
            st.subheader('Current mapping')
            if existing and existing.official:
                official(existing.official)
                item=(existing.comparison.ranked_active+existing.comparison.other_status)[0]
                if verified:st.write(f'{item.weighted_score:g}/{item.score_max:g} points · coverage {item.compared_axes}/6')
                label=category(item,verified=verified,approval_blocked=blocked)
                st.write(label)
                if label in (ELIGIBLE,PENDING):
                    st.caption('Agreement supported by reviewed evidence. Retaining this mapping can be a successful human-review outcome.')
                    st.info('Next: review the remaining considerations before a retention decision.' if blocked else 'Next: make a deliberate retention decision in Decision.')
                elif label==INCOMPATIBLE:st.warning('Next: investigate confirmed axis conflicts. Consideration acknowledgement cannot clear them; no automatic replacement.')
                elif label==NON_ACTIVE:st.info('Next: investigate status and official MapTo relationships. No automatic replacement.')
                else:st.info('Next: establish the unresolved axis relationships. Reviewing considerations alone cannot establish compatibility.')
            elif existing:st.info('The supplied code is not resolved in the configured local release. Investigate the identifier.')
            else:st.info('Supply a current code in Input, or choose its component-specific published mapping.')
        with columns[1]:
            st.subheader('Reviewed characteristics')
            st.table([{'Axis':LABELS[a],'Value':getattr(report.profile,a).value or 'Unknown'} for a in AXES])
            st.caption('Method applicability: '+{'no':'Not clinically distinguishing','yes':'Clinically distinguishing','unknown':'Applicability unknown'}[report.profile.method_distinguishing])
        with columns[2]:
            st.subheader('Alternative candidates')
            if not supported:
                st.write('No other fully supported alternative is displayed in this retrieved pool. Unresolved compatibility records are separated below; reviewing considerations alone is insufficient. This does not establish global LOINC absence.')
            for item in supported:
                st.write(item.candidate.loinc_num+' — '+item.candidate.long_common_name)
                st.caption(category(item,verified=verified,approval_blocked=blocked))
                st.caption(f'{item.weighted_score:g} points · {item.compared_axes}/6 compared')
                candidate_details(item)
        if existing and existing.official:
            with st.expander('Current mapping — axis agreements, conflicts and unresolved evidence'):
                item=(existing.comparison.ranked_active+existing.comparison.other_status)[0]
                st.dataframe([{'Axis':LABELS[c.axis],'Reviewed value':c.local.value or 'Unknown','Official value':c.candidate_value or '(blank Method)',
                    'Comparison':c.state.title(),'Explanation':c.explanation} for c in item.comparisons],hide_index=True)
                for conflict in item.hard_conflicts:st.warning(conflict.rule_id+': '+conflict.reason)
    else:
        st.subheader('Eligible human-review candidates' if not blocked else 'Strongly supported discovery — consideration review needed')
        if not verified:st.info('No verified comparison facts yet. Review source evidence before interpreting lexical records.')
        elif not supported:st.info('No fully supported candidate in this retrieved pool. Clarify unresolved axis relationships or investigate conflicts; do not force a shortlist.')
        for item in supported:
            st.write(f'{item.candidate.loinc_num} — {item.candidate.long_common_name} · {item.weighted_score:g} points · {item.compared_axes}/6')
            st.caption(category(item,verified=verified,approval_blocked=blocked));candidate_details(item)
    # Display buckets, not a new clinical rule. No pool, score, flag or ordering is rewritten.
    all_items=report.ranked_active+report.other_status
    for label in (UNRESOLVED,INCOMPATIBLE,UNVERIFIED,NON_ACTIVE):
        items=[item for item in all_items if item.candidate.loinc_num!=current_code and category(item,verified=verified,approval_blocked=blocked)==label]
        if not items:continue
        with st.expander(f'{label} ({len(items)})'):
            if label==UNRESOLVED:st.info('Essential compatibility is not established. These are investigation records, not suitable alternatives; consideration acknowledgement is insufficient.')
            if label==INCOMPATIBLE:st.info('Confirmed hard conflicts exclude these records regardless of points.')
            for item in items:candidate_details(item)
    with st.expander('Official direct MapTo investigation'):
        from src.mapto import direct_review
        try:
            links=direct_review(settings,report)
            for link in links.relationships:
                st.text('Official MapTo: '+link.source.loinc_num+' → '+link.target.loinc_num+' — '+link.target.long_common_name)
                st.text('Official comment: '+(link.official_fields.get('COMMENT') or '(blank)'));official(link.target)
        except (ValueError,OSError):st.caption('MapTo unavailable; draft readiness remains blocked.')
    with st.expander('Full lexical results and retrieval details'):
        search_audit(result['pool'])
        for c in result['pool'].candidates:official(c)
    if st.button('Continue to Decision',key='ws_to_decision'):go(3)


def case_context(bundle,review,settings):
    if bundle is None:
        st.caption('Case information is unconfirmed or has changed. Confirm the current information in Input; previous decisions are unavailable.')
        return
    assay=bundle.assay
    source_names={'manual_directory':'Manual directory','package_insert_excerpt':'Package insert','additional_technical_evidence':'Additional evidence','static_html':'Synthetic HTML preview','structured_details':'Structured details'}
    sources=', '.join(dict.fromkeys(source_names.get(d.source_type,d.source_type) for d in bundle.receipt.source_documents))
    code=bundle.current_document.mappings[bundle.current_index].code if bundle.current_document else None
    track=st.session_state.get('ws_controls',{}).get('track','order') if assay.mapping_type=='both' else assay.mapping_type
    mode='Mock demo' if review and review.current.mode=='mock' else 'Manual review' if review else 'Not analyzed'
    status='Review test characteristics'
    if st.session_state.get('ws_pending'):status='Unapplied correction — decisions and downloads unavailable'
    elif review:
        try:
            _,audit=rv.comparison(review,track,confirm_map(track),actions_map(track))
            saved=valid_saved(bundle,review,track,settings)
            if audit['approval_blocked']:status='Approval blocked — review considerations / integrity findings'
            elif saved:
                kind=st.session_state.get('ws_subjects',{}).get(track,'alternatives')
                report=saved['existing'].comparison if kind=='current' and saved['existing'] else saved['result']['report']
                status='Human decision available' if report.shortlist else 'Compatibility / clarification investigation needed'
                try:
                    _,_,_,context=base.decision_context(bundle,review,saved,kind,settings)
                    if base.history().current(context):status='Current human decision recorded'
                except (ValueError,OSError):pass
            else:status='Ready to compare reviewed characteristics'
        except ValueError:status='Review changed — refresh before comparison'
    with st.container(border=True):
        st.text('Current case: '+assay.local_name)
        st.caption(bundle.workflow+' · '+assay.mapping_type.title()+(' · Component: '+bundle.receipt.component if bundle.receipt.component else '')+(' · Current LOINC: '+code if code else ''))
        st.caption('Sources: '+sources+' · Provider: '+mode+' · Status: '+status)


def render(settings,database_ready):
    if 'ws_next' in st.session_state:st.session_state['ws_stage']=st.session_state.pop('ws_next')
    stage=st.radio('Mapping workspace',STAGES,horizontal=True,key='ws_stage',label_visibility='collapsed')
    st.caption(f'LOINC {settings.loinc_version} · Mock demo / manual review · network and Live AI disabled')
    bundle=st.session_state.get('ws_bundle');review=st.session_state.get('ws_review')
    context_area=st.empty() if stage!=STAGES[0] else None
    if stage==STAGES[0]:input_stage(settings)
    elif not bundle:
        st.info('Prepare reviewed sources in Input first. No later stage can bypass this step.')
        if st.button('Go to Input',key='ws_go_input'):go(0)
    elif stage==STAGES[1]:review_stage(bundle)
    elif stage==STAGES[2]:compare_stage(bundle,review,settings)
    else:decision_stage(bundle,review,settings)
    if context_area is not None:
        with context_area.container():case_context(st.session_state.get('ws_bundle'),st.session_state.get('ws_review'),settings)
    if not database_ready:st.info('Local terminology database unavailable; prepare/review evidence now and resolve setup before candidate lookup.')
