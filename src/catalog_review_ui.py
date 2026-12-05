"""Compact v2 UI: explicitly selected claims, immutable facts and no automatic calls."""
import json
import streamlit as st
from src.candidate_review import build_review_context,ReviewError
from src.claim_catalog import build_catalog,run_catalog_review,PROMPT_PATH,CatalogSelection,expand_selection,selection_schema
from src.config import load_settings
from src.extraction import fingerprint
from src.llm.catalog_review_provider import MockCatalogReviewProvider,OpenAICatalogReviewProvider,catalog_payload
from src.llm.openai_settings import review_settings


def catalog_provider():return MockCatalogReviewProvider()


def render_catalog_review(report,*,profile_origin='manual_assertion',revision_token=''):
    track=report.profile.mapping_type
    st.subheader('Grounded AI Candidate Review — Claim Catalog v2')
    mode=st.selectbox('Candidate review provider',['Mock Mode','OpenAI Live Mode'],key='catalog_mode_'+track)
    live=mode=='OpenAI Live Mode'
    st.caption('Model selects/prioritizes supported catalog options; wording is controlled. Mock is simulated selection, not measured AI performance.')
    try:
        snapshot=build_catalog(build_review_context(report,profile_origin=profile_origin,revision_token=revision_token))
        blocked=False;configuration=None
        if live and snapshot.legacy.eligible:
            settings=load_settings();limits=review_settings(settings.openai)
            consent=st.checkbox('I confirm synthetic/public data only and consent to sending this profile, official candidates and evidence catalog to OpenAI.',key='catalog_consent_'+track+'_'+snapshot.wire['context_id'])
            provider=OpenAICatalogReviewProvider(settings.openai,settings.project_root,consent=consent)
            _,bound,_,_=catalog_payload(snapshot,settings.openai)
            st.caption(f'Offline conservative input bound {bound:,}; limit {limits.max_input_tokens:,}. Not an exact token count.')
            blocked=not(limits.enabled and limits.live_approved and consent) or bound>limits.max_input_tokens
            if blocked:st.info('Live selection blocked by gates, consent or input limit. Shared request/spending limits also apply.')
            configuration=[settings.openai.model_dump(mode='json'),consent]
        else:provider=catalog_provider()
        key=fingerprint([snapshot.wire_json,selection_schema(snapshot)[1],PROMPT_PATH.read_text(),mode,getattr(provider,'identity',type(provider).__name__),configuration])
    except (ValueError,OSError):
        st.session_state.pop('catalog_state_'+track,None)
        st.info('Catalog unavailable or oversized; deterministic comparisons remain available.');return
    state=st.session_state.setdefault('catalog_state_'+track,{'key':None,'attempts':{},'display':None})
    if state['key']!=key:state['key']=key;state['display']=None
    label=('Send catalog review to OpenAI' if live else 'Generate Mock catalog selection') if snapshot.legacy.eligible else 'Explain empty shortlist (deterministic catalog)'
    if st.button(label,key='catalog_review_'+track,disabled=blocked):
        if key not in state['attempts']:
            if len(state['attempts'])>=8:state['attempts'].pop(next(iter(state['attempts'])))
            try:state['attempts'][key]=run_catalog_review(snapshot,provider,allow_live=live)
            except (ReviewError,OSError):state['attempts'][key]=None
        state['display']=key
    if state['display']!=key:return
    result=state['attempts'][key]
    if result is None:
        st.info('Catalog selection rejected or provider failed. No retry, repair or Mock fallback.');return
    try:
        selection=CatalogSelection.model_validate_json(result.selection_json)
        expand_selection(snapshot,selection)
    except ValueError:
        st.info('Cached selection failed grounding validation; nothing rendered.');return
    wire=snapshot.wire;options=snapshot.options
    st.caption(result.provider_name+'; '+result.mode+'; candidate_review_v2; human review required, no assignment.')
    if result.mode=='live':
        metadata=json.loads(result.metadata_json)
        st.caption(f"Returned model {metadata['returned_model']}; API usage {metadata['usage']}; latency {metadata['latency_seconds']:.3f}s.")
    for key_id in selection.clarification_ids:st.info(wire['unresolved'][key_id])
    st.text({'ELIGIBLE_FOR_HUMAN_REVIEW':'Eligible candidates available for human review.',
        'INFORMATION_REQUIRED':'Additional information required; no submission inference.',
        'NO_ELIGIBLE_IN_POOL':'No eligible candidate in this pool; no global terminology-absence conclusion.'}[selection.outcome])
    # Candidate presentation keeps the deterministic shortlist order; selection order
    # prioritizes findings only, never changes numerical rank or eligibility.
    selected={x.candidate_code:x.claim_ids for x in selection.candidate_reviews}
    for item in snapshot.legacy.eligible:
        c=item.candidate
        st.text(f'{c.loinc_num} — {c.long_common_name}; {c.status}; release {c.loinc_version}; ORDER_OBS {c.order_obs}')
        st.caption(f'Deterministic {item.weighted_score:g}/{item.score_max:g} points; coverage {item.compared_axes}/6.')
        unknown=[x.axis for x in item.comparisons if x.state=='UNKNOWN']
        st.text('Deterministic UNKNOWN axes: '+(', '.join(unknown) or 'none')+'.')
        for key_id in selected[c.loinc_num]:
            option=options[key_id];axis=option['axis'];kind=option['kind']
            if axis:
                comp=next(x for x in item.comparisons if x.axis==axis)
                st.text(f'Selected finding {key_id}: {axis} {comp.state}. {comp.explanation}')
            elif kind=='METHOD_OPTIONAL':st.text(f'Selected finding {key_id}: absent Method remains UNKNOWN/unscored; supported applicability permits review.')
            else:st.text(f'Selected finding {key_id}: fixed {kind.lower()} fact; no model-edited value.')
        with st.expander('Catalog evidence — '+c.loinc_num):
            st.json({'official':wire['candidates'][c.loinc_num]['official'],'local_evidence':wire['profile'],
                'selected_options':{k:wire['catalog'][k] for k in selected[c.loinc_num]}})
    for key_id in selection.comparison_ids:
        option=options[key_id]
        st.text(f'Selected difference {key_id}: '+', '.join(option['codes'])+' — official '+option['axis']+' differs; no superiority or rank change.')
    if selection.excluded_discussions:
        with st.expander('Selected excluded context — never promoted'):
            for item in selection.excluded_discussions:
                c=wire['candidates'][item.candidate_code]
                st.text(item.candidate_code+' — '+c['official']['long_common_name']+'; '+c['official']['status']+'; release '+wire['loinc_version'])
                st.json({'official':c['official'],'fixed_exclusion_reasons':c['reasons'],'selected_options':{k:wire['catalog'][k] for k in item.claim_ids}})
    st.caption(f'Bounded catalog: {len(snapshot.legacy.eligible)} eligible/{len(snapshot.legacy.excluded)} excluded; {snapshot.legacy.omitted_from_context_count} pool records omitted.')
    return result
