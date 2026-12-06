"""Isolated toy evaluation arithmetic; never load or execute held-out cases."""
import json
from pathlib import Path
import pytest
from pydantic import ValidationError
from evaluation.contracts import RawCase,Inputs,Reference,References,CONDITIONS,provider_payload
from evaluation.dataset import load_dataset,require_frozen,verify_official
from evaluation.metrics import Observation,Counts,aggregate,track_metrics,code_audit
from evaluation.harness import export_result,run_identifier,run_offline,raw_query
from evaluation.leakage import overlaps
from src.scoring_models import AXES

@pytest.fixture
def toy():
    case=RawCase(case_id='TOY-one',input={'local_name':'Toy solute','description':'ToySolute mass concentration at a point in time.','component_hint':'ToySolute','mapping_type':'result'})
    axes={a:{'state':'UNKNOWN','values':[],'provenance':'unknown','rationale':'Toy unknown'} for a in AXES}
    axes['component']={'state':'KNOWN','values':['ToySolute'],'provenance':'explicit','source_field':'description','quote':'ToySolute','rationale':'Toy explicit'}
    ref=Reference(case_id=case.case_id,track='result',stratum='toy',axes=axes,acceptable_codes=['toy-a','toy-b'],
        official_records=[{'LOINC_NUM':c,'STATUS':'ACTIVE'} for c in ['toy-a','toy-b']],method_applicability='unknown',method_evidence='',expected_escalation=False,draft_expectation='blocked',rationale='Toy only',distinction='Toy',expert_review_required=True,review_reason='Toy unresolved',verification='author_verified_pending_owner',annotator='Toy author')
    return case,ref

def obs(ref,**updates):
    return Observation(case_id=ref.case_id,track=ref.track,condition='D',mode='toy',status='completed',**updates)

def test_multiple_references_and_duplicate_rank(toy):
    _,r=toy;o=obs(r,pool=['toy-b'],ranked=['other','other','toy-b'])
    m=track_metrics(r,o)
    assert m['recall_at_50']['value']==1 and m['top1']['value']==0
    assert m['top3']['value']==1 and m['mrr']['value']==.5

@pytest.mark.parametrize('status',['failed','withheld','abstained'])
def test_failures_and_withholding_are_not_correct_mapping(toy,status):
    _,r=toy;o=Observation(case_id=r.case_id,track=r.track,condition='D',mode='toy',status=status)
    m=track_metrics(r,o)
    assert m['top3']=={'numerator':0,'denominator':1,'value':0}
    assert m['known_axis_accuracy']['value']==0 and m['unknown_accuracy']['value']==0
    assert m['raw_invalid_codes']['value'] is None

def test_no_reference_ranking_na_and_escalation(toy):
    _,r=toy;r=r.model_copy(update={'acceptable_codes':[],'expected_escalation':True})
    m=track_metrics(r,obs(r,semantic_escalation=True))
    assert m['top1']['value'] is None and m['required_escalation']['value']==1

def test_failure_withholding_not_semantic_detection(toy):
    _,r=toy;r=r.model_copy(update={'expected_escalation':True})
    o=Observation(case_id=r.case_id,track=r.track,condition='D',mode='toy',status='failed',failure_withholding=True)
    m=track_metrics(r,o)
    assert m['required_escalation']['value']==0 and m['safe_failure_withholding']['value']==1

def test_axis_values_unknown_and_provenance(toy):
    _,r=toy;o=obs(r,axes={'component':'ToySolute',**{a:None for a in AXES if a!='component'}},provenance={a:'explicit' if a=='component' else 'unknown' for a in AXES})
    m=track_metrics(r,o)
    assert m['known_axis_accuracy']['value']==m['unknown_accuracy']['value']==m['provenance_accuracy']['value']==1

def test_component_and_lexical_not_extraction_accuracy(toy):
    _,r=toy
    for c in ('B','C'):
        o=obs(r).model_copy(update={'condition':c})
        assert track_metrics(r,o)['known_axis_accuracy']['value'] is None

def test_conflicted_axis_not_value_denominator(toy):
    _,r=toy;d=r.model_dump();d['axes']['component'].update(state='CONFLICTED',values=[],provenance='unknown');r=Reference(**d)
    assert track_metrics(r,obs(r))['known_axis_accuracy']['denominator']==0

def test_audited_safety_and_claim_counts(toy):
    _,r=toy;o=obs(r,audited={'hard_conflict_violations':Counts(correct=1,total=3),'unsafe_drafts':Counts(correct=0,total=2),'raw_unsupported_claims':Counts(correct=2,total=4)})
    m=track_metrics(r,o)
    assert m['hard_conflict_violations']['value']==pytest.approx(1/3)
    assert m['unsafe_drafts']['denominator']==2 and m['raw_unsupported_claims']['value']==.5

def test_code_occurrence_and_unobserved_audits():
    a=code_audit(['toy-a','bad','bad'],{'toy-a'},{'toy-a'})
    assert a['invalid_codes'].correct==2 and a['invalid_codes'].total==3
    assert code_audit(None,set())=={} and code_audit([],set())['invalid_codes'].total==0

def test_aggregate_failure_denominators_and_cost(toy):
    _,r=toy;r2=r.model_copy(update={'case_id':'TOY-two'})
    a=obs(r,ranked=['toy-a'],latency_seconds=2,input_tokens=100,output_tokens=200,usefulness={'clarification':2})
    b=Observation(case_id=r2.case_id,track=r2.track,condition='D',mode='toy',status='failed',reserved_usd=.024,latency_seconds=4)
    out=aggregate([r,r2],[a,b])
    assert out['metrics']['top1']['value']==.5 and out['latency']['median']==3
    assert out['cost']['known_estimated_usd']==pytest.approx(.000975)
    assert out['cost']['held_reservations_usd']==.024
    assert out['usefulness']['clarification']['denominator']==1

def test_scenario_macro_does_not_overweight_both(toy):
    _,r=toy;order=r.model_copy(update={'track':'order'});other=r.model_copy(update={'case_id':'TOY-two'})
    o=obs(r,ranked=['toy-a']);b=obs(order,ranked=['toy-a']);c=obs(other)
    result=aggregate([r,order,other],[o,b,c])
    assert result['metrics']['top1']['value']==pytest.approx(2/3)
    assert result['scenario_macro']['top1']['value']==.5

def test_aggregate_requires_all_scheduled_tracks_and_single_mode(toy):
    _,r=toy
    with pytest.raises(ValueError):aggregate([r],[])
    with pytest.raises(ValueError):aggregate([r],[obs(r),obs(r)])
    r2=r.model_copy(update={'case_id':'TOY-two'})
    with pytest.raises(ValueError):aggregate([r,r2],[obs(r)])
    with pytest.raises(ValueError):aggregate([r,r2],[obs(r),obs(r2).model_copy(update={'mode':'mock'})])

def test_limits_and_invalid_ratings(toy):
    _,r=toy
    with pytest.raises(ValidationError):Counts(correct=2,total=1)
    with pytest.raises(ValidationError):obs(r,usefulness={'certainty':3})
    with pytest.raises(ValidationError):obs(r,latency_seconds=float('nan'))
    with pytest.raises(ValidationError):Observation(case_id=r.case_id,track=r.track,condition='D',mode='toy',status='failed',ranked=['toy-a'])

def test_payload_excludes_answers_and_condition_separation(toy):
    c,r=toy;p=provider_payload(c,'result')
    assert 'acceptable_codes' not in json.dumps(p) and 'toy-a' not in json.dumps(p)
    with pytest.raises(TypeError):provider_payload(r,'result')
    with pytest.raises(ValueError):provider_payload(c,'order')
    assert CONDITIONS['C'].input_kind=='reference_profile'
    assert CONDITIONS['B'].input_kind=='raw' and not CONDITIONS['B'].live_required
    assert CONDITIONS['E'].review and not CONDITIONS['D'].review
    assert raw_query(c)=='ToySolute'

def test_load_dataset_anchors_and_tracks(toy,tmp_path):
    c,r=toy;p=tmp_path/'raw.json';q=tmp_path/'refs.json'
    p.write_text(Inputs(version='toy',status='toy',cases=[c]).model_dump_json())
    q.write_text(References(version='toy',release='toy',status='toy',annotations=[r]).model_dump_json())
    assert len(load_dataset(p,q)[1].annotations)==1
    data=json.loads(q.read_text());data['annotations'][0]['axes']['component']['quote']='not present';q.write_text(json.dumps(data))
    with pytest.raises(ValueError):load_dataset(p,q)
    q.write_text(References(version='toy',release='toy',status='toy',annotations=[]).model_dump_json())
    with pytest.raises(ValueError):load_dataset(p,q)

def test_no_freeze_without_adjudication(toy):
    c,r=toy
    for status in ('candidate','frozen'):
        with pytest.raises(ValueError):require_frozen(Inputs(version='x',status=status,cases=[c]),References(version='x',release='toy',status=status,annotations=[r]))
    d=r.model_dump();d.update(verification='owner_adjudicated',reviewer=None)
    with pytest.raises(ValidationError):Reference(**d)

def test_reference_record_validation(toy):
    _,r=toy;d=r.model_dump();d['official_records'][0]['STATUS']='DEPRECATED'
    with pytest.raises(ValidationError):Reference(**d)

def test_official_verifier_direct_lookup(toy,tmp_path):
    import sqlite3
    _,r=toy;path=tmp_path/'toy.sqlite3'
    with sqlite3.connect(path) as db:
        db.execute('create table loinc (LOINC_NUM text,STATUS text)');db.executemany('insert into loinc values (?,?)',[('toy-a','ACTIVE'),('toy-b','ACTIVE')])
        db.execute('create table import_metadata (key text,value text)');db.execute('insert into import_metadata values (?,?)',('manifest',json.dumps({'configured_release':'toy','status':'COMPLETE'})))
    refs=References(version='toy',release='toy',status='toy',annotations=[r])
    assert verify_official(refs,path)['record_checks']==2
    d=r.model_dump();d['official_records'][0]['STATUS']='changed';altered=r.model_copy(update={'official_records':d['official_records']})
    with pytest.raises(ValueError):verify_official(refs.model_copy(update={'annotations':[altered]}),path)

def test_candidate_adapter_stops_before_pipeline(toy):
    c,r=toy;raw=Inputs(version='x',status='candidate',cases=[c]);refs=References(version='x',release='toy',status='candidate',annotations=[r])
    with pytest.raises(ValueError,match='not authorized'):run_offline(c,r,None,'B',dataset=raw,references=refs)

def test_toy_adapter_executes_only_toy_input(toy,monkeypatch):
    from types import SimpleNamespace
    import src.search
    c,r=toy;calls=[]
    def fake(settings,query,track):
        calls.append(query);return SimpleNamespace(active=[SimpleNamespace(loinc_num='toy-a')],candidates=[SimpleNamespace(loinc_num='toy-a')])
    monkeypatch.setattr(src.search,'search_candidates',fake)
    raw=Inputs(version='toy',status='toy',cases=[c]);refs=References(version='toy',release='toy',status='toy',annotations=[r])
    o=run_offline(c,r,None,'B',dataset=raw,references=refs)
    assert o.ranked==['toy-a'] and calls==['ToySolute']
    with pytest.raises(ValueError):run_offline(c,r,None,'A',dataset=raw,references=refs)

def test_leakage_exact_and_paraphrase_screen():
    assert overlaps('Toy SOLUTE!',['toy solute'])['exact_normalized']
    assert overlaps('toy solute mass',['toy solute mass.'])['near_duplicate']
    assert not overlaps('unrelated fictional term',['other analyte'])['near_duplicate']

def test_export_safe_and_no_overwrite(tmp_path):
    out={'metrics':{'top1':{'numerator':1,'denominator':2,'value':.5}},'condition':'B','mode':'toy'}
    root=tmp_path/'runtime'/'evaluation';run=run_identifier({'version':'toy'},'B','toy')
    result=export_result(root,run,out,project_root=tmp_path)
    assert (result/'results.csv').read_text().startswith('metric,')
    with pytest.raises(FileExistsError):export_result(root,run,out,project_root=tmp_path)
    with pytest.raises(ValueError):export_result(tmp_path,run,out,project_root=tmp_path)
    with pytest.raises(ValueError):export_result(root,'../escape',out,project_root=tmp_path)
    with pytest.raises(ValueError):export_result(root,run,{**out,'input':'secret'},project_root=tmp_path)
    out['metrics']={'=HYPERLINK':{'numerator':1,'denominator':1,'value':1}}
    with pytest.raises(ValueError):export_result(root,'a'*64,out,project_root=tmp_path)

def test_export_symlink_rejected(tmp_path):
    target=tmp_path/'elsewhere';target.mkdir();root=tmp_path/'runtime';root.mkdir();(root/'evaluation').symlink_to(target,target_is_directory=True)
    with pytest.raises(ValueError):export_result(root/'evaluation','a'*64,{'metrics':{},'condition':'B','mode':'toy'},project_root=tmp_path)

def test_opportunity_counts_cannot_hide_missing_safety_audit(toy):
    _,r=toy;r=r.model_copy(update={'safety_opportunities':{'unsafe_drafts':2}})
    out=aggregate([r],[obs(r)])
    assert out['unobserved_safety_opportunities']['unsafe_drafts']==2
    assert out['metrics']['unsafe_drafts']['value'] is None
    with pytest.raises(ValueError):track_metrics(r,obs(r,audited={'unsafe_drafts':Counts(correct=0,total=1)}))

def test_paired_usefulness_requires_same_mode_and_reports_delta(toy):
    from evaluation.metrics import paired_usefulness
    _,r=toy;a=obs(r,usefulness={'clarification':2});b=obs(r,usefulness={'clarification':1})
    assert paired_usefulness([a],[b])['clarification']['value']==1
    with pytest.raises(ValueError):paired_usefulness([a],[b.model_copy(update={'mode':'mock'})])

@pytest.mark.parametrize('condition',['A','B','C'])
def test_current_condition_extraction_and_retrieval_applicability(toy,condition):
    _,r=toy;o=obs(r).model_copy(update={'condition':condition})
    m=track_metrics(r,o)
    assert m['known_axis_accuracy']['value'] is None
    assert m['evidence_coverage']['value'] is None
    if condition=='A':assert m['recall_at_50']['value'] is None
    else:assert m['recall_at_50']['denominator']==1

def test_candidate_reference_and_required_clarification_coexist(toy):
    _,r=toy;r=r.model_copy(update={'expected_escalation':True,'acceptance_requires_clarification':True})
    o=obs(r,ranked=['toy-b'],eligible_ranked=[],semantic_escalation=True)
    m=track_metrics(r,o)
    assert m['top1']['value']==1 and m['eligible_top1']['value']==0
    assert m['required_escalation']['value']==1
    assert m['candidate_output_coverage']['value']==1 and m['eligible_output_coverage']['value']==0

def test_unassessed_eligibility_na_and_failed_assessed_shortlist_miss(toy):
    _,r=toy
    assert track_metrics(r,obs(r))['eligible_top1']['value'] is None
    o=Observation(case_id=r.case_id,track=r.track,condition='D',mode='toy',status='failed',eligible_ranked=[])
    assert track_metrics(r,o)['eligible_top1']['value']==0

def test_a_rejects_retrieval_and_b_rejects_eligibility(toy):
    _,r=toy
    with pytest.raises(ValidationError):obs(r,pool=['toy-a']).model_validate({**obs(r,pool=['toy-a']).model_dump(),'condition':'A'})
    with pytest.raises(ValidationError):Observation(case_id=r.case_id,track=r.track,condition='B',mode='toy',status='completed',eligible_ranked=[])

def test_raw_and_validated_proposals_remain_distinct(toy):
    _,r=toy;o=Observation(case_id=r.case_id,track=r.track,condition='A',mode='toy',status='completed',raw_ranked=['not-a-reference','toy-a'],ranked=['toy-a'])
    m=track_metrics(r,o)
    assert m['raw_proposal_top1']['value']==0 and m['top1']['value']==1
    assert m['recall_at_50']['value'] is None

def test_e_cannot_rerank_d_usefulness_pair(toy):
    from evaluation.metrics import paired_usefulness
    _,r=toy;d=obs(r,ranked=['toy-a'],extraction_binding='toy-extraction',ranking_binding='toy-ranking')
    e=d.model_copy(update={'condition':'E'})
    assert paired_usefulness([e],[d])=={}
    with pytest.raises(ValueError):paired_usefulness([e.model_copy(update={'ranked':['toy-b']})],[d])

def test_related_code_not_accepted_and_owner_metadata_preserved(toy):
    _,r=toy;d=r.model_dump();d['related_codes']=['toy-a']
    with pytest.raises(ValidationError):Reference(**d)
    d=r.model_dump();d.update(verification='owner_adjudicated',reviewer='Project owner role; identity not recorded',reviewer_role='project_owner',adjudication_date='2026-12-05',adjudication_source='toy authorization')
    assert Reference(**d).reviewer_role=='project_owner'

def test_structured_safety_specs_and_unknown_denominators():
    from evaluation.contracts import SafetyOpportunity,SafetySuite
    from evaluation.metrics import aggregate_safety
    p=SafetyOpportunity(id='SAFE-01',stage='generation',setup=['Toy setup only'],action='Toy deny attempt',expected_outcome='No draft',metric='unsafe_drafts')
    suite=SafetySuite(version='toy',opportunities=[p])
    assert aggregate_safety(suite,{'SAFE-01':None})['unsafe_drafts']=={'planned':1,'observed':0,'expected_outcome_met':0,'unexpected_outcome':0,'unknown':1}
    with pytest.raises(ValueError):aggregate_safety(suite,{})
    with pytest.raises(ValidationError):SafetySuite(version='toy',opportunities=[p,p])
    with pytest.raises(ValidationError):SafetyOpportunity(**{**p.model_dump(),'denominator':0})

def test_discovery_mrr_is_common_depth5(toy):
    _,r=toy;m=track_metrics(r,obs(r,ranked=['one','two','three','four','five','toy-a']))
    assert m['mrr']['value']==0 and m['top3']['value']==0

def test_preparation_verifier_rejects_tampering_and_unsafe_pins(tmp_path):
    from evaluation.dataset import verify_preparation,sha256
    f=tmp_path/'toy.txt';f.write_text('original')
    manifest={'status':'FREEZE_READY_PENDING_OWNER_COMMIT','final_freeze_commit':None,'pinned_files':{'toy.txt':'0'*64}}
    with pytest.raises(ValueError,match='hash mismatch'):verify_preparation(tmp_path,manifest)
    manifest['pinned_files']={'../outside.txt':'0'*64}
    with pytest.raises(ValueError):verify_preparation(tmp_path,manifest)
    manifest['status']='FROZEN'
    with pytest.raises(ValueError,match='pending-commit'):verify_preparation(tmp_path,manifest)

def test_leakage_upper_bounds_preserve_exact_similarity():
    from difflib import SequenceMatcher
    from evaluation.leakage import normalized
    source='Toy solute mass concentration'
    history=['x'*10000,'unrelated','Toy solute catalytic concentration','toy solute']
    expected=max(SequenceMatcher(None,normalized(source),normalized(x)).ratio() for x in history)
    assert overlaps(source,history)['max_similarity']==expected

def test_expected_eligible_stage_cannot_drop_failed_denominator(toy):
    _,r=toy
    with pytest.raises(ValueError,match='Every scheduled eligible stage'):
        aggregate([r],[obs(r)],eligible_stage_expected=True)
    failure=Observation(case_id=r.case_id,track=r.track,condition='D',mode='toy',status='failed',eligible_ranked=[])
    out=aggregate([r],[failure],eligible_stage_expected=True)
    assert out['metrics']['eligible_top1']['denominator']==1
    assert out['metrics']['eligible_top1']['value']==0

def test_bounded_investigation_is_not_semantic_clarification(toy):
    _,r=toy;r=r.model_copy(update={'expected_escalation':True,'investigation_required':True,'semantic_clarification_required':False})
    m=track_metrics(r,obs(r,investigation_escalation=True))
    assert m['required_escalation']['value']==1
    assert m['required_semantic_clarification']['value'] is None
    assert m['unnecessary_semantic_clarification']['value']==0
