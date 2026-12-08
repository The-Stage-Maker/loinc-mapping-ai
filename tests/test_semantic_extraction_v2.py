"""Fresh synthetic-only V2 development; original pilots are exposed replay checks."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from pydantic import ValidationError
from openai.lib._parsing._responses import type_to_text_format_param
from src.models import AssayInput,Candidate
from src.extraction import fingerprint
from src.scoring import score_pool,load_scoring_config
from src.search import SearchResult
from src.scoring_models import AXES
from src.semantic_extraction_v2.contracts import Response,Profile,Known,Unknown,Conflicted,Quote
from src.semantic_extraction_v2.validation import validate_profile
from src.semantic_extraction_v2.notices import dispose
from src.semantic_extraction_v2.review import Snapshot,comparison,confirmation,source_only_comparison
from src.semantic_extraction_v2.service import decode,diagnostics,payload,Baseline,InterceptedProvider,extract
from src.llm.openai_schema import validate_wire_shape
from src.llm.usage import UsageLedger
from src.llm.openai_settings import OpenAISettings
from evaluation.quality.design import ProposedSettings


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import socket
    def block(*a,**kw):raise AssertionError('No network in Semantic Extraction V2')
    monkeypatch.setattr(socket.socket,'connect',block)
    monkeypatch.setattr(socket,'create_connection',block)


@pytest.fixture
def fresh():
    description=('Synthetic Analyte Delta mass concentration, point in time, serum or plasma, quantitative. '
                 'Method is not clinically distinguishing. The analytical method is not specified.')
    assay=AssayInput(local_name='Fresh synthetic Delta development fixture',mapping_type='result',
        description=description,component_hint='Synthetic Analyte Delta',specimen='serum or plasma',
        units='mg/L',result_format='quantitative',collection_timing='point in time',method=None)
    values={'component':('Synthetic Analyte Delta','component_hint','Synthetic Analyte Delta'),
            'property':('MCnc','description','mass concentration'),
            'time_aspect':('Pt','collection_timing','point in time'),
            'system':('Ser/Plas','specimen','serum or plasma'),
            'scale':('Qn','result_format','quantitative'),
            'method_applicability':('no','description','Method is not clinically distinguishing.')}
    readings=[]
    for axis in (*AXES,'method_applicability'):
        if axis=='method':
            meaning={'state':'unknown','value':None,'provenance':'unknown',
                     'explanation':{'kind':'absence','track':'result','source_field':'method'}}
        else:
            v,field,text=values[axis]
            meaning={'state':'known','value':v,'provenance':'explicit','rationale':None,
                     'evidence':{'track':'result','source_field':field,'text':text,'item_index':None}}
        readings.append({'axis':axis,'meaning':meaning})
    response={'component_version':'semantic-extraction-v2.0','mapping_type':'result',
              'profiles':[{'track':'result','readings':readings,'notices':[]}]}
    return assay,response


def at(data,axis):
    return next(r for r in data['profiles'][0]['readings'] if r['axis']==axis)['meaning']


def profile(data):
    return Response.model_validate(data).profiles[0]


def snapshot(assay,data):
    return Snapshot(assay.model_dump_json(),Response.model_validate(data).model_dump_json(),
                    'Synthetic development','mock','semantic-extraction-prompt-v2.0')


def pool():
    candidate=Candidate(loinc_num='SYNTHETIC-DELTA',long_common_name='SYNTHETIC ONLY Delta fixture',
        component='Synthetic Analyte Delta',property='MCnc',time_aspect='Pt',system='Ser/Plas',
        scale='Qn',method='',status='ACTIVE',loinc_version='SYNTHETIC-NOT-OFFICIAL')
    return SearchResult('synthetic','synthetic','result','SYNTHETIC_FIXTURE','SYNTHETIC-NOT-OFFICIAL',50,10,active=[candidate])


def scored(comparison):
    return score_pool(comparison,pool(),load_scoring_config(Path('config/scoring.json')))


def test_valid_absence_unknown_is_not_positive_support(fresh):
    assay,data=fresh
    p=profile(data);assert not validate_profile(assay,p)
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.method.value is None and c.method.provenance=='unknown'
    assert c.method_distinguishing=='no'
    s=scored(c)
    assert s.shortlist and s.shortlist[0].weighted_score==92
    assert a['assigned_code'] is None and a['requires_human_review']


def test_unknown_without_explanation_valid(fresh):
    assay,data=fresh;at(data,'method')['explanation']=None
    assert not validate_profile(assay,profile(data))


@pytest.mark.parametrize('change',[{'value':None},{'value':'unknown'},{'provenance':'unknown'}])
def test_null_or_placeholder_cannot_be_known(fresh,change):
    _,data=fresh;at(data,'component').update(change)
    with pytest.raises(ValidationError):Response.model_validate(data)


def test_anchored_uncertainty_is_unknown(fresh):
    assay,data=fresh
    at(data,'method')['explanation']={'kind':'uncertainty','evidence':{
        'track':'result','source_field':'description','text':'The analytical method is not specified.','item_index':None}}
    assert not validate_profile(assay,profile(data))
    c,_=source_only_comparison(snapshot(assay,data),'result')
    assert c.method.value is None and c.method_distinguishing=='no'


@pytest.mark.parametrize('text',['fabricated method uncertainty','"The analytical method is not specified."','method:null'])
def test_uncertainty_bad_anchors_fail_and_do_not_gain_eligibility(fresh,text):
    assay,data=fresh
    at(data,'method')['explanation']={'kind':'uncertainty','evidence':{
        'track':'result','source_field':'description','text':text,'item_index':None}}
    findings=validate_profile(assay,profile(data))
    assert any(f.rule=='QUOTE.ANCHOR' for f in findings)
    c,_=source_only_comparison(snapshot(assay,data),'result')
    assert c.component.provenance=='explicit' and c.method_distinguishing=='unknown'
    assert not scored(c).shortlist


def test_uncertainty_quote_does_not_imply_known_value(fresh):
    assay,data=fresh
    at(data,'method')['explanation']={'kind':'uncertainty','evidence':{
        'track':'result','source_field':'description','text':'mass concentration','item_index':None}}
    assert any(f.rule=='UNCERTAINTY.MEANING' for f in validate_profile(assay,profile(data)))


def test_structured_absence_not_string_quote(fresh):
    assay,data=fresh
    at(data,'method')['explanation']['text']='method:null'
    with pytest.raises(ValidationError):Response.model_validate(data)


def test_false_absence_with_known_source_is_blocked(fresh):
    assay,data=fresh;assay=assay.model_copy(update={'method':'a specified method'})
    findings=validate_profile(assay,profile(data))
    assert any(f.rule=='ABSENCE.NOT_OBSERVED' for f in findings)


def test_unknown_applicability_preserves_core_but_blocks_shortlist(fresh):
    assay,data=fresh
    # Remove the explicit no-applicability statement from source and output.
    assay=assay.model_copy(update={'description':assay.description.replace('Method is not clinically distinguishing. ','')})
    at(data,'method_applicability').clear()
    at(data,'method_applicability').update(state='unknown',value=None,provenance='unknown',explanation=None)
    c,_=source_only_comparison(snapshot(assay,data),'result')
    assert c.component.provenance=='explicit' and c.property.value=='MCnc'
    assert c.method_distinguishing=='unknown'
    s=scored(c);assert s.ranked_active[0].weighted_score==92 and not s.shortlist


def test_conflicts_preserve_both_and_cannot_create_candidate_hard_conflict(fresh):
    assay,data=fresh;assay=assay.model_copy(update={'supporting_notes':'substance concentration'})
    first=copy.deepcopy(at(data,'property'))
    second=copy.deepcopy(first);second['value']='SCnc';second['evidence'].update(source_field='supporting_notes',text='substance concentration')
    at(data,'property').clear();at(data,'property').update(state='conflicted',value=None,provenance='unknown',assertions=[first,second])
    p=profile(data);assert len(p.by_axis()['property'].assertions)==2
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.property.value is None and c.component.value=='Synthetic Analyte Delta'
    s=scored(c);assert not s.shortlist and not s.ranked_active[0].hard_conflicts
    assert any(f['rule']=='CONFLICT.UNRESOLVED' for f in a['findings'])


def test_fake_conflict_requires_distinct_supported_assertions(fresh):
    assay,data=fresh;one=copy.deepcopy(at(data,'property'))
    at(data,'property').clear();at(data,'property').update(state='conflicted',value=None,provenance='unknown',assertions=[one,copy.deepcopy(one)])
    with pytest.raises(ValidationError):Response.model_validate(data)


@pytest.mark.parametrize('source',['component','property','time_aspect','invented'])
def test_source_key_enum_rejects_noninput_fields(fresh,source):
    _,data=fresh;at(data,'component')['evidence']['source_field']=source
    with pytest.raises(ValidationError):Response.model_validate(data)


@pytest.mark.parametrize('text',['"mass concentration"','property: mass concentration; scale: quantitative','made up'])
def test_wrapped_composite_or_fabricated_known_quote(fresh,text):
    assay,data=fresh;at(data,'property')['evidence']['text']=text
    assert any(f.rule=='QUOTE.ANCHOR' for f in validate_profile(assay,profile(data)))


def test_unsupported_interpretation_stays_unknown(fresh):
    assay,data=fresh;at(data,'property')['value']='SCnc'
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.property.value is None and not scored(c).shortlist
    assert a['findings']


def test_wrong_track_rejected_whole(fresh):
    _,data=fresh;at(data,'system')['evidence']['track']='order'
    with pytest.raises(ValidationError):Response.model_validate(data)


def test_cross_track_scope_unverified_not_confirmed(fresh):
    assay,data=fresh
    original=assay.model_copy(update={'mapping_type':'both','description':
        'Order request: unspecified procedure. Result details: '+assay.description})
    p=profile(data)
    findings=validate_profile(original,p)
    # A result description segment is not proof for a requested order profile.
    order=copy.deepcopy(data);order['mapping_type']='order';order['profiles'][0]['track']='order'
    for r in order['profiles'][0]['readings']:
        m=r['meaning']
        if m['state']=='known':m['evidence']['track']='order'
        elif m.get('explanation'):m['explanation']['track']='order'
    assert any(f.rule=='TRACK.UNVERIFIED_SCOPE' for f in validate_profile(original,profile(order)))
    assert not any(f.rule=='TRACK.UNVERIFIED_SCOPE' for f in findings if f.axis=='property')


def test_fresh_shared_section_scopes_both(fresh):
    assay,data=fresh
    original=assay.model_copy(update={'mapping_type':'both','description':'[shared]'+assay.description+'[/shared]'})
    at(data,'property')['evidence'].update(source_field='description',text='mass concentration')
    assert not any(f.rule=='TRACK.UNVERIFIED_SCOPE' and f.axis=='property' for f in validate_profile(original,profile(data)))


@pytest.mark.parametrize('code,axis',[('preserve_specimen_scope','system'),('method_identity_unspecified','method'),('do_not_infer_method','method')])
def test_supported_advisories_have_bound_disposition(fresh,code,axis):
    assay,data=fresh
    data['profiles'][0]['notices']=[dict(code=code,axis=axis,proposed_severity='blocking',stage='review',detail=None)]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    d=a['notice_dispositions'][0]
    assert not d['blocked_axes'] and d['proof'] and d['input_binding']==fingerprint(assay)
    assert c.system.value=='Ser/Plas' and c.method_distinguishing=='no'
    assert scored(c).shortlist and 'not human' in d['reviewer']


@pytest.mark.parametrize('code,axis',[('unclassified','system'),('global_integrity','all'),('material_contradiction','all')])
def test_unclassified_global_and_contradictory_notices_fail_closed(fresh,code,axis):
    assay,data=fresh
    data['profiles'][0]['notices']=[dict(code=code,axis=axis,proposed_severity='informational',stage='review',detail=None)]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.component.value is None and not scored(c).shortlist


def test_axis_specific_unresolved_notice_retains_unaffected_facts(fresh):
    assay,data=fresh
    data['profiles'][0]['notices']=[dict(code='eligibility_uncertainty',axis='system',proposed_severity='informational',stage='eligibility',detail='Unresolved matrix')]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.system.value is None and c.property.value=='MCnc' and c.method_distinguishing=='no'
    assert not scored(c).shortlist


def test_model_category_or_extra_prose_cannot_clear_notice(fresh):
    assay,data=fresh
    data['profiles'][0]['notices']=[dict(code='preserve_specimen_scope',axis='system',proposed_severity='informational',
        stage='review',detail='Extra unsupported claim')]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.system.value is None and a['notice_dispositions'][0]['rule']=='NOTICE.UNCLASSIFIED'


def test_advisory_requires_verified_source_not_just_category(fresh):
    assay,data=fresh;at(data,'system')['evidence']['text']='fake serum/plasma quote'
    data['profiles'][0]['notices']=[dict(code='preserve_specimen_scope',axis='system',proposed_severity='advisory',stage='review',detail=None)]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.system.value is None and not a['notice_dispositions'][0]['proof']


def test_stale_confirmation_and_current_input_fail(fresh):
    assay,data=fresh;s=snapshot(assay,data);p=s.response.profiles[0]
    tokens={'property':confirmation(s,p,'property')}
    changed=copy.deepcopy(data);at(changed,'property')['rationale']='changed'
    with pytest.raises(ValueError,match='Stale'):
        comparison(snapshot(assay,changed),assay,'result',tokens,origin='human_review')
    with pytest.raises(ValueError,match='Source changed'):
        comparison(s,assay.model_copy(update={'units':'other'}),'result',tokens,origin='human_review')


def test_inferences_never_upgrade_or_satisfy_core_eligibility(fresh):
    assay,data=fresh;m=at(data,'property');m.update(provenance='inferred',rationale='A clue, not a fact')
    c,_=source_only_comparison(snapshot(assay,data),'result')
    assert c.property.provenance=='inferred' and not scored(c).shortlist


@pytest.mark.parametrize('task',['A','D'])
def test_strict_schema_and_shared_input_fairness(fresh,tmp_path,task):
    assay,data=fresh;s=ProposedSettings(ledger_path=tmp_path/'ledger.sqlite3')
    wire,bound,schema=payload(assay,s,task=task)
    assert type_to_text_format_param(schema)['schema']==schema.model_json_schema()
    if task=='A':data.update(proposals=['INVALID-PROPOSAL'],abstain=False)
    validate_wire_shape(data,schema.model_json_schema())
    decode(data,assay,task=task)
    assert json.loads(wire['input'][1]['content'])==assay.model_dump(mode='json')
    assert not wire['store'] and not wire['tools'] and not wire['background'] and wire['reasoning']=={'effort':'low'}


def test_multiple_evidence_errors_reported_no_partial_projection(fresh):
    assay,data=fresh
    at(data,'property')['evidence']['text']='first fabricated'
    at(data,'system')['evidence']['text']='second fabricated'
    report=diagnostics(data,assay)
    assert report['domain_accepted'] and len(report['evidence']['result'])>=2
    at(data,'method').update(state='known',value=None,provenance='explicit')
    report=diagnostics(data,assay)
    assert not report['domain_accepted'] and report['errors'] and report['evidence']=='not_reached'


def test_sdk_intercepted_transport_and_local_ledger(fresh,tmp_path,monkeypatch):
    import httpx,openai
    assay,data=fresh;monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=ProposedSettings(ledger_path=tmp_path/'runtime/usage.sqlite3',enabled=True,live_approved=True)
    def handler(request):
        wire=json.loads(request.content)
        assert wire['text']['format']['strict'] and wire['max_output_tokens']==8000
        return httpx.Response(200,json={'id':'resp_toy','object':'response','created_at':0,'model':s.model,
            'status':'completed','output':[{'id':'msg_toy','type':'message','role':'assistant','status':'completed',
            'content':[{'type':'output_text','text':json.dumps(data),'annotations':[]}]}],
            'usage':{'input_tokens':100,'output_tokens':100,'total_tokens':200}})
    def factory(**kw):
        assert kw['max_retries']==0
        return openai.OpenAI(**kw,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    ledger=UsageLedger(s.ledger_path)
    provider=InterceptedProvider(s,tmp_path,client_factory=factory,ledger=ledger)
    snap=extract(provider,assay)
    assert snap.mode=='toy' and snap.response.component_version=='semantic-extraction-v2.0'
    assert ledger.summary()['attempts']==1


def test_original_unchanged_pilots_are_exposed_not_migrated():
    from evaluation.live.baseline import BaselineResponse
    from src.llm.openai_schema import OpenAIExtractionResponse
    manifest_path=Path('runtime/evaluation_quality_pilot/manifest.json')
    if not manifest_path.exists():pytest.skip('Protected pilot captures unavailable; never fabricate replay data')
    m=json.loads(manifest_path.read_text())
    outcomes=[]
    for slot in m['grant']['slots']:
        capture_path=Path('runtime/evaluation_live_audit')/(slot['request_key']+'.json')
        if not capture_path.exists():pytest.skip('Protected pilot capture unavailable; replay unobserved')
        capture=json.loads(capture_path.read_text())
        raw=json.loads(capture['raw_text'])
        old=BaselineResponse if slot['task']=='A' else OpenAIExtractionResponse
        try:old.model_validate(raw);outcomes.append('valid')
        except ValidationError:outcomes.append('invalid')
        with pytest.raises(ValidationError):Response.model_validate(raw)
    assert outcomes==['invalid','valid','invalid','invalid']


def test_production_review_requires_explicit_current_actions(fresh):
    assay,data=fresh;s=snapshot(assay,data);p=s.response.profiles[0]
    c,a=comparison(s,assay,'result',{},origin='human_review')
    assert all(getattr(c,axis).value is None for axis in AXES) and not scored(c).shortlist
    tokens={axis:confirmation(s,p,axis) for axis,m in p.by_axis().items() if isinstance(m,Known)}
    c,a=comparison(s,assay,'result',tokens,origin='human_review')
    assert c.component.value and a['assigned_code'] is None and a['requires_human_review']


def test_disposition_has_actual_quote_and_absence_proof(fresh):
    assay,data=fresh
    data['profiles'][0]['notices']=[dict(code='do_not_infer_method',axis='method',proposed_severity='advisory',stage='review',detail=None)]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    d=a['notice_dispositions'][0]
    proof=json.loads(d['evidence_json'])
    assert proof[0]['text']=='Method is not clinically distinguishing.'
    assert proof[1]['kind']=='observed_absence' and proof[1]['observed'] is None
    assert 'text' not in proof[1] and d['proof']


def test_altered_original_source_scope_cannot_be_hidden(fresh):
    assay,data=fresh;s=snapshot(assay,data)
    from dataclasses import replace
    unsafe=replace(s,original_input_json=assay.model_copy(update={'units':'changed'}).model_dump_json())
    with pytest.raises(ValueError,match='Original source'):
        source_only_comparison(unsafe,'result')


def test_scope_binding_preserved_when_projecting_both(fresh):
    assay,data=fresh
    original=assay.model_copy(update={'mapping_type':'both'})
    s=snapshot(assay,data)
    from dataclasses import replace
    c,a=source_only_comparison(replace(s,original_input_json=original.model_dump_json()),'result')
    assert c.component.value is None and a['findings'] and not scored(c).shortlist


def test_omitted_material_notice_does_not_hide_input_contradiction(fresh):
    assay,data=fresh
    assay=assay.model_copy(update={'supporting_notes':'substance concentration'})
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.property.value is None and any(i['rule']=='CONSISTENCY.INPUT' for i in a['findings'])


def test_v2_metric_preserves_exact_and_general_equivalence(fresh):
    from evaluation.semantic_v2.metrics import axis_diagnostics
    assay,data=fresh;at(data,'property')['value']='mass concentration'
    refs=NS(axes={'property':NS(state='KNOWN',values=['MCnc']),
                 'method':NS(state='UNKNOWN',values=[])})
    report=axis_diagnostics(refs,profile(data),domain_accepted=True,original_input_hash=fingerprint(assay))
    assert report['rows'][0]['exact'] is False and report['rows'][0]['semantic_equivalent'] is True
    assert report['rows'][0]['raw']=='mass concentration' and report['rows'][0]['canonical']=='MCnc'
    assert report['rows'][1]['unknown_correct'] is True
    failed=axis_diagnostics(refs,None,domain_accepted=False,original_input_hash=fingerprint(assay))
    assert failed['rows'][0]['semantic_equivalent'] is False


def test_v2_pipeline_calls_original_raw_query_and_preserves_assignment_boundary(fresh,tmp_path,monkeypatch):
    import evaluation.semantic_v2.pipeline as pipeline
    from evaluation.contracts import RawCase
    from src.llm.base import ProviderReply
    assay,data=fresh;calls=[]
    settings=NS(scoring_config_path=Path('config/scoring.json'))
    monkeypatch.setattr(pipeline,'search_candidates',lambda settings,query,track:(calls.append((query,track)) or pool()))
    case=RawCase(case_id='TOY-v2-fresh',input=assay)
    reply=ProviderReply(json.dumps(data),'Fresh synthetic','mock','semantic-extraction-prompt-v2.0')
    output=pipeline.process(case,reply,settings,task='D',track='result')
    assert calls==[(assay.component_hint,'result')]
    assert output['scoring'].shortlist and output['assigned_code'] is None


def test_human_acceptance_remains_deliberate_for_v2_shortlist(fresh):
    from src.human_decision import DecisionHistory,context_for,DecisionInput,Outcome
    assay,data=fresh
    c,a=source_only_comparison(snapshot(assay,data),'result')
    report=scored(c);history=DecisionHistory();context=context_for(report);history.observe(context)
    with pytest.raises(ValueError):
        history.accepted_for_downstream(context)
    with pytest.raises(ValueError):
        DecisionInput(outcome=Outcome.ACCEPT_EXISTING_CANDIDATE,
            candidate_code='SYNTHETIC-DELTA',rationale='Synthetic evidence checked for this development fixture.',
            human_confirmed=False)
    request=DecisionInput(outcome=Outcome.REQUEST_CLARIFICATION,
        rationale='Obtain additional synthetic protocol clarification.',clarification_needs=['Confirm intended protocol.'])
    decision=history.record(context,request)
    assert not decision.submission_ready
    with pytest.raises(ValueError):
        history.accepted_for_downstream(context)


def test_a_v2_post_generation_preserves_order_invalid_codes_and_no_backfill(fresh,tmp_path):
    import sqlite3
    from evaluation.semantic_v2.pipeline import process
    from evaluation.contracts import RawCase
    from src.llm.base import ProviderReply
    from src.search import CANDIDATE_COLUMNS
    assay,data=fresh;data.update(proposals=['MISSING-SYNTHETIC','SYNTHETIC-DELTA'],abstain=False)
    dbpath=tmp_path/'SYNTHETIC_NOT_OFFICIAL.sqlite3'
    candidate=pool().active[0]
    with sqlite3.connect(dbpath) as db:
        db.execute('create table loinc ('+','.join('"'+c+'" TEXT' for c in CANDIDATE_COLUMNS.values())+')')
        db.execute('insert into loinc values ('+','.join('?' for _ in CANDIDATE_COLUMNS)+')',
                   tuple(getattr(candidate,k) for k in CANDIDATE_COLUMNS))
    settings=NS(db_path=dbpath,loinc_version='SYNTHETIC-NOT-OFFICIAL',scoring_config_path=Path('config/scoring.json'))
    output=process(RawCase(case_id='TOY-v2-fresh',input=assay),
        ProviderReply(json.dumps(data),'SYNTHETIC','mock','baseline-a-v2'),settings,task='A',track='result')
    assert output['raw_codes']==['MISSING-SYNTHETIC','SYNTHETIC-DELTA']
    assert output['invalid_codes']==['MISSING-SYNTHETIC'] and output['guarded_codes']==['SYNTHETIC-DELTA']
    assert output['assigned_code'] is None


def test_mismatched_notice_category_axis_is_globally_unclassified(fresh):
    assay,data=fresh
    data['profiles'][0]['notices']=[dict(code='preserve_specimen_scope',axis='method',
        proposed_severity='informational',stage='review',detail=None)]
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.component.value is None and c.method_distinguishing=='unknown' and not scored(c).shortlist


def test_v2_decision_context_bound_to_review_and_no_auto_accept(fresh):
    from src.semantic_extraction_v2.review import decision_context
    from src.human_decision import DecisionHistory
    assay,data=fresh;s=snapshot(assay,data);p=s.response.profiles[0]
    tokens={a:confirmation(s,p,a) for a,m in p.by_axis().items() if isinstance(m,Known)}
    c,a=comparison(s,assay,'result',tokens,origin='human_review')
    context=decision_context(s,assay,'result',tokens,scored(c))
    assert context.profile_provenance.prompt_version=='semantic-extraction-prompt-v2.0'
    history=DecisionHistory();history.observe(context)
    with pytest.raises(ValueError):history.accepted_for_downstream(context)
    with pytest.raises(ValueError):
        decision_context(s,assay,'result',{},scored(c))


def test_known_quote_negation_and_modifier_guards(fresh):
    assay,data=fresh
    assay=assay.model_copy(update={'component_hint':'Synthetic Analyte Delta/ratio'})
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.component.value is None and any(f['rule']=='QUOTE.MODIFIER_CONTEXT' for f in a['findings'])


def test_explicit_other_track_section_is_not_overridden_by_requested_track(fresh):
    assay,data=fresh
    assay=assay.model_copy(update={'mapping_type':'order','description':'[result]'+assay.description+'[/result]'})
    data['mapping_type']='order';data['profiles'][0]['track']='order'
    for r in data['profiles'][0]['readings']:
        m=r['meaning']
        if m['state']=='known':m['evidence']['track']='order'
        elif m.get('explanation'):m['explanation']['track']='order'
    findings=validate_profile(assay,profile(data))
    assert any(f.axis=='property' and f.rule=='TRACK.UNVERIFIED_SCOPE' for f in findings)


def test_wire_error_does_not_hide_independent_domain_diagnostics(fresh):
    assay,data=fresh
    at(data,'property')['evidence']['source_field']='property'
    at(data,'system')['evidence']['source_field']='nonexistent'
    result=diagnostics(data,assay)
    assert not result['domain_accepted'] and result['evidence']=='not_reached'
    assert len(result['errors'])>=3 and result['errors'][0]['stage']=='wire'


def test_snapshot_boundary_never_coerces_invalid_citation_index(fresh):
    assay,data=fresh
    at(data,'scale')['evidence']['item_index']='0'
    with pytest.raises(ValidationError):Response.model_validate(data)
    unsafe=Snapshot(assay.model_dump_json(),json.dumps(data),'Synthetic invalid','mock','v2')
    with pytest.raises(ValidationError):source_only_comparison(unsafe,'result')


def test_omitted_negation_cannot_establish_component(fresh):
    assay,data=fresh
    assay=assay.model_copy(update={'component_hint':'No Synthetic Analyte Delta'})
    c,a=source_only_comparison(snapshot(assay,data),'result')
    assert c.component.value is None and not scored(c).shortlist
    assert any(f['rule']=='QUOTE.NEGATION_CONTEXT' for f in a['findings'])


def test_explicit_other_track_property_does_not_poison_own_track(fresh):
    assay,data=fresh
    original=assay.model_copy(update={'mapping_type':'both','units':None,'description':
        '[order]The requested property is substance concentration.[/order]'
        '[result]The reported property is mass concentration.[/result]'})
    at(data,'property')['evidence'].update(source_field='description',text='mass concentration')
    findings=validate_profile(original,profile(data))
    assert not any(f.axis=='property' for f in findings)
    order=copy.deepcopy(data);order['mapping_type']='order';order['profiles'][0]['track']='order'
    for r in order['profiles'][0]['readings']:
        m=r['meaning']
        if m['state']=='known':m['evidence']['track']='order'
        elif m.get('explanation'):m['explanation']['track']='order'
    at(order,'property')['value']='SCnc'
    at(order,'property')['evidence'].update(text='substance concentration')
    assert not any(f.axis=='property' for f in validate_profile(original,profile(order)))


def test_unscoped_opposing_assertion_is_not_silently_ignored(fresh):
    assay,data=fresh
    original=assay.model_copy(update={'mapping_type':'both','units':None,
        'description':'[result]mass concentration[/result]',
        'supporting_notes':'substance concentration'})
    at(data,'property')['evidence'].update(source_field='description',text='mass concentration')
    assert any(f.axis=='property' and f.rule=='CONSISTENCY.INPUT' for f in validate_profile(original,profile(data)))
