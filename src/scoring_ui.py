"""Manual semantic evidence and auditable scoring, independent for each track."""
import streamlit as st
from pydantic import ValidationError

from src.config import Settings
from src.candidate_review_ui import render_grounded_review
from src.extraction import fingerprint
from src.human_decision_ui import render_human_review
from src.consistency import manual_consistency_issues
from src.scoring import load_scoring_config, score_pool
from src.scoring_models import AXES, ComparisonProfile, SemanticValue
from src.search import SearchResult


def render_scoring(settings: Settings, result: SearchResult) -> None:
    track = result.mapping_type
    st.subheader(f'{track.title()} semantic profile and comparison')
    st.caption('Scores reflect the last submitted profile; submit again after edits.')
    st.caption('Enter semantic axis meanings, not guesses from the search query. Blank values remain UNKNOWN. '
               'Explicit is your assertion; inferred requires a source and rationale. '
               'No AI extraction is active. Official values are never edited.')
    try:
        config = load_scoring_config(settings.scoring_config_path)
    except (OSError, ValueError):
        st.error('Scoring configuration is missing or invalid. Check SCORING_CONFIG_PATH in Setup configuration.')
        return
    with st.form(f'semantic_{track}'):
        entries = {}
        for axis in AXES:
            value = st.text_input(f'{axis} value', key=f'semantic_{track}_{axis}')
            with st.expander(f'{axis.replace("_", " ").title()} detailed evidence', expanded=False):
                provenance = st.selectbox(f'{axis} provenance', ['explicit', 'inferred', 'unknown'],
                                         key=f'provenance_{track}_{axis}')
                source = st.text_input(f'{axis} source', value='Manual reviewer entry',
                                       key=f'source_{track}_{axis}')
                support = st.text_input(f'{axis} supporting evidence / inference rationale',
                                        key=f'support_{track}_{axis}')
                entries[axis] = (value, provenance, source, support)
        distinguishing = st.selectbox('Does the method have clinically distinguishing meaning?',
                                      ['unknown', 'no', 'yes'], key=f'method_context_{track}')
        context_support = st.text_input('Evidence supporting the method applicability decision',
                                        key=f'method_context_support_{track}')
        complex_panel = st.checkbox('Complex panel or component-membership evidence needed',
                                    key=f'complex_panel_{track}')
        submitted = st.form_submit_button(f'Compare and score {track} candidates')
    values_signature = (tuple(entries.items()), distinguishing, context_support, complex_panel,
                        result.original_query, result.strategy, result.loinc_version,
                        tuple(c.model_dump_json() for c in result.candidates), config.model_dump_json())
    key = f'scoring_report_{track}'
    if submitted:
        try:
            evidence = {}
            for axis, (value, provenance, source, support) in entries.items():
                if not value.strip():
                    evidence[axis] = SemanticValue()
                else:
                    evidence[axis] = SemanticValue(value=value, provenance=provenance, source=source,
                        supporting_text=support or (value if provenance == 'explicit' else ''))
            profile = ComparisonProfile(mapping_type=track, **evidence,
                method_distinguishing=distinguishing, method_context_evidence=context_support,
                complex_panel=complex_panel)
            issues=manual_consistency_issues(profile)
            if issues:
                st.session_state.pop(key,None)
                for issue in issues:
                    st.error(issue.message)
                    for observed in issue.evidence:
                        st.text(f'{observed.source_field}: {observed.text}')
                st.info('Clarification required: contradictory assertions are not passed to scoring as confirmed facts.')
                return
            st.session_state[key] = (values_signature, score_pool(profile, result, config))
        except (ValueError, ValidationError):
            st.session_state.pop(key, None)
            st.error('Check the profile: entered values need explicit/inferred provenance and a source; '
                     'inferences need a rationale; yes/no method applicability needs supporting evidence.')
    saved = st.session_state.get(key)
    if not saved:
        return
    if saved[0] != values_signature:
        st.session_state.pop(key, None)
        st.info('Profile, query, pool, or scoring configuration changed; compare again.')
        return
    render_scoring_report(saved[1],revision_token=fingerprint([repr(saved[0]),]))


def render_scoring_report(report, *, clarification_required: bool = False, profile_origin='manual_assertion',revision_token='',evidence_binding='',draft_assay=None,profile_provenance=None) -> None:
    st.warning('Human review is required. Points are experimental—not a probability, clinical confidence, '
               'or an approval threshold. No LOINC code is recommended or assigned.')
    st.markdown('**Reviewed semantic profile**')
    st.dataframe([{'Axis': axis, **getattr(report.profile, axis).model_dump()} for axis in AXES],
                  hide_index=True)
    st.caption(f'Policy: {report.config.version}; rules: {report.rules_version}. '
               f'Weights: {report.config.weights}; multipliers: {report.config.multipliers}')
    if report.missing_information:
        st.info('Missing information / clarification: ' + '; '.join(report.missing_information))
    incomplete=clarification_required or bool(report.missing_information) or any(
        c.state=='UNKNOWN' and c.axis!='method' for item in report.ranked_active for c in item.comparisons)
    if incomplete and not report.shortlist:
        st.info('Insufficient information or unresolved evidence: clarification/expert review is required. Missing information alone does not justify a new-term request.')
    for limitation in report.limitations:
        if incomplete and 'No defensible match' in limitation:
            continue
        st.caption(limitation)
    advisory=render_grounded_review(report,profile_origin=profile_origin,revision_token=revision_token)
    render_human_review(report,origin=profile_origin,revision_token=revision_token,advisory=advisory,evidence_binding=evidence_binding,assay=draft_assay,profile_provenance=profile_provenance)
    st.markdown('**Ranked shortlist for human review**')
    if not report.shortlist:
        st.info('No eligible shortlist candidate in this pool and evidence. Clarify the profile or seek expert review.')
    for index, scored in enumerate(report.shortlist, start=1):
        c = scored.candidate
        st.text(f'{index}. {c.loinc_num} — {c.long_common_name}; {c.status}; release {c.loinc_version}; '
                f'points {scored.weighted_score:g}/{scored.score_max:g}; coverage {scored.compared_axes}/6')
    shortlisted_codes = {item.candidate.loinc_num for item in report.shortlist}
    # All official fields remain above in the retrieval view, and are repeated here
    # for every compared candidate, including rejected/other-status terms.
    for heading, candidates in [('ACTIVE candidate comparisons (includes withheld candidates)', report.ranked_active),
                                 ('Inactive / other-status comparisons — expert review only', report.other_status)]:
        st.markdown(f'**{heading}**')
        for item in candidates:
            c = item.candidate
            with st.expander(f'{c.loinc_num} — {c.long_common_name} | '
                             f'{item.weighted_score:g}/{item.score_max:g} points | '
                             f'{"shortlisted for review" if c.loinc_num in shortlisted_codes else "eligible outside shortlist cap" if item.eligible_for_shortlist else "withheld"}'):
                st.text(f'Status {c.status}; release {c.loinc_version}; ORDER_OBS {c.order_obs}; '
                        f'retrieval rank {item.retrieval_rank}; original lexical score {item.lexical_score}')
                st.caption('Phase 1B does not expose a numeric BM25 score; None means unavailable, not zero.')
                st.write(f'Coverage {item.compared_axes}/6 (includes established conflicts); '
                         f'explicit {item.explicit_axes}, inferred {item.inferred_axes}.')
                st.dataframe([{
                    'Axis': comp.axis, 'Local value': comp.local.value,
                    'Official value': comp.candidate_value, 'State': comp.state,
                    'Provenance': comp.local.provenance, 'Evidence source': comp.local.source,
                    'Supporting text': comp.local.supporting_text, 'Rule': comp.rule_id,
                    'Explanation': comp.explanation, 'Official data source': comp.candidate_source,
                    'Rule sources': '; '.join(comp.rule_sources), 'Rule basis': comp.rule_basis,
                    'Method context evidence': comp.context_evidence,
                } for comp in item.comparisons], hide_index=True)
                for conflict in item.hard_conflicts:
                    st.error(f'Hard conflict [{conflict.rule_id}]: {conflict.axis} — {conflict.reason}')
                for reason in item.review_reasons:
                    st.info(reason)
                if c.external_copyright_notice:
                    st.warning('External copyright notice applies.')
                    st.text(c.external_copyright_notice)
