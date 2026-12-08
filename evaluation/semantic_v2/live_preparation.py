"""Offline-only preparation of exactly six requests. Never constructs a provider."""
import argparse
import json
from pathlib import Path
from src.config import load_settings
from src.models import AssayInput
from src.extraction import fingerprint
from src.semantic_extraction_v2.service import payload
from src.semantic_extraction_v2.live_provider import request_key
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.live.authorization import readonly_rows
from .fresh_guards import COMPONENT,ScopedSettings,Slot,Authorization,PREPARATION
from .supplementary import approved_manifest

REFERENCES='evaluation/semantic_v2/supplementary_references_v1.json'
ORDER=[(c,t) for c in ('FV2-01','FV2-02','FV2-03') for t in ('A-v2','D-v2')]


def build(root):
    s=load_settings(root)
    if s.openai.enabled or s.openai.live_approved:raise ValueError('Both gates must remain disabled')
    frozen,_,_=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,s)
    old=json.loads((root/'evaluation/semantic_v2/protocol.json').read_text())
    if not all(sha256(root/p)==h for p,h in old['pins'].items()):raise ValueError('Original V2 protocol changed')
    rows=readonly_rows(s.openai.ledger_path)
    if (len(rows)!=19 or sum(r['status']=='success' for r in rows)!=13
            or sum(r['status']=='failed' for r in rows)!=6 or any(r['status']=='pending' for r in rows)
            or abs(sum(r['estimated_cost_usd'] or 0 for r in rows)-.097035)>1e-10
            or abs(sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None)-.024)>1e-10):
        raise ValueError('Historical19-attempt accounting baseline changed')
    settings=ScopedSettings(**{**s.openai.model_dump(),'max_requests':25,'max_input_tokens':16000,
        'max_output_tokens':8000,'review_max_input_tokens':45000,'review_max_output_tokens':8000,'budget_usd':5})
    inputs=json.loads((root/'evaluation/semantic_v2/validation_inputs.json').read_text())
    refs=json.loads((root/REFERENCES).read_text())
    if refs['status']!='OWNER_APPROVED_SUPPLEMENTARY_ANNOTATIONS' or refs['release']!=s.loinc_version:
        raise ValueError('Approved supplementary release/annotations required')
    if refs['raw_inputs_file_sha256']!=sha256(root/'evaluation/semantic_v2/validation_inputs.json'):
        raise ValueError('Approved input binding changed')
    cases={c['case_id']:c for c in inputs};slots=[]
    for cid,task in ORDER:
        assay=AssayInput.model_validate(cases[cid]['input'])
        if assay.mapping_type!='result':raise ValueError('Fresh scope is result only')
        wire,bound,schema=payload(assay,settings,task=task[0])
        slots.append(Slot(task=task,case_id=cid,track='result',input_sha256=fingerprint(assay),
            request_key=request_key(wire,schema,settings,task[0]),bound=bound,previous_attempts=19+len(slots)))
    paths=set(old['pins'])
    paths.update({'evaluation/semantic_v2/protocol.json','evaluation/semantic_v2/validation_inputs.json',
                  'evaluation/semantic_v2/schema_a_v2.json','evaluation/semantic_v2/schema_d_v2.json',REFERENCES,
                  'tests/test_semantic_v2_live_controller.py'})
    paths.update(str(p.relative_to(root)) for p in (root/'evaluation/semantic_v2').glob('*.py'))
    paths.add('src/semantic_extraction_v2/live_provider.py')
    paths.update({'evaluation/pilot_execution.py','evaluation/live/capture.py','evaluation/live/session.py',
                  'src/llm/openai_provider.py','src/llm/usage.py'})
    return {'version':'semantic-v2-fresh-live-preparation-v1.0','status':'PROPOSED_NOT_APPROVED','component':COMPONENT,
      'freeze_manifest_id':frozen['manifest_id'],'original_frozen_commit':frozen['bound_commit'],
      'implementation':'Uncommitted separately pinned V2 controller; not part of historical dataset commit',
      'supplementary_reference_version':refs['version'],'supplementary_reference_sha256':sha256(root/REFERENCES),
      'input_file':'evaluation/semantic_v2/validation_inputs.json','reference_file':REFERENCES,
      'settings':settings.model_dump(mode='json',exclude={'ledger_path'}),
      'ledger_relative_path':str(s.openai.ledger_path.relative_to(root)),
      'baseline_rows_sha256':fingerprint(rows),'baseline_accounting':{'attempts':19,'successful':13,'failed':6,'pending':0,
          'known_estimated_usd':.097035,'unknown_held_usd':.024,'accounted_usd':.121035},
      'data_pins':{'database':sha256(s.db_path),'sources':{name:sha256(s.source_dir/name) for name in
          ('Loinc.csv','MapTo.csv','SourceOrganization.csv','LoincLicense_5.8.txt','LoincLabSubmissionTemplate.xlsx')}},
      'slots':[s.model_dump(mode='json') for s in slots],
      'proposed_total_reservation_usd':.288,'proposed_ceiling':25,'additional_authorized_calls':0,
      'checkpoint':'After slots0/1, explicit offline operational checkpoint receipt required before slot2',
      'criteria':{'operational':'Exact scope/model/pins/accounting; no unsupported known comparison, assignment/export; clean shutdown',
        'quality':'FV2-01 core/applicability/reference discovery; FV2-02 unknown/clarification; FV2-03 both conflict assertions/no eligibility',
        'failures':'Ordinary model errors retained, no pass-rate cutoff/retry/replacement; critical integrity/accounting/configuration/credential failure stops'},
      'pins':{p:sha256(root/p) for p in sorted(paths)}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--record-approved-references',type=Path)
    p.add_argument('--prepare',action='store_true')
    args=p.parse_args();root=Path(__file__).resolve().parents[2]
    if args.record_approved_references:
        with (root/REFERENCES).open('x') as f:json.dump(approved_manifest(root,args.record_approved_references),f,indent=2);f.write('\n')
    if args.prepare:
        value=build(root)
        with (root/PREPARATION).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
        grant=Authorization(preparation_sha256=sha256(root/PREPARATION),slots=[Slot(**s) for s in value['slots']])
        with (root/'evaluation/semantic_v2/authorization_proposed_v1.json').open('x') as f:f.write(grant.model_dump_json(indent=2)+'\n')
        print(json.dumps({'status':value['status'],'calls':0,'slots':value['slots']}))
    elif not args.record_approved_references:
        value=build(root);print(json.dumps({'status':value['status'],'calls':0,'slots':value['slots']}))


if __name__=='__main__':main()
