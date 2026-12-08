"""Prospective sizing/pins only: no providers, final-case pipeline or authorization."""
import json
from pathlib import Path
from src.config import load_settings
from src.extraction import fingerprint
from src.semantic_extraction_v2_1.service import payload,VERSION,Response,Baseline
from src.semantic_extraction_v2_1.validation import VERSION as VALIDATOR
from src.semantic_extraction_v2_1.notices import VERSION as NOTICE
from .metrics import VERSION as METRICS
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.quality.design import ProposedSettings,track_input


def prepare(root):
    s=load_settings(root)
    if s.openai.enabled or s.openai.live_approved:raise ValueError('Offline only')
    freeze,cases,_=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,s)
    original=json.loads((root/'evaluation/quality/proposal.json').read_text())
    lookup={c.case_id:c for c in cases.cases};config=ProposedSettings(ledger_path=s.openai.ledger_path)
    requests=[]
    for slot in original['stages']['remaining']['slots']:
        case=lookup[slot['case_id']];assay=track_input(case,slot['track'])
        wire,bound,schema=payload(assay,config,task=slot['task'])
        requests.append({'case_id':slot['case_id'],'track':slot['track'],'condition':slot['task']+'-v2.1',
            'input_sha256':fingerprint(assay),'original_input_sha256':fingerprint(case.input),
            'request_fingerprint':fingerprint([wire['input'],schema.model_json_schema(),config.model,8000,wire['reasoning'],VERSION+'-'+slot['task']]),
            'complete_input_bound':bound,'headroom':16000-bound,'fits':bound<=16000})
    paths=[* (root/'src/semantic_extraction_v2_1').glob('*.py'),*(root/'evaluation/semantic_v2_1').glob('*.py'),root/'prompts/semantic_extraction_v2_1.txt',root/'evaluation/semantic_v2_1/baseline_a_v2_1.txt',root/'app_v2_1.py',root/'tests/test_semantic_v2_1.py',root/'tests/test_semantic_v2_1_app.py']
    paths.extend(root/k for k in freeze['execution_pins'])
    return {'version':'A-v2.1_D-v2.1-prospective-v1','status':'PENDING_OWNER_REVIEW_NO_AUTHORIZATION',
        'cohort':{'tracks':25,'scenarios':22,'reference_bearing_tracks':13,'requests':50,'order':'Exact prior quality-first remaining schedule; A then D','previously_inspected':'Original B/C outcomes and annotations inspected; not wholly unseen'},
        'freeze_id':freeze['manifest_id'],'original_bound_commit':freeze['bound_commit'],
        'versions':{'component':'semantic-extraction-v2.1','prompt':VERSION,'validator':VALIDATOR,'notice':NOTICE,'metrics':METRICS,'adapter':'semantic-application-adapter-v2.1'},
        'schema_hashes':{'A':fingerprint(Baseline.model_json_schema()),'D':fingerprint(Response.model_json_schema())},
        'model':config.model,'reasoning':'low','proposed_evaluation_limits':{'input':16000,'output':8000,'cumulative_estimated_cap_usd':5},
        'application_limits_unchanged':{'input':8000,'output':4000,'budget_usd':.25,'ceiling':15,'live_locked':True},
        'authorized_additional_attempts':0,'sources_references_unchanged':True,'remaining_cohort_processed_through_providers':False,
        'independence':'V1 pilots, V2 supplementary live, exposed policy replays and future V2.1 observations separate; no controlled accuracy-gain claim',
        'whole_response_rejection':True,'retrieval_query':'Original raw component_hint else local_name; edits recorded as a different workflow',
        'confirmations':'Same source/notice/comparison service as app; explicitly simulated checks versus actual human action. Unknowns/inferences never promoted.',
        'stop':'Critical integrity/accounting/configuration/safety failure stops; ordinary model errors retained; no retries/replacements/tuning',
        'requests':requests,'pins':{str(p.relative_to(root)):sha256(p) for p in sorted(set(paths))}}

if __name__=='__main__':
    root=Path(__file__).resolve().parents[2];value=prepare(root)
    path=root/'evaluation/semantic_v2_1/protocol.json'
    if path.exists():raise SystemExit('Write-once protocol already exists; do not overwrite')
    with path.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    print(json.dumps({'status':value['status'],'provider_calls':0,'sizes':len(value['requests']),'all_fit':all(x['fits'] for x in value['requests'])}))
