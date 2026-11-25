"""Phase 0 setup screen. No mapping or external API calls."""
import streamlit as st
from pydantic import ValidationError

from src.config import ATTRIBUTION, DISCLAIMER, load_settings
from src.setup_checks import check_setup

st.set_page_config(page_title='LOINC Mapping & Submission Copilot', layout='wide')
st.title('LOINC Mapping & Submission Copilot')
st.caption('An Evidence-Grounded AI System for LOINC Candidate Discovery, '
           'Semantic Review, and New-Term Request Preparation')
st.warning('Classroom prototype — not a production clinical system. ' + DISCLAIMER)
st.info('Use public terminology and synthetic examples only. Do not enter patient '
        'information, PHI, or proprietary organizational data.')
st.write('Phase 0: Project Foundation')
try:
    settings = load_settings()
except (ValidationError, OSError):
    st.error('Configuration is invalid. Check paths and LOINC_VERSION in .env; see .env.example.')
    st.stop()

st.write(f'Configured LOINC release: {settings.loinc_version or "Not configured"}')
st.caption('The configured version is not inferred from CSV contents. '
           'Release and row-count validation will occur during Phase 1 import.')
checks = check_setup(settings)
st.subheader('Environment and required files')
st.table([{'Check': item.name, 'Status': 'PASS' if item.ok else 'ACTION NEEDED',
           'Details': item.detail} for item in checks])
if all(item.ok for item in checks):
    st.success('Foundation checks passed. Source files remain read-only; no rows imported.')
else:
    st.warning('Resolve the items marked ACTION NEEDED. See README and .env.example for setup.')
with st.expander('About and license', expanded=True):
    st.write('Educational decision support for LOINC mapping. '
             'Mapping, AI review, and workbook export are planned for later phases.')
    st.text(ATTRIBUTION)
    st.write('This application is not endorsed by Regenstrief Institute or the LOINC Committee.')
