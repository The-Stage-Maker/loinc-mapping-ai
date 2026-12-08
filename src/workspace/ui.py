"""One rendered stage at a time. Session controls retain deliberate human actions."""
from dataclasses import asdict
import json
import streamlit as st

from src.config import ATTRIBUTION, DISCLAIMER
from src.extraction import fingerprint
from src.final_review import service as rv
from src.models import AssayInput
from src.semantic_extraction_v2_1.contracts import Known
from src.semantic_extraction_v2_1.providers import development_cases
from src.web_sources.directory_policy import load_policy
from src.web_sources.contracts import SourceError
from src.search import search_candidates
from src.scoring_models import AXES
from src.human_decision_ui import history,render_history
from src.mapto_ui import readiness_history
from src.submission_ui import draft_session
from . import service as ws

STAGES=['1 · Input','2 · Review','3 · Compare','4 · Decision']
LABELS={'component':'Component','property':'Property','time_aspect':'Time','system':'System','scale':'Scale','method':'Method','method_applicability':'Method applicability'}


def clear_results():st.session_state['ws_results']={}


def invalidate():
    if st.session_state.get('ws_review'):st.session_state['ws_prior']=st.session_state['ws_review']
    st.session_state['ws_bundle']=None;st.session_state['ws_review']=None
    st.session_state['ws_confirm']={};st.session_state['ws_actions']={};st.session_state['ws_subjects']={};st.session_state['ws_pending']=False
    clear_results()


def control(kind,label,key,default=None,change=None,**kwargs):
    """Permanent values survive Streamlit cleanup of widgets on hidden stages."""
    controls=st.session_state.setdefault('ws_controls',{})
    widget='ui:'+key
    if widget not in st.session_state:st.session_state[widget]=controls.get(key,default)
    def update():
        controls[key]=st.session_state[widget]
        if change:change(st.session_state[widget])
    return getattr(st,kind)(label,key=widget,on_change=update,**kwargs)


def source_edited():
    invalidate()
    for field in ('independent','scope_checked'):
        st.session_state.setdefault('ws_data',{})[field]=False
        st.session_state.setdefault('ws_controls',{})['input:'+field]=False
        st.session_state.pop('ui:input:'+field,None)


def input_control(kind,label,key,default='',**kwargs):
    data=st.session_state.setdefault('ws_data',{})
    def changed(v):
        data[key]=v
        if key in ('independent','scope_checked','source_rationale'):invalidate()
        else:source_edited()
    value=control(kind,label,'input:'+key,data.get(key,default),changed,**kwargs)
    data[key]=value
    return value


def go(index):
    st.session_state['ws_next']=STAGES[index];st.rerun()


def load_demo(name):
    case=next(c for c in development_cases() if c['id']==name);a=case['assay']
    data=st.session_state.setdefault('ws_data',{})
    data.update(name=a.local_name,scope=a.mapping_type,directory=a.description,insert='',extra=a.supporting_notes or '')
    data.update({k:getattr(a,k) or '' for k in ws.STRUCTURED})
    st.session_state['ws_demo']=name;st.session_state['ws_page']=None
    for key in list(st.session_state.setdefault('ws_controls',{})):
        if key.startswith(('input:','selection:')):st.session_state['ws_controls'].pop(key,None)
    for key in list(st.session_state):
        if key.startswith(('ui:input:','ui:selection:')):st.session_state.pop(key,None)
    source_edited();st.session_state.pop('ws_prior',None)


def new_case():
    source_edited();st.session_state.pop('ws_prior',None)
    st.session_state['ws_page']=None;st.session_state['ws_demo']=None;st.session_state['ws_data']={}
    st.session_state['ws_controls']={}
    for k in list(st.session_state):
        if k.startswith('ui:'):st.session_state.pop(k,None)


def input_stage(settings):
    st.header('Enter test information')
    st.button('Start a new mapping case',key='ws_new_case',on_click=new_case)
    workflow=input_control('radio','Mapping objective','workflow','New Test Mapping',options=['New Test Mapping','Existing Mapping Review'],horizontal=True)
    st.caption('A questioned mapping may be appropriate. Retaining a supported current code is a successful review.')
    with st.expander('Try a guided synthetic demo'):
        choice=st.selectbox('Demo case',['normal','missing','contradictory'],key='ws_demo_choice')
        st.button('Load guided demo',key='ws_load_demo',on_click=load_demo,args=(choice,))
        st.caption('Mock playback supports only these exact inputs. Other evidence uses manual review; no live AI is enabled.')
    a,b=st.columns([3,2])
    with a:input_control('text_input','Test Name','name',placeholder='Independent laboratory test name')
    with b:input_control('selectbox','Mapping Type','scope','result',options=['order','result','both'],format_func=lambda x:x.title())
    with st.expander('Online directory or synthetic preview'):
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
            component=control('selectbox','Target resultable component','selection:component',None,lambda _:source_edited(),options=[None]+components,format_func=lambda x:x or 'Choose one component')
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
    input_control('text_area','Laboratory Test Directory Information','directory',height=110,placeholder='Paste independent characteristics; keep current codes in the separate mapping field.')
    with st.expander('Optional supporting information'):
        input_control('text_area','Reagent Package Insert (Optional)','insert',height=95)
        input_control('text_area','Additional Technical Evidence (Optional)','extra',height=95)
    with st.expander('Optional Structured Details'):
        for key in ws.STRUCTURED:input_control('text_input',key.replace('_',' ').title(),key)
    if workflow=='Existing Mapping Review':
        input_control('text_input','Current LOINC code (optional if selected from preview)','code',placeholder='Investigation subject, never a reference answer')
        st.caption('If supplied here, this code is the review subject; the published preview mapping remains separately preserved.')
    if st.session_state.get('ws_prior'):
        with st.expander('Updating evidence for this case'):
            st.caption('If test characteristics changed, explain the authoritative update and cite a literal quotation from the revised input. This reuses the existing reconciliation guard; contradictions cannot be acknowledged away. For a different test, start a new mapping case.')
            input_control('selectbox','Authoritative revised evidence field','revision_field','description',options=['description','supporting_notes',*ws.STRUCTURED])
            input_control('text_input','Authoritative revised quotation','revision_quote')
            input_control('text_area','What changed and why is it authoritative?','revision_why',height=85)
    independent=input_control('checkbox','I reviewed selected evidence for mapping codes and answer-like labels; it is independent laboratory evidence.','independent',False)
    scope=input_control('checkbox','I checked the selected component and Order / Result scope.','scope_checked',False)
    rationale=input_control('text_input','Source selection and scope rationale','source_rationale',placeholder='Explain why these sources apply to this case')
    if st.button('Use reviewed sources',key='ws_prepare',type='primary'):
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
    with st.expander('Name-only manual search'):
        query=st.text_input('Manual search keywords',value=st.session_state['ws_data'].get('name',''),key='ws_manual_query')
        if st.button('Search terminology without analysis',key='ws_manual_search'):
            try:st.session_state['ws_manual_pool']=search_candidates(settings,query,'result')
            except (ValueError,OSError):st.info('Local search unavailable; check diagnostics.')
        pool=st.session_state.get('ws_manual_pool')
        if pool:
            st.caption('Lexical records only; no semantic equivalence, recommendation or approval.')
            search_audit(pool,shown=min(10,len(pool.candidates)))
            for c in pool.candidates[:10]:official(c)


def active_track(bundle):
    tracks=['order','result'] if bundle.assay.mapping_type=='both' else [bundle.assay.mapping_type]
    if len(tracks)==1:return tracks[0]
    return control('radio','Review track','track','order',options=tracks,horizontal=True)


def confirm_map(track):return st.session_state.setdefault('ws_confirm',{}).setdefault(track,{})
def actions_map(track):return st.session_state.setdefault('ws_actions',{}).setdefault(track,{})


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
    st.dataframe([{'Characteristic':LABELS[a],'Extracted Value (Demo)' if review.original.mode=='mock' else 'Initial value':original[a].value or 'Unknown / conflict',
        'Current value':m.value or ('Conflicting assertions' if m.state=='conflicted' else 'Unknown'),
        'Source evidence':m.evidence.text if isinstance(m,Known) else 'Opposing assertions' if m.state=='conflicted' else 'No supported value',
        'Evidence status':'Needs clarification' if a in blocked else ('Checked inference' if m.provenance=='inferred' else 'Checked explicit evidence') if a in confirmations else 'Inferred — unconfirmed' if m.provenance=='inferred' else 'Unreviewed' if isinstance(m,Known) else 'Unknown'} for a,m in readings.items()],hide_index=True)
    cols=st.columns(3)
    for i,(axis,m) in enumerate(readings.items()):
        if not isinstance(m,Known):continue
        def checked(value,a=axis):
            if value:confirmations[a]=rv.token(review,track,a)
            else:confirmations.pop(a,None)
            clear_results()
        with cols[i%3]:control('checkbox','Checked '+LABELS[axis],namespace+track+axis+':checked',axis in confirmations,checked,disabled=axis in blocked)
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


def search_audit(pool,shown=None):
    st.caption(f'Strategy: {pool.strategy} · submitted: {pool.original_query} · normalized: {pool.normalized_query} · retrieved: {len(pool.candidates)} · shown: {len(pool.candidates) if shown is None else shown} · limit: {pool.limit} · pool capped: {pool.limited} · {pool.runtime_seconds:.3f}s · release {pool.loinc_version}')


def official(candidate):
    st.text(candidate.loinc_num+' — '+candidate.long_common_name)
    st.caption(f'Status {candidate.status} · LOINC {candidate.loinc_version} · ORDER_OBS {candidate.order_obs or "blank"}')
    st.text(' / '.join(str(getattr(candidate,a) or '(blank Method)' if a=='method' else getattr(candidate,a)) for a in AXES))
    if candidate.external_copyright_notice:st.text('External copyright: '+candidate.external_copyright_notice)


def candidate_details(item, *, label=None):
    c=item.candidate
    with st.expander(label or c.loinc_num+' — '+c.long_common_name):
        official(c)
        st.dataframe([{'Axis':LABELS[x.axis],'Reviewed laboratory meaning':x.local.value or 'Unknown',
                       'Official meaning':x.candidate_value or '(blank)','Comparison':x.state.title(),
                       'Why':x.explanation} for x in item.comparisons],hide_index=True)
        if item.hard_conflicts:st.warning('Confirmed hard conflict: '+'; '.join(c.rule_id for c in item.hard_conflicts))
        if item.review_reasons:st.caption('; '.join(item.review_reasons))


def current_signature(bundle,review,track,query,mode,settings):
    return fingerprint([bundle.binding,review.binding,confirm_map(track),
        {str(k):v.model_dump() for k,v in actions_map(track).items()},query,mode,
        settings.loinc_version,settings.db_path.stat().st_mtime_ns,settings.scoring_config_path.read_text()])


def valid_saved(bundle,review,track,settings):
    entry=st.session_state.setdefault('ws_results',{}).get(track)
    if not entry or st.session_state.get('ws_pending'):return None
    signature,saved,query,mode=entry
    try:
        if signature != current_signature(bundle,review,track,query,mode,settings):
            st.session_state['ws_results'].pop(track,None);return None
    except (ValueError,OSError):return None
    return saved


def compare_stage(bundle,review,settings):
    st.header('Compare LOINC candidates')
    if not review:st.info('First review the test characteristics. Name-only search remains in Input.');return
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
    confirmed=any(getattr(report.profile,a).value is not None for a in AXES)
    if not confirmed:st.info('No verified comparison facts yet. These are lexical results only; confirm supported characteristics in Review.')
    elif audit['approval_blocked']:st.info('Supported discovery candidates are visible. Resolve mapping considerations before acceptance or draft preparation.')
    elif report.shortlist:st.success(f'{len(report.shortlist)} candidate(s) eligible for human review. No code has been assigned.')
    else:st.info('No candidate is eligible with this evidence. Clarify unknown or conflicting characteristics; this does not establish terminology absence.')
    st.caption('Experimental weighted points / 100; coverage counts compared axes, including conflicts. Neither is clinical confidence.')
    if bundle.workflow=='Existing Mapping Review':
        columns=st.columns(3)
        with columns[0]:
            st.subheader('Current mapping')
            existing=saved['existing']
            if existing and existing.official:
                official(existing.official)
                labels={'AGREEMENT_FOR_HUMAN_REVIEW':'Agreement supported — retention can be successful after human review.',
                    'CONFIRMED_SEMANTIC_CONFLICT':'Confirmed semantic conflict — do not retain or replace automatically.',
                    'NON_ACTIVE':'Non-ACTIVE — investigate official MapTo relationships.',
                    'INSUFFICIENT_EVIDENCE_OR_UNRESOLVED_COMPATIBILITY':'Insufficient evidence / unresolved compatibility.',
                    'NOT_IN_LOCAL_RELEASE':'Identifier is not resolved in the configured local release.'}
                for finding in existing.findings:st.write(labels[finding])
                if audit['approval_blocked']:st.caption('Any apparent agreement remains pending consideration review.')
            else:st.info('Supply a current code in Input, or choose its component-specific published mapping.')
        with columns[1]:
            st.subheader('Reviewed characteristics')
            st.table([{'Axis':LABELS[a],'Value':getattr(report.profile,a).value or 'Unknown'} for a in AXES])
            st.caption('Method applicability: '+report.profile.method_distinguishing)
        with columns[2]:
            st.subheader('Alternative candidates')
            useful=[x for x in report.ranked_active if not x.hard_conflicts][:3] if confirmed else []
            if not useful:st.write('No supported alternatives to display. Clarify evidence or inspect lexical details.')
            for x in useful:st.text(f'{x.candidate.loinc_num} — {x.candidate.long_common_name}\n{x.weighted_score:g} points · {x.compared_axes}/6 compared')
        if saved['existing']:
            for x in saved['existing'].comparison.ranked_active+saved['existing'].comparison.other_status:
                candidate_details(x,label='Current code: agreements, conflicts and unknown evidence')
    st.subheader('Supported semantic candidates' if confirmed else 'Review evidence before semantic ranking')
    useful=[x for x in report.ranked_active if not x.hard_conflicts][:5] if confirmed else []
    for x in useful:
        category='Pending consideration review' if audit['approval_blocked'] else 'Eligible for human review' if x.eligible_for_shortlist else 'Clarification needed'
        st.write(f'**{x.candidate.loinc_num} — {x.candidate.long_common_name}** · {x.weighted_score:g} points · coverage {x.compared_axes}/6 · {category}')
        candidate_details(x)
    if not useful:st.write('Review supported facts or refine the search. No forced shortlist is created.')
    with st.expander('Other candidates, confirmed conflicts and non-ACTIVE investigation'):
        shown={x.candidate.loinc_num for x in useful}
        for x in report.ranked_active+report.other_status:
            if x.candidate.loinc_num not in shown:candidate_details(x)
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


def decision_context(bundle,review,saved,kind,settings):
    from src.human_decision import context_for
    from src.mapto import direct_review
    report,audit=ws.downstream(bundle,review,saved,kind)
    links=direct_review(settings,report)
    origin='workspace_'+('existing' if bundle.workflow=='Existing Mapping Review' else 'new')
    context=context_for(report,origin=origin,evidence_binding=fingerprint([bundle.binding,audit,kind]),
        related_evidence_fingerprint=links.evidence_fingerprint,related_evidence_json=links.model_dump_json(),
        profile_provenance=rv.provenance(saved['result']))
    return report,audit,links,context


def observe_contexts(bundle,review,settings):
    """Navigation is not an evidence edit. Re-observe only recomputed valid contexts."""
    if not bundle or not review:return
    for track in ('order','result'):
        saved=valid_saved(bundle,review,track,settings)
        if not saved:continue
        for kind in (st.session_state.get('ws_subjects',{}).get(track,'alternatives'),):
            if kind=='current' and saved['existing'] is None:continue
            try:
                _,audit,links,context=decision_context(bundle,review,saved,kind,settings)
                history().observe(context)
                from src.human_decision import context_for
                target=context_for(links.target_report,origin=context.scope+'_mapto',evidence_binding=fingerprint([bundle.binding,audit]),related_evidence_fingerprint=links.evidence_fingerprint,related_evidence_json=links.model_dump_json())
                if links.target_report.shortlist and target.scope in history().contexts:history().observe(target)
            except (ValueError,OSError):pass


def decision_stage(bundle,review,settings):
    from src.human_decision import DecisionInput,Outcome
    from src.candidate_review_ui import render_grounded_review
    from src.mapto_ui import render_mapto,render_readiness
    st.header('Make a mapping decision')
    if not review:st.info('Review and compare the evidence first.');return
    track=active_track(bundle);saved=valid_saved(bundle,review,track,settings)
    if not saved:st.info('Compare the current reviewed evidence first. Stale or unapplied edits withdraw decisions and downloads.');return
    try:
        rv.for_downstream(saved['result'])
    except ValueError:
        st.warning('Approval blocked by unresolved considerations or integrity findings. Return to Review; discovery results remain available in Compare.')
        if st.button('Return to Review',key='ws_back_review'):go(1)
        return
    kind=control('radio','Decision subject',review.binding+track+'decision_kind',st.session_state.get('ws_subjects',{}).get(track,'alternatives'),lambda value:st.session_state.setdefault('ws_subjects',{}).update({track:value}),options=['alternatives','current'] if saved['existing'] else ['alternatives'],format_func=lambda x:'Current mapping — retain if supported' if x=='current' else 'Candidate discovery',horizontal=True)
    try:report,audit,links,context=decision_context(bundle,review,saved,kind,settings)
    except (ValueError,OSError):st.warning('Current decision context or official MapTo evidence unavailable. No approval/export is offered.');return
    history().observe(context)
    if report.missing_information:st.info('Clarification needed: '+'; '.join(report.missing_information))
    options=[None,'Retain current mapping' if kind=='current' else 'Accept a reviewed candidate','Request clarification','Investigate further']+([] if kind=='current' else ['Consider a new term provisionally'])
    key=context.context_fingerprint
    outcome=control('selectbox','Your decision',key+'outcome',None,options=options,format_func=lambda x:x or 'Choose a decision')
    accepting=outcome in ('Retain current mapping','Accept a reviewed candidate')
    codes=[x.candidate.loinc_num for x in report.shortlist]
    chosen=None;confirmed=False;needs=''
    if accepting:
        chosen=control('selectbox','Candidate to accept',key+'candidate',None,options=[None]+codes,format_func=lambda x:x or 'Choose an eligible code')
        confirmed=control('checkbox','I accept this code for this track after reviewing the evidence.',key+'accept',False)
        if not codes:st.warning('No eligible ACTIVE candidate. Clarify evidence or investigate; acceptance is unavailable.')
    if outcome=='Request clarification':needs=control('text_area','Questions requiring clarification',key+'questions','',height=85)
    rationale=control('text_area','Decision rationale',key+'rationale','',height=90)
    if st.button('Record mapping decision',key='ws_record_decision',disabled=outcome is None or (accepting and not codes)):
        try:
            enums={'Retain current mapping':Outcome.ACCEPT_EXISTING_CANDIDATE,'Accept a reviewed candidate':Outcome.ACCEPT_EXISTING_CANDIDATE,'Request clarification':Outcome.REQUEST_CLARIFICATION,'Investigate further':Outcome.INVESTIGATE_FURTHER,'Consider a new term provisionally':Outcome.CONSIDER_NEW_TERM}
            record=history().record(context,DecisionInput(outcome=enums[outcome],candidate_code=chosen,rationale=rationale,
                human_confirmed=confirmed,clarification_needs=[s.strip() for s in needs.splitlines() if s.strip()]))
            st.success(('Current mapping retained for this educational review.' if kind=='current' and accepting else 'Human decision recorded for this educational review.')+' No automatic production assignment or submission.')
        except ValueError:st.error('Not recorded: use a meaningful rationale, an eligible code plus deliberate acceptance, or a clarification question. No safeguards were overridden.')
    current=history().current(context)
    if current:st.caption('Recorded outcome: '+current.request.outcome.value+' · current · session only')
    with st.expander('Optional grounded candidate explanation — Mock'):
        # Existing contract and provider gates, including stale-context checks.
        advisory=render_grounded_review(report,profile_origin='manual_assertion' if review.manual or review.edits else 'extraction_review',revision_token=fingerprint([key,bundle.binding]))
        st.caption('Advisory only. Mapping decisions above use verified deterministic evidence; explanations never assign a code.')
    with st.expander('Official MapTo investigation and protected new-term draft'):
        render_mapto(links,origin=context.scope,evidence_binding=fingerprint([bundle.binding,audit]))
        if kind=='alternatives':render_readiness(context,history(),links,assay=bundle.assay)
        else:st.caption('Use the candidate-discovery decision context for new-term investigation and protected draft readiness; reviewing one current code is not a broad search.')
    render_history(history(),scope=context.scope)


def render(settings,database_ready):
    if 'ws_next' in st.session_state:st.session_state['ws_stage']=st.session_state.pop('ws_next')
    stage=st.radio('Mapping workspace',STAGES,horizontal=True,key='ws_stage',label_visibility='collapsed')
    st.caption(f'LOINC {settings.loinc_version} · Mock demo / manual review · network and Live AI disabled')
    bundle=st.session_state.get('ws_bundle');review=st.session_state.get('ws_review')
    if stage==STAGES[0]:input_stage(settings)
    elif not bundle:
        st.info('Prepare reviewed sources in Input first. No later stage can bypass this step.')
        if st.button('Go to Input',key='ws_go_input'):go(0)
    elif stage==STAGES[1]:review_stage(bundle)
    elif stage==STAGES[2]:compare_stage(bundle,review,settings)
    else:decision_stage(bundle,review,settings)
    if not database_ready:st.info('Local terminology database unavailable; prepare/review evidence now and resolve setup before candidate lookup.')
