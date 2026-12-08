"""Offline source-workspace services; assertions are tests, not clinical approval."""
from dataclasses import replace
import socket
import pytest
from src.workspace import service as ws
from src.final_review import service as rv
from src.semantic_extraction_v2_1.providers import development_cases
from src.config import load_settings
from src.web_sources.contracts import SourceError

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no(*a,**k):raise AssertionError('Offline')
    monkeypatch.setattr(socket.socket,'connect',no);monkeypatch.setattr(socket,'getaddrinfo',no)


def data(case_id='normal',**changes):
    assay=next(c['assay'] for c in development_cases() if c['id']==case_id)
    d={'name':assay.local_name,'scope':assay.mapping_type,'directory':assay.description,'insert':'','extra':assay.supporting_notes or '',
       'workflow':'New Test Mapping',**{k:getattr(assay,k) or '' for k in ws.STRUCTURED}}
    return d|changes


def bundle(name='normal',**changes):
    return ws.prepare(data(name,**changes),independent=True,scope=True,rationale='AUTOMATED TEST independent source and scope review',demo_id=name)


def checked(b):
    r=ws.analyze(b);p=r.current.response.profiles[0];track=p.track
    confirmations={a:rv.token(r,track,a) for a,m in p.by_axis().items() if m.state=='known'}
    actions={}
    for i,n in enumerate(p.notices):
        proof=rv.caution_proof(r,track,i)
        if proof:
            q=proof[0]
            actions[i]=rv.investigate(r,track,i,rationale='AUTOMATED TEST full explanation and source investigation only.',
                source_field=q.get('source_field','method'),quote=q.get('text',''),human_investigation_confirmed=True,other_material_concern=False)
    return r,confirmations,actions

@pytest.mark.parametrize('source',['directory','insert','extra','combination','structured'])
def test_source_combinations_and_literal_lineage(source):
    d={'name':'Synthetic glucose','scope':'result'}
    if source=='combination':d|={'directory':'Glucose quantitative result.','insert':'Serum or plasma.','extra':'Mass concentration in mg/L.'}
    elif source=='structured':d['component_hint']='Glucose'
    else:d[source]='Glucose quantitative result in serum or plasma.'
    b=ws.prepare(d,independent=True,scope=True,rationale='AUTOMATED TEST selected applicable synthetic source')
    assert not b.demo_id and ws.verify(b).description
    if source!='structured':assert ws.literal_sources(b,'description','Glucose quantitative result')
    r=ws.manual(b);assert all(m.meaning.state=='unknown' for m in r.current.response.profiles[0].readings)


def test_no_name_only_analysis_and_mapping_code_isolation():
    with pytest.raises(SourceError):ws.prepare({'name':'Test','scope':'result'},independent=True,scope=True,rationale='TEST independent evidence')
    d=data(workflow='Existing Mapping Review',code='2345-7')
    b=ws.prepare(d,independent=True,scope=True,rationale='AUTOMATED TEST source review',demo_id='normal')
    assert b.current_document.mappings[0].code=='2345-7' and '2345-7' not in b.assay_json
    assert b.assay==bundle().assay and b.binding!=bundle().binding


def test_bundle_binding_component_selection_and_receipt_tampering():
    page=ws.synthetic_page('components')
    with pytest.raises(SourceError):ws.prepare({'name':'Test','scope':'result'},page=page,selected=['b2'],independent=True,scope=True,rationale='TEST component scope')
    for component in ('Glucose','Sodium'):
        ids=[b.id for b in page.blocks if b.component==component and b.selectable]
        b=ws.prepare({'name':'Synthetic '+component,'scope':'result','workflow':'Existing Mapping Review'},page=page,selected=ids,component=component,
            published_index=next(i for i,m in enumerate(page.mappings) if m.component==component),independent=True,scope=True,rationale='AUTOMATED TEST independent component review')
        assert b.current_document.mappings[b.current_index].component==component
        assert all(m.code not in b.assay_json for m in page.mappings)
        with pytest.raises(SourceError):ws.verify(replace(b,assay_json=b.assay.model_copy(update={'description':'Changed'}).model_dump_json()))

@pytest.mark.parametrize('name',['normal','missing','contradictory'])
def test_existing_semantic_policies_and_source_bound_results(name):
    b=bundle(name);r,c,a=checked(b)
    saved=ws.compare(b,r,load_settings(),'result',c,a,'Zinc')
    if name=='normal':
        z=next(x for x in saved['result']['report'].shortlist if x.candidate.loinc_num=='5763-8')
        assert (z.weighted_score,z.compared_axes)==(92,5)
        ws.downstream(b,r,saved)
    else:assert not saved['result']['report'].shortlist
    if name=='contradictory':assert saved['result']['report'].profile.property.value is None
    with pytest.raises(SourceError):ws.downstream(replace(b,workflow='Existing Mapping Review'),r,saved)


def test_manual_recovery_retains_notices_and_scope_separation():
    b=bundle();r=ws.analyze(b);manual=ws.manual(b,r)
    assert manual.original==r.original and manual.current.response.profiles[0].notices==r.current.response.profiles[0].notices
    both=ws.prepare({'name':'Synthetic Both','scope':'both','insert':'Order panel and individual glucose result; exact scope needs review.'},independent=True,scope=True,rationale='TEST both source scope')
    assert {p.track for p in ws.manual(both).current.response.profiles}=={'order','result'}


def test_quotes_cannot_cross_imported_source_boundaries():
    b=ws.prepare({'name':'Synthetic glucose','scope':'result','directory':'Glucose mass concentration.','insert':'Serum or plasma.'},
                 independent=True,scope=True,rationale='AUTOMATED TEST independent source review')
    r=ws.manual(b)
    # A quotation spanning the combined description would pass field-only anchoring;
    # the imported receipt additionally requires one original literal source block.
    r=rv.edit(r,'result','component',state='known',value='Glucose',source_field='description',quote=b.assay.description)
    with pytest.raises(SourceError):ws.compare(b,r,load_settings(),'result',{}, {},'Glucose')


def test_changed_case_cannot_bypass_authoritative_reconciliation():
    old=bundle('contradictory');previous=ws.analyze(old)
    changed=data('contradictory',name='Synthetic clarified Zinc',extra='',directory='Zinc mass concentration, point in time, quantitative. Method is not clinically distinguishing.')
    new=ws.prepare(changed,independent=True,scope=True,rationale='AUTOMATED TEST source update')
    with pytest.raises(SourceError):ws.manual(new,previous)
    changed.update(revision_field='description',revision_quote='Zinc mass concentration',revision_why='AUTOMATED TEST authoritative source correction replaces the opposing assertion.')
    corrected=ws.prepare(changed,independent=True,scope=True,rationale='AUTOMATED TEST independent revised source review')
    r=ws.manual(corrected,previous)
    assert r.original==previous.original and r.source_history
    assert all(m.meaning.state=='unknown' for m in r.current.response.profiles[0].readings)
    unchanged_contradiction=ws.prepare(data('contradictory',name='Synthetic still conflicting',revision_field='description',revision_quote='Zinc mass concentration',revision_why='AUTOMATED TEST update cannot clear actual contradictory evidence.'),
        independent=True,scope=True,rationale='AUTOMATED TEST independent revised source review')
    with pytest.raises(ValueError):ws.manual(unchanged_contradiction,previous)
