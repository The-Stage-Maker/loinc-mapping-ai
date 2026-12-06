"""Compact local human review; providers cannot invoke the record action."""
import streamlit as st
from src.human_decision import (DecisionHistory, DecisionInput, Outcome, context_for, validated_source)


def history() -> DecisionHistory:
    if 'human_decision_history' not in st.session_state:
        st.session_state['human_decision_history'] = DecisionHistory()
    return st.session_state['human_decision_history']


def render_human_review(report, *, origin='manual_assertion', revision_token='', advisory=None, evidence_binding='',related_evidence_fingerprint='',related_evidence_json='',include_mapto=True,assay=None,profile_provenance=None):
    st.subheader(f'Human Mapping Review — {report.profile.mapping_type.title()}')
    store=history()
    from src.mapto_ui import load_mapto,render_mapto,render_readiness
    review=load_mapto(report) if include_mapto else None
    if include_mapto:
        related_evidence_fingerprint=review.evidence_fingerprint if review else 'MAPTO_UNAVAILABLE'
        related_evidence_json=review.model_dump_json() if review else ''
    try:
        source=validated_source(report,advisory,origin=origin,revision_token=revision_token) if advisory else None
        context=context_for(report,origin=origin,source=source,evidence_binding=evidence_binding,related_evidence_fingerprint=related_evidence_fingerprint,related_evidence_json=related_evidence_json,profile_provenance=profile_provenance)
        store.observe(context)
    except ValueError:
        st.error('Decision context failed validation. Reconfirm evidence and compare again.');return
    key='human_'+context.scope+'_'+context.context_fingerprint[:16]
    st.caption(f'Review source: {context.source.kind}. Session-only history; lost on restart/disconnection. No reviewer identity or credentials are asserted.')
    if report.missing_information:st.info('Clarification needed: '+'; '.join(report.missing_information))
    st.dataframe([{'Code':x.candidate.loinc_num,'Official name':x.candidate.long_common_name,
        'Status':x.candidate.status,'Release':x.candidate.loinc_version,'Points':f'{x.weighted_score:g}/{x.score_max:g}',
        'Coverage':f'{x.compared_axes}/6','Matching axes':', '.join(c.axis for c in x.comparisons if c.state in {'MATCH','COMPATIBLE'}),
        'Unknown axes':', '.join(c.axis for c in x.comparisons if c.state=='UNKNOWN')} for x in report.shortlist],hide_index=True)
    with st.expander('Decision evidence and excluded candidates'):
        for item in report.shortlist:
            c=item.candidate
            st.text(f'{c.loinc_num} — {c.long_common_name}; {c.status}; release {c.loinc_version}; ORDER_OBS {c.order_obs}')
            st.json({a:getattr(c,a) for a in ['component','property','time_aspect','system','scale','method']})
            if c.external_copyright_notice:st.text(c.external_copyright_notice)
        st.dataframe([{'Code':x.candidate.loinc_num,'Official name':x.candidate.long_common_name,
            'Status':x.candidate.status,'Release':x.candidate.loinc_version,'Reasons':'; '.join(x.review_reasons)} for x in report.rejected],hide_index=True)
        st.caption('Full six-axis evidence and notices remain in the comparison sections. Scores do not approve a code.')
    options=list(Outcome)
    outcome=st.selectbox('Human decision outcome',options,format_func=lambda x:x.value,key=key+'_outcome')
    codes=[None]+[x.candidate.loinc_num for x in report.shortlist]
    names={x.candidate.loinc_num:x.candidate.long_common_name for x in report.shortlist}
    selected=st.selectbox('Candidate to accept (choose deliberately)',codes,
        format_func=lambda x:'Choose a candidate' if x is None else x+' — '+names[x],key=key+'_candidate')
    rationale=st.text_area('Human decision rationale',key=key+'_rationale',max_chars=4000)
    needs=st.text_area('Clarification needs (one per line)',key=key+'_needs')
    confirmed=st.checkbox('I explicitly accept this candidate for this track after reviewing its evidence.',key=key+'_confirmed')
    if outcome==Outcome.CONSIDER_NEW_TERM:
        st.info('Provisional consideration only. Separate draft readiness requires investigation and explicit confirmation; it is not proof of terminology absence or submission authorization.')
    if not report.shortlist:st.info('No eligible candidate in this pool. Clarify or investigate; missing information alone does not justify a new-term request.')
    if st.button('Record human decision',key=key+'_record'):
        try:
            request=DecisionInput(outcome=outcome,rationale=rationale,candidate_code=selected,
                clarification_needs=[x.strip() for x in needs.splitlines() if x.strip()],human_confirmed=confirmed)
            decision=store.record(context,request)
            st.success('Human decision recorded locally: '+decision.request.outcome.value)
        except ValueError:
            st.error('Decision not recorded. Acceptance needs an eligible selected candidate, explicit confirmation and a meaningful rationale (at least three words/12 letters or digits). Other outcomes must clear candidate/acceptance confirmation; clarification requires a question.')
    current=store.current(context)
    if current:
        st.text(f'Recorded: {current.request.outcome.value}; {current.state}; '+('provisional' if current.provisional else 'explicit human acceptance')+'. No production assignment or submission.')
    else:st.caption('PENDING_REVIEW — no recorded human decision for this current context.')
    render_history(store,scope=context.scope)
    if include_mapto:
        render_mapto(review,origin=origin,evidence_binding=evidence_binding)
        render_readiness(context,store,review,assay=assay)


def render_history(store=None, *, scope=None):
    store=store or history()
    records=[r for r in store.records if scope is None or r.scope==scope]
    if not records:return
    with st.expander('Human decision history' if scope else 'Session decision audit summary'):
        st.dataframe([{'ID':r.decision_id,'UTC':r.reviewed_at_utc,'Workflow / track':r.scope,
            'Outcome':r.request.outcome.value,'Validity':r.state,'Rationale':r.request.rationale,
            'Release':r.loinc_version,'Prior decision':r.prior_decision_id or '',
            'Explicit acceptance':r.request.human_confirmed,'Submission ready':False} for r in records],hide_index=True)
