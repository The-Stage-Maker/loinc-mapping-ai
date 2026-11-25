"""Synthetic semantic inputs; no claim of a correct official mapping."""
import pytest
from pydantic import ValidationError

from src.models import (AssayInput, AssaySemanticProfile, CandidateReview,
                        EvidenceItem, SemanticProfiles)


def test_input_and_independent_defaults():
    first = AssayInput(local_name='Synthetic assay', mapping_type='both', description='Synthetic only')
    second = AssayInput(local_name='Another synthetic assay', mapping_type='result', description='Synthetic only')
    first.typical_answers.append('Synthetic answer')
    assert second.typical_answers == []
    assert first.specimen is None


@pytest.mark.parametrize('change', [
    {'local_name': '   '}, {'mapping_type': 'combined'}, {'description': 42},
    {'unexpected_field': 'forbidden'},
])
def test_invalid_input_rejected(change):
    values = dict(local_name='Synthetic assay', mapping_type='result', description='Synthetic only')
    with pytest.raises(ValidationError):
        AssayInput(**(values | change))


def test_both_requires_separate_profiles():
    profiles = [AssaySemanticProfile(mapping_type=track) for track in ['order', 'result']]
    result = SemanticProfiles(mapping_type='both', profiles=profiles)
    assert result.profiles[0].method is None
    assert SemanticProfiles.model_validate_json(result.model_dump_json()) == result


@pytest.mark.parametrize('tracks', [['order'], ['order', 'order'], ['result', 'result']])
def test_both_rejects_incomplete_or_duplicate_tracks(tracks):
    with pytest.raises(ValidationError):
        SemanticProfiles(mapping_type='both', profiles=[
            AssaySemanticProfile(mapping_type=track) for track in tracks])


def test_single_track_rejects_opposite():
    with pytest.raises(ValidationError):
        SemanticProfiles(mapping_type='order', profiles=[AssaySemanticProfile(mapping_type='result')])


def test_explicit_evidence_has_source():
    evidence = EvidenceItem(field_name='system', extracted_value='Synthetic specimen',
                            source_field='specimen', supporting_text='Synthetic specimen',
                            inference_type='explicit')
    assert evidence.inference_type == 'explicit'


@pytest.mark.parametrize('values', [
    dict(field_name='system', inference_type='explicit', extracted_value='Synthetic specimen'),
    dict(field_name='system', inference_type='unknown', extracted_value='Synthetic specimen'),
    dict(field_name='invalid_axis', inference_type='unknown'),
])
def test_invalid_evidence(values):
    with pytest.raises(ValidationError):
        EvidenceItem(**values)


def test_human_review_cannot_be_disabled():
    with pytest.raises(ValidationError):
        CandidateReview(outcome='REVIEW_REQUIRED', reviewer_summary='Synthetic review',
                        requires_human_review=False)


def test_recommended_code_must_be_a_candidate():
    with pytest.raises(ValidationError):
        CandidateReview(outcome='DEFENSIBLE_CANDIDATE', reviewer_summary='Synthetic only',
                        recommended_loinc='SYNTHETIC-NOT-AN-OFFICIAL-CODE')


def test_no_match_has_no_recommendation():
    result = CandidateReview(outcome='NO_DEFENSIBLE_MATCH',
                             reviewer_summary='No defensible match was found')
    assert result.recommended_loinc is None
    assert result.requires_human_review
