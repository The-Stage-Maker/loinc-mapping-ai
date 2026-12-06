"""Explicit generate/download actions; every presentation rechecks current authorization."""
import json
import streamlit as st
from src.submission import DraftSession,DraftRequest,SubmissionError,plan


def draft_session():
    if 'verified_draft_session' not in st.session_state:st.session_state['verified_draft_session']=DraftSession()
    return st.session_state['verified_draft_session']


def render_submission(request:DraftRequest):
    st.markdown('**New-Term Submission Draft**')
    st.caption(f'{request.context.track.title()} track — DRAFT / NOT APPROVED FOR SUBMISSION. Single row; no order/result merging. Native Excel compatibility remains unverified.')
    session=draft_session();scope=request.context.scope
    try:
        from src.submission import authorize
        packet=authorize(request);_,rows=plan(packet,request.context)
    except SubmissionError:
        session.materials.pop(scope,None)
        st.info('Generation/download unavailable until current human-approved readiness, official template and evidence checks pass.');return
    with st.expander('Prefill provenance and outstanding information'):
        st.dataframe([{'Cell':x['cell'],'Template field':x['template_field'],'Value':x['value'],
            'Provenance':x['category']} for x in rows],hide_index=True)
        st.text('; '.join(packet.remaining_submission_information))
        st.caption('Unknown or unsupported fields remain blank. No official colors, comments or worksheet structure are changed. Companion report is application-generated.')
    if st.button('Generate verified DRAFT',key='generate_workbook_'+scope):
        try:session.generate(request)
        except SubmissionError as exc:st.error(str(exc));return
    if scope not in session.materials:return
    try:item=session.available(request)
    except SubmissionError:
        st.info('Prior draft is stale or failed verification; download withheld. Reconfirm readiness before generating again.');return
    st.success('Programmatic workbook verification PASS. Overall compatibility PARTIAL pending native Excel review. Submission readiness remains false.')
    st.download_button('Download verified DRAFT workbook',data=item.workbook,file_name=item.filename,
        mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',key='download_workbook_'+scope)
    st.download_button('Download DRAFT provenance and outstanding-information report',data=item.companion,
        file_name=item.filename[:-5]+'.provenance.json',mime='application/json',key='download_provenance_'+scope)
    st.caption('Only current verified materials are offered. Files or download links already retained outside this application cannot be automatically revoked.')
