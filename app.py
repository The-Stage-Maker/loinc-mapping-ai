"""Phase 1A ingestion status screen. No mapping or external API calls."""
import streamlit as st
from pydantic import ValidationError

from src.loinc_db import inspect_database
from src.config import ATTRIBUTION, DISCLAIMER, load_settings
from src.setup_checks import check_setup

st.set_page_config(page_title='LOINC Mapping & Submission Copilot', layout='wide')
st.title('LOINC Mapping & Submission Copilot')
st.caption('An Evidence-Grounded AI System for LOINC Candidate Discovery, '
           'Semantic Review, and New-Term Request Preparation')
st.warning('Classroom prototype — not a production clinical system. ' + DISCLAIMER)
st.info('Use public terminology and synthetic examples only. Do not enter patient '
        'information, PHI, or proprietary organizational data.')
st.write('Phase 1A: Local LOINC Data Ingestion')
try:
    settings = load_settings()
except (ValidationError, OSError):
    st.error('Configuration is invalid. Check paths and LOINC_VERSION in .env; see .env.example.')
    st.stop()

st.write(f'Configured LOINC release: {settings.loinc_version or "Not configured"}')
st.caption('The configured version is not inferred from CSV contents. '
           'Documented release counts are compared during import; archive authenticity is separate.')
database = inspect_database(settings)
checks = check_setup(settings, database_status=database)
st.subheader('Environment and required files')
st.table([{'Check': item.name, 'Status': 'PASS' if item.ok else 'ACTION NEEDED',
           'Details': item.detail} for item in checks])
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
    st.warning(f"Database status: {database['status']}. {database['detail']}")
with st.expander('About and license', expanded=True):
    st.write('Educational decision support for LOINC mapping. '
             'Mapping, AI review, and workbook export are planned for later phases.')
    st.text(ATTRIBUTION)
    st.write('This application is not endorsed by Regenstrief Institute or the LOINC Committee.')
