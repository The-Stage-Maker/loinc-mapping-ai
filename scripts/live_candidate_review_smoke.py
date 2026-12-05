"""One owner-authorized glucose review only. Default is OFFLINE preflight, no send.

Uses the existing frozen development context and guarded provider; never extracts,
loops, retries, automatically grants repeats, enables gates or logs raw API responses.
"""
import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.config import load_settings,ATTRIBUTION
from src.candidate_review import ReviewContext,ContextSnapshot,run_review
from src.llm.openai_candidate_review import (OpenAICandidateReviewProvider,OpenAICandidateReviewResponse,
    review_payload,review_fingerprint,review_binding)
from src.llm.openai_settings import review_settings,read_api_key
from src.loinc_db import inspect_database
from src.llm.usage import UsageLedger
from scripts.candidate_review_preflight import contexts

CASE='review_glucose_with_hard_conflict'


def serialized_size(value):
    return len(json.dumps(value,ensure_ascii=False,separators=(',',':')).encode())


def sizing(context,settings):
    payload,bound,_=review_payload(context,settings)
    def text_size(value):return serialized_size(value)-2  # escaped string content
    groups={'confirmed_profile':['profile','profile_origin'],'eligible_candidate_information':['eligible'],
        'excluded_candidate_information':['excluded'],'evidence_references':['references','unresolved']}
    data=context.model_dump(mode='json')
    contributions={label:sum(text_size(json.dumps(k)+':'+json.dumps(data[k],ensure_ascii=False,separators=(',',':'))) for k in fields) for label,fields in groups.items()}
    contributions['review_prompt']=text_size(payload['input'][0]['content'])
    contributions['structured_outputs_schema']=serialized_size(OpenAICandidateReviewResponse.model_json_schema())
    contributions['other_context_and_request_overhead']=bound-sum(contributions.values())
    assert sum(contributions.values())==bound
    return {'conservative_input_bound':bound,'contributions_byte_per_token':contributions,
        'context_utf8_bytes':len(context.model_dump_json().encode()),'framing_allowance':1024,
        'method':'UTF-8 byte-per-token upper approximation plus framing; not an exact tokenizer'}


def prepare(settings, *, grounding_repeat=False):
    if not inspect_database(settings,verify_hashes=True)['ok']:raise ValueError('Source/database preflight failed.')
    saved=json.loads((settings.project_root/'docs/candidate_review_preflight_results.json').read_text())
    context=ReviewContext.model_validate(next(x['context'] for x in saved['cases'] if x['case']==CASE))
    fresh=next(c for name,c in contexts(settings) if name==CASE)
    if context!=fresh:raise ValueError('Frozen diagnostic context differs from recomputed official facts.')
    # Expected assertions are local only; NOT added to the prompt/context/request.
    if len(context.eligible)!=1 or len(context.excluded)!=1 or context.mapping_type!='result' or context.profile_origin!='synthetic_test':raise ValueError('Unexpected synthetic fixture.')
    a=context.eligible[0];b=context.excluded[0]
    if (a.candidate.loinc_num,a.weighted_score,a.compared_axes)!=( '2345-7',92,5) or b.candidate.loinc_num!='14749-6' or not b.hard_conflicts:raise ValueError('Diagnostic facts changed.')
    if any(x.candidate.external_copyright_notice for x in context.eligible+context.excluded):raise ValueError('Unexpected third-party notice: inspect applicable terms before transmission.')
    limits=review_settings(settings.openai);size=sizing(context,settings.openai)
    reserve=(limits.max_input_tokens*limits.input_usd_per_million+limits.max_output_tokens*limits.output_usd_per_million)/1e6
    with sqlite3.connect(limits.ledger_path.as_uri()+'?mode=ro',uri=True) as db:
        rows=db.execute('SELECT status,estimated_cost_usd,reserved_usd FROM requests').fetchall()
        duplicate=db.execute('SELECT 1 FROM requests WHERE request_key=?',(review_fingerprint(context,limits),)).fetchone() is not None
    spent=sum(cost if cost is not None else reservation for _,cost,reservation in rows)
    preflight={'case':CASE,'sizing':size,'model':limits.model,'historical_attempts':len(rows),
        'pending_attempts':sum(status=='pending' for status,_,_ in rows),'duplicate':duplicate,
        'initial_reservation_usd':reserve,'remaining_estimated_budget_before':limits.budget_usd-spent,
        'review_limits':[limits.max_input_tokens,limits.max_output_tokens],
        'extraction_limits':[settings.openai.max_input_tokens,settings.openai.max_output_tokens],
        'key_present':bool(read_api_key(settings.project_root))}
    if (len(rows)!=(11 if grounding_repeat else 10) or preflight['pending_attempts']
        or duplicate!=grounding_repeat or limits.max_requests!=(12 if grounding_repeat else 11)
        or limits.model!='gpt-5.4-mini-2026-03-17' or reserve>.05175+1e-12 or limits.budget_usd!=.25
        or preflight['review_limits']!=[45000,4000] or preflight['extraction_limits']!=[8000,4000]
        or size['conservative_input_bound']>45000 or spent+reserve>.25+1e-12):raise ValueError('One-attempt authorization/configuration/accounting preconditions not satisfied.')
    if grounding_repeat:
        original=json.loads((settings.project_root/'docs/openai_candidate_review_live_positive.json').read_text())
        parent=review_fingerprint(context,limits)
        if (original['ledger_attempt']['request_key']!=parent or original['validation']['grounding']!='REJECTED'):
            raise ValueError('Original failed review fingerprint/evidence mismatch.')
        with sqlite3.connect(limits.ledger_path.as_uri()+'?mode=ro',uri=True) as db:
            row=db.execute('SELECT status,error_code,prompt_version,requested_model FROM requests WHERE request_key=?',(parent,)).fetchone()
            if row!=('failed','invalid','candidate_review_v1',limits.model):raise ValueError('Original failed parent no longer matches.')
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='review_diagnostic_authorizations'").fetchone():
                if db.execute('SELECT 1 FROM review_diagnostic_authorizations WHERE parent_request_key=?',(parent,)).fetchone():
                    raise ValueError('Review diagnostic authorization already exists; no re-grant.')
        preflight.update(parent_request_key=parent,request_binding=review_binding(context,limits),
            reason='investigate_grounding_failure',grounding_repeat=True)
    return context,preflight


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case',choices=[CASE],default=CASE)
    parser.add_argument('--send',action='store_true')
    parser.add_argument('--confirm-external-transfer',action='store_true')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--grounding-diagnostic-repeat',action='store_true',help='Explicit owner-authorized one-use review grant and repeat; never automatic.')
    args=parser.parse_args();settings=load_settings()
    if args.send and (not args.confirm_external_transfer or args.output is None):parser.error('Sending requires explicit transfer confirmation and a new report path.')
    if args.output and (args.output.exists() or args.output.suffix!='.json' or args.output.resolve().is_relative_to(settings.source_dir)):parser.error('Choose a new JSON report outside official sources.')
    context,preflight=prepare(settings,grounding_repeat=True) if args.grounding_diagnostic_repeat else prepare(settings)
    if not args.send:
        print(json.dumps({'mode':'offline_preflight','preflight':preflight},indent=2));return 0
    if not(settings.openai.enabled and settings.openai.live_approved):parser.error('Both live gates must be explicitly enabled for the one authorized action.')
    result={'case':CASE,'purpose':'Actual single synthetic development review, NOT independent/clinical evaluation',
        'attribution':ATTRIBUTION,'preflight':preflight}
    try:
        grant=None
        if args.grounding_diagnostic_repeat:
            ledger=UsageLedger(settings.openai.ledger_path)
            grant=ledger.authorize_review_diagnostic_repeat(preflight['parent_request_key'],preflight['parent_request_key'],
                binding=preflight['request_binding'],reason=preflight['reason'])
            result['diagnostic_authorization_id']=grant
        provider=OpenAICandidateReviewProvider(settings.openai,settings.project_root,consent=True,
            **({'diagnostic_authorization_id':grant} if grant else {}))
        reviewed=run_review(ContextSnapshot(context.model_dump_json()),provider,allow_live=True)
        # Accepted allowlisted claim records only, never raw response/envelope/text.
        result.update(status='ACCEPTED',accepted_structured_claims=json.loads(reviewed.response_json),
            api_metadata=json.loads(reviewed.metadata_json))
    except Exception:
        result.update(status='REJECTED_OR_FAILED',detail='Inspect sanitized per-attempt diagnostics and ledger; no retry or raw response logging.')
    finally:
        os.environ['OPENAI_LIVE_ENABLED']='false';os.environ['OPENAI_LIVE_APPROVED']='false'
    result['gates_disabled_after']=True
    with args.output.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({k:result[k] for k in ['case','status','gates_disabled_after']}))
    return 0 if result['status']=='ACCEPTED' else 1

if __name__=='__main__':raise SystemExit(main())
