"""Small explicit V2.1 UI using the same services as evaluation. Mock default."""
import json
from dataclasses import replace
import streamlit as st
from src.models import AssayInput
from src.extraction import fingerprint
from src.search_ui import _render_result
from src.scoring_ui import render_scoring_report
from .contracts import Known,AXES
from .providers import MockProvider,OpenAIProviderV21,development_cases
from .service import extract,decode,VERSION
from .review import Snapshot,confirmation,comparison,decision_context
from .workflow import compare
from .notices import dispose


def clear():
    for key in list(st.session_state):
        if key in ('v21_snapshot','v21_original') or key.startswith('v21_results'):st.session_state.pop(key,None)
    st.session_state['v21_generation']=st.session_state.get('v21_generation',0)+1


def render(settings,*,database_ready):
    version=st.selectbox('Extraction version',['V2.1','V1 — historical'],key='semantic_version')
    if st.session_state.get('semantic_active_version')!=version:
        clear();st.session_state.pop('extraction_snapshot',None)
        st.session_state['semantic_active_version']=version
    if version.startswith('V1'):
        from src.extraction_ui import render_extraction
        render_extraction(settings,database_ready=database_ready);return
    st.caption('Active extraction: '+VERSION+'; shared application/evaluation adapter v2.1')
    mode=st.selectbox('V2.1 provider mode',['Mock Mode','OpenAI Live Mode'],key='v21_mode')
    if st.session_state.get('v21_previous_mode')!=mode:
        clear();st.session_state['v21_previous_mode']=mode
    live=mode=='OpenAI Live Mode';config=settings.openai
    if live:
        st.warning('Live execution requires separate owner authorization and both configuration gates. No allowance is added by selecting this mode. Manual recovery remains available.')
        st.caption(f'General application policy: input {config.max_input_tokens}, output {config.max_output_tokens}, estimated cap ${config.budget_usd:g}, ceiling {config.max_requests}; separate from quality-first evaluation settings.')
    else:st.warning('MOCK: exact synthetic fixture playback, not measured AI performance. Edited inputs are not silently substituted.')
    fixtures=development_cases();ids=[c['id'] for c in fixtures]
    selected=st.selectbox('V2.1 synthetic example',ids,key='v21_case')
    if st.button('Load V2.1 synthetic example',key='v21_load'):
        clear();case=next(c for c in fixtures if c['id']==selected)
        for name,value in case['assay'].model_dump(mode='json').items():
            st.session_state['v21_input_'+name]=json.dumps(value) if name=='typical_answers' else value or ''
    fields={}
    for name in AssayInput.model_fields:
        key='v21_input_'+name
        if name=='mapping_type':fields[name]=st.selectbox('V2.1 mapping type',['result','order','both'],key=key)
        elif name=='typical_answers':
            st.session_state.setdefault(key,'[]')
            raw=st.text_area('V2.1 typical answers (JSON list)',key=key)
            try:fields[name]=json.loads(raw)
            except ValueError:st.error('Typical answers must be a JSON list.');clear();return
        else:fields[name]=st.text_input('V2.1 '+name.replace('_',' '),key=key) if name not in ('description','supporting_notes') else st.text_area('V2.1 '+name.replace('_',' '),key=key)
    for name in fields:
        if name not in ('local_name','description','mapping_type','typical_answers') and fields[name]=='':fields[name]=None
    try:assay=AssayInput.model_validate(fields)
    except ValueError:
        st.info('Load a synthetic example or enter a name/description. Manual search fallback remains available.');clear();return
    source=fingerprint([assay.model_dump(mode='json'),mode,version])
    if st.session_state.get('v21_source')!=source:
        clear();st.session_state['v21_source']=source
    consent=False
    consent_key='v21_consent_'+source[:12]
    if live:
        if st.session_state.pop('v21_consent_consumed',False):st.session_state[consent_key]=False
        consent=st.checkbox('I authorize one synthetic/public input transfer to OpenAI after separate owner approval; no patient or proprietary data.',key=consent_key)
        st.caption('store=False does not guarantee zero retention. Failed calls are not retried or replaced with Mock output.')
    if st.button('Analyze V2.1 semantics',key='v21_analyze',disabled=live and not (config.enabled and config.live_approved and consent)):
        clear()
        try:
            if live:st.session_state['v21_consent_consumed']=True
            provider=OpenAIProviderV21(config,settings.project_root,consent=consent) if live else MockProvider(selected)
            snapshot=extract(provider,assay)
            st.session_state['v21_snapshot']=snapshot;st.session_state['v21_original']=snapshot
        except (ValueError,OSError):
            st.error('Extraction unavailable or unsupported Mock input; no fallback output. Use Manual search fallback or reload an exact example.')
    snapshot=st.session_state.get('v21_snapshot')
    if snapshot is None:return
    st.caption(f'Actual provider: {snapshot.provider}; mode={snapshot.mode}; component=semantic-extraction-v2.1')
    with st.expander('Preserved original extraction'):
        st.json(st.session_state['v21_original'].response.model_dump(mode='json'))
    # Typed edits use a complete strict envelope; invalid edits suppress all downstream UI.
    editkey='v21_edit_'+fingerprint(snapshot.__dict__)[:12]
    edited=st.text_area('Editable V2.1 structured profile (JSON; evidence must remain anchored)',value=snapshot.response_json,key=editkey,height=180)
    if edited!=snapshot.response_json:
        st.warning('Profile edits invalidate confirmations and downstream results. Apply a valid complete profile before continuing.')
        st.session_state.pop('v21_results',None)
        if st.button('Apply V2.1 profile edits',key='v21_apply'):
            try:
                parsed=decode(json.loads(edited),assay)
                st.session_state['v21_snapshot']=replace(snapshot,response_json=parsed.model_dump_json())
                st.session_state['v21_generation']=st.session_state.get('v21_generation',0)+1
                st.rerun()
            except ValueError:st.error('Complete profile invalid; no partial recovery or comparison.')
        return
    for profile in snapshot.response.profiles:
        track=profile.track;prefix=f'v21_{st.session_state.get("v21_generation",0)}_{fingerprint(snapshot.__dict__)[:12]}_{track}'
        st.subheader(track.title()+' — V2.1 semantic summary')
        st.dataframe([{'axis':a,'state':m.state,'value':m.value,'provenance':m.provenance} for a,m in profile.by_axis().items()],hide_index=True)
        findings,dispositions=dispose(snapshot.source_assay,profile)
        st.write('Source evidence and uncertainty')
        for axis,m in profile.by_axis().items():
            with st.expander(axis+' evidence'):
                st.json(m.model_dump(mode='json'))
        for n,d in zip(profile.notices,dispositions):
            st.write(f'Notice {n.code}: {n.detail or n.code.replace("_"," ")} | affected {n.axis} | {d.rule} | {d.severity}')
        with st.expander('Deterministic findings and disposition proofs'):
            st.json({'findings':[vars(f) for f in findings],'proofs':[vars(d) for d in dispositions]})
        tokens={}
        for axis,m in profile.by_axis().items():
            if isinstance(m,Known) and st.checkbox('I checked '+track+' '+axis+' and its original evidence',key=prefix+'_confirm_'+axis):
                tokens[axis]=confirmation(snapshot,profile,axis)
        current,audit=comparison(snapshot,assay,track,tokens,origin='human_review')
        for item in audit['clarifications']:st.info(item)
        if audit['independent_conflicts']:
            st.warning('Independent source conflict detected; this is separate from model extraction.')
            st.json(audit['independent_conflicts'])
        # Same raw-source default query as evaluation; deliberate edits are labeled.
        query=st.text_input('V2.1 '+track+' search query (edits are a different search workflow)',value=assay.component_hint or assay.local_name,key=prefix+'_query')
        signature=fingerprint([prefix,snapshot.__dict__,assay.model_dump(mode='json'),tokens,query,settings.loinc_version,settings.db_path.stat().st_mtime_ns if database_ready else None])
        resultkey='v21_results_'+track
        if st.button('Find V2.1 '+track+' candidates',key=prefix+'_search',disabled=not database_ready):
            try:st.session_state[resultkey]=(signature,compare(snapshot,settings,track,confirmations=tokens,query=query))
            except (ValueError,OSError):st.error('Comparison unavailable; no mapping assigned.');st.session_state.pop(resultkey,None)
        saved=st.session_state.get(resultkey)
        if not saved:continue
        if saved[0]!=signature:
            st.session_state.pop(resultkey,None);st.info('Evidence/query changed: comparison and approvals withdrawn. Search again.');continue
        out=saved[1];report=out['scoring']
        _render_result(out['retrieval'])
        verified=any(getattr(current,a).value is not None for a in AXES if a!='method_applicability')
        st.subheader('Eligible candidates for explicit human review' if report.shortlist else 'Discovery only — clarification required')
        if not verified:st.warning('Unverified lexical search results only; no semantic confidence or supported recommendation.')
        else:st.caption('Comparison uses only current verified/confirmed facts. Partial support does not mean eligibility.')
        st.dataframe([{'code':z.candidate.loinc_num,'classification':'confirmed hard conflict' if z.hard_conflicts else 'non-ACTIVE — investigate MapTo' if z.candidate.status!='ACTIVE' else 'eligible for human review' if z.eligible_for_shortlist else 'discovery only / withheld for clarification','points':z.weighted_score if verified else None,'coverage':z.compared_axes} for z in report.ranked_active+report.other_status],hide_index=True)
        context=decision_context(snapshot,assay,track,tokens,report)
        render_scoring_report(report,clarification_required=bool(audit['clarifications']),profile_origin='extraction_review',revision_token=signature,evidence_binding=fingerprint([snapshot.input_json,snapshot.original_input_json,snapshot.original_response_json,audit]),draft_assay=assay,profile_provenance=context.profile_provenance)
