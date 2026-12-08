"""Presentation only; official definitions read locally, no semantic policy edits."""
from dataclasses import replace
import socket
import pytest
from test_workspace import bundle,checked
from test_scoring import profile,candidate,evidence,pool
from src.workspace import service as ws
from src.workspace.presentation import *
from src.config import load_settings
from src.semantic_comparison import canonical
from src.scoring import score_pool,load_scoring_config
from src.semantic_extraction_v2_1.contracts import Unknown,Known,Quote

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('Offline')
    monkeypatch.setattr(socket,'getaddrinfo',no);monkeypatch.setattr(socket.socket,'connect',no)


def zinc():
    b=bundle(workflow='Existing Mapping Review',code='5763-8');r,c,a=checked(b)
    return ws.compare(b,r,load_settings(),'result',c,{},'Zinc')

@pytest.mark.parametrize('code,system,points,coverage,eligible',[
 ('5763-8','Ser/Plas',92,5,True),('9487-0','Water',72,4,False),
 ('17778-2','WBC',72,4,False),('5760-4','Dial fld',72,4,False),('5761-2','RBC',72,4,False)])
def test_observed_official_systems_evidence_points_and_display_category(code,system,points,coverage,eligible):
    s=zinc();report=s['result']['report'];x=next(x for x in report.ranked_active if x.candidate.loinc_num==code)
    assert x.candidate.status=='ACTIVE' and x.candidate.loinc_version=='2.83'
    assert (x.candidate.component,x.candidate.property,x.candidate.time_aspect,x.candidate.system,x.candidate.scale,x.candidate.method)==('Zinc','MCnc','Pt',system,'Qn','')
    comp=next(c for c in x.comparisons if c.axis=='system')
    assert comp.local.value=='serum or plasma' and comp.local.provenance=='explicit'
    assert comp.local.supporting_text=='serum or plasma' and 'specimen' in comp.local.source
    assert (comp.state,comp.rule_id)==(('MATCH','AXIS.WHOLE_FIELD_ALIAS') if eligible else ('UNKNOWN','REL.UNESTABLISHED'))
    assert canonical('system',system)==('Ser/Plas' if eligible else None)
    assert not x.hard_conflicts and (x.weighted_score,x.compared_axes,x.eligible_for_shortlist)==(points,coverage,eligible)
    assert category(x,verified=True,approval_blocked=True)==(PENDING if eligible else UNRESOLVED)
    assert category(x,verified=True,approval_blocked=False)==(ELIGIBLE if eligible else UNRESOLVED)


def test_alternative_filter_keeps_raw_pool_scores_and_shortlist_intact():
    s=zinc();r=s['result']['report'];before=r.model_dump_json();raw=s['result']['pool'].candidates
    shown=suitable(r.ranked_active,current_code='5763-8')
    assert not shown
    assert any(c.loinc_num=='5763-8' for c in raw) and r.shortlist[0].candidate.loinc_num=='5763-8'
    assert before==r.model_dump_json()

@pytest.mark.parametrize('local,official,state,label',[
 ('serum','Ser/Plas','COMPATIBLE',ELIGIBLE),('plasma','Ser/Plas','COMPATIBLE',ELIGIBLE),
 ('Ser/Plas','Ser','UNKNOWN',UNRESOLVED),('serum','Plas','UNKNOWN',UNRESOLVED),
 ('Urine','Ser/Plas','CONFLICT',INCOMPATIBLE)])
def test_broader_narrower_unknown_and_confirmed_conflict_preserved(local,official,state,label):
    config=load_scoring_config(load_settings().scoring_config_path)
    item=score_pool(profile(system=local),pool(candidate(system=official)),config).ranked_active[0]
    assert item.comparisons[3].state==state
    assert category(item,verified=True,approval_blocked=False)==label
    if state=='CONFLICT':assert not suitable([item])


def test_status_and_unverified_categories_are_independent_of_points():
    config=load_scoring_config(load_settings().scoring_config_path)
    active=score_pool(profile(),pool(candidate()),config).ranked_active[0]
    assert category(active,verified=False,approval_blocked=True)==UNVERIFIED
    inactive=score_pool(profile(),pool(candidate(status='DEPRECATED')),config).other_status[0]
    assert category(inactive,verified=True,approval_blocked=False)==NON_ACTIVE
    assert not suitable([inactive])


def test_unknown_conflicted_applicability_are_separate_plain_labels():
    from src.semantic_extraction_v2_1.contracts import Conflicted
    assert meaning_text(Unknown(state='unknown'),'method')=='Unknown'
    assert meaning_text(Unknown(state='unknown'),'method_applicability')=='Applicability unknown'
    q=Quote(track='result',source_field='description',text='Synthetic explicit evidence')
    yes=Known(state='known',value='yes',provenance='explicit',evidence=q)
    no=Known(state='known',value='no',provenance='explicit',evidence=q)
    assert meaning_text(yes,'method_applicability')=='Clinically distinguishing'
    assert meaning_text(no,'method_applicability')=='Not clinically distinguishing'
    conflict=Conflicted(state='conflicted',assertions=[yes,no])
    assert meaning_text(conflict,'method_applicability')=='Conflicted'
