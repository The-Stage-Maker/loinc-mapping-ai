"""Synthetic review subjects, never gold labels; existing deterministic policy reused."""
from dataclasses import replace
from pathlib import Path
import socket

import pytest

from src.config import load_settings
from src.models import AssayInput
from src.web_sources.existing_mapping import investigate
from src.web_sources.parser import prepare_html
from src.web_sources.adapter import adapt, verify_packet
from src.web_sources.contracts import SourceError
from test_scoring import profile, candidate, pool
from test_web_sources import document, packet


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(*args,**kwargs):raise AssertionError('Network prohibited')
    monkeypatch.setattr(socket.socket,'connect',refuse)
    monkeypatch.setattr(socket,'getaddrinfo',refuse)


def test_appropriate_published_mapping_retention_is_successful_review(monkeypatch):
    import src.web_sources.existing_mapping as service
    def lookup(settings, code, track, *, mode):
        assert code=='2345-7' and track=='result' and mode=='code'
        # Clearly synthetic terminology fixture, not a claimed official definition.
        return pool(candidate(loinc_num=code))
    monkeypatch.setattr(service,'search_candidates',lookup)
    result=investigate(load_settings(),document('existing'),0,component=None,track='result',
                       reviewed_profile=profile(),independent_evidence_binding='AUTOMATED_TEST_ONLY')
    assert result.findings==('AGREEMENT_FOR_HUMAN_REVIEW',)
    assert result.comparison.shortlist[0].weighted_score==92
    assert result.retained_mapping_is_valid_outcome and result.requires_human_review
    assert result.assigned_code is None and result.replacement_code is None


@pytest.mark.parametrize('changes,status,expected', [
    ({'property':'SCnc'},'ACTIVE','CONFIRMED_SEMANTIC_CONFLICT'),
    ({'system':None},'ACTIVE','INSUFFICIENT_EVIDENCE_OR_UNRESOLVED_COMPATIBILITY'),
    ({},'DEPRECATED','NON_ACTIVE'),
    ({},'DISCOURAGED','NON_ACTIVE'),
])
def test_existing_review_conflict_insufficient_nonactive(monkeypatch,changes,status,expected):
    import src.web_sources.existing_mapping as service
    monkeypatch.setattr(service,'search_candidates',lambda *a,**k:pool(candidate(loinc_num='2345-7',status=status)))
    result=investigate(load_settings(),document('existing'),0,component=None,track='result',
                       reviewed_profile=profile(**changes),independent_evidence_binding='AUTOMATED_TEST_ONLY')
    assert expected in result.findings and not result.comparison.shortlist
    assert result.assigned_code is result.replacement_code is None
    if expected=='CONFIRMED_SEMANTIC_CONFLICT':
        assert any(c.rule_id=='PROP.MCNC_SCNC' for c in result.comparison.ranked_active[0].hard_conflicts)


def test_components_cannot_inherit_other_code(monkeypatch):
    import src.web_sources.existing_mapping as service
    monkeypatch.setattr(service,'search_candidates',lambda *a,**k:pytest.fail('Wrong component must not search'))
    with pytest.raises(SourceError,match='component'):
        investigate(load_settings(),document('components'),0,component='Sodium',track='result',
                    reviewed_profile=profile(),independent_evidence_binding='AUTOMATED_TEST_ONLY')


def test_unknown_membership_not_semantic_mismatch(monkeypatch):
    import src.web_sources.existing_mapping as service
    monkeypatch.setattr(service,'search_candidates',lambda *a,**k:pool())
    result=investigate(load_settings(),document('existing'),0,component=None,track='result',
                       reviewed_profile=profile(),independent_evidence_binding='AUTOMATED_TEST_ONLY')
    assert result.findings==('NOT_IN_LOCAL_RELEASE',) and result.official is None


def test_actual_official_definition_is_separate_readonly_investigation():
    settings=load_settings()
    if not settings.db_path.exists():pytest.skip('Official local database unavailable')
    result=investigate(settings,document('existing'),0,component=None,track='result',
                       reviewed_profile=profile(),independent_evidence_binding='AUTOMATED_TEST_ONLY_NOT_OWNER_APPROVAL')
    c=result.official
    assert (c.loinc_num,c.component,c.property,c.time_aspect,c.system,c.scale,c.method,c.status,c.loinc_version)==(
        '2345-7','Glucose','MCnc','Pt','Ser/Plas','Qn','','ACTIVE','2.83')
    assert c.long_common_name and c.order_obs
    # This is integration evidence for official lookup, not validation of a real laboratory mapping.
    assert result.findings==('AGREEMENT_FOR_HUMAN_REVIEW',)
    imported=packet(document('existing'))
    assert '2345-7' not in imported.input_json and c.long_common_name not in imported.input_json


def test_adapter_receipt_stale_edits_and_existing_review_workflow_compatibility():
    from src.final_review.service import manual_snapshot,start,edit,evidence
    imported=packet(document())
    assay=verify_packet(imported)
    review=start(manual_snapshot(assay),manual=True)
    changed=edit(review,'result','component',state='known',value='Glucose',source_field='description',
                 quote='Glucose mass concentration in serum or plasma.',rationale='AUTOMATED TEST source-supported value')
    checked,findings,blocked,global_failure=evidence(changed,'result')
    assert not global_failure and next(r.meaning.value for r in checked.readings if r.axis=='component')=='Glucose'
    # No provider execution, approval or six-axis inference in the source adapter.
    modified=AssayInput.model_validate_json(imported.input_json).model_copy(update={'description':'Different source'})
    with pytest.raises(SourceError):
        verify_packet(replace(imported,input_json=modified.model_dump_json()))
