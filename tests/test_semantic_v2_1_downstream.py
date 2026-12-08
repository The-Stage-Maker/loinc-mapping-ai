"""Actual V2.1 handoff into MapTo/readiness/writer on isolated SYNTHETIC fixtures."""
import json
from dataclasses import replace
import pytest
from test_search import search_settings
from test_mapto_readiness import mapping,source_report,SOURCE
from test_submission import request_fixture
from src.semantic_extraction_v2_1.providers import development_cases,MockProvider
from src.semantic_extraction_v2_1.service import extract
from src.semantic_extraction_v2_1.review import confirmation,comparison,decision_context
from src.semantic_extraction_v2_1.contracts import Known
from src.human_decision import context_for,DecisionHistory,DecisionInput,Outcome
from src.draft_readiness import ReadinessHistory,DraftFacts
from src.mapto import direct_review
from src.submission import DraftSession,SubmissionError
from src.extraction import fingerprint


def test_v21_review_mapto_readiness_verified_draft_and_stale(request_fixture):
    req=request_fixture;c=development_cases()[0];snap=extract(MockProvider('normal'),c['assay']);profile=snap.response.profiles[0]
    tokens={a:confirmation(snap,profile,a) for a,m in profile.by_axis().items() if isinstance(m,Known)}
    semantic,audit=comparison(snap,c['assay'],'result',tokens,origin='human_review')
    # Exact lookup of a synthetic inactive source for downstream investigation,
    # not a lexical-discovery or final-evaluation claim.
    report=source_report(req.settings,SOURCE,p=semantic);relationships=direct_review(req.settings,report)
    assert not report.shortlist and not relationships.target_report.shortlist
    base=decision_context(snap,c['assay'],'result',tokens,report)
    context=context_for(report,origin='extraction_review',evidence_binding=fingerprint([snap.__dict__,audit]),profile_provenance=base.profile_provenance,
        related_evidence_fingerprint=relationships.evidence_fingerprint,related_evidence_json=relationships.model_dump_json())
    history=DecisionHistory();history.observe(context)
    history.record(context,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='AUTOMATED SYNTHETIC TEST reviewer considered this bounded investigation, not owner or clinical approval.'))
    ready=ReadinessHistory();facts=DraftFacts(local_name=c['assay'].local_name,description=c['assay'].description,units=c['assay'].units)
    ready.approve(context,history,relationships,facts,req.template,req.confirmation)
    req=replace(req,context=context,decisions=history,readiness=ready,mapto=relationships,facts=facts)
    session=DraftSession();material=session.generate(req);data=json.loads(material.companion)
    assert data['profile_origin']['prompt_version'].endswith('v2.1')
    assert not data['submission_ready'] and session.available(req)==material
    # Edits remove the observed context: an old packet/download cannot resurrect.
    history.begin_render();history.end_render()
    with pytest.raises(SubmissionError):session.available(req)
    assert not session.materials
