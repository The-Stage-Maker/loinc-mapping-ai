"""Visible mock-extracted summary, explicit human review, unchanged search/scoring."""

import json
import sqlite3

import streamlit as st

from src.llm.openai_provider import OpenAIProvider
from src.llm.usage import UsageLedger

from src.evidence_validation import validate_evidence
from src.extraction import ExtractionError, ExtractionSnapshot, extract_semantics, fingerprint
from src.config import Settings
from src.extraction_review import confirmation_token, review_profile, to_comparison_profile
from src.llm.base import UnsupportedMockInput
from src.llm.mock_provider import MockLLMProvider, load_mock_cases
from src.models import AssayInput, AssaySemanticProfile, EvidenceItem, MethodApplicability
from src.scoring import load_scoring_config, score_pool
from src.scoring_models import AXES
from src.scoring_ui import render_scoring_report
from src.human_decision import ProfileProvenance
from src.search import search_candidates
from src.search_ui import _render_result

INPUT_FIELDS=('local_name','description','component_hint','specimen','units','result_format',
              'collection_timing','method','instrument','reagent_kit','supporting_notes')


def _load_demo(case):
    for name in INPUT_FIELDS:
        st.session_state[f'lab_{name}']=case['input'].get(name) or ''
    st.session_state['lab_mapping_type']=case['input']['mapping_type']
    st.session_state['lab_answers']='\n'.join(case['input'].get('typical_answers',[]))
    st.session_state.pop('extraction_snapshot',None)
    st.session_state['extraction_generation']=st.session_state.get('extraction_generation',0)+1


def _invalidate(prefix):
    st.session_state.pop(prefix+'_review',None)
    st.session_state.pop(prefix+'_results',None)


def _changed_value(prefix,axis):
    for suffix,empty in [('source',''),('quote',''),('rationale',''),('provenance','unknown'),('confirmed',False)]:
        st.session_state[f'{prefix}_{axis}_{suffix}']=empty
    _invalidate(prefix)


def _changed_evidence(prefix,axis):
    st.session_state[f'{prefix}_{axis}_confirmed']=False
    _invalidate(prefix)


def _issues(issues):
    if issues:
        st.warning('Clarification required. Affected assertions are withheld from confirmed scoring evidence.')
        for issue in issues:
            st.text(f'{issue.severity} [{issue.rule_id}] {issue.axis}: {issue.message}')
            for evidence in issue.evidence:
                st.text(f'{evidence.source_field}: {evidence.text}')


def _review_track(settings: Settings,snapshot: ExtractionSnapshot,original: AssaySemanticProfile,
                  assay: AssayInput,database_ready: bool) -> None:
    track=original.mapping_type
    prefix=f"ex_{st.session_state.get('extraction_generation',0)}_{fingerprint(assay)[:12]}_{track}"
    st.subheader(f'{track.title()} — editable six-axis summary')
    original_issues=validate_evidence(assay,original)
    if original_issues:
        st.warning('The original extraction has validation findings. Review or correct the affected evidence below.')
        with st.expander('Original extraction validation findings',expanded=False):
            _issues(original_issues)
    st.caption('Provider explicit ≠ human confirmed. Edits clear old evidence and confirmation. '
               'Inferred evidence remains inferred after review; known facts are not manufactured.')
    with st.expander('Original extracted profile (preserved separately)'):
        st.json(original.model_dump())
    sources=['',*AssayInput.model_fields]
    original_evidence={e.field_name:e for e in original.evidence}
    entries={}
    for axis in AXES:
        old=original_evidence[axis]
        key=f'{prefix}_{axis}'
        st.session_state.setdefault(key+'_value',getattr(original,axis) or '')
        st.session_state.setdefault(key+'_provenance',old.inference_type)
        st.session_state.setdefault(key+'_source',old.source_field or '')
        st.session_state.setdefault(key+'_quote',old.supporting_text or '')
        st.session_state.setdefault(key+'_rationale',old.inference_rationale or '')
        value=st.text_input(axis.replace('_',' ').title(),key=key+'_value',on_change=_changed_value,args=(prefix,axis))
        st.caption(f'Originally extracted: {getattr(original,axis)!r}; provenance: {old.inference_type}; not human-confirmed by the provider.')
        with st.expander(f'{axis} evidence and inference details'):
            provenance=st.selectbox('Provenance', ['unknown','explicit','inferred'],key=key+'_provenance',on_change=_changed_evidence,args=(prefix,axis))
            source=st.selectbox('Original input source field',sources,key=key+'_source',on_change=_changed_evidence,args=(prefix,axis))
            quote=st.text_area('Quoted supporting text',key=key+'_quote',on_change=_changed_evidence,args=(prefix,axis))
            rationale=st.text_input('Separate inference rationale',key=key+'_rationale',on_change=_changed_evidence,args=(prefix,axis))
        confirmed=st.checkbox(f'I reviewed {axis} value and its evidence',key=key+'_confirmed',on_change=_invalidate,args=(prefix,))
        entries[axis]=(value,provenance,source,quote,rationale,confirmed)
    method=original.method_applicability
    axis='method_applicability';key=f'{prefix}_{axis}'
    for suffix,default in [('value',method.distinguishing),('provenance',method.inference_type),('source',method.source_field or ''),('quote',method.supporting_text or ''),('rationale',method.inference_rationale or '')]:
        st.session_state.setdefault(key+'_'+suffix,default)
    applicability=st.selectbox('Clinically distinguishing method?', ['unknown','no','yes'],key=key+'_value',on_change=_changed_value,args=(prefix,axis))
    with st.expander('Method applicability evidence'):
        provenance=st.selectbox('Applicability provenance',['unknown','explicit','inferred'],key=key+'_provenance',on_change=_changed_evidence,args=(prefix,axis))
        source=st.selectbox('Applicability input source',sources,key=key+'_source',on_change=_changed_evidence,args=(prefix,axis))
        quote=st.text_area('Applicability quote',key=key+'_quote',on_change=_changed_evidence,args=(prefix,axis))
        rationale=st.text_input('Applicability inference rationale',key=key+'_rationale',on_change=_changed_evidence,args=(prefix,axis))
    method_confirmed=st.checkbox('I reviewed method applicability and its evidence',key=key+'_confirmed',on_change=_invalidate,args=(prefix,))
    notices=original.ambiguities+original.contradictory_evidence+original.extraction_warnings
    for label,items in [('Missing information',original.missing_information),('Ambiguities',original.ambiguities),
                        ('Contradictory evidence',original.contradictory_evidence),('Extraction warnings',original.extraction_warnings),
                        ('Clarification questions',original.clarification_questions)]:
        if items:
            st.text('Original extraction '+label+': '+'; '.join(items))
    notices_reviewed=st.checkbox('I reviewed the listed ambiguities/warnings (does not override validation)',key=prefix+'_notices',on_change=_invalidate,args=(prefix,)) if notices else True
    resolution_note=st.text_area('Explain the disposition/correction of reported contradictions (validation still applies)',key=prefix+'_resolution',on_change=_invalidate,args=(prefix,)) if original.contradictory_evidence else ''
    if st.button(f'Validate and confirm {track} profile',key=prefix+'_confirm'):
        try:
            values={};evidence=[]
            for name,(v,p,s,q,r,c) in entries.items():
                values[name]=v if v.strip() else None
                evidence.append(EvidenceItem(field_name=name,extracted_value=values[name],inference_type=p,
                    source_field=s or None,supporting_text=q or None,inference_rationale=r or None))
            draft=AssaySemanticProfile(**(original.model_dump() | values | {'evidence':evidence,
                'method_applicability':MethodApplicability(distinguishing=applicability,inference_type=provenance,
                    source_field=source or None,supporting_text=quote or None,inference_rationale=rationale or None)}))
            confirmations={name:confirmation_token(snapshot,draft,name) for name,entry in entries.items() if entry[-1]}
            if method_confirmed:
                confirmations['method_applicability']=confirmation_token(snapshot,draft,'method_applicability')
            reviewed=review_profile(snapshot,assay,draft,confirmations,notices_reviewed=notices_reviewed,resolution_note=resolution_note)
            st.session_state[prefix+'_review']=reviewed
        except ValueError:
            _invalidate(prefix)
            st.error('Profile/evidence contract invalid: known values require a quote/source; inferences need a rationale; unknowns must have no evidence.')
    reviewed=st.session_state.get(prefix+'_review')
    if reviewed:
        profile,issues=to_comparison_profile(snapshot,assay,reviewed)
        _issues(issues)
        st.info(f'Human review: {len(reviewed.confirmations)} current confirmations. Unconfirmed or blocked axes remain UNKNOWN; no code is assigned.')
        st.dataframe([{'Axis':a,'Value passed to comparison':getattr(profile,a).value,
                       'Provenance':getattr(profile,a).provenance} for a in AXES],hide_index=True)
        suggested=' '.join(part for part in [profile.component.value or assay.component_hint or assay.local_name,assay.specimen] if part)[:256]
        query=st.text_input(f'Proposed {track} retrieval query — inspect/edit before search',value=suggested,
                            key=prefix+'_query',on_change=lambda:st.session_state.pop(prefix+'_results',None))
        try:
            policy=load_scoring_config(settings.scoring_config_path)
            database_stamp=settings.db_path.stat().st_mtime_ns if database_ready else None
        except (ValueError,OSError):
            st.session_state.pop(prefix+'_results',None)
            st.error('Scoring configuration or database unavailable; check Setup diagnostics.')
            return
        signature=(reviewed,query,settings.loinc_version,database_stamp,policy.model_dump_json())
        if st.button(f'Search and compare {track}',key=prefix+'_search',disabled=not database_ready):
            try:
                retrieved=search_candidates(settings,query,track)
                compared=score_pool(profile,retrieved,policy)
                st.session_state[prefix+'_results']=(signature,retrieved,compared,issues)
            except (ValueError,OSError):
                st.session_state.pop(prefix+'_results',None)
                st.error('Search/comparison is unavailable. Check configuration or clarify the query; no assignment was made.')
        saved=st.session_state.get(prefix+'_results')
        if saved and saved[0]==signature and database_ready:
            _render_result(saved[1])
            render_scoring_report(saved[2],clarification_required=bool(saved[3]),profile_origin='extraction_review',revision_token=fingerprint([repr(saved[0]),fingerprint(assay)]),evidence_binding=fingerprint([assay.model_dump(mode='json'),repr(reviewed)]),draft_assay=assay,profile_provenance=ProfileProvenance(kind='reviewed_live_extraction' if snapshot.mode=='live' else 'reviewed_mock_extraction',provider=snapshot.provider_name,prompt_version=snapshot.prompt_version,input_fingerprint=reviewed.input_digest,extraction_fingerprint=reviewed.extraction_digest,confirmation_references=dict(reviewed.confirmations)))
        elif saved:
            st.session_state.pop(prefix+'_results',None)
            st.info('Query, reviewed evidence, configuration or database changed; search/compare again.')


def render_extraction(settings: Settings, *, database_ready: bool) -> None:
    if st.session_state.pop('live_consent_consumed',False):
        st.session_state['live_transfer_consent']=False
    mode=st.selectbox('Extraction provider', ['Mock Mode','OpenAI Live Mode'],key='extraction_provider')
    live=mode=='OpenAI Live Mode'
    config=settings.openai
    signature=(mode,config.model,config.max_input_tokens,config.max_output_tokens,config.enabled,config.live_approved) if config else (mode,)
    if st.session_state.get('extraction_provider_signature')!=signature:
        st.session_state.pop('extraction_snapshot',None)
        st.session_state['live_transfer_consent']=False
        st.session_state['extraction_provider_signature']=signature
    st.subheader('Laboratory test input — '+mode)
    consent=False
    if live:
        st.caption('Provider: OpenAI Responses API; selected model: '+config.model)
        st.warning('EXTERNAL DATA TRANSFER: clicking Send transmits the entered laboratory text to OpenAI. Use synthetic or authorized public examples only; never patient or proprietary data. store=False is not a zero-retention guarantee.')
        consent=st.checkbox('I confirm this is synthetic/authorized public data and authorize this one external request',key='live_transfer_consent')
        if not (config.enabled and config.live_approved):
            st.info('Live requests are locked. Separate owner approval and OPENAI_LIVE_ENABLED / OPENAI_LIVE_APPROVED configuration are required. Mock Mode and manual fallback remain available.')
        try:
            st.caption('Persistent local usage (estimated costs, not billing): '+json.dumps(UsageLedger(config.ledger_path).summary()))
        except (OSError,sqlite3.Error):
            st.error('Local usage ledger unavailable. Live requests will fail closed.')
    else:
        st.warning('MOCK MODE: deterministic synthetic fixture playback. No real AI, API key, network connection, or measured model performance.')
    cases=load_mock_cases();labels={case['id']:case['label'] for case in cases}
    selected=st.selectbox('Supported synthetic development cases',list(labels),format_func=labels.get,key='mock_case',on_change=lambda:st.session_state.pop('extraction_snapshot',None))
    case=next(c for c in cases if c['id']==selected)
    st.button('Load synthetic demo',on_click=_load_demo,args=(case,),key='load_mock_demo')
    fields={}
    fields['local_name']=st.text_input('Test name',key='lab_local_name')
    fields['mapping_type']=st.selectbox('Mapping type',['result','order','both'],key='lab_mapping_type')
    fields['description']=st.text_area('Description',key='lab_description')
    for name in ['component_hint','specimen','units','result_format']:
        fields[name]=st.text_input(name.replace('_',' ').title(),key='lab_'+name)
    with st.expander('Additional laboratory details'):
        for name in ['collection_timing','method','instrument','reagent_kit','supporting_notes']:
            fields[name]=st.text_input(name.replace('_',' ').title(),key='lab_'+name)
        answers=st.text_area('Typical answers (one per line)',key='lab_answers')
    fields['typical_answers']=answers.splitlines() if answers else []
    try:
        assay=AssayInput.model_validate(fields)
    except ValueError:
        st.info('Enter a test name and description, or load a synthetic demo.')
        st.session_state.pop('extraction_snapshot',None)
        return
    snapshot=st.session_state.get('extraction_snapshot')
    if snapshot and fingerprint(assay)!=fingerprint(snapshot.assay):
        st.session_state.pop('extraction_snapshot',None)
        snapshot=None
        st.info('Source input changed: extraction, evidence confirmations and downstream results invalidated. Extract again.')
    with st.expander('Original input (preserved)'):
        st.json(assay.model_dump())
    if st.button('Send extraction request to OpenAI' if live else 'Extract Semantic Profile',key='extract_profile',
                 disabled=live and not (config.enabled and config.live_approved and consent)):
        try:
            st.session_state.pop('extraction_snapshot',None)
            if live:
                st.session_state['live_consent_consumed']=True
            provider=OpenAIProvider(config,settings.project_root,consent=consent) if live else MockLLMProvider(selected)
            snapshot=extract_semantics(provider,assay)
            st.session_state['extraction_snapshot']=snapshot
            st.session_state['extraction_generation']=st.session_state.get('extraction_generation',0)+1
        except (OSError,sqlite3.Error):
            st.session_state.pop('extraction_snapshot',None)
            snapshot=None
            st.error('Local usage tracking failed. No automatic retry; use manual fallback and inspect local budget records.')
        except (ValueError,UnsupportedMockInput,ExtractionError) as exc:
            st.session_state.pop('extraction_snapshot',None)
            snapshot=None
            st.error(str(exc))
    if snapshot:
        st.caption(f'{snapshot.provider_name}; mode={snapshot.mode}; prompt={snapshot.prompt_version}. Original response is kept separately from edits.')
        if snapshot.mode=='live':
            st.caption('Actual API response metadata: '+snapshot.metadata_json)
        for profile in snapshot.response.profiles:
            _review_track(settings,snapshot,profile,assay,database_ready)
