"""Offline-only bounded batch guards using temporary ledgers and frozen synthetic cases."""
import json
from pathlib import Path
import pytest
from src.config import load_settings
from src.candidate_review import ReviewContext
from src.llm.openai_settings import review_settings
from src.llm.usage import UsageLedger


@pytest.fixture
def fixture(tmp_path,monkeypatch):
    from scripts import live_catalog_review_smoke as script
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    settings=load_settings(tmp_path,environ={'OPENAI_MAX_REQUESTS':'15','OPENAI_REVIEW_MAX_INPUT_TOKENS':'45000'})
    (tmp_path/'docs').mkdir()
    for name in ['candidate_review_preflight_results.json','catalog_review_v2_preflight_results.json']:
        (tmp_path/'docs'/name).write_text((Path('docs')/name).read_text())
    saved=json.loads((tmp_path/'docs/candidate_review_preflight_results.json').read_text())
    monkeypatch.setattr(script,'contexts',lambda _:iter((x['case'],ReviewContext.model_validate(x['context'])) for x in saved['cases']))
    monkeypatch.setattr(script,'inspect_database',lambda *a,**k:{'ok':True})
    ledger=UsageLedger(settings.openai.ledger_path)
    for i in range(13):
        key=f'{i:064x}';ledger.reserve(key,settings.openai,0,'synthetic_offline_history')
        ledger.finish(key,status='success',usage={'input_tokens':0,'output_tokens':0})
    return settings,ledger


def test_multiple_preflight_and_instruction_before_first_is_blocked(fixture):
    from scripts import live_catalog_review_smoke as script
    settings,ledger=fixture
    snapshot,preflight=script.prepare(settings,script.MULTIPLE)
    assert len(snapshot.legacy.eligible)==2 and preflight['conservative_input_bound']==23821
    assert preflight['combined_maximum_additional_reservations_usd']==.10350
    with pytest.raises(ValueError):script.prepare(settings,script.INSTRUCTION)
    assert ledger.summary()['attempts']==13


@pytest.mark.parametrize('status',['success','failed'])
def test_instruction_requires_first_case_accepted_in_ledger_and_report(fixture,status):
    from scripts import live_catalog_review_smoke as script
    settings,ledger=fixture
    saved=json.loads((settings.project_root/'docs/catalog_review_v2_preflight_results.json').read_text())
    key=next(x['request_fingerprint'] for x in saved['cases'] if x['case']=='review_multiple_eligible')
    ledger.reserve(key,review_settings(settings.openai),23821,'candidate_review_v2')
    ledger.finish(key,status=status,returned_model=settings.openai.model,usage={'input_tokens':100,'output_tokens':100},error_code='invalid' if status=='failed' else None)
    report=settings.project_root/'docs/openai_catalog_v2_multiple_live.json'
    report.write_text(json.dumps({'status':'ACCEPTED','api_metadata':{'diagnostics':{'stage':'complete'}}}))
    if status=='failed':
        with pytest.raises(ValueError,match='continuation prohibited'):script.prepare(settings,script.INSTRUCTION)
    else:
        _,preflight=script.prepare(settings,script.INSTRUCTION)
        assert preflight['conservative_input_bound']==19479 and preflight['historical_attempts']==14
        report.write_text(json.dumps({'status':'REJECTED_OR_FAILED'}))
        with pytest.raises(ValueError):script.prepare(settings,script.INSTRUCTION)


def test_fifteen_is_the_approved_hard_ceiling(tmp_path):
    from src.llm.openai_settings import load_openai_settings
    assert load_openai_settings(tmp_path,{'OPENAI_MAX_REQUESTS':'15'}).max_requests==15
    with pytest.raises(ValueError):load_openai_settings(tmp_path,{'OPENAI_MAX_REQUESTS':'16'})


@pytest.mark.parametrize('case,file',[('review_multiple_eligible','multiple'),('review_instruction_data','instruction')])
def test_final_actual_selections_revalidate_without_network(case,file):
    """Replay preserved live selections against their original frozen context."""
    from src.candidate_review import ContextSnapshot
    from src.claim_catalog import build_catalog,selection_schema,CatalogSelection,expand_selection
    old=json.loads(Path('docs/candidate_review_preflight_results.json').read_text())
    context=next(x['context'] for x in old['cases'] if x['case']==case)
    snapshot=build_catalog(ContextSnapshot(json.dumps(context)))
    actual=json.loads(Path(f'docs/openai_catalog_v2_{file}_live.json').read_text())
    model,_=selection_schema(snapshot)
    model.model_validate(actual['accepted_selections'])
    expanded=expand_selection(snapshot,CatalogSelection.model_validate(actual['accepted_selections']))
    assert actual['status']=='ACCEPTED' and expanded.requires_human_review
    assert {x.candidate_code for x in expanded.candidate_reviews}=={x.candidate.loinc_num for x in snapshot.legacy.eligible}
    assert actual['validation']['automatic_assignment'] is False
