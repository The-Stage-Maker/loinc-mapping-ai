"""Offline CLI adapter checks only; fake accepted/rejected outcomes, never live."""
import json
import pytest
from test_claim_catalog import snapshot,independent
from src.claim_catalog import CatalogReviewResult,CatalogSelection,expand_selection
from src.config import load_settings


@pytest.mark.parametrize('failure',[False,True])
def test_single_case_v2_cli_fake_action_restores_gates(tmp_path,monkeypatch,failure):
    from scripts import live_catalog_review_smoke as script
    settings=load_settings(tmp_path,environ={'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true'})
    s=snapshot();data=CatalogSelection.model_validate(independent(s))
    monkeypatch.setattr(script,'load_settings',lambda:settings)
    monkeypatch.setattr(script,'prepare',lambda _:(s,{'case':script.CASE}))
    monkeypatch.setattr(script,'OpenAICatalogReviewProvider',lambda *a,**k:object())
    calls=[]
    def action(*a,**k):
        calls.append(1);assert k['allow_live']
        if failure:raise ValueError('PRIVATE RAW RESPONSE')
        return CatalogReviewResult(data.model_dump_json(),expand_selection(s,data).model_dump_json(),'SIMULATED','live','{}')
    monkeypatch.setattr(script,'run_catalog_review',action)
    output=tmp_path/'result.json'
    monkeypatch.setattr('sys.argv',['live_catalog_review_smoke.py','--send','--confirm-external-transfer','--output',str(output)])
    assert script.main()==(1 if failure else 0) and len(calls)==1
    result=json.loads(output.read_text());assert result['gates_disabled_after'] and 'PRIVATE' not in output.read_text()
    import os
    assert os.environ['OPENAI_LIVE_ENABLED']==os.environ['OPENAI_LIVE_APPROVED']=='false'


def test_v2_cli_defaults_offline_no_provider_and_requires_transfer(tmp_path,monkeypatch,capsys):
    from scripts import live_catalog_review_smoke as script
    monkeypatch.setattr(script,'load_settings',lambda:load_settings(tmp_path,environ={}))
    monkeypatch.setattr(script,'prepare',lambda _:(snapshot(),{'case':script.CASE}))
    monkeypatch.setattr(script,'OpenAICatalogReviewProvider',lambda *a,**k:(_ for _ in ()).throw(AssertionError('Offline never constructs provider')))
    monkeypatch.setattr('sys.argv',['live_catalog_review_smoke.py']);assert script.main()==0
    assert 'offline_preflight' in capsys.readouterr().out
    monkeypatch.setattr('sys.argv',['live_catalog_review_smoke.py','--send'])
    with pytest.raises(SystemExit):script.main()


def test_approved_cumulative_thirteen_is_bounded(tmp_path):
    from src.llm.openai_settings import load_openai_settings
    assert load_openai_settings(tmp_path,{'OPENAI_MAX_REQUESTS':'13'}).max_requests==13
    with pytest.raises(ValueError):load_openai_settings(tmp_path,{'OPENAI_MAX_REQUESTS':'16'})


def test_actual_preserved_v2_response_revalidates_offline():
    """Replay one accepted synthetic development response; no API invocation."""
    from pathlib import Path
    from src.candidate_review import ContextSnapshot
    from src.claim_catalog import build_catalog,selection_schema
    result=json.loads(Path('docs/openai_catalog_v2_live_positive.json').read_text())
    old=json.loads(Path('docs/candidate_review_preflight_results.json').read_text())
    context=next(x['context'] for x in old['cases'] if x['case']=='review_glucose_with_hard_conflict')
    s=build_catalog(ContextSnapshot(json.dumps(context)))
    model,_=selection_schema(s);model.model_validate(result['accepted_selections'])
    resolved=expand_selection(s,CatalogSelection.model_validate(result['accepted_selections']))
    assert result['status']=='ACCEPTED' and result['api_metadata']['diagnostics']['stage']=='complete'
    assert resolved.candidate_reviews[0].candidate_code=='2345-7'
    assert s.legacy.eligible[0].weighted_score==92 and s.legacy.eligible[0].compared_axes==5
    assert s.legacy.excluded[0].hard_conflicts[0].rule_id=='PROP.MCNC_SCNC'
    assert result['deterministic_facts']['automatic_assignment'] is False
