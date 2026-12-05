"""Isolated synthetic relationship and readiness edges; official artifacts are never mutated."""
import csv
from pathlib import Path
import pytest
from test_search import search_settings,_write
from test_candidate_review import profile
from src.loinc_db import build_database,sha256_file
from src.mapto import direct_review,validate_binding
from src.scoring import score_pool,load_scoring_config
from src.search import search_candidates,SearchResult
from src.human_decision import DecisionHistory,DecisionInput,Outcome,context_for
from src.draft_readiness import (DraftFacts,InvestigationConfirmation,TemplateInspection,
    ReadinessHistory,assess_readiness)

A='900000001-0';B='900000002-0';SOURCE='900000003-0';TRIAL='900000006-0';NONE='900000007-0';CHAIN='900000009-0'


@pytest.fixture
def mapping(search_settings):
    s=search_settings
    with (s.source_dir/'Loinc.csv').open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    for row in rows:
        row.update(COMPONENT='Glucose',PROPERTY='MCnc',TIME_ASPCT='Pt',SYSTEM='Ser/Plas',SCALE_TYP='Qn',METHOD_TYP='')
    rows[1]['PROPERTY']='SCnc'
    _write(s.source_dir/'Loinc.csv',rows)
    _write(s.source_dir/'MapTo.csv',[{'LOINC':SOURCE,'MAP_TO':code,'COMMENT':'  Synthetic relationship β; not equivalence  '} for code in [A,B,TRIAL]]+
        [{'LOINC':TRIAL,'MAP_TO':CHAIN,'COMMENT':'Synthetic chain; do not traverse'}])
    build_database(s)
    return s.model_copy(update={'scoring_config_path':Path('config/scoring.json').resolve()})


def source_report(s,code=SOURCE,p=None):
    p=p or profile()
    return score_pool(p,search_candidates(s,code,p.mapping_type,mode='code'),load_scoring_config(s.scoring_config_path))


def blocked_review(s,monkeypatch):
    # Rebuild temporary SYNTHETIC fixtures only, never official data.
    _write(s.source_dir/'MapTo.csv',[{'LOINC':SOURCE,'MAP_TO':B,'COMMENT':'Synthetic incompatible Property target'}])
    build_database(s)
    r=source_report(s);v=direct_review(s,r);return r,v


def setup_gate(r,v):
    context=context_for(r,related_evidence_fingerprint=v.evidence_fingerprint);history=DecisionHistory();history.observe(context)
    history.record(context,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='Reviewed this bounded synthetic investigation; draft preparation warrants consideration.'))
    return context,history


def facts():return DraftFacts(local_name='Synthetic glucose test',description='Synthetic result assay with explicitly supported core semantics.',units='mg/dL')
def confirmation():return InvestigationConfirmation(investigation_reviewed=True,mapto_reviewed=True,draft_appropriate=True,rationale='Available synthetic investigation supports preparing a protected draft.')
def template():return TemplateInspection(sha256='0'*64,sheets=['Synthetic template'],submission_headers={'F':'Local Test Name'},header_comments={},submitter_fields={},named_ranges={},formula_cells=[])


def test_readonly_direction_multiple_targets_outside_pool_and_no_chain(mapping):
    before=sha256_file(mapping.db_path);r=source_report(mapping);v=direct_review(mapping,r);validate_binding(r,v)
    assert len(v.relationships)==3 and {x.target.loinc_num for x in v.relationships}=={A,B,TRIAL}
    assert all(x.source.loinc_num==SOURCE and not x.target_in_original_pool for x in v.relationships)
    assert CHAIN not in {x.candidate.loinc_num for x in v.target_report.ranked_active}
    assert v.relationships[0].official_fields['COMMENT']=='  Synthetic relationship β; not equivalence  '
    scores={x.candidate.loinc_num:x for x in v.target_report.ranked_active+v.target_report.other_status}
    assert scores[A].eligible_for_shortlist and scores[A].weighted_score==92
    assert not scores[B].eligible_for_shortlist and scores[B].weighted_score==72 and scores[B].hard_conflicts
    assert not scores[TRIAL].eligible_for_shortlist
    assert r.other_status[0].weighted_score==92 and not r.shortlist  # source status never inherited
    assert sha256_file(mapping.db_path)==before
    assert not direct_review(mapping,source_report(mapping,A)).relationships  # no reverse lookup


def test_zero_relationship_and_target_already_present(mapping):
    v=direct_review(mapping,source_report(mapping,NONE));assert not v.relationships and v.sources_without_relationship==[NONE]
    # Original pool explicitly includes active target and non-ACTIVE source.
    p=profile();source=search_candidates(mapping,SOURCE,'result',mode='code').inactive[0]
    target=search_candidates(mapping,A,'result',mode='code').active[0]
    pool=SearchResult('Synthetic combined pool','Synthetic combined pool','result','SYNTHETIC','9.99',50,10,active=[target],inactive=[source])
    v=direct_review(mapping,score_pool(p,pool,load_scoring_config(mapping.scoring_config_path)))
    assert next(x for x in v.relationships if x.target.loinc_num==A).target_in_original_pool


def test_relationship_bound_fails_closed_and_not_truncated(mapping,monkeypatch):
    monkeypatch.setattr('src.mapto.MAX_RELATIONSHIPS',2)
    with pytest.raises(ValueError,match='bound'):direct_review(mapping,source_report(mapping))


def test_independent_target_acceptance_requires_same_human_guards(mapping):
    v=direct_review(mapping,source_report(mapping));c=context_for(v.target_report,origin='synthetic_mapto',related_evidence_fingerprint=v.evidence_fingerprint)
    h=DecisionHistory();h.observe(c);assert not h.records
    with pytest.raises(ValueError):h.record(c,DecisionInput(outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,candidate_code=B,human_confirmed=True,rationale='Synthetic conflict must remain excluded.'))
    d=h.record(c,DecisionInput(outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,candidate_code=A,human_confirmed=True,rationale='Automated synthetic reviewer confirms independently supported evidence.'))
    assert d.selected_candidate.weighted_score==92 and not d.submission_ready


def test_readiness_and_phase4_packet_unknown_optional_method(mapping,monkeypatch):
    r,v=blocked_review(mapping,monkeypatch);c,h=setup_gate(r,v);f=facts();t=template();a=confirmation();store=ReadinessHistory()
    check=assess_readiness(c,h,v,f,t,a);assert check.draft_preparation_allowed and not check.submission_ready
    with pytest.raises(ValueError):store.for_draft(c,h,v,f,t,a,settings=mapping)
    first=store.approve(c,h,v,f,t,a);assert store.approve(c,h,v,f,t,a)==first and len(store.records)==1
    monkeypatch.setattr('src.draft_readiness.inspect_template',lambda _:t)
    packet=store.for_draft(c,h,v,f,t,a,settings=mapping)
    method=next(x for x in packet.fields if x.template_column=='AA')
    assert method.value is None and method.provenance=='unknown'
    assert packet.draft_only and not packet.submission_ready and not list(mapping.project_root.glob('output/*.xlsx'))


@pytest.mark.parametrize('change',['missing_property','inferred_property','unknown_method_applicability','distinguishing_method_unknown','name','description','units','contradictory_units'])
def test_essential_readiness_blocks(mapping,monkeypatch,change):
    from src.scoring_models import SemanticValue
    r,v=blocked_review(mapping,monkeypatch);p=r.profile;f=facts()
    if change=='missing_property':p=p.model_copy(update={'property':SemanticValue()})
    elif change=='inferred_property':p=p.model_copy(update={'property':p.property.model_copy(update={'provenance':'inferred'})})
    elif change=='unknown_method_applicability':p=p.model_copy(update={'method_distinguishing':'unknown'})
    elif change=='distinguishing_method_unknown':p=p.model_copy(update={'method_distinguishing':'yes'})
    elif change in {'name','description','units'}:f=f.model_copy(update={ {'name':'local_name'}.get(change,change):''})
    else:f=f.model_copy(update={'units':'mmol/L'})
    r=source_report(mapping,p=p);v=direct_review(mapping,r);c,h=setup_gate(r,v)
    assert any('ESSENTIAL_INFORMATION_MISSING' in x for x in assess_readiness(c,h,v,f,template(),confirmation()).blockers)


@pytest.mark.parametrize('change',['investigation','mapto','confirmation','rationale','human_decision','eligible_target','nonactive_target','no_lookup','no_template'])
def test_other_readiness_blocks(mapping,monkeypatch,change):
    r,v=blocked_review(mapping,monkeypatch);a=confirmation();t=template()
    if change=='eligible_target':
        _write(mapping.source_dir/'MapTo.csv',[{'LOINC':SOURCE,'MAP_TO':A,'COMMENT':'Synthetic eligible target'}]);build_database(mapping);r=source_report(mapping);v=direct_review(mapping,r)
    if change=='nonactive_target':
        _write(mapping.source_dir/'MapTo.csv',[{'LOINC':SOURCE,'MAP_TO':TRIAL,'COMMENT':'Synthetic unresolved status'}]);build_database(mapping);r=source_report(mapping);v=direct_review(mapping,r)
    c,h=setup_gate(r,v)
    if change=='investigation':a=a.model_copy(update={'investigation_reviewed':False})
    elif change=='mapto':a=a.model_copy(update={'mapto_reviewed':False})
    elif change=='confirmation':a=a.model_copy(update={'draft_appropriate':False})
    elif change=='rationale':a=a.model_copy(update={'rationale':'ok'})
    elif change=='human_decision':h.record(c,DecisionInput(outcome=Outcome.INVESTIGATE_FURTHER,rationale='Additional synthetic investigation remains necessary.'))
    elif change=='no_lookup':v=None
    elif change=='no_template':t=None
    check=assess_readiness(c,h,v,facts(),t,a);assert not check.draft_preparation_allowed and check.blockers


def test_existing_ordinary_candidate_blocks_even_without_mapto(mapping):
    r=source_report(mapping,A);v=direct_review(mapping,r);c,h=setup_gate(r,v)
    assert any(x.startswith('EXISTING_ELIGIBLE_CANDIDATE') for x in assess_readiness(c,h,v,facts(),template(),confirmation()).blockers)


def test_stale_context_and_facts_and_track_specific_approvals(mapping,monkeypatch):
    r,v=blocked_review(mapping,monkeypatch);c,h=setup_gate(r,v);store=ReadinessHistory();f=facts();t=template();a=confirmation()
    store.approve(c,h,v,f,t,a);monkeypatch.setattr('src.draft_readiness.inspect_template',lambda _:t)
    with pytest.raises(ValueError):store.for_draft(c,h,v,f.model_copy(update={'description':'Changed synthetic description'}),t,a,settings=mapping)
    assert store.records[0].state=='stale'
    order=source_report(mapping,p=profile('order'));ov=direct_review(mapping,order);oc=context_for(order,related_evidence_fingerprint=ov.evidence_fingerprint);h.observe(oc)
    h.record(oc,DecisionInput(outcome=Outcome.CONSIDER_NEW_TERM,rationale='Synthetic order investigation is independently considered.'))
    assert oc.context_fingerprint!=c.context_fingerprint
    with pytest.raises(ValueError):store.for_draft(oc,h,ov,f,t,a,settings=mapping)
    store.approve(c,h,v,f,t,a);h.begin_render();h.end_render();store.synchronize(h)
    assert all(x.state=='stale' for x in store.records)


def test_mapto_change_invalidates_parent_and_prevents_old_packet(mapping,monkeypatch):
    r,v=blocked_review(mapping,monkeypatch);c,h=setup_gate(r,v);store=ReadinessHistory();store.approve(c,h,v,facts(),template(),confirmation())
    _write(mapping.source_dir/'MapTo.csv',[{'LOINC':SOURCE,'MAP_TO':B,'COMMENT':'Changed synthetic official evidence'}]);build_database(mapping)
    new=direct_review(mapping,r);nc=context_for(r,related_evidence_fingerprint=new.evidence_fingerprint);h.observe(nc);store.synchronize(h)
    assert h.records[0].state=='stale' and store.records[0].state=='stale'
    with pytest.raises(ValueError):assess_readiness(c,h,new,facts(),template(),confirmation())


def test_legitimate_nonapplicable_units_and_no_direct_relationship(mapping):
    r=source_report(mapping,NONE);v=direct_review(mapping,r);c,h=setup_gate(r,v)
    f=facts().model_copy(update={'units':'','units_not_applicable':True,'units_explanation':'Synthetic measurement is explicitly unit independent.'})
    # Supported non-applicability, not guessed units. Does not authorize actual submission.
    check=assess_readiness(c,h,v,f,template(),confirmation());assert check.draft_preparation_allowed


@pytest.mark.parametrize('change',['template','relationships','policy','missing_template'])
def test_phase4_guard_rechecks_sources_after_approval(mapping,monkeypatch,change):
    import json
    r,v=blocked_review(mapping,monkeypatch);c,h=setup_gate(r,v);f=facts();t=template();a=confirmation();store=ReadinessHistory();store.approve(c,h,v,f,t,a)
    monkeypatch.setattr('src.draft_readiness.inspect_template',lambda _:t)
    if change=='template':monkeypatch.setattr('src.draft_readiness.inspect_template',lambda _:t.model_copy(update={'sha256':'1'*64}))
    elif change=='missing_template':
        def missing(_):raise OSError('Synthetic missing file')
        monkeypatch.setattr('src.draft_readiness.inspect_template',missing)
    elif change=='relationships':
        _write(mapping.source_dir/'MapTo.csv',[]);build_database(mapping)
    else:
        path=mapping.project_root/'synthetic-scoring.json';d=json.loads(Path('config/scoring.json').read_text());d['version']='synthetic-changed-policy';path.write_text(json.dumps(d));mapping=mapping.model_copy(update={'scoring_config_path':path})
    with pytest.raises(ValueError):store.for_draft(c,h,v,f,t,a,settings=mapping)
    assert store.records[0].state=='stale'


def test_unresolved_ordinary_relationship_and_existing_interface(mapping):
    from src.human_decision import new_term_readiness
    r=source_report(mapping,A,p=profile(system='Unsupported synthetic fraction'))
    v=direct_review(mapping,r);c,h=setup_gate(r,v)
    check=new_term_readiness(c,history=h,review=v,facts=facts(),template=template(),confirmation=confirmation())
    assert check.assessed and not check.draft_preparation_allowed
    assert any(x.startswith('INVESTIGATION_REQUIRED') for x in check.blockers)


def test_related_snapshot_fingerprint_cannot_be_silently_changed(mapping):
    v=direct_review(mapping,source_report(mapping))
    with pytest.raises(ValueError):context_for(source_report(mapping),related_evidence_fingerprint=v.evidence_fingerprint,related_evidence_json='{}')
