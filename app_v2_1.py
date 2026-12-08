"""Extraction/review UI. Mock default; live calls require configuration and deliberate consent."""
import streamlit as st
from pydantic import ValidationError

from src.semantic_extraction_v2_1.ui import render as render_extraction
from src.loinc_db import inspect_database
from src.config import APP_TITLE, APP_SUBTITLE, ATTRIBUTION, DISCLAIMER, load_settings
from src.search_ui import render_search
from src.setup_checks import check_setup
from src.human_decision_ui import history,render_history
from src.mapto_ui import readiness_history
from src.submission_ui import draft_session

st.set_page_config(page_title=APP_TITLE, layout='wide')
st.title(APP_TITLE)
st.caption(APP_SUBTITLE)
st.warning('Classroom prototype — not a production clinical system. ' + DISCLAIMER)
st.info('Use public terminology and synthetic examples only. Do not enter patient '
        'information, PHI, or proprietary organizational data.')
st.write('V2.1 integration — explicit version selection, human review and protected drafts')
try:
    settings = load_settings()
except (ValidationError, OSError):
    history().begin_render()
    history().end_render()
    readiness_history().synchronize(history())
    draft_session().synchronize(history(),readiness_history())
    st.error('Configuration is invalid. Check paths and LOINC_VERSION in .env; see .env.example.')
    st.stop()

st.write(f'Configured LOINC release: {settings.loinc_version or "Not configured"}')
st.caption('The configured version is not inferred from CSV contents. '
           'Documented release counts are compared during import; archive authenticity is separate.')
decision_history=history()
decision_history.begin_render()
database = inspect_database(settings)
extraction_tab, search_tab, setup_tab = st.tabs(['Laboratory input / extraction', 'Manual search fallback', 'Setup diagnostics'])
with extraction_tab:
    render_extraction(settings,database_ready=database['ok'])
with search_tab:
    render_search(settings, database_ready=database['ok'])
with setup_tab:
    checks = check_setup(settings, database_status=database)
    st.subheader('Environment and required files')
    show_paths = st.checkbox('Show local setup paths', value=False)
    def safe_detail(detail: str) -> str:
        if show_paths:
            return detail
        paths = {str(path): f'[{name}]' for name, path in settings.required_files().items()}
        paths.update({str(settings.project_root): '[project]', str(settings.source_dir): '[source]',
                      str(settings.db_path): '[database]'})
        for path in sorted(paths, key=len, reverse=True):
            detail = detail.replace(path, paths[path])
        return detail
    st.table([{'Check': item.name, 'Status': 'PASS' if item.ok else 'ACTION NEEDED',
               'Details': safe_detail(item.detail)} for item in checks])
    if all(item.ok for item in checks):
        st.success('Source and database checks passed. Original files remain read-only.')
    else:
        st.warning('Resolve the items marked ACTION NEEDED. See README and .env.example for setup.')
    st.subheader('Local database import')
    if database['ok']:
        manifest = database['manifest']
        st.write(f"Import status: {manifest['status']} | Database release: "
                 f"{manifest['configured_release']} | Schema: {manifest['schema_version']}")
        st.write(f"Imported at (UTC): {manifest['imported_at_utc']}")
        st.write(f"Database size: {database['size_bytes']:,} bytes | "
                 f"FTS5 index available: {manifest['fts5_available']}")
        st.table([{'Source': source['filename'], 'Imported rows': source['rows']}
                  for source in manifest['sources']])
        st.write(f"Release comparison: {manifest['release_comparison']['status']}")
        st.caption('Screen checks current source size/mtime and database counts/quick_check. '
                   'For full source SHA-256 verification, run scripts/verify_setup.py --verify-hashes.')
        with st.expander('Import provenance and validation results'):
            st.json(manifest)
    else:
        st.warning(f"Database status: {database['status']}. {safe_detail(database['detail'])}")
with st.expander('About and license', expanded=True):
    st.write('Educational decision support for LOINC mapping. '
             'Grounded AI advice is optional; human acceptance is recorded separately. Protected DRAFT export requires current readiness checks; native Microsoft Excel compatibility has not been tested.')
    st.text(ATTRIBUTION)
    st.write('This application is not endorsed by Regenstrief Institute or the LOINC Committee.')

# Mark decisions stale even when changed/invalid inputs remove the comparison view.
decision_history.end_render()
readiness_history().synchronize(decision_history)
draft_session().synchronize(decision_history,readiness_history())
render_history(decision_history)
