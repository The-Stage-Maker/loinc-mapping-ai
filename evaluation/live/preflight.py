"""Offline payload sizing and inactive authorization proposal; never instantiates a provider."""
import argparse
import json
import subprocess
from pathlib import Path
from evaluation.freeze import load_frozen
from evaluation.dataset import sha256
from evaluation.live.selection import select_subset
from evaluation.live.baseline import baseline_payload,BaselineResponse,task_fingerprint,MODEL
from evaluation.live.authorization import Authorization,Slot,readonly_rows,history_digest
from src.llm.openai_provider import request_payload
from src.llm.openai_schema import OpenAIExtractionResponse
from src.config import load_settings

def build_preparation(root,settings,manifest_path):
    if (settings.openai.enabled or settings.openai.live_approved or settings.openai.max_requests!=15
        or settings.openai.model!=MODEL or settings.openai.max_input_tokens!=8000
        or settings.openai.max_output_tokens!=4000 or settings.openai.budget_usd!=.25
        or settings.openai.input_usd_per_million!=.75 or settings.openai.output_usd_per_million!=4.5):
        raise ValueError('Expected unchanged live-disabled model/token/budget configuration')
    frozen,cases,refs=load_frozen(manifest_path,root,settings)
    rules=json.loads((root/'evaluation/run_rules.json').read_text())
    selection=select_subset(cases,refs,rules)
    rows=readonly_rows(settings.openai.ledger_path)
    if len(rows)!=15 or any(r['status']=='pending' for r in rows):
        raise ValueError('Expected unchanged15-attempt ledger, no pending requests')
    if sum(r['status']=='success' for r in rows)!=12 or sum(r['status']=='failed' for r in rows)!=3:
        raise ValueError('Expected12 successful and3 failed historical attempts')
    spent=sum(r['estimated_cost_usd'] if r['estimated_cost_usd'] is not None else r['reserved_usd'] for r in rows)
    if abs(spent-.10291650)>1e-10:raise ValueError('Expected preserved accounting baseline')
    cases_by_id={c.case_id:c for c in cases.cases};requests=[];slots=[]
    for selected in selection['selected']:
        c=cases_by_id[selected['case_id']]
        for task in ('A','D'):
            payload,bound,version=baseline_payload(c.input,settings.openai) if task=='A' else request_payload(c.input,settings.openai)
            schema=BaselineResponse if task=='A' else OpenAIExtractionResponse
            key=task_fingerprint(payload,schema,settings.openai,version)
            slots.append(Slot(task=task,case_id=c.case_id,track='result',input_sha256=selected['raw_sha256'],request_key=key,expected_previous_attempts=15+len(slots)))
            requests.append({'task':task,'case_id':c.case_id,'track':'result','conservative_input_bound':bound,'within8000':bound<=8000,
                'output_cap':4000,'reservation_usd':.024,'prompt_version':version,'request_key':key})
    codefiles=[p for p in (root/'evaluation/live').rglob('*') if p.is_file() and p.suffix in ('.py','.txt') and '__pycache__' not in p.parts]
    # Pin the unchanged production transport/validators/prompt code as well.
    codefiles += [root/p for p in frozen['execution_pins'] if Path(p).suffix in ('.py','.txt') or p in ('config/scoring.json','src/semantic_rules.json')]
    codefiles=sorted(set(codefiles+[root/'tests/test_live_evaluation.py']))
    preparation={'version':'phase5c2a-v1','status':'OFFLINE_PREPARATION_ONLY','freeze_manifest_id':frozen['manifest_id'],
        'frozen_bound_commit':frozen['bound_commit'],'current_implementation_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
        'new_wiring_provenance':'Uncommitted evaluation-only code; exact hashes recorded, not claimed part of current commit',
        'selection_rules_sha256':sha256(root/'evaluation/run_rules.json'),'requests':requests,'slots':[x.model_dump() for x in slots],
        'baseline_history_sha256':history_digest(rows),'baseline_ledger':{'attempts':15,'successful':12,'failed':3,'pending':0,
            'known_estimated_cost_usd':sum(r['estimated_cost_usd'] or 0 for r in rows),
            'unknown_held_usd':sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None),
            'remaining_estimated_usd':.25-spent},'model':settings.openai.model,
        'proposed_scope':{'A_requests':2,'D_extractions':2,'cumulative_ceiling':19,'four_attempt_reservations_usd':.096,'budget_usd':.25},
        'actual_configuration':{'ceiling':settings.openai.max_requests,'enabled':settings.openai.enabled,'approved':settings.openai.live_approved},
        'code_hashes':{str(p.relative_to(root)):sha256(p) for p in codefiles},
        'D_query':'Exact frozen raw_query(case): component_hint else local_name; no extracted-component substitution/requery',
        'metrics':'Frozen condition/ranking applicability retained; prospective supplemental A/D axes/evidence audit separately labeled',
        'stop_rules':['No approved grant, both gates, transfer consent or exact fingerprint: no request',
            'Input bound exceeded: no truncation or request','Any network/refusal/incomplete/schema/model/credential failure stops later slots',
            'Valid semantic mistakes/invalid raw proposals are audited; never repaired/retried','No replacement cases or automatic spending',
            'E is disabled and has no authorized slot']}
    return selection,preparation

def write_proposal(root,selection,preparation):
    directory=root/'evaluation/live'
    for name,value in [('selection.json',selection),('preparation.json',preparation),('baseline_a_schema.json',BaselineResponse.model_json_schema())]:
        with (directory/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    proposal=Authorization(selection_sha256=sha256(directory/'selection.json'),preparation_sha256=sha256(directory/'preparation.json'),
        baseline_history_sha256=preparation['baseline_history_sha256'],slots=[Slot(**s) for s in preparation['slots']])
    with (directory/'authorization_proposed.json').open('x') as f:f.write(proposal.model_dump_json(indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare',action='store_true',help='Write new offline proposal, never overwrite')
    args=parser.parse_args();settings=load_settings();root=settings.project_root
    path=next((root/'evaluation/freezes').glob('*/manifest.json'))
    selection,preparation=build_preparation(root,settings,path)
    if args.prepare:write_proposal(root,selection,preparation)
    print(json.dumps({'selected':selection['selected'],'optional_E':selection['optional_E'],
        'requests':preparation['requests'],'actual_configuration':preparation['actual_configuration'],
        'live_calls':0,'status':'NO_EXECUTION_AUTHORIZATION'},indent=2))
