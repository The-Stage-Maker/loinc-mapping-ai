"""Final versioned Live integration readiness; no activation on startup."""
import streamlit as st
from src.config import APP_TITLE,DISCLAIMER,ATTRIBUTION,load_settings
from src.loinc_db import inspect_database
from src.human_decision_ui import history
from src.mapto_ui import readiness_history
from src.submission_ui import draft_session
from src.final_live.ui import render
from src.workspace.ui import observe_contexts

st.set_page_config(page_title=APP_TITLE,layout='wide')
st.title(APP_TITLE)
st.caption('Evidence-Grounded Candidate Discovery, Semantic Review, and New-Term Request Preparation')
st.caption('Educational prototype. '+DISCLAIMER+' Use public/synthetic information only; no patient or proprietary data.')
store=history();store.begin_render()
try:
    settings=load_settings();database=inspect_database(settings)
    render(settings,database['ok'])
except (ValueError,OSError):
    st.error('Local configuration or evidence is unavailable. Use manual input or inspect Advanced Diagnostics.')
finally:
    try:observe_contexts(st.session_state.get('ws_bundle'),st.session_state.get('ws_review'),settings)
    except (NameError,ValueError,OSError):pass
    store.end_render();readiness_history().synchronize(store);draft_session().synchronize(store,readiness_history())
with st.expander('Advanced Diagnostics and license'):
    from src.setup_checks import check_setup
    try:st.table([{'Check':c.name,'Status':'PASS' if c.ok else 'Action needed'} for c in check_setup(settings,database_status=database)])
    except (NameError,ValueError,OSError):st.caption('Setup checks unavailable. See README.')
    from src.final_live.policy import scoped,reservation
    from evaluation.live.authorization import readonly_rows
    try:
        st.caption('Prospective task limits only — no active grant or automatic request.')
        st.table([{'Task':task,'Input bound':scoped(settings.openai,task).max_input_tokens,'Output maximum':8000,'Maximum estimated reservation':reservation(scoped(settings.openai,task))} for task in ('extraction','review')])
        st.write('Live gates:',settings.openai.enabled,settings.openai.live_approved,'| Recorded attempts:',len(readonly_rows(settings.openai.ledger_path)))
        for field in ('final_extract_preflight','final_review_preflight'):
            if st.session_state.get(field):st.text(st.session_state[field])
    except (NameError,ValueError,OSError):st.caption('AI readiness details unavailable. No request was sent.')
    st.text(ATTRIBUTION)
    st.caption('No endorsement by Regenstrief Institute or the LOINC Committee. Native Microsoft Excel compatibility NOT TESTED; overall workbook compatibility PARTIAL. Session history is not a durable clinical audit log.')
