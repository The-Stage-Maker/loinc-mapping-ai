"""Offline post-output reporting only; never imported by providers or execution."""
import json
import sqlite3
from pathlib import Path
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.live.authorization import readonly_rows
from evaluation.live.metrics import paired_metrics
from evaluation.metrics import Observation, aggregate
from src.config import load_settings, ATTRIBUTION
from src.evidence_validation import quote_exists
from src.extraction import ExtractionResponse
from src.models import AssaySemanticProfile
from src.scoring_models import AXES


def build(root):
    settings=load_settings(root)
    folder=root/'runtime/evaluation_quality_pilot'
    manifest=json.loads((folder/'manifest.json').read_text())
    _,cases,references=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    refs={(r.case_id,r.track):r for r in references.annotations}
    inputs={c.case_id:c.input for c in cases.cases}
    rows=readonly_rows(settings.openai.ledger_path)
    assert len(rows)==19 and rows[:15]==manifest['historical_rows']
    assert not settings.openai.enabled and not settings.openai.live_approved
    assert json.loads((folder/'CLOSED.json').read_text())['status']=='CLOSED_PILOT_FINISHED'
    results=[];observations={'A':[],'D':[]}
    with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        official={}
        def register(code):
            r=db.execute('select * from loinc where LOINC_NUM=?',(code,)).fetchone()
            if r is not None:
                official[code]={k:r[k] for k in ('LOINC_NUM','DisplayName','LONG_COMMON_NAME','STATUS',
                    'COMPONENT','PROPERTY','TIME_ASPCT','SYSTEM','SCALE_TYP','METHOD_TYP','ORDER_OBS','EXTERNAL_COPYRIGHT_NOTICE')}
                official[code]['release']=settings.loinc_version
                return True
            return False
        for i,slot in enumerate(manifest['grant']['slots']):
            key=slot['request_key'];row=next(r for r in rows if r['request_key']==key)
            outcome=json.loads((root/'runtime/evaluation_live_outcomes'/(key+'.json')).read_text())
            capture=json.loads((root/'runtime/evaluation_live_audit'/(key+'.json')).read_text())
            raw=json.loads(capture['raw_text']) if capture['capture_complete'] else None
            rawprofile=(raw.get('profile') if slot['task']=='A' else (raw.get('profiles') or [None])[0]) if raw else None
            codes=[p['code'] for p in raw.get('proposals',[])] if raw and slot['task']=='A' else None
            valid=[register(code) for code in codes] if codes is not None else None
            diagnostics=outcome.get('metadata',{}).get('diagnostics',outcome.get('diagnostics',{}))
            profile=None
            if outcome['status']=='completed':
                result=outcome['result']
                o=Observation.model_validate(result['observation'])
                profile=AssaySemanticProfile.model_validate(result['original_extraction']['profiles'][0]) if slot['task']=='D' else AssaySemanticProfile.model_validate(result['original_extraction_profile'])
                for c in result.get('retrieved_candidates',[]):register(c['loinc_num'])
                evidence=result.get('evidence_audit')
            else:
                o=Observation(case_id=slot['case_id'],track=slot['track'],condition=slot['task'],
                    mode='live',status='failed',eligible_ranked=[] if slot['task']=='D' else None,
                    raw_ranked=codes,attempts=1,failure_withholding=True,requested_model=row['requested_model'],
                    returned_model=row['returned_model'],input_tokens=row['input_tokens'],output_tokens=row['output_tokens'],
                    reasoning_tokens=row['reasoning_tokens'],cached_tokens=row['cached_tokens'],
                    reserved_usd=.048,latency_seconds=row['latency_seconds'])
                evidence=None
            observations[slot['task']].append(o)
            ref=refs[(slot['case_id'],slot['track'])]
            for code in ref.acceptable_codes:
                assert register(code)
            metric=paired_metrics(ref,o,profile,evidence)
            anchors=[]
            if rawprofile:
                for e in rawprofile.get('evidence',[]):
                    anchors.append({'axis':e.get('field_name'),'source_field':e.get('source_field'),
                        'quote':e.get('supporting_text'),'provenance':e.get('inference_type'),
                        'anchor_found':quote_exists(inputs[slot['case_id']],e.get('source_field'),e.get('supporting_text'))})
                e=rawprofile.get('method_applicability',{})
                anchors.append({'axis':'method_applicability','source_field':e.get('source_field'),
                    'quote':e.get('supporting_text'),'provenance':e.get('inference_type'),
                    'anchor_found':quote_exists(inputs[slot['case_id']],e.get('source_field'),e.get('supporting_text'))})
            rawdiag=None
            if codes is not None:
                rawdiag={'scope':'Recovered raw-code diagnostic after rejected output, NOT accepted-profile or frozen ranking success',
                    'codes':codes,'validity':[{'code':c,'exists_in_local_release':v} for c,v in zip(codes,valid)],
                    'top1_reference_present':bool(codes and codes[0] in ref.acceptable_codes),
                    'top3_reference_present':bool(set(codes[:3])&set(ref.acceptable_codes))}
            results.append({'case_id':slot['case_id'],'track':slot['track'],'condition':slot['task'],
                'attempted':True,'status':outcome['status'],'outcome_kind':outcome['kind'],
                'request_key':key,'complete_input_bound':slot['input_bound'],'headroom':16000-slot['input_bound'],
                'usage':{k:row[k] for k in ('input_tokens','output_tokens','reasoning_tokens','cached_tokens','latency_seconds','reserved_usd','estimated_cost_usd')},
                'requested_model':row['requested_model'],'returned_model':row['returned_model'],
                'api_completion_status':diagnostics.get('api_completion_status'),'http_status':diagnostics.get('http_status'),
                'incomplete_reason':diagnostics.get('incomplete_reason'),'refusal':diagnostics.get('refusal'),
                'validation_errors':diagnostics.get('validation_errors',[]),
                'raw_axes':{a:rawprofile.get(a) for a in AXES} if rawprofile else None,
                'raw_provenance':{e.get('field_name'):e.get('inference_type') for e in rawprofile.get('evidence',[])} if rawprofile else None,
                'raw_method_applicability':rawprofile.get('method_applicability') if rawprofile else None,
                'raw_clarification_questions':raw.get('clarification_questions',[]) if slot['task']=='A' and raw else rawprofile.get('clarification_questions',[]) if rawprofile else None,
                'raw_abstain':raw.get('abstain') if raw and slot['task']=='A' else None,
                'raw_code_diagnostic':rawdiag,
                'raw_quote_anchor_diagnostic':{'scope':'Post-output unvalidated quote inspection; not accepted evidence precision/clinical truth','items':anchors},
                'observation':o.model_dump(mode='json'),'metrics':metric,
                'accepted_evidence_audit':evidence,
                'validated_candidate_membership_diagnostic': {
                    'scope':'Post-output exact primary-key membership audit; no ranking repair',
                    'listed':len(o.pool), 'valid':sum(register(code) for code in o.pool)}
                    if o.pool else {'listed':0,'valid':0,'rate':None},
                'raw_quote_diagnostic_limitation':'Quote inspection does not validate rejected profiles or establish correct interpretation; no fabricated repair',

                'accepted_source_findings':outcome.get('result',{}).get('source_findings'),
                'simulated_actions':outcome.get('result',{}).get('simulated_actions'),
                'old_limits':{'actual_input_over8000':row['input_tokens']>8000 if row['input_tokens'] is not None else None,
                              'actual_output_over4000':row['output_tokens']>4000 if row['output_tokens'] is not None else None},
                'assigned_code':None,'requires_human_review':True})
    chosen=[refs[('EVAL-01','result')],refs[('EVAL-09','result')]]
    known=sum(r['estimated_cost_usd'] or 0 for r in rows)
    held=sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None)
    return {'version':'quality-first-pilot-v1','scope':'Four actual live attempts on two pilot tracks, not full-cohort or clinical accuracy',
        'attribution':ATTRIBUTION,'client_date':'2026-12-06','release':settings.loinc_version,'execution_manifest_sha256':sha256(folder/'manifest.json'),
        'frozen_manifest_id':manifest['freeze_manifest_id'],'frozen_bound_commit':manifest['bound_commit'],
        'actual_current_commit':manifest['current_commit'],'execution_wiring':'Uncommitted, separately pinned before live outputs',
        'observations':results,'aggregates':{condition:aggregate(chosen,obs,eligible_stage_expected=condition=='D') for condition,obs in observations.items()},
        'official_records':official,'accounting':{'attempts':len(rows),'successful':sum(r['status']=='success' for r in rows),
            'failed':sum(r['status']=='failed' for r in rows),'pending':sum(r['status']=='pending' for r in rows),
            'new_attempts':4,'new_known_estimated_cost_usd':sum(r['estimated_cost_usd'] or 0 for r in rows[15:]),
            'maximum_pilot_reservation_usd':.192,'historical_rows_unchanged':rows[:15]==manifest['historical_rows'],
            'cumulative_known_estimated_usd':known,'unknown_held_usd':held,'cumulative_accounted_usd':known+held,
            'approved_budget_usd':5,'remaining_approved_budget_usd':5-known-held},
        'shutdown':{'enabled':settings.openai.enabled,'approved':settings.openai.live_approved,'mock_default':True,
            'authorization':'CLOSED_PILOT_FINISHED','additional_authorized_calls':0,
            'general_application_settings':'Unchanged legacy15/.25/8000/4000; pilot used separately approved scoped19/5/16000/8000 settings'},
        'limitations':['A frozen extraction metrics N/A; profile audit supplemental',
                      'Rejected raw axes/quotes/codes retained separately, never repaired into accepted observations',
                      'Exact reference-value metrics do not canonicalize raw natural-language aliases post hoc',
                      'No controlled old/new-token comparison; all measured usage fits old limits',
                      'No Condition E, remaining cohort, retries or model switching']}


if __name__=='__main__':
    result=build(Path.cwd())
    path=Path('docs/evaluation_quality_first_pilot_summary.json')
    with path.open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print('Sanitized actual pilot summary written; no network/provider execution')
