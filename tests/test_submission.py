"""Synthetic approved inputs; source template changes only on temporary fixture workbooks."""
from dataclasses import replace
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import pytest
from openpyxl import Workbook,load_workbook
from test_search import search_settings
from test_mapto_readiness import mapping,blocked_review,setup_gate,facts,confirmation,source_report,A
from src.draft_readiness import inspect_template,ReadinessHistory
from src.human_decision import context_for,DecisionHistory,DecisionInput,Outcome,ProfileProvenance
from src.mapto import direct_review
from src.submission import DraftRequest,DraftSession,SubmissionError,FIELD_HEADERS,STATUS_HEADER,STATUS_TEXT,save_demonstration


@pytest.fixture
def request_fixture(mapping,monkeypatch):
    r,v=blocked_review(mapping,monkeypatch)
    w=Workbook();w.active.title='Submitter Information';s=w.create_sheet('Submission');w.create_sheet('Example Submission')['A1']='Synthetic example retained, not used as data'
    w.worksheets[0]['A2']='Name';w.worksheets[0]['A4']='Email'
    for col,title in FIELD_HEADERS.items():s[col+'1']=title
    s['AB1']=STATUS_HEADER
    path=mapping.project_root/'SYNTHETIC-input-template.xlsx';w.save(path);w.close()
    monkeypatch.setattr('src.submission.TEMPLATE_SHA256',sha256(path.read_bytes()).hexdigest())
    settings=mapping.model_copy(update={'template_path':path});c,h=setup_gate(r,v)
    t=inspect_template(path);f=facts();a=confirmation();ready=ReadinessHistory();ready.approve(c,h,v,f,t,a)
    return DraftRequest(settings,c,h,ready,v,f,t,a)


def reapprove(req,*,facts=None,context=None,confirmation=None):
    r=replace(req,facts=facts or req.facts,context=context or req.context,confirmation=confirmation or req.confirmation)
    if r.decisions.current(r.context) is None:
        r.decisions.observe(r.context);r.decisions.record(r.context,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='Automated synthetic reviewer considers a protected draft.'))
    r.readiness.approve(r.context,r.decisions,r.mapto,r.facts,r.template,r.confirmation)
    return r


def test_verified_mapping_preservation_and_missing_fields(request_fixture):
    req=request_fixture;before=req.settings.template_path.read_bytes();session=DraftSession();item=session.generate(req)
    assert session.available(req)==item and req.settings.template_path.read_bytes()==before
    w=load_workbook(BytesIO(item.workbook));r=json.loads(item.companion)
    try:
        for f in json.loads(item.packet_json)['fields']:
            assert w['Submission'][f['template_column']+'2'].value==f['value']
        assert w['Submission']['AB2'].value==STATUS_TEXT
        assert w['Submitter Information']['B2'].value is None
    finally:w.close()
    assert not r['submission_ready'] and r['overall_compatibility']=='PARTIAL' and not r['native_excel_verified']
    assert next(x for x in r['fields'] if x['cell']=='AA2')['category']=='intentionally_unknown_non_distinguishing'
    assert next(x for x in r['fields'] if x['cell']=='AB2')['category']=='deterministic'
    assert any(x['cell']=='Submitter Information!B2' for x in r['outstanding_fields'])
    assert all(x['unchanged'] for x in r['verification']['entry_hashes'] if x['entry']!=r['verification']['target_part'])


@pytest.mark.parametrize('change',['track','approval','field','extra_field','context'])
def test_fabricated_or_modified_packets_rejected(request_fixture,change):
    req=request_fixture;p=req.readiness.for_draft(req.context,req.decisions,req.mapto,req.facts,req.template,req.confirmation,settings=req.settings)
    if change=='track':p=p.model_copy(update={'track':'order'})
    elif change=='approval':p=p.model_copy(update={'approval_id':'fabricated'})
    elif change=='context':p=p.model_copy(update={'context_fingerprint':'0'*64})
    elif change=='field':p=p.model_copy(update={'fields':[p.fields[0].model_copy(update={'value':'Synthetic altered'})]+p.fields[1:]})
    else:p=p.model_copy(update={'fields':p.fields+[p.fields[0].model_copy(update={'template_column':'A'})]})
    s=DraftSession()
    with pytest.raises(SubmissionError):s.generate(req,p)
    assert not s.materials


@pytest.mark.parametrize('change',['approval','decision','essential','investigation','mapto','template','scoring'])
def test_stale_downloads_and_generation_blocked(request_fixture,change,tmp_path):
    req=request_fixture;s=DraftSession();s.generate(req)
    if change=='approval':req.readiness.records.clear()
    elif change=='decision':req.decisions.record(req.context,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='More synthetic investigation is required.'))
    elif change=='essential':req=replace(req,facts=req.facts.model_copy(update={'description':''}))
    elif change=='investigation':req=replace(req,confirmation=req.confirmation.model_copy(update={'investigation_reviewed':False}))
    elif change=='mapto':req=replace(req,mapto=req.mapto.model_copy(update={'complete':False}))
    elif change=='template':req.settings.template_path.write_bytes(b'SYNTHETIC changed invalid input')
    else:
        path=tmp_path/'changed-policy.json';data=json.loads(req.settings.scoring_config_path.read_text());data['version']='SYNTHETIC changed';path.write_text(json.dumps(data));req=replace(req,settings=req.settings.model_copy(update={'scoring_config_path':path}))
    with pytest.raises(SubmissionError):s.available(req)
    assert not s.materials
    with pytest.raises(SubmissionError):s.generate(req)


def test_existing_eligible_candidate_blocks_writer(request_fixture):
    req=request_fixture;r=source_report(req.settings,A);v=direct_review(req.settings,r);c=context_for(r,related_evidence_fingerprint=v.evidence_fingerprint);h=DecisionHistory();h.observe(c);h.record(c,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='Automated synthetic reviewer requests investigation.'))
    altered=replace(req,context=c,decisions=h,mapto=v,readiness=ReadinessHistory())
    with pytest.raises(ValueError):altered.readiness.approve(c,h,v,req.facts,req.template,req.confirmation)
    with pytest.raises(SubmissionError):DraftSession().generate(altered)


@pytest.mark.parametrize('value',['=1+1','+SYNTHETIC','-SYNTHETIC','@SYNTHETIC','\t=1+1','  =1+1','Synthetic _x005F_x0041_','  Synthetic α & <β>\nline  '])
def test_literal_and_escape_values_through_actual_guard(request_fixture,value):
    req=reapprove(request_fixture,facts=request_fixture.facts.model_copy(update={'local_name':value}))
    item=DraftSession().generate(req);r=json.loads(item.companion)
    assert r['verification']['cells']['F2']['logical_value']==value
    assert r['verification']['cells']['F2']['type']=='s' and not r['verification']['cells']['F2']['has_formula']


@pytest.mark.parametrize('value',['Synthetic\x00invalid','S'*32768])
def test_invalid_values_withheld_without_truncation(request_fixture,value):
    req=reapprove(request_fixture,facts=request_fixture.facts.model_copy(update={'local_name':value}))
    s=DraftSession()
    with pytest.raises(SubmissionError):s.generate(req)
    assert not s.materials


def test_duplicate_actions_do_not_write_twice(request_fixture,monkeypatch):
    import src.submission as mod
    writer=mod.apply_probe;calls=[]
    def spy(*a,**kw):calls.append(True);return writer(*a,**kw)
    monkeypatch.setattr(mod,'apply_probe',spy);s=DraftSession();first=s.generate(request_fixture)
    assert s.generate(request_fixture)==first and s.available(request_fixture)==first and len(calls)==1


def test_verification_failure_never_publishes(request_fixture,monkeypatch):
    def failed(*a,**kw):raise ValueError('PRIVATE synthetic diagnostic')
    monkeypatch.setattr('src.submission.verify_probe',failed);s=DraftSession()
    with pytest.raises(SubmissionError) as exc:s.generate(request_fixture)
    assert 'PRIVATE' not in str(exc.value) and not s.materials


def test_tampered_retained_bytes_rejected(request_fixture):
    s=DraftSession();item=s.generate(request_fixture)
    s.materials[item.scope]=replace(item,workbook=item.workbook+b'Synthetic altered')
    with pytest.raises(SubmissionError):s.available(request_fixture)
    assert not s.materials


def test_safe_names_no_source_names_and_disk_requires_demo_scope(request_fixture):
    req=reapprove(request_fixture,facts=request_fixture.facts.model_copy(update={'local_name':'../../SYNTHETIC sensitive name'}))
    s=DraftSession();item=s.generate(req)
    assert '/' not in item.filename and 'sensitive' not in item.filename and 'DRAFT' in item.filename
    with pytest.raises(SubmissionError):save_demonstration(item,req,s)


@pytest.mark.parametrize('kind',['reviewed_mock_extraction','reviewed_live_extraction'])
def test_confirmed_extraction_provenance_is_not_manual(request_fixture,kind):
    req=request_fixture;r=json.loads(req.context.report_json)
    provenance=ProfileProvenance(kind=kind,provider='Synthetic simulated extraction origin',prompt_version='synthetic',input_fingerprint='1'*64,extraction_fingerprint='2'*64,confirmation_references={a:'3'*64 for a in ['component','property','time_aspect','system','scale']})
    from src.scoring_models import ScoringReport
    c=context_for(ScoringReport.model_validate(r),profile_provenance=provenance,related_evidence_fingerprint=req.mapto.evidence_fingerprint)
    req=reapprove(req,context=c);item=DraftSession().generate(req);rows=json.loads(item.companion)['fields']
    expected='human_confirmed_mock_fixture' if kind=='reviewed_mock_extraction' else 'human_confirmed_live_ai_extracted'
    assert next(x for x in rows if x['cell']=='V2')['category']==expected
    assert next(x for x in rows if x['cell']=='F2')['category']=='human_entered'


def test_independent_order_and_result_artifacts(request_fixture):
    from test_candidate_review import profile
    req=request_fixture;r=source_report(req.settings,p=profile('order'));v=direct_review(req.settings,r);c,h=setup_gate(r,v);ready=ReadinessHistory();ready.approve(c,h,v,req.facts,req.template,req.confirmation)
    order=replace(req,context=c,decisions=h,mapto=v,readiness=ready)
    s=DraftSession();a=s.generate(req);b=s.generate(order)
    assert a.scope!=b.scope and a.filename!=b.filename and len(s.materials)==2
    assert json.loads(a.companion)['track']=='result' and json.loads(b.companion)['track']=='order'


def test_confirmed_method_and_answers_are_literal_supported_fields(request_fixture):
    from test_candidate_review import profile
    req=request_fixture;r=source_report(req.settings,p=profile(method='IA'));v=direct_review(req.settings,r);c,h=setup_gate(r,v)
    f=req.facts.model_copy(update={'typical_answers':['Synthetic numeric example 1','Synthetic numeric example 2']})
    ready=ReadinessHistory();ready.approve(c,h,v,f,req.template,req.confirmation)
    revised=replace(req,context=c,decisions=h,mapto=v,facts=f,readiness=ready)
    report=json.loads(DraftSession().generate(revised).companion)
    assert report['verification']['cells']['AA2']['logical_value']=='IA'
    assert report['verification']['cells']['N2']['logical_value']=='Synthetic numeric example 1; Synthetic numeric example 2'


def test_old_stale_approval_does_not_invalidate_new_current_approval(request_fixture):
    from src.scoring_models import ScoringReport
    req=request_fixture;s=DraftSession();old=s.generate(req)
    c=context_for(ScoringReport.model_validate_json(req.context.report_json),evidence_binding='Synthetic revised confirmation binding',related_evidence_fingerprint=req.mapto.evidence_fingerprint)
    revised=reapprove(req,context=c);new=s.generate(revised)
    assert new.filename!=old.filename and revised.readiness.records[0].state=='stale' and revised.readiness.records[-1].state=='current'
    assert s.available(revised)==new


def test_revoked_during_verification_is_not_downloadable(request_fixture,monkeypatch):
    import src.submission as mod
    req=request_fixture;s=DraftSession();s.generate(req);verify=mod.verify_probe
    def revoke(*a,**kw):
        req.decisions.record(req.context,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='Automated synthetic revocation during verification.'))
        return verify(*a,**kw)
    monkeypatch.setattr(mod,'verify_probe',revoke)
    with pytest.raises(SubmissionError):s.available(req)
    assert not s.materials


def test_symlink_runtime_cannot_escape_project(request_fixture,tmp_path):
    from src.scoring_models import ScoringReport
    req=request_fixture;c=context_for(ScoringReport.model_validate_json(req.context.report_json),origin='synthetic_demo',related_evidence_fingerprint=req.mapto.evidence_fingerprint)
    req=reapprove(req,context=c);runtime=req.settings.project_root/'runtime';outside=tmp_path/'outside';outside.mkdir()
    runtime.symlink_to(outside,target_is_directory=True)
    s=DraftSession();item=s.generate(req)
    with pytest.raises(SubmissionError):save_demonstration(item,req,s)
    assert not list(outside.iterdir())


def test_no_ai_or_network_dependency_in_generation(request_fixture,monkeypatch):
    import socket
    def forbidden(*a,**kw):raise AssertionError('No network allowed')
    monkeypatch.setattr(socket,'create_connection',forbidden)
    monkeypatch.setattr('src.llm.openai_provider.OpenAIProvider.extract_semantics',forbidden)
    assert DraftSession().generate(request_fixture).workbook
