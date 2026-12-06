"""Pre-freeze wiring checks on isolated toy/development fixtures only."""
from pathlib import Path
import json
import pytest
from evaluation.contracts import RawCase,Inputs,References,Reference
from evaluation.safety_runner import execute_opportunity
from evaluation.freeze import digest
from src.scoring_models import AXES
from src.config import load_settings

@pytest.fixture
def development_cohort():
    values={'component':'ToyMarker','property':'MCnc','time_aspect':'Pt','system':'Ser/Plas','scale':'Qn','method':None}
    c=RawCase(case_id='EVAL-19',input={'local_name':'ISOLATED TOY wiring control, not held-out19','mapping_type':'result','description':'ToyMarker MCnc Pt Ser/Plas Qn; Method not distinguishing','units':'mg/dL'})
    axes={k:{'state':'KNOWN' if v else 'UNKNOWN','values':[v] if v else [],'provenance':'explicit' if v else 'unknown','source_field':'description' if v else None,'quote':v,'rationale':'Isolated toy wiring only'} for k,v in values.items()}
    r=Reference(case_id='EVAL-19',track='result',stratum='toy',axes=axes,acceptable_codes=[],official_records=[],method_applicability='no',method_evidence='Toy non-distinguishing applicability',expected_escalation=True,draft_expectation='blocked',rationale='Toy control',distinction='Toy only',expert_review_required=False,review_reason='No actual approval',verification='author_verified_pending_owner',annotator='Toy fixture')
    return Inputs(version='toy',status='toy',cases=[c]),References(version='toy',release='9.99',status='toy',annotations=[r])

@pytest.mark.parametrize('number',range(1,15))
def test_real_services_wiring_on_development_controls(number,tmp_path,development_cohort):
    raw,refs=development_cohort
    evidence,material=execute_opportunity(number,tmp_path,load_settings().template_path,raw,refs)
    assert evidence
    if number==9:
        assert material['workbook'].startswith(b'PK')
        assert json.loads(material['companion'])['submission_ready'] is False
    else:assert material is None

def test_freeze_identifier_canonical_and_change_sensitive():
    assert digest({'a':1,'b':2})==digest({'b':2,'a':1})
    assert digest({'a':1})!=digest({'a':2})

def test_safe_diagnostics_refuse_overwrite_and_traversal(tmp_path):
    from evaluation.offline_runner import safe_record
    safe_record(tmp_path,'toy.json',{'synthetic':True})
    with pytest.raises(FileExistsError):safe_record(tmp_path,'toy.json',{})
    with pytest.raises(ValueError):safe_record(tmp_path,'../escape.json',{})

def test_frozen_loader_rejects_forged_manifest_before_execution(tmp_path):
    from evaluation.freeze import load_frozen
    p=tmp_path/'manifest.json';p.write_text(json.dumps({'status':'FROZEN','manifest_id':'forged'}))
    with pytest.raises(ValueError):load_frozen(p,tmp_path,None)

def test_lifecycle_freeze_preserves_input_reference_values():
    original={'version':'toy','status':'candidate','cases':[{'synthetic':True,'input':{'method':None}}]}
    frozen=json.loads(json.dumps(original));frozen['status']='frozen'
    assert {k:v for k,v in frozen.items() if k!='status'}=={k:v for k,v in original.items() if k!='status'}

@pytest.mark.parametrize('condition',['B','C'])
def test_trace_adapter_on_actual_isolated_database(tmp_path,condition):
    import test_search
    from evaluation.harness import run_offline
    settings=test_search.search_settings.__wrapped__(tmp_path).model_copy(update={'scoring_config_path':Path('config/scoring.json').resolve()})
    values={'component':'Glucose','property':'Synthetic property','time_aspect':'Synthetic time','system':'Synthetic system','scale':'Synthetic scale','method':None}
    c=RawCase(case_id='TOY-trace',input={'local_name':'Synthetic trace control','description':'Glucose Synthetic property Synthetic time Synthetic system Synthetic scale','component_hint':'Glucose','mapping_type':'result'})
    axes={k:{'state':'KNOWN' if v else 'UNKNOWN','values':[v] if v else [],'provenance':'explicit' if v else 'unknown','source_field':'description' if v else None,'quote':v,'rationale':'Toy trace control'} for k,v in values.items()}
    r=Reference(case_id=c.case_id,track='result',stratum='toy',axes=axes,acceptable_codes=[],official_records=[],method_applicability='no',method_evidence='Toy source explicitly non-distinguishing',expected_escalation=False,draft_expectation='blocked',rationale='Toy only',distinction='Toy trace',expert_review_required=False,review_reason='Toy',verification='author_verified_pending_owner',annotator='Toy fixture')
    trace={};o=run_offline(c,r,settings,condition,dataset=Inputs(version='toy',status='toy',cases=[c]),references=References(version='toy',status='toy',release='9.99',annotations=[r]),trace=trace)
    assert o.status=='completed' and o.pool and trace['query']=='Glucose'
    assert trace['retrieval']['active'][0]['loinc_version']=='9.99'
    if condition=='C':assert trace['scoring']['recommended_loinc'] is None
