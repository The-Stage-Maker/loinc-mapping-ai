"""Offline relationship inspection and protected draft readiness controls."""
import streamlit as st
from src.config import load_settings
from src.mapto import direct_review,validate_binding
from src.scoring_models import AXES
from src.draft_readiness import (DraftFacts,InvestigationConfirmation,ReadinessHistory,
    inspect_template,assess_readiness)


def readiness_history():
    if 'draft_readiness_history' not in st.session_state:st.session_state['draft_readiness_history']=ReadinessHistory()
    return st.session_state['draft_readiness_history']


def load_mapto(report):
    try:return direct_review(load_settings(),report)
    except (ValueError,OSError):return None


def render_mapto(review, *, origin, evidence_binding):
    st.markdown('**Official direct MapTo review**')
    if review is None:
        st.info('Official MapTo lookup unavailable. Draft readiness is blocked; check local setup.');return
    st.caption(f'{len(review.sources)} relevant non-ACTIVE sources; {len(review.relationships)} direct relationships. No chains, automatic replacement or equivalence inference.')
    if review.sources_without_relationship:
        st.info('No direct relationship found for: '+', '.join(review.sources_without_relationship)+'. This does not establish that no alternative term exists.')
    if not review.sources:st.caption('No non-ACTIVE sources in this retrieved pool. This is not an exhaustive investigation.')
    with st.expander('Official relationships and independently scored targets'):
        scored={x.candidate.loinc_num:x for x in review.target_report.ranked_active+review.target_report.other_status}
        for row in review.relationships:
            source,target=row.source,row.target;item=scored[target.loinc_num]
            st.text(f'{source.loinc_num} — {source.long_common_name} ({source.status}) → {target.loinc_num} — {target.long_common_name} ({target.status}); release {review.release}')
            st.text('Official COMMENT: '+(row.official_fields.get('COMMENT') or '(blank)'))
            st.caption('Target '+('already present in original pool' if row.target_in_original_pool else 'outside original pool')+f'; independently scored {item.weighted_score:g}/{item.score_max:g}; coverage {item.compared_axes}/6; '+('eligible for human review' if item.eligible_for_shortlist else 'withheld'))
            st.dataframe([{'Axis':a,'Source official':getattr(source,a),'Target official':getattr(target,a),
                'Target vs local':next(c.state for c in item.comparisons if c.axis==a)} for a in AXES],hide_index=True)
            st.text(f'ORDER_OBS source {source.order_obs}; target {target.order_obs} (context only).')
            for c in (source,target):
                if c.external_copyright_notice:st.warning('External copyright notice applies.');st.text(c.external_copyright_notice)
            for conflict in item.hard_conflicts:st.error(conflict.rule_id+': '+conflict.reason)
            for reason in item.review_reasons:st.caption(reason)
            st.json({'relationship':row.official_fields,'source_status_information':{k:row.source_official_fields.get(k,'') for k in ['STATUS_REASON','STATUS_TEXT']},'target_status_information':{k:row.target_official_fields.get(k,'') for k in ['STATUS_REASON','STATUS_TEXT']}})
        # Human actions only on this independently computed shortlist; never promote into ordinary retrieval.
        if review.target_report.shortlist:
            from src.human_decision_ui import render_human_review
            render_human_review(review.target_report,origin=origin+'_mapto',evidence_binding=evidence_binding,
                related_evidence_fingerprint=review.evidence_fingerprint,related_evidence_json=review.model_dump_json(),include_mapto=False)


def render_readiness(context,history,review,*,assay=None):
    st.markdown('**New-term draft readiness**')
    store=readiness_history();key='draft_'+context.scope+'_'+context.context_fingerprint[:16]
    with st.expander('Draft information and explicit investigation review',expanded=False):
        name=st.text_input('Synthetic local test name for draft',value=assay.local_name if assay else '',key=key+'_name')
        description=st.text_area('Supported test description for draft',value=assay.description if assay else '',key=key+'_description')
        units=st.text_input('Reported units for draft',value=(assay.units or '') if assay else '',key=key+'_units')
        na=st.checkbox('Units are not applicable to this test',key=key+'_units_na')
        explanation=st.text_input('Evidence supporting units non-applicability',key=key+'_units_why')
        investigation=st.checkbox('I reviewed the available bounded searches and remaining alternatives.',key=key+'_investigation')
        mapto=st.checkbox('I reviewed all direct MapTo results, empty results and independently scored targets.',key=key+'_mapto')
        appropriate=st.checkbox('I explicitly confirm that protected draft preparation is appropriate for this track.',key=key+'_appropriate')
        rationale=st.text_area('Rationale for draft preparation after investigation',key=key+'_rationale')
    try:
        facts=DraftFacts(local_name=name,description=description,units=units,units_not_applicable=na,units_explanation=explanation,
            typical_answers=assay.typical_answers if assay else [])
        confirmation=InvestigationConfirmation(investigation_reviewed=investigation,mapto_reviewed=mapto,
            draft_appropriate=appropriate,rationale=rationale)
        try:template=inspect_template(load_settings().template_path)
        except (OSError,ValueError):template=None
        assessment=assess_readiness(context,history,review,facts,template,confirmation)
        store.invalidate(context.scope,assessment.assessment_fingerprint)
        if assessment.blockers:st.info('Draft preparation blocked:\n'+'\n'.join('- '+x for x in assessment.blockers))
        if st.button('Record draft-preparation approval',key=key+'_approve',disabled=not assessment.draft_preparation_allowed):
            store.approve(context,history,review,facts,template,confirmation)
            st.success('Human-approved protected draft readiness recorded; no workbook created or request submitted.')
        current=next((r for r in reversed(store.records) if r.scope==context.scope and r.state=='current'),None)
        st.caption('Current readiness: '+('human-approved for protected draft preparation only' if current else 'not approved for draft preparation')+'. No exhaustive terminology-absence claim or submission approval.')
        from src.submission_ui import render_submission
        from src.submission import DraftRequest
        if review is not None and template is not None:
            render_submission(DraftRequest(load_settings(),context,history,store,review,facts,template,confirmation))
    except ValueError:
        store.invalidate(context.scope);st.error('Readiness evidence is invalid or stale. Revisit the current confirmed context.')
