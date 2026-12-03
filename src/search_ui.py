"""Initial terminology-search UI; no automatic mapping recommendation."""
import streamlit as st

from src.config import Settings
from src.scoring_ui import render_scoring
from src.search import SearchError, SearchResult, search_candidates


def _reset_search() -> None:
    st.session_state.pop('retrieval_results', None)
    for track in ('order', 'result'):
        st.session_state[f'{track}_query'] = ''
        st.session_state.pop(f'scoring_report_{track}', None)


def _render_result(result: SearchResult) -> None:
    st.subheader(f'{result.mapping_type.title()} context — retrieved candidates')
    st.text(f'Submitted query: {result.original_query}\nNormalized query: {result.normalized_query}')
    st.write(f'Strategy: {result.strategy} | Retrieved: {len(result.candidates)} '
             f'({len(result.active)} ACTIVE, {len(result.inactive)} other status) | '
             f'Runtime: {result.runtime_seconds:.4f} seconds | Release: {result.loinc_version}')
    if result.expansions:
        st.text('Lexical expansions: ' + '; '.join(result.expansions))
    for warning in result.warnings:
        st.info(warning)
    if result.limited:
        st.info('The candidate pool reached a configured limit. Use a more specific query; '
                'the displayed count is not the total number of matching terms.')
    if not result.candidates:
        st.info('No candidates were found by the current search. '
                'This does not establish that no suitable LOINC term exists.')
        return
    for label, candidates in [('ACTIVE terms', result.active),
                              ('Inactive and other-status terms — review separately', result.inactive)]:
        st.markdown(f'**{label}**')
        if not candidates:
            st.caption('None in this retrieved pool.')
            continue
        st.dataframe([{
            'LOINC_NUM': c.loinc_num,
            'DisplayName / LONG_COMMON_NAME': c.display_name or c.long_common_name,
            'LONG_COMMON_NAME': c.long_common_name, 'STATUS': c.status,
            'COMPONENT': c.component, 'PROPERTY': c.property, 'TIME_ASPCT': c.time_aspect,
            'SYSTEM': c.system, 'SCALE_TYP': c.scale, 'METHOD_TYP': c.method,
            'ORDER_OBS (context only)': c.order_obs, 'Release': c.loinc_version,
            'EXTERNAL_COPYRIGHT_NOTICE': c.external_copyright_notice,
        } for c in candidates], hide_index=True, width='stretch')
        notices = [c for c in candidates if c.external_copyright_notice]
        if notices:
            st.warning('External copyright notices apply to some retrieved terms.')
            with st.expander(f'{label}: complete external copyright notices'):
                for candidate in notices:
                    st.text(f'{candidate.loinc_num} — {candidate.display_name or candidate.long_common_name}')
                    st.text(candidate.external_copyright_notice)


def render_search(settings: Settings, *, database_ready: bool) -> None:
    st.subheader('Terminology search')
    st.warning('Retrieved candidates are not validated mapping recommendations. '
               'Lexical relevance is not clinical or semantic equivalence. No code is assigned.')
    st.caption('Order and result contexts are searched separately. ORDER_OBS is supporting '
               'metadata and never excludes a term. Semantic comparison is a separate manual step below.')
    if not database_ready:
        st.info('Search requires a validated local database. Open Setup diagnostics for status and instructions.')
        return
    st.caption(f'Text-search pool limit: {settings.retrieval_limit}; inactive/other-status cap: '
               f'{settings.inactive_retrieval_limit}. Exact lookup returns at most one term.')
    context = st.selectbox('Mapping context', ['Result', 'Order', 'Both'],key='manual_mapping_context')
    mode_label = st.selectbox('Search mode', ['Text search', 'Exact code lookup'],key='manual_search_mode')
    mode = 'text' if mode_label == 'Text search' else 'code'
    tracks = ['order', 'result'] if context == 'Both' else [context.lower()]
    with st.form('terminology_search'):
        queries = {track: st.text_input(f'{track.title()} query', key=f'{track}_query',
                                       max_chars=256) for track in tracks}
        submitted = st.form_submit_button('Search terminology',key='manual_search_submit')
    st.button('Reset search', on_click=_reset_search,key='manual_search_reset')
    signature = (context, mode, tuple(queries.items()), settings.loinc_version,
                 str(settings.db_path), settings.db_path.stat().st_mtime_ns,
                 settings.retrieval_limit, settings.inactive_retrieval_limit,
                 settings.retrieval_timeout_ms)
    if submitted:
        try:
            with st.spinner('Retrieving official terminology…'):
                results = [search_candidates(settings, queries[track], track, mode=mode)
                           for track in tracks]
            st.session_state['retrieval_results'] = (signature, results)
        except SearchError as exc:
            st.session_state.pop('retrieval_results', None)
            st.error(str(exc))
    saved = st.session_state.get('retrieval_results')
    if saved and saved[0] == signature:
        for result in saved[1]:
            _render_result(result)
            render_scoring(settings, result)
    elif saved:
        st.session_state.pop('retrieval_results', None)
        st.caption('Search inputs or database changed. Run a new search.')
