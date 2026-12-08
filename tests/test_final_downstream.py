"""Phase6 policy through synthetic MapTo/readiness/workbook guards; no official writes."""
import json
from dataclasses import replace
import pytest
from test_search import search_settings
from test_mapto_readiness import mapping,source_report,SOURCE
from test_submission import request_fixture
from test_final_review import case,confirm,investigate
from src.final_review import service as s
from src.mapto import direct_review
from src.human_decision import context_for,DecisionHistory,DecisionInput,Outcome
from src.draft_readiness import ReadinessHistory,DraftFacts
from src.submission import DraftSession,SubmissionError
from src.extraction import fingerprint


def test_human_review_mapto_verified_draft_stale(request_fixture):
    req=request_fixture;c,r=case();tokens=confirm(r);actions=investigate(r)
    comp,audit=s.comparison(r,'result',tokens,actions)
    report=source_report(req.settings,SOURCE,p=comp);links=direct_review(req.settings,report)
    assert links.relationships and not links.target_report.shortlist
    result={'review':r,'report':report,'confirmations':tokens,'investigations':actions}
    ready,_=s.for_downstream(result)
    context=context_for(ready,origin='extraction_review',evidence_binding=fingerprint(audit),profile_provenance=s.provenance(result),related_evidence_fingerprint=links.evidence_fingerprint,related_evidence_json=links.model_dump_json())
    history=DecisionHistory();history.observe(context)
    history.record(context,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='AUTOMATED TEST human investigation of isolated synthetic source, not owner approval.'))
    facts=DraftFacts(local_name=c['assay'].local_name,description=c['assay'].description,units=c['assay'].units)
    store=ReadinessHistory();store.approve(context,history,links,facts,req.template,req.confirmation)
    req=replace(req,context=context,decisions=history,readiness=store,mapto=links,facts=facts)
    session=DraftSession();item=session.generate(req);assert not json.loads(item.companion)['submission_ready']
    history.begin_render();history.end_render()
    with pytest.raises(SubmissionError):session.available(req)
    assert not session.materials


def test_no_downstream_context_while_concern_unresolved(request_fixture):
    c,r=case();result=s.search(r,request_fixture.settings,'result',confirm(r),{})
    with pytest.raises(ValueError):s.for_downstream(result)
