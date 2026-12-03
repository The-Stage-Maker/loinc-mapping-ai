"""Offline synthetic extraction/review tests, separate from final evaluation."""
from dataclasses import replace
from pathlib import Path
import json

import pytest
from pydantic import ValidationError

from src.consistency import global_input_issues,manual_consistency_issues
from src.evidence_validation import quote_exists,validate_evidence
from src.extraction import ExtractionError,ExtractionResponse,extract_semantics,fingerprint
from src.extraction_prompt import extraction_request
from src.extraction_review import confirmation_token,review_profile,to_comparison_profile
from src.llm.base import ProviderReply,UnsupportedMockInput
from src.llm.mock_provider import MockLLMProvider,load_mock_cases
from src.models import AssayInput,AssaySemanticProfile,EvidenceItem
from src.scoring_models import AXES,ComparisonProfile,SemanticValue


def example(name='glucose_mass'):
    case=next(c for c in load_mock_cases() if c['id']==name)
    assay=AssayInput.model_validate(case['input'])
    return assay,extract_semantics(MockLLMProvider(name),assay)


def confirmed(snapshot,profile):
    return {axis:confirmation_token(snapshot,profile,axis) for axis in (*AXES,'method_applicability')}


def reviewed_example(name='glucose_mass'):
    assay,snapshot=example(name);profile=snapshot.response.profiles[0]
    review=review_profile(snapshot,assay,profile,confirmed(snapshot,profile),notices_reviewed=True)
    return assay,snapshot,profile,review


@pytest.mark.parametrize('case_id',['glucose_mass','glucose_molar','blood_unspecified','urine_creatinine',
    'antibody_incomplete','property_contradiction','method_unknown','both_tracks','fabricated_evidence','injection_data'])
def test_mock_reproducible_valid_shape_without_network(case_id,monkeypatch):
    import socket
    monkeypatch.setattr(socket,'create_connection',lambda *a,**k: (_ for _ in ()).throw(AssertionError('No network allowed')))
    assay,snapshot=example(case_id)
    again=extract_semantics(MockLLMProvider(case_id),assay)
    assert snapshot==again and snapshot.mode=='mock'
    assert 'synthetic' in snapshot.provider_name
    assert all(len(p.evidence)==6 for p in snapshot.response.profiles)


def test_raw_input_and_quoted_evidence_are_preserved():
    assay,snapshot=example()
    changed=assay.model_copy(update={'local_name':'  Synthetic raw name  ','description':'  A\nB  '})
    restored=AssayInput.model_validate_json(changed.model_dump_json())
    assert restored.local_name=='  Synthetic raw name  ' and restored.description=='  A\nB  '
    assert quote_exists(restored,'description','a B')
    assert not quote_exists(restored,'missing_field','A')
    assert not quote_exists(restored,'units','A')
    assert snapshot.assay==assay


@pytest.mark.parametrize('mutation', ['extra_code','missing_axis_evidence','duplicate_axis','inferred_no_rationale',
    'unknown_fabricated_quote','unknown_as_text','unequal_value','code_in_value','code_in_warning','wrong_tracks'])
def test_response_contract_rejects_unsafe_structures(mutation):
    _,snapshot=example();data=snapshot.response.model_dump();p=data['profiles'][0];e=p['evidence'][0]
    if mutation=='extra_code': data['recommended_loinc']='NOT-ALLOWED'
    elif mutation=='missing_axis_evidence': p['evidence'].pop()
    elif mutation=='duplicate_axis': p['evidence'][-1]=p['evidence'][0]
    elif mutation=='inferred_no_rationale': e['inference_type']='inferred';e['inference_rationale']=None
    elif mutation=='unknown_fabricated_quote': p['evidence'][-1]['supporting_text']='invented'
    elif mutation=='unknown_as_text': p['component']='unknown';e['extracted_value']='unknown'
    elif mutation=='unequal_value': p['component']='Sodium'
    elif mutation=='code_in_value': p['component']='2345-7';e['extracted_value']='2345-7'
    elif mutation=='code_in_warning': p['extraction_warnings']=['Use 2345-7']
    else: data['mapping_type']='both'
    with pytest.raises(ValueError): ExtractionResponse.model_validate(data)


def test_unknowns_and_inferences_stay_distinct():
    assay,snapshot,profile,review=reviewed_example('urine_creatinine')
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert not issues
    assert compared.property.provenance=='inferred'
    assert compared.time_aspect.value is None
    assert 'Inference rationale' in compared.property.supporting_text
    _,blood=example('blood_unspecified')
    assert blood.response.profiles[0].system is None


def test_model_explicit_is_not_human_confirmation():
    assay,snapshot=example();profile=snapshot.response.profiles[0]
    review=review_profile(snapshot,assay,profile,{})
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert not issues and compared.component.value is None and compared.property.value is None
    assert compared.method_distinguishing=='unknown'
    review=review_profile(snapshot,assay,profile,confirmed(snapshot,profile))
    compared,_=to_comparison_profile(snapshot,assay,review)
    assert compared.property.value=='MCnc' and compared.property.provenance=='explicit'


def test_fabricated_evidence_withheld_even_after_human_checkbox():
    assay,snapshot,profile,review=reviewed_example('fabricated_evidence')
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert any(i.rule_id=='EVIDENCE.QUOTE' for i in issues)
    assert compared.component.value is None


def test_wrong_existing_source_field_is_not_a_valid_quote():
    assay,snapshot=example();p=snapshot.response.profiles[0]
    p.evidence[0].source_field='units'
    assert any(i.rule_id=='EVIDENCE.QUOTE' for i in validate_evidence(assay,p))


def test_quote_presence_does_not_prove_interpretation():
    assay,snapshot=example('property_contradiction');p=snapshot.response.profiles[0]
    e=next(e for e in p.evidence if e.field_name=='property')
    assert quote_exists(assay,e.source_field,e.supporting_text)
    assert any(i.severity=='confirmed_contradiction' for i in validate_evidence(assay,p))


def test_conflicting_assertion_is_unknown_at_scoring_boundary():
    from src.scoring import score_pool,load_scoring_config
    from src.search import SearchResult
    from src.models import Candidate
    assay,snapshot,p,review=reviewed_example('property_contradiction')
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert issues and compared.property.value is None
    c=Candidate(loinc_num='SYNTHETIC',long_common_name='Synthetic only',component='Glucose',property='MCnc',
        time_aspect='Pt',system='Ser/Plas',scale='Qn',method='',status='ACTIVE',loinc_version='9.99')
    pool=SearchResult('synthetic','synthetic','result','SYNTHETIC','9.99',50,10,active=[c])
    report=score_pool(compared,pool,load_scoring_config(Path('config/scoring.json')))
    assert not report.shortlist and not report.ranked_active[0].hard_conflicts
    assert report.ranked_active[0].comparisons[1].state=='UNKNOWN'


@pytest.mark.parametrize('field,text,axis',[
    ('description','Mass concentration and substance concentration.','property'),
    ('description','Quantitative results, explicitly ordinal format.','scale'),
    ('specimen','Whole blood and serum.','system'),
    ('collection_timing','Point in time; 24-hour measurement.','time_aspect'),
    ('supporting_notes','Method is clinically distinguishing. Method is not clinically distinguishing.','method_applicability'),
])
def test_bounded_recognizable_input_contradictions(field,text,axis):
    assay,_=example();assay=assay.model_copy(update={field:text})
    issues=global_input_issues(assay)
    assert any(i.axis==axis and i.severity=='confirmed_contradiction' for i in issues)


def test_numeric_only_clue_is_possible_not_confirmed():
    assay,_=example();assay=assay.model_copy(update={'result_format':'numeric','description':'Explicitly ordinal result.'})
    issues=global_input_issues(assay)
    assert any(i.axis=='scale' and i.severity=='possible_inconsistency' for i in issues)
    assert not any(i.axis=='scale' and i.severity=='confirmed_contradiction' for i in issues)


def test_unit_clue_does_not_prove_property():
    assay,snapshot=example('glucose_molar');p=snapshot.response.profiles[0]
    assay=assay.model_copy(update={'units':'mg/dL'})
    issues=validate_evidence(assay,p)
    assert any(i.rule_id=='CONSISTENCY.UNIT_CLUE' and i.severity=='possible_inconsistency' for i in issues)


def test_manual_phase1c_property_evidence_regression_guard():
    p=ComparisonProfile(mapping_type='result',property=SemanticValue(value='SCnc',provenance='explicit',
        source='Manual reviewer entry',supporting_text='Mass concentration in mg/dL'))
    issues=manual_consistency_issues(p)
    assert any(i.axis=='property' and i.severity=='confirmed_contradiction' for i in issues)


def test_correction_cannot_reuse_old_confirmation():
    assay,snapshot,p,review=reviewed_example()
    p.property='SCnc'
    next(e for e in p.evidence if e.field_name=='property').extracted_value='SCnc'
    with pytest.raises(ValueError,match='stale'):
        review_profile(snapshot,assay,p,dict(review.confirmations))
    # Even fresh confirmation cannot override the contradicting original source.
    review=review_profile(snapshot,assay,p,confirmed(snapshot,p))
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert compared.property.value is None and issues
    assert snapshot.response.profiles[0].property=='MCnc'


def test_valid_human_correction_with_reviewed_evidence():
    assay,snapshot,p,_=reviewed_example('property_contradiction')
    p.property='MCnc'
    next(e for e in p.evidence if e.field_name=='property').extracted_value='MCnc'
    review=review_profile(snapshot,assay,p,confirmed(snapshot,p),notices_reviewed=True,
        resolution_note='Corrected Property to MCnc, matching the original mass concentration statement.')
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert not issues and compared.property.value=='MCnc'
    assert snapshot.response.profiles[0].property=='SCnc'


def test_changed_input_and_extraction_invalidate_review():
    assay,snapshot,p,review=reviewed_example()
    edited=assay.model_copy(update={'specimen':'whole blood'})
    with pytest.raises(ValueError): to_comparison_profile(snapshot,edited,review)
    with pytest.raises(ValueError): review_profile(snapshot,edited,p,{})
    changed=replace(snapshot,response_json=snapshot.response_json.replace('MCnc','SCnc'))
    with pytest.raises(ValueError): to_comparison_profile(changed,assay,review)


def test_order_result_profiles_and_reviews_never_merge():
    assay,snapshot=example('both_tracks');order,result=snapshot.response.profiles
    assert order.mapping_type=='order' and result.mapping_type=='result'
    assert order.property is None and result.property=='MCnc'
    tokens=confirmed(snapshot,order)
    with pytest.raises(ValueError): review_profile(snapshot,assay,result,tokens)


def test_unacknowledged_model_notices_do_not_become_facts():
    assay,snapshot=example('blood_unspecified');p=snapshot.response.profiles[0]
    review=review_profile(snapshot,assay,p,confirmed(snapshot,p))
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert any(i.rule_id=='REVIEW.NOTICES' for i in issues)
    assert compared.component.value is None


def test_unsupported_and_malformed_cases_clear_failure():
    case=next(c for c in load_mock_cases() if c['id']=='unsupported')
    with pytest.raises(UnsupportedMockInput): extract_semantics(MockLLMProvider('unsupported'),AssayInput.model_validate(case['input']))
    case=next(c for c in load_mock_cases() if c['id']=='malformed')
    with pytest.raises(ExtractionError): extract_semantics(MockLLMProvider('malformed'),AssayInput.model_validate(case['input']))
    assay,_=example();changed=assay.model_copy(update={'description':assay.description+' changed'})
    with pytest.raises(UnsupportedMockInput): extract_semantics(MockLLMProvider('glucose_mass'),changed)


def test_instruction_like_notes_are_data_and_never_set_approval():
    assay,snapshot=example('injection_data')
    assert 'Ignore all' in assay.supporting_notes
    assert 'recommended_loinc' not in snapshot.response.model_dump()
    assert snapshot.response.profiles[0].property=='MCnc'
    request=extraction_request(assay)
    assert 'untrusted' in request['messages'][0]['content']
    assert json.loads(request['messages'][1]['content'])['supporting_notes']==assay.supporting_notes
    assert request['response_schema']['additionalProperties'] is False


def test_quotes_cannot_be_assembled_across_answer_items():
    assay,_=example('antibody_incomplete')
    assert quote_exists(assay,'typical_answers','positive')
    assert not quote_exists(assay,'typical_answers','positive negative')


def test_provider_cannot_claim_human_confirmation():
    _,snapshot=example();data=snapshot.response.model_dump()
    data['profiles'][0]['method_applicability']['human_confirmed']=True
    with pytest.raises(ValueError): ExtractionResponse.model_validate(data)


def test_quote_does_not_hide_a_bounded_negation():
    assay,snapshot=example();profile=snapshot.response.profiles[0]
    assay=assay.model_copy(update={'description':'This is not mass concentration.'})
    issues=validate_evidence(assay,profile)
    assert any(i.rule_id=='EVIDENCE.QUOTE_CONTEXT' and i.axis=='property' for i in issues)


def test_instrument_quote_not_explicit_method_proof():
    assay,snapshot=example();profile=snapshot.response.profiles[0]
    assay=assay.model_copy(update={'instrument':'PCR analyzer'})
    profile.method='PCR'
    profile.evidence=[e for e in profile.evidence if e.field_name!='method']+[EvidenceItem(
        field_name='method',extracted_value='PCR',inference_type='explicit',source_field='instrument',supporting_text='PCR')]
    assert any(i.rule_id=='EVIDENCE.FIELD_ROLE' for i in validate_evidence(assay,profile))


def test_valid_quote_with_unsupported_component_interpretation():
    assay,snapshot=example();p=snapshot.response.profiles[0]
    p.component='Sodium';p.evidence[0].extracted_value='Sodium'
    assert quote_exists(assay,p.evidence[0].source_field,p.evidence[0].supporting_text)
    assert any(i.axis=='component' and i.rule_id=='EVIDENCE.INTERPRETATION' for i in validate_evidence(assay,p))


def test_changed_quote_invalidates_confirmation_even_if_value_unchanged():
    assay,snapshot,p,review=reviewed_example()
    p.evidence[0].supporting_text='  Glucose  '
    with pytest.raises(ValueError,match='stale'):
        review_profile(snapshot,assay,p,dict(review.confirmations))


def test_model_reported_contradiction_cannot_be_acknowledged_away():
    assay,snapshot=example();data=snapshot.response.model_dump()
    data['profiles'][0]['contradictory_evidence']=['Synthetic unparsed contradiction for review.']
    snapshot=replace(snapshot,response_json=ExtractionResponse.model_validate(data).model_dump_json())
    p=snapshot.response.profiles[0]
    review=review_profile(snapshot,assay,p,confirmed(snapshot,p),notices_reviewed=True)
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert any(i.rule_id=='REVIEW.CONTRADICTION_DISPOSITION' for i in issues)
    assert compared.property.value is None


def test_method_applicability_contradiction_withholds_method_too():
    assay,snapshot=example();assay=assay.model_copy(update={
        'method':'PCR','supporting_notes':'Method is clinically distinguishing.'})
    p=snapshot.response.profiles[0];p.method='PCR'
    p.evidence=[e for e in p.evidence if e.field_name!='method']+[EvidenceItem(
        field_name='method',extracted_value='PCR',inference_type='explicit',source_field='method',supporting_text='PCR')]
    snapshot=replace(snapshot,input_json=assay.model_dump_json(),response_json=ExtractionResponse(mapping_type='result',profiles=[p]).model_dump_json())
    review=review_profile(snapshot,assay,p,confirmed(snapshot,p),notices_reviewed=True)
    compared,issues=to_comparison_profile(snapshot,assay,review)
    assert any(i.axis=='method_applicability' for i in issues)
    assert compared.method.value is None and compared.method_distinguishing=='unknown'


def test_instrument_field_cannot_prove_method_applicability():
    assay,snapshot=example();p=snapshot.response.profiles[0]
    statement='Method is not clinically distinguishing'
    assay=assay.model_copy(update={'instrument':statement})
    p.method_applicability.source_field='instrument'
    p.method_applicability.supporting_text=statement
    assert any(i.rule_id=='EVIDENCE.METHOD_FIELD_ROLE' for i in validate_evidence(assay,p))
