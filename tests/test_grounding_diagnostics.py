"""SIMULATED independent reviews/failures. Never reproduction of discarded live output."""
import json
import sqlite3
from pathlib import Path
import pytest
from test_candidate_review import report,profile,candidate
from test_openai_provider import FakeClient,api_response
from src.candidate_review import (build_review_context,CandidateReviewResponse,validate_review,
    run_review,ReviewError,ContextSnapshot)
from src.grounding_diagnostics import GroundingError,RULE_IDS,sanitize_grounding
from src.llm.openai_candidate_review import OpenAICandidateReviewProvider,review_fingerprint
from src.llm.openai_provider import OpenAIProviderError
from src.llm.openai_settings import load_openai_settings,review_settings
from src.llm.usage import UsageLedger,BudgetError


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import socket
    def blocked(*a,**k):raise AssertionError('No network in diagnostic tests')
    monkeypatch.setattr(socket.socket,'connect',blocked)
    monkeypatch.setattr(socket,'create_connection',blocked)


def ref(context,kind,code=None,axis=None):
    return next(k for k,v in context.references.items() if (v.kind,v.candidate_code,v.axis)==(kind,code,axis))


def independent(context):
    """Hand-authored schema/fact-backed response, no Mock provider dependency."""
    return {'context_id':context.context_id,'mapping_type':context.mapping_type,'outcome':context.outcome,
        'candidate_reviews':[{'candidate_code':x.candidate.loinc_num,'claims':[
            {'kind':'AXIS_'+comp.state,'axis':comp.axis,'evidence_refs':[ref(context,'axis',x.candidate.loinc_num,comp.axis)]}
            for comp in reversed(x.comparisons)]} for x in reversed(context.eligible)],
        'excluded_discussions':[{'candidate_code':x.candidate.loinc_num,'claims':[
            {'kind':'EXCLUDED','axis':None,'evidence_refs':[ref(context,'exclusion',x.candidate.loinc_num)]},
            *[{'kind':'HARD_CONFLICT','axis':c.axis,'evidence_refs':[ref(context,'hard_conflict',x.candidate.loinc_num,c.axis)]} for c in x.hard_conflicts]]} for x in reversed(context.excluded)],
        'comparisons':[],'questions':[{'evidence_refs':[k]} for k in reversed(context.unresolved)],
        'limitation_refs':[ref(context,'retrieval')],'requires_human_review':True}


def failed_case(rule):
    c=build_review_context(report(),profile_origin='synthetic_test').context;d=independent(c)
    discussion=d['candidate_reviews'][0];claim=discussion['claims'][0]
    # The first hand-authored claim is Method UNKNOWN, intentionally not Mock order.
    code=discussion['candidate_code'];excluded=d['excluded_discussions'][0];x=excluded['candidate_code']
    if rule=='CONTEXT_ID':d['context_id']='PRIVATE WRONG ID'
    elif rule=='TRACK':d['mapping_type']='order'
    elif rule=='OUTCOME':d['outcome']='NO_ELIGIBLE_IN_POOL'
    elif rule=='REFERENCE_UNKNOWN':claim['evidence_refs']=['PRIVATE REFERENCE sk-synthetic-secret']
    elif rule=='REFERENCE_TRACK':
        k=claim['evidence_refs'][0];c.references[k]=c.references[k].model_copy(update={'mapping_type':'order'})
    elif rule=='REFERENCE_KIND':claim['evidence_refs']=[ref(c,'points',code)]
    elif rule=='REFERENCE_CANDIDATE':claim['evidence_refs']=[ref(c,'axis',x,'method')]
    elif rule=='REFERENCE_AXIS':claim['evidence_refs']=[ref(c,'axis',code,'property')]
    elif rule=='CANDIDATE_DUPLICATE':d['candidate_reviews'].append(discussion.copy())
    elif rule=='CANDIDATE_ALLOWLIST':discussion['candidate_code']=x
    elif rule=='ELIGIBLE_COVERAGE':d['candidate_reviews']=[]
    elif rule=='CLAIM_DUPLICATE':discussion['claims'].append(claim.copy())
    elif rule=='EXCLUDED_AXIS':excluded['claims']=[{'kind':'AXIS_MATCH','axis':'component','evidence_refs':[ref(c,'axis',x,'component')]}]
    elif rule=='COMPARISON_STATE':claim['kind']='AXIS_MATCH'
    elif rule=='EXCLUDED_SCORE':excluded['claims']=[{'kind':'POINTS','axis':None,'evidence_refs':[ref(c,'points',x)]}]
    elif rule=='UNEXPECTED_AXIS':discussion['claims']=[{'kind':'COVERAGE','axis':'method','evidence_refs':[ref(c,'coverage',code)]}]
    elif rule=='METHOD_OPTIONAL':discussion['claims']=[{'kind':'METHOD_OPTIONAL','axis':'method','evidence_refs':[ref(c,'method')]}]
    elif rule=='EXCLUSION':excluded['claims'][0]['axis']='property'
    elif rule=='HARD_CONFLICT':
        k=excluded['claims'][1]['evidence_refs'][0];c.references[k]=c.references[k].model_copy(update={'index':-1})
    elif rule=='PAIR_ALLOWLIST':d['comparisons']=[{'left_code':code,'right_code':x,'axis':'property','evidence_refs':[ref(c,'axis',code,'property'),ref(c,'axis',x,'property')]}]
    elif rule=='PAIR_DIFFERENCE':
        c=build_review_context(report(items=[candidate(),candidate('SYNTHETIC-B')])).context;d=independent(c)
        d['comparisons']=[{'left_code':'SYNTHETIC-A','right_code':'SYNTHETIC-B','axis':'property','evidence_refs':[ref(c,'axis','SYNTHETIC-A','property'),ref(c,'axis','SYNTHETIC-B','property')]}]
    elif rule=='QUESTION_SET':d['questions']=[{'evidence_refs':[ref(c,'profile',axis='method')]}]
    elif rule=='CONTEXT_AXIS':c.eligible[0].comparisons.pop()
    else:raise AssertionError('Missing rule fixture')
    return c,d


@pytest.mark.parametrize('rule',sorted(RULE_IDS))
def test_every_grounding_rule_has_safe_diagnostic(rule):
    c,d=failed_case(rule)
    with pytest.raises(GroundingError) as caught:validate_review(c,CandidateReviewResponse.model_validate(d))
    finding=caught.value.finding
    assert finding['rule_id']=='GR.'+rule and finding['disposition']=='WITHHELD'
    assert finding['mapping_type']=='result' and finding['stage']=='evidence_validation'
    assert 'PRIVATE' not in json.dumps(finding) and 'sk-synthetic' not in json.dumps(finding)
    assert finding==sanitize_grounding(finding)


def test_independent_valid_ordering_uncertainty_and_compatibility():
    c=build_review_context(report(profile(system='serum'),[candidate(),candidate('SYNTHETIC-B',system='Ser'),candidate('SYNTHETIC-X',property='SCnc')])).context
    d=independent(c)
    d['comparisons']=[{'left_code':'SYNTHETIC-B','right_code':'SYNTHETIC-A','axis':'system',
        'evidence_refs':[ref(c,'axis','SYNTHETIC-B','system'),ref(c,'axis','SYNTHETIC-A','system')]}]
    validate_review(c,CandidateReviewResponse.model_validate(d))
    assert any(x['kind']=='AXIS_COMPATIBLE' for review in d['candidate_reviews'] for x in review['claims'])
    unknown=build_review_context(report(profile(property=None,scale=None))).context
    questions=independent(unknown);assert len(questions['questions'])>=2
    validate_review(unknown,CandidateReviewResponse.model_validate(questions))
    # Wording is not an output field; changing supplied controller question text
    # cannot make a correctly referenced/reordered response invalid.
    unknown.unresolved.update({k:'Alternate synthetic controller wording' for k in unknown.unresolved})
    validate_review(unknown,CandidateReviewResponse.model_validate(questions))


def test_independent_eligible_plus_excluded_and_optional_method():
    c=build_review_context(report()).context;d=independent(c)
    d['candidate_reviews'][0]['claims'] += [
        {'kind':'METHOD_OPTIONAL','axis':None,'evidence_refs':[ref(c,'method')]},
        {'kind':'POINTS','axis':None,'evidence_refs':[ref(c,'points','SYNTHETIC-A')]},
        {'kind':'COVERAGE','axis':None,'evidence_refs':[ref(c,'coverage','SYNTHETIC-A')]}]
    validate_review(c,CandidateReviewResponse.model_validate(d))
    # Excluded conflict-axis explanations remain accepted as before.
    d['excluded_discussions'][0]['claims'].append({'kind':'AXIS_CONFLICT','axis':'property','evidence_refs':[ref(c,'axis','SYNTHETIC-X','property')]})
    validate_review(c,CandidateReviewResponse.model_validate(d))


@pytest.mark.parametrize('rule',sorted(RULE_IDS))
def test_fake_api_captures_rule_before_discard_and_preserves_usage(tmp_path,monkeypatch,rule):
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=load_openai_settings(tmp_path,{'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true','OPENAI_REVIEW_MAX_INPUT_TOKENS':'45000'})
    c,d=failed_case(rule);data=CandidateReviewResponse.model_validate(d)
    fake=FakeClient(api_response(data));p=OpenAICandidateReviewProvider(s,tmp_path,consent=True,client_factory=fake.factory)
    # Structural context defenses can be tested at the same callback as model errors.
    with pytest.raises(OpenAIProviderError) as caught:p.review_candidates(c)
    diag=caught.value.diagnostics
    assert diag['grounding_failure']['rule_id']=='GR.'+rule
    assert diag['usage']['input_tokens']==1000 and diag['usage']['output_tokens']==2000
    assert p.ledger.summary()['failed']==1 and p.ledger.summary()['unknown_usage']==0
    assert p.ledger.summary()['estimated_or_reserved_usd']==pytest.approx(.00975)
    files=list(s.ledger_path.with_suffix('.diagnostics').glob('*.json'));assert len(files)==1
    stored=files[0].read_text()
    assert json.loads(stored)['grounding_failure']==diag['grounding_failure']
    assert 'PRIVATE' not in stored and 'synthetic-test-secret' not in stored
    assert 'Synthetic protocol specifies' not in stored and data.model_dump_json() not in stored


def test_unsafe_diagnostic_metadata_never_persisted():
    raw={'rule_id':'GR.REFERENCE_UNKNOWN','candidate_id':'PRIVATE','claim_type':'PRIVATE','mapping_type':'PRIVATE',
        'reference_id':'sk-PRIVATE','location':['PRIVATE',999999], 'expected':'PRIVATE','observed':'PRIVATE','arbitrary':'PRIVATE'}
    safe=sanitize_grounding(raw)
    assert 'PRIVATE' not in json.dumps(safe) and set(safe)=={'stage','rule_id','claim_type','candidate_id','mapping_type','reference_id','location','expected','observed','disposition'}


def test_existing_audited_repeat_is_not_currently_compatible_with_review_reservation(tmp_path,monkeypatch):
    """Temporary SYNTHETIC audit only; never grant on the project ledger."""
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=load_openai_settings(tmp_path,{'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true','OPENAI_REVIEW_MAX_INPUT_TOKENS':'45000'})
    c,d=failed_case('COMPARISON_STATE');fake=FakeClient(api_response(CandidateReviewResponse.model_validate(d)))
    p=OpenAICandidateReviewProvider(s,tmp_path,consent=True,client_factory=fake.factory)
    with pytest.raises(OpenAIProviderError):p.review_candidates(c)
    key=review_fingerprint(c,p.settings)
    with sqlite3.connect(p.ledger.path) as db:before=db.execute('SELECT * FROM requests').fetchall()
    # Legacy test grant binds to the same parent/fingerprint; its .024 ceiling
    # must block the review's .05175 reservation BEFORE a second fake client call.
    authorization=p.ledger.authorize_diagnostic_repeat(key,key,reason='investigate_parsing_failure')
    repeat=OpenAICandidateReviewProvider(s,tmp_path,consent=True,client_factory=fake.factory,diagnostic_authorization_id=authorization)
    with pytest.raises(BudgetError,match='reservation limit'):repeat.review_candidates(c)
    with sqlite3.connect(p.ledger.path) as db:assert db.execute('SELECT * FROM requests').fetchall()==before
    assert p.ledger.authorization_status(authorization)['consumed_at'] is None
    assert len(fake.calls)==1 and p.ledger.summary()['attempts']==1
    with pytest.raises(BudgetError,match='Duplicate'):p.review_candidates(c)


def test_independent_review_roundtrip_and_known_reference_diagnostics():
    c,d=failed_case('REFERENCE_CANDIDATE')
    roundtrip=type(c).model_validate_json(c.model_dump_json())
    with pytest.raises(GroundingError) as error:validate_review(roundtrip,CandidateReviewResponse.model_validate(d))
    diagnostic=error.value.finding
    assert diagnostic['claim_type']=='AXIS_UNKNOWN'
    assert diagnostic['candidate_id']=='SYNTHETIC-A'
    assert diagnostic['reference_id'] in c.references
    assert diagnostic['location']==['candidate_reviews',0,'claims',0,'evidence_refs',0]
    good=independent(roundtrip);validate_review(roundtrip,CandidateReviewResponse.model_validate_json(json.dumps(good)))


def test_intercepted_sdk_grounding_rejection_captures_bounded_diagnostic(tmp_path,monkeypatch):
    import openai
    import httpx
    monkeypatch.setenv('OPENAI_API_KEY','synthetic-test-secret')
    s=load_openai_settings(tmp_path,{'OPENAI_LIVE_ENABLED':'true','OPENAI_LIVE_APPROVED':'true','OPENAI_REVIEW_MAX_INPUT_TOKENS':'45000'})
    c,d=failed_case('REFERENCE_UNKNOWN');calls=[]
    def handler(request):
        calls.append(1)
        return httpx.Response(200,headers={'x-request-id':'req_0123456789abcdef'},json={
            'id':'resp_synthetic','object':'response','created_at':0,'model':s.model,'status':'completed',
            'output':[{'id':'msg_synthetic','type':'message','role':'assistant','status':'completed','content':[
                {'type':'output_text','text':json.dumps(d),'annotations':[]}]}],
            'usage':{'input_tokens':1000,'output_tokens':2000,'total_tokens':3000},'tools':[],'parallel_tool_calls':False})
    def factory(**kwargs):return openai.OpenAI(**kwargs,http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    p=OpenAICandidateReviewProvider(s,tmp_path,consent=True,client_factory=factory)
    with pytest.raises(OpenAIProviderError) as error:p.review_candidates(c)
    assert len(calls)==1 and error.value.diagnostics['grounding_failure']['rule_id']=='GR.REFERENCE_UNKNOWN'
    assert error.value.diagnostics['grounding_failure']['reference_id'] is None
    assert 'PRIVATE' not in json.dumps(error.value.diagnostics)
    assert p.ledger.summary()['failed']==1 and p.ledger.summary()['unknown_usage']==0


def test_hand_authored_valid_review_of_frozen_official_glucose_context():
    """Hypothetical response, NOT the unavailable actual model output."""
    from src.candidate_review import ReviewContext
    record=json.loads(Path('docs/candidate_review_preflight_results.json').read_text())
    c=ReviewContext.model_validate(next(x['context'] for x in record['cases'] if x['case']=='review_glucose_with_hard_conflict'))
    prefix='result:'+c.context_id[:32]+':'
    data={'context_id':c.context_id,'mapping_type':'result','outcome':'ELIGIBLE_FOR_HUMAN_REVIEW',
        'candidate_reviews':[{'candidate_code':'2345-7','claims':[
            *[{'kind':'AXIS_MATCH','axis':axis,'evidence_refs':[prefix+'2345-7:'+axis]}
              for axis in ['system','component','scale','property','time_aspect']],
            {'kind':'AXIS_UNKNOWN','axis':'method','evidence_refs':[prefix+'2345-7:method']},
            {'kind':'METHOD_OPTIONAL','axis':None,'evidence_refs':[prefix+'method']}]}],
        'excluded_discussions':[{'candidate_code':'14749-6','claims':[
            {'kind':'EXCLUDED','axis':None,'evidence_refs':[prefix+'14749-6:excluded']},
            {'kind':'HARD_CONFLICT','axis':'property','evidence_refs':[prefix+'14749-6:hard:0']}]}],
        'comparisons':[],'questions':[],'limitation_refs':[prefix+'retrieval'],'requires_human_review':True}
    validate_review(c,CandidateReviewResponse.model_validate(data))
    assert c.eligible[0].weighted_score==92 and c.eligible[0].compared_axes==5
