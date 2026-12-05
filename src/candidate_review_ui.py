"""Explicit offline review action; no automatic generation on Streamlit reruns."""
import json
import streamlit as st
from src.config import load_settings
from src.llm.openai_candidate_review import OpenAICandidateReviewProvider, review_payload
from src.llm.openai_settings import review_settings
from src.candidate_review import (build_review_context,run_review,validate_review,CandidateReviewResponse,
                                  PROMPT_PATH,ReviewError)
from src.extraction import fingerprint
from src.llm.mock_candidate_review import MockCandidateReviewProvider


def review_provider():return MockCandidateReviewProvider()


def render_legacy_grounded_review(report, *, profile_origin='manual_assertion',revision_token=''):
    track=report.profile.mapping_type
    st.subheader('Grounded AI Candidate Review')
    mode=st.selectbox('Candidate review provider',['Mock Mode','OpenAI Live Mode'],key='grounded_mode_'+track)
    live=mode=='OpenAI Live Mode'
    st.caption('Simulated structured review, not live AI output.' if not live else 'OpenAI mode selected; no request until an explicit authorized action. Wording is rendered from validated model-selected claims.')
    try:
        snapshot=build_review_context(report,profile_origin=profile_origin,revision_token=revision_token)
        context=snapshot.context
        blocked=False;config_identity=None
        if live and context.eligible:
            settings=load_settings()
            consent=st.checkbox('I confirm this context contains only permitted synthetic/public data and consent to sending the reviewed profile, evidence and candidate context to OpenAI.',key='grounded_consent_'+track+'_'+context.context_id)
            provider=OpenAICandidateReviewProvider(settings.openai,settings.project_root,consent=consent)
            limits=review_settings(settings.openai)
            _,estimate,_=review_payload(context,settings.openai)
            st.caption(f'Offline conservative input bound: {estimate:,} tokens; configured limit {limits.max_input_tokens:,}. No exact tokenizer or billing guarantee.')
            blocked=not(settings.openai.enabled and settings.openai.live_approved and consent) or estimate>limits.max_input_tokens
            if blocked:st.info('Live review blocked: approval/consent gates or conservative input limit not satisfied. No request will be sent. Existing request and spending ceilings also apply.')
            config_identity=[settings.openai.model_dump(mode='json'),consent]
        else:provider=review_provider()
        key=fingerprint([context.context_id,PROMPT_PATH.read_text(),getattr(provider,'identity',type(provider).__name__),mode,config_identity])
    except (ValueError,OSError):
        st.session_state.pop('grounded_state_'+track,None)
        st.info('Review context unavailable or exceeds its bounds. Deterministic comparisons remain available.')
        return
    state=st.session_state.setdefault('grounded_state_'+track,{'key':None,'attempts':{},'display':None})
    if state['key']!=key:
        state['key']=key;state['display']=None
    label=('Send candidate review to OpenAI' if live else 'Generate Mock grounded review') if context.eligible else 'Explain empty shortlist (deterministic)'
    if st.button(label,key='grounded_review_'+track,disabled=blocked):
        if key not in state['attempts']:
            if len(state['attempts'])>=8:state['attempts'].pop(next(iter(state['attempts'])))
            try:state['attempts'][key]=run_review(snapshot,provider,allow_live=live)
            except (ReviewError,OSError):state['attempts'][key]=None
        state['display']=key
    if state['display']!=key:return
    result=state['attempts'].get(key)
    if result is None:
        st.info('Review failed validation/provider execution. No automatic retry or Mock fallback; deterministic facts remain available.')
        return
    response=CandidateReviewResponse.model_validate_json(result.response_json)
    validate_review(context,response)
    st.caption(result.provider_name+'; '+result.mode+'; '+result.prompt_version+'; advisory, human review required.')
    if result.mode=='live' and result.metadata_json:
        metadata=json.loads(result.metadata_json)
        st.caption(f"OpenAI returned model: {metadata['returned_model']}; API-reported usage: {metadata['usage']}; latency {metadata['latency_seconds']:.3f}s. No automatic assignment.")
    for question in response.questions:st.info(context.unresolved[question.evidence_refs[0]])
    outcomes={'ELIGIBLE_FOR_HUMAN_REVIEW':'Eligible candidates available for human review; no assignment.',
              'INFORMATION_REQUIRED':'Additional information or expert clarification required.',
              'NO_ELIGIBLE_IN_POOL':'No eligible candidate in this retrieved pool. This does not establish global terminology absence or submission eligibility.'}
    st.text(outcomes[response.outcome])
    items={item.candidate.loinc_num:item for item in context.eligible+context.excluded}
    for discussion in response.candidate_reviews:
        item=items[discussion.candidate_code];c=item.candidate
        st.text(f'{c.loinc_num} — {c.long_common_name} | {c.status}, release {c.loinc_version}, ORDER_OBS {c.order_obs}')
        st.caption(f'Deterministic facts: {item.weighted_score:g}/{item.score_max:g} points; coverage {item.compared_axes}/6. Validated claim explanation below.')
        supported=[claim.axis for claim in discussion.claims if claim.kind in {'AXIS_MATCH','AXIS_COMPATIBLE'}]
        unknown=[comp.axis for comp in item.comparisons if comp.state=='UNKNOWN']
        st.text('Selected supported axes: '+(', '.join(supported) or 'none selected')+'. Deterministic UNKNOWN axes: '+(', '.join(unknown) or 'none')+'.')
        if any(claim.kind=='METHOD_OPTIONAL' for claim in discussion.claims):
            st.text('Absent Method remains UNKNOWN and unscored; supported non-distinguishing applicability permits human review.')
        with st.expander('Review evidence — '+c.loinc_num):
            for claim in discussion.claims:
                st.text(f'{claim.kind} {claim.axis or ""} — '+', '.join(claim.evidence_refs))
                if claim.axis:
                    comp=next(comp for comp in item.comparisons if comp.axis==claim.axis)
                    st.text(f'Local {comp.local.value!r} ({comp.local.provenance}); official {comp.candidate_value!r}; {comp.explanation}')
            st.text('Official axes: '+' / '.join(str(getattr(c,a)) for a in ['component','property','time_aspect','system','scale','method']))
            if c.external_copyright_notice:st.text(c.external_copyright_notice)
    for pair in response.comparisons:
        st.text(f'{pair.left_code} — {items[pair.left_code].candidate.long_common_name} and {pair.right_code} — {items[pair.right_code].candidate.long_common_name} differ on official {pair.axis}; no superiority is inferred. Sources: '+', '.join(pair.evidence_refs))
    if response.excluded_discussions:
        with st.expander('Supplied excluded context — never promoted'):
            for discussion in response.excluded_discussions:
                item=items[discussion.candidate_code];c=item.candidate
                st.text(f'{c.loinc_num} — {c.long_common_name}; {c.status}, release {c.loinc_version}; ORDER_OBS {c.order_obs}')
                st.text('Official axes: '+' / '.join(str(getattr(c,a)) for a in ['component','property','time_aspect','system','scale','method']))
                for reason in item.review_reasons:st.text(reason)
                if c.external_copyright_notice:st.text(c.external_copyright_notice)
    st.caption(f'Bounded review: {len(context.eligible)} eligible, {len(context.excluded)} excluded supplied; {context.omitted_from_context_count} pool records omitted. No global absence claim.')
    return result


def render_grounded_review(report, *, profile_origin='manual_assertion',revision_token=''):
    version=st.selectbox('Review contract',['Claim catalog v2','Evidence references v1 (historical)'],key='grounded_contract_'+report.profile.mapping_type)
    marker='active_grounded_contract_'+report.profile.mapping_type
    if st.session_state.get(marker)!=version:
        st.session_state[marker]=version
        for prefix in ['grounded_state_','catalog_state_']:
            state=st.session_state.get(prefix+report.profile.mapping_type)
            if state is not None:state['display']=None
    if version=='Claim catalog v2':
        from src.catalog_review_ui import render_catalog_review
        return render_catalog_review(report,profile_origin=profile_origin,revision_token=revision_token)
    return render_legacy_grounded_review(report,profile_origin=profile_origin,revision_token=revision_token)
