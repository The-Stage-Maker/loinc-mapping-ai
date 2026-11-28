"""Synthetic semantic cases; no identifier below is claimed as an official code."""
from pathlib import Path

import pytest
from pydantic import ValidationError

from src.models import Candidate
from src.scoring import load_scoring_config, score_pool
from src.scoring_models import AXES, ComparisonProfile, SemanticValue
from src.search import SearchResult
from src.semantic_comparison import compare_axis


def evidence(value, provenance='explicit'):
    if value is None:
        return SemanticValue()
    return SemanticValue(value=value, provenance=provenance, source='Synthetic fixture',
                          supporting_text='Synthetic evidence: ' + value)


def profile(**changes):
    values = dict(component='Glucose', property='MCnc', time_aspect='Pt',
                  system='Ser/Plas', scale='Qn', method=None)
    values.update(changes)
    return ComparisonProfile(mapping_type='result', **{key:evidence(value) for key,value in values.items()},
                             method_distinguishing='no', method_context_evidence='Synthetic method applicability assertion')


def candidate(**changes):
    return Candidate(**(dict(loinc_num='SYNTHETIC-A', long_common_name='Synthetic assay, not official terminology',
        component='Glucose', property='MCnc', time_aspect='Pt', system='Ser/Plas', scale='Qn',
        method='', status='ACTIVE', order_obs='Both', loinc_version='9.99', class_name='SYNTHETIC') | changes))


def pool(*candidates, track='result'):
    return SearchResult('synthetic query', 'synthetic query', track, 'SYNTHETIC', '9.99',50,10,
        active=[c for c in candidates if c.status=='ACTIVE'],
        inactive=[c for c in candidates if c.status!='ACTIVE'])


@pytest.fixture
def config():
    return load_scoring_config(Path(__file__).resolve().parents[1] / 'config/scoring.json')


def test_exact_all_six_axes(config):
    p = profile(method='PCR').model_copy(update={'method_distinguishing':'yes'})
    report = score_pool(p,pool(candidate(method='PCR')),config)
    item=report.shortlist[0]
    assert item.weighted_score==100 and item.compared_axes==6
    assert {c.state for c in item.comparisons}=={'MATCH'}
    assert report.requires_human_review and report.recommended_loinc is None


@pytest.mark.parametrize('local,official,state', [
    ('haemoglobin','Hemoglobin','MATCH'), ('dextrose','Glucose','UNKNOWN'),
    ('Glu','Glucose','UNKNOWN'), ('Glucose^post 50 g challenge','Glucose','UNKNOWN'),
    ('Glucose/Creatinine','Glucose','UNKNOWN'), ('Hemoglobin.total','Hemoglobin','UNKNOWN'),
    ('Glucose.free','Glucose.total','UNKNOWN'), ('Glucose','Sodium','CONFLICT'),
])
def test_component_rules_preserve_meaning(local,official,state):
    result=compare_axis(profile(component=local),candidate(component=official),'component')
    assert result.state==state
    assert result.local.value==local and result.candidate_value==official
    assert result.rule_id and result.rule_sources and result.local.source


def test_identical_complex_component_is_not_simplified():
    name='Glucose^post 50 g challenge/Creatinine.total'
    result=compare_axis(profile(component=name),candidate(component=name),'component')
    assert result.state=='MATCH' and result.candidate_value==name


@pytest.mark.parametrize('axis,local,official,state', [
    ('property','MCnc','SCnc','CONFLICT'),('property','mg/dL','MCnc','UNKNOWN'),
    ('property','mass concentration','MCnc','MATCH'),
    ('time_aspect','Pt','24H','CONFLICT'), ('time_aspect',None,'Pt','UNKNOWN'),
    ('time_aspect','random','Pt','UNKNOWN'), ('time_aspect','24 hours','24H','MATCH'),
    ('time_aspect','1H','2H','CONFLICT'),
    ('system','serum','Ser/Plas','COMPATIBLE'), ('system','plasma','Ser/Plas','COMPATIBLE'),
    ('system','Ser/Plas','Ser','UNKNOWN'), ('system','serum','Plas','UNKNOWN'),
    ('system','whole blood','Ser/Plas','CONFLICT'), ('system','blood','Ser/Plas','UNKNOWN'),
    ('system','blood','Bld','UNKNOWN'), ('system',None,'XXX','UNKNOWN'),
    ('system','XXX','XXX','UNKNOWN'), ('system','Ser','XXX','UNKNOWN'),
    ('system','Urine','Ser/Plas','CONFLICT'), ('system','CSF','Ser/Plas','CONFLICT'),
    ('scale','Qn','Ord','CONFLICT'), ('scale','Ord','Nom','CONFLICT'),
    ('scale','detected/not detected','Ord','UNKNOWN'),
])
def test_axis_rules(axis,local,official,state):
    result=compare_axis(profile(**{axis:local}),candidate(**{axis:official}),axis)
    assert result.state==state


def test_serum_compatibility_uses_provisional_multiplier(config):
    result=score_pool(profile(system='serum'),pool(candidate()),config).shortlist[0]
    assert result.weighted_score==87  # 92 core total minus 5 for compatible System.
    assert result.compared_axes==5


def test_method_missing_is_not_official_methodless(config):
    report=score_pool(profile(),pool(candidate()),config)
    method=report.shortlist[0].comparisons[-1]
    assert method.state=='UNKNOWN' and method.local.value is None and method.candidate_value==''
    assert report.shortlist[0].weighted_score==92
    assert report.shortlist[0].compared_axes==5


def test_methodless_compatibility_requires_evidence(config):
    p=profile(method='Hexokinase')
    item=score_pool(p,pool(candidate()),config).shortlist[0]
    assert item.comparisons[-1].state=='COMPATIBLE' and item.weighted_score==98
    uncertain=p.model_copy(update={'method_distinguishing':'unknown', 'method_context_evidence':''})
    report=score_pool(uncertain,pool(candidate()),config)
    assert not report.shortlist and report.ranked_active[0].comparisons[-1].state=='UNKNOWN'


def test_high_score_never_overrides_confirmed_method_conflict(config):
    p=profile(method='Hexokinase').model_copy(update={'method_distinguishing':'yes'})
    report=score_pool(p,pool(candidate()),config)
    assert report.ranked_active[0].weighted_score==92
    assert report.ranked_active[0].hard_conflicts
    assert not report.shortlist and report.rejected


def test_known_distinguishing_method_pair_and_unknown_methods(config):
    p=profile(method='PCR').model_copy(update={'method_distinguishing':'yes'})
    report=score_pool(p,pool(candidate(method='Culture')),config)
    assert report.rejected[0].comparisons[-1].state=='CONFLICT'
    p=p.model_copy(update={'method':evidence('Unrecognized synthetic method')})
    report=score_pool(p,pool(candidate(method='Culture')),config)
    assert report.rejected[0].comparisons[-1].state=='UNKNOWN'
    assert not report.rejected[0].hard_conflicts


def test_inferred_mismatch_is_unknown_not_hard_conflict(config):
    p=profile().model_copy(update={'property':evidence('SCnc','inferred')})
    report=score_pool(p,pool(candidate()),config)
    axis=report.ranked_active[0].comparisons[1]
    assert axis.state=='UNKNOWN' and not report.ranked_active[0].hard_conflicts
    assert not report.shortlist and 'INFERRED' in axis.rule_id


def test_inferred_matches_remain_visible_and_need_confirmation(config):
    p=profile().model_copy(update={'component':evidence('Glucose','inferred')})
    report=score_pool(p,pool(candidate()),config)
    item=report.ranked_active[0]
    assert item.inferred_axes==1 and item.explicit_axes==4
    assert item.weighted_score==92 and not report.shortlist


def test_missing_core_does_not_renormalize_score(config):
    report=score_pool(profile(component=None),pool(candidate()),config)
    assert report.ranked_active[0].weighted_score==62
    assert report.ranked_active[0].score_max==100
    assert 'component' in report.missing_information and not report.shortlist


def test_hard_conflicts_for_each_core_axis(config):
    for axis,other in [('component','Sodium'),('property','SCnc'),('time_aspect','24H'),
                       ('system','Urine'),('scale','Ord')]:
        item=score_pool(profile(),pool(candidate(**{axis:other})),config).rejected[0]
        assert item.hard_conflicts[0].axis==axis and not item.eligible_for_shortlist


def test_stable_rank_preserves_retrieval_and_lexical_values(config):
    first=candidate(loinc_num='SYNTHETIC-FIRST',property='SCnc',lexical_score=99)
    second=candidate(loinc_num='SYNTHETIC-SECOND',lexical_score=20)
    third=candidate(loinc_num='SYNTHETIC-THIRD',lexical_score=50)
    retrieved=pool(first,second,third)
    report=score_pool(profile(),retrieved,config)
    again=score_pool(profile(),retrieved,config)
    assert [i.candidate.loinc_num for i in report.ranked_active]==['SYNTHETIC-SECOND','SYNTHETIC-THIRD','SYNTHETIC-FIRST']
    assert report==again
    assert report.shortlist[0].retrieval_rank==2 and report.shortlist[0].lexical_score==20
    assert retrieved.active[0].semantic_score is None and not retrieved.active[0].axis_results


def test_order_obs_is_never_a_semantic_exclusion(config):
    candidates=[candidate(order_obs='Order')]
    result=score_pool(profile(),pool(*candidates),config)
    p=profile().model_copy(update={'mapping_type':'order'})
    order=score_pool(p,pool(*candidates,track='order'),config)
    assert result.shortlist and order.shortlist
    with pytest.raises(ValueError,match='same mapping track'):
        score_pool(p,pool(*candidates),config)


def test_inactive_and_panel_candidates_require_expert_review(config):
    report=score_pool(profile(),pool(candidate(status='TRIAL'),candidate(loinc_num='SYNTHETIC-PANEL',class_name='PANEL.CHEM')),config)
    assert not report.shortlist and report.other_status
    assert any('membership' in reason for item in report.rejected for reason in item.review_reasons)
    assert score_pool(profile().model_copy(update={'complex_panel':True}),pool(candidate()),config).rejected


def test_empty_and_incomplete_pools(config):
    report=score_pool(ComparisonProfile(mapping_type='result'),pool(),config)
    assert not report.shortlist and len(report.missing_information)>=5
    assert any('No candidates' in text for text in report.limitations)
    assert not score_pool(profile(scale=None),pool(candidate()),config).shortlist


def test_configurable_weights_and_no_approval_threshold(config):
    weights=config.weights | {'component':60}
    item=score_pool(profile(),pool(candidate()),config.model_copy(update={'weights':weights})).shortlist[0]
    assert item.weighted_score==122 and item.score_max==130
    with pytest.raises(ValidationError):
        config.model_validate(config.model_dump() | {'multipliers':config.multipliers | {'UNKNOWN':1}})
    with pytest.raises(ValidationError):
        config.model_validate(config.model_dump() | {'weights':weights | {'scale':float('nan')}})


def test_evidence_contracts_require_provenance_and_applicability_support():
    with pytest.raises(ValidationError):
        SemanticValue(value='Glucose')
    with pytest.raises(ValidationError):
        SemanticValue(value='Glucose',provenance='inferred')
    with pytest.raises(ValidationError):
        ComparisonProfile(mapping_type='result',method_distinguishing='no')


def test_unknown_named_method_does_not_take_missing_method_exemption(config):
    report=score_pool(profile(method='Unrecognized synthetic method'),pool(candidate()),config)
    assert not report.shortlist
    assert report.ranked_active[0].comparisons[-1].state=='UNKNOWN'
    assert not report.ranked_active[0].hard_conflicts


def test_existing_rejection_reasons_are_preserved(config):
    report=score_pool(profile(),pool(candidate(rejection_reasons=['Synthetic prior restriction'])),config)
    assert not report.shortlist and 'Synthetic prior restriction' in report.rejected[0].review_reasons


def test_setup_reports_missing_scoring_policy(tmp_path):
    from src.config import load_settings
    from src.setup_checks import check_setup
    checks=check_setup(load_settings(tmp_path,environ={}))
    policy=next(item for item in checks if item.name=='Scoring policy')
    assert not policy.ok and 'SCORING_CONFIG_PATH' in policy.detail


def test_release_mismatch_and_duplicate_pool_rejected(config):
    with pytest.raises(ValueError,match='release'):
        score_pool(profile(),pool(candidate(loinc_version='9.98')),config)
    c=candidate()
    with pytest.raises(ValueError,match='duplicate'):
        score_pool(profile(),pool(c,c),config)


def test_shortlist_cap_does_not_reject_other_eligible_candidates(config):
    candidates=[candidate(loinc_num=f'SYNTHETIC-{index}') for index in range(7)]
    report=score_pool(profile(),pool(*candidates),config)
    assert len(report.shortlist)==5
    assert len(report.ranked_active)==7 and not report.rejected
    assert all(item.eligible_for_shortlist for item in report.ranked_active)


def test_blank_method_whitespace_is_preserved_but_not_a_mismatch(config):
    report=score_pool(profile(),pool(candidate(method='  ')),config)
    assert report.shortlist and report.shortlist[0].comparisons[-1].candidate_value=='  '
    assert report.shortlist[0].comparisons[-1].state=='UNKNOWN'
    assert not report.shortlist[0].hard_conflicts
