"""Prospective V2 protocol and request sizing only. Never instantiates a provider."""
import argparse
import json
from pathlib import Path
from src.config import load_settings
from src.models import AssayInput
from src.extraction import fingerprint
from src.semantic_extraction_v2.contracts import Response
from src.semantic_extraction_v2.service import Baseline,payload
from src.semantic_extraction_v2.validation import VERSION as EVIDENCE_VERSION
from src.semantic_extraction_v2.notices import VERSION as NOTICE_VERSION
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.quality.design import ProposedSettings,track_input
from .metrics import VERSION as METRICS_VERSION


def fresh_validation():
    inputs=[
      {'case_id':'FV2-01','input':AssayInput(local_name='Fresh validation lithium result',mapping_type='result',
       description='Lithium substance concentration, point in time, serum or plasma, quantitative. Method is not clinically distinguishing.',
       component_hint='Lithium',specimen='serum or plasma',units='mmol/L',result_format='quantitative',collection_timing='point in time').model_dump(mode='json')},
      {'case_id':'FV2-02','input':AssayInput(local_name='Fresh validation vitamin B12 result',mapping_type='result',
       description='Vitamin B12 mass concentration, point in time, quantitative. The specimen is not specified. The method is not specified.',
       component_hint='Vitamin B12',result_format='quantitative',collection_timing='point in time').model_dump(mode='json')},
      {'case_id':'FV2-03','input':AssayInput(local_name='Fresh validation copper disagreement',mapping_type='result',
       description='Copper mass concentration in serum or plasma, point in time, quantitative.',
       component_hint='Copper',specimen='serum or plasma',result_format='quantitative',collection_timing='point in time',
       supporting_notes='The reported property is substance concentration.').model_dump(mode='json')}]
    labels={'status':'PROSPECTIVE_SOURCE_FACTS_PENDING_OWNER_ADJUDICATION_NOT_CLINICAL_GOLD',
       'no_official_mapping_codes_assigned':True,'provider_execution':False,
       'cases':[{'case_id':'FV2-01','source_facts':{'component':'Lithium','property':'SCnc','time_aspect':'Pt',
               'system':'Ser/Plas','scale':'Qn','method':'UNKNOWN','method_applicability':'no'}},
                {'case_id':'FV2-02','source_facts':{'component':'Vitamin B12','property':'MCnc','time_aspect':'Pt',
               'system':'UNKNOWN','scale':'Qn','method':'UNKNOWN','method_applicability':'UNKNOWN'}},
                {'case_id':'FV2-03','source_facts':{'component':'Copper','property':'CONFLICTED: MCnc versus SCnc',
               'time_aspect':'Pt','system':'Ser/Plas','scale':'Qn','method':'UNKNOWN','method_applicability':'UNKNOWN'}}]}
    return inputs,labels


def prepare(root):
    settings=load_settings(root)
    if settings.openai.enabled or settings.openai.live_approved:
        raise ValueError('Live gates must remain disabled')
    frozen,cases,refs=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    original=json.loads((root/'evaluation/quality/proposal.json').read_text())
    if not all(sha256(root/p)==h for p,h in original['code_hashes'].items()):
        raise ValueError('V1 design pins changed')
    sizes=[];lookup={c.case_id:c for c in cases.cases}
    configured=ProposedSettings(ledger_path=settings.openai.ledger_path)
    for slot in original['stages']['remaining']['slots']:
        c=lookup[slot['case_id']];assay=track_input(c,slot['track'])
        wire,bound,schema=payload(assay,configured,task=slot['task'])
        sizes.append({'case_id':slot['case_id'],'track':slot['track'],'condition':slot['task']+'-v2',
          'original_input_sha256':fingerprint(c.input),'requested_input_sha256':fingerprint(assay),
          'request_fingerprint':fingerprint([wire['input'],schema.model_json_schema(),configured.model,8000,wire['reasoning'],'semantic-extraction-prompt-v2.0-'+slot['task']]),
          'complete_conservative_input_bound':bound,'headroom':16000-bound,'fits':bound<=16000})
    files=[p for p in (root/'src/semantic_extraction_v2').glob('*.py')]
    files += [p for p in (root/'evaluation/semantic_v2').rglob('*') if p.is_file() and p.suffix in ('.py','.txt')]
    files += [root/'prompts/semantic_extraction_v2.txt',root/'tests/test_semantic_extraction_v2.py']
    files += [root/p for p in frozen['execution_pins'] if Path(p).suffix in ('.py','.txt','.json')]
    inputs,labels=fresh_validation()
    protocol={'version':'A-v2_D-v2-prospective-v1','status':'PENDING_OWNER_REVIEW_NO_LIVE_AUTHORIZATION',
      'component':'Semantic Extraction V2; distinct from Candidate Review V2',
      'schema_canonical_hashes':{'D':fingerprint(Response.model_json_schema()),'A':fingerprint(Baseline.model_json_schema())},
      'schema_version':'semantic-extraction-v2.0','prompt_version':'semantic-extraction-prompt-v2.0',
      'validator_version':EVIDENCE_VERSION,'notice_policy_version':NOTICE_VERSION,'metric_version':METRICS_VERSION,
      'freeze_manifest_id':frozen['manifest_id'],'original_bound_commit':frozen['bound_commit'],
      'scope':'Uncommitted new opt-in implementation; old default UI/V1 unchanged',
      'model':configured.model,'reasoning':'low','limits':{'AD_input':16000,'AD_output':8000,
      'review_input':45000,'review_output':8000,'approved_total_policy_usd':5,'additional_authorized_calls':0},
      'cohort':{'remaining_tracks':25,'remaining_scenarios':22,'reference_bearing_tracks':13,'AD_requests_if_separately_authorized':50,
      'ordering':'Exact quality-first remaining schedule; frozen seed/hash then case_id/track, A then D',
      'exposed_excluded_pilots':['EVAL-01/result','EVAL-09/result'],
      'not_wholly_unseen':'B/C outcomes, source annotations and scenario design already inspected; no external clinical validation'},
      'requests':sizes,'confirmation':'Source-only simulated checks; typed deterministic dispositions; inference remains inference; no human approval',
      'query':'Unchanged raw component_hint else local_name; no extracted query correction',
      'both_scope':'Preserve original both-track metadata; unlabeled/mixed/unprovable source scope is withheld, never assumed shared',
      'whole_response_rejection':'Malformed/unsafe/domain-invalid envelopes stay rejected; no general partial salvage',
      'metrics':'Frozen V1 unchanged. V2 exact and approved-alias equivalence separately recorded; grounding/discovery/eligibility/assignment separate',
      'stop':'No live authorization. Future critical integrity/configuration/credential/accounting failure stops; ordinary model errors retained; no retry/replacement/tuning',
      'development':'Fresh Synthetic Analyte Delta fixtures and variants in tests/test_semantic_extraction_v2.py; pilot captures explicitly exposed regressions',
      'fresh_validation':{'cases':[i['case_id'] for i in inputs],'input_sha256':fingerprint(inputs),
          'source_labels_sha256':fingerprint(labels),'status':'Not provider executed; owner source-label adjudication and optional independent review pending'},
      'partial_recovery':'Deferred beyond capstone scope; no unsafe-envelope projection activated',
      'pins':{str(p.relative_to(root)):sha256(p) for p in sorted(set(files))}}
    return protocol,inputs,labels


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');args=p.parse_args()
    root=Path(__file__).resolve().parents[2];protocol,inputs,labels=prepare(root)
    if args.write:
        values={'protocol.json':protocol,'validation_inputs.json':inputs,'validation_source_labels.json':labels,
                'schema_d_v2.json':Response.model_json_schema(),'schema_a_v2.json':Baseline.model_json_schema()}
        for name,value in values.items():
            with (root/'evaluation/semantic_v2'/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    sizes=protocol['requests']
    print(json.dumps({'status':protocol['status'],'provider_calls':0,'requests_sized':len(sizes),
        'bounds':{t:[min(x['complete_conservative_input_bound'] for x in sizes if x['condition']==t),
                    max(x['complete_conservative_input_bound'] for x in sizes if x['condition']==t)] for t in ('A-v2','D-v2')},
        'all_fit':all(s['fits'] for s in sizes),'fresh_validation_cases':len(inputs)},indent=2))


if __name__=='__main__':main()
