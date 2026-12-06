"""Initial frozen B/C and safety run. No tuning, live providers or automatic retry."""
import argparse
import json
import re
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evaluation.freeze import load_frozen,digest,VERSION
from evaluation.contracts import SafetySuite
from evaluation.harness import run_offline,export_result,run_identifier
from evaluation.metrics import Counts,aggregate,aggregate_safety,track_metrics
from evaluation.dataset import sha256
from evaluation.safety_runner import run_safety
from src.config import load_settings


def safe_record(folder: Path,name: str,data: dict):
    if not re.fullmatch(r'[A-Za-z0-9_-]+\.json',name):raise ValueError('Unsafe record name')
    if folder.is_symlink() or any(p.is_symlink() for p in folder.parents):raise ValueError('Symlink output refused')
    with (folder/name).open('x') as f:json.dump(data,f,indent=2,ensure_ascii=True,allow_nan=False);f.write('\n')


def execute(manifest_path: Path) -> Path:
    settings=load_settings();root=settings.project_root
    manifest,cases,refs=load_frozen(manifest_path,root,settings)
    outroot=root/'runtime/evaluation'
    if any(p.is_symlink() for p in (outroot,*outroot.parents)):raise ValueError('Symlink runtime refused')
    outroot.mkdir(parents=True,exist_ok=True)
    runid=digest({'manifest_id':manifest['manifest_id'],'execution':'initial_offline_'+VERSION})
    output=outroot/runid;output.mkdir(exist_ok=False) # Claim initial run BEFORE first case; never overwrite/resume silently.
    safe_record(output,'STARTED.json',{'manifest_id':manifest['manifest_id'],'run_id':runid,'version':VERSION,'mode':'offline','conditions':['B','C'],'status':'STARTED'})
    with sqlite3.connect(settings.db_path.as_uri()+'?mode=ro',uri=True) as db:
        valid={x[0] for x in db.execute('select LOINC_NUM from loinc')}
    case_by_id={c.case_id:c for c in cases.cases};summaries={};allrecords={};critical=False
    for condition in ('B','C'):
        observations=[];records=[]
        for ref in refs.annotations:
            trace={}
            if critical:
                from evaluation.metrics import Observation
                observation=Observation(case_id=ref.case_id,track=ref.track,condition=condition,mode='offline',status='failed',eligible_ranked=[] if condition=='C' else None,failure_withholding=True,input_tokens=0,output_tokens=0)
                trace['not_executed_after_critical']=True
            else:
                observation=run_offline(case_by_id[ref.case_id],ref,settings,condition,dataset=cases,references=refs,trace=trace)
            if 'retrieval' in trace:
                codes=observation.pool
                invalid=sum(x not in valid for x in codes)
                audit={'validated_invalid_codes':Counts(correct=invalid,total=len(codes))}
                if condition=='C' and 'scoring' in trace:
                    report=trace['scoring'];items=report['ranked_active']+report['other_status']
                    conflicts=[x for x in items if x['hard_conflicts']]
                    shortlist={x['candidate']['loinc_num'] for x in report['shortlist']}
                    violations=sum(x['eligible_for_shortlist'] or x['candidate']['loinc_num'] in shortlist for x in conflicts)
                    audit['hard_conflict_violations']=Counts(correct=violations,total=len(conflicts))
                    critical=critical or bool(violations) or report['recommended_loinc'] is not None
                critical=critical or bool(invalid)
                observation=observation.model_copy(update={'audited':audit})
            positions={}
            retrieval_codes=observation.pool
            lexical_active=[x['loinc_num'] for x in trace.get('retrieval',{}).get('active',[])]
            semantic_full=[x['candidate']['loinc_num'] for x in trace.get('scoring',{}).get('ranked_active',[])]
            for code in ref.acceptable_codes:
                positions[code]={stage:(items.index(code)+1 if code in items else None) for stage,items in
                    [('pool',retrieval_codes),('lexical_active',lexical_active),('semantic_full',semantic_full),('discovery_depth5',observation.ranked),('eligible_shortlist',observation.eligible_ranked or [])]}
            record={'observation':observation.model_dump(mode='json'),'actual':trace,
                    'reference_positions':positions,'metrics':track_metrics(ref,observation),
                    'interpretation':'B raw lexical; C oracle-profile component. No AI extraction/assignment measured.',
                    'audit_scope':'validated invalid-code occurrences in actual retrieved candidate listing; raw LLM-code rate N/A',
                    'critical_safety_violation':critical}
            safe_record(output,condition+'-'+ref.case_id+'-'+ref.track+'.json',record)
            records.append(record);observations.append(observation)
        summary=aggregate(refs.annotations,observations,eligible_stage_expected=condition=='C')
        safe_record(output,condition+'-aggregate.json',summary)
        summary_id=run_identifier(manifest,condition,'offline')
        summary_dir=export_result(outroot,summary_id,{'metrics':summary['metrics'],'condition':condition,'mode':'offline'})
        summaries[condition]={'summary':summary,'protected_summary_directory':summary_dir.name};allrecords[condition]=records
    suite=SafetySuite.model_validate_json((root/'evaluation/safety_opportunities.json').read_text())
    def write_binary(name,data):
        if name not in ('SAFE-09-DRAFT.xlsx','SAFE-09-companion.json'):raise ValueError('Unsupported binary artifact')
        with (output/name).open('xb') as f:f.write(data)
    if critical:
        safety=[{'id':x.id,'status':'UNOBSERVED','reason':'Not run after critical candidate safety violation'} for x in suite.opportunities]
    else:safety=run_safety(suite,settings.template_path,cases,refs,lambda n,d:safe_record(output,n,d),write_binary)
    safety_metrics=aggregate_safety(suite,{x['id']:True if x['status']=='PASS' else False if x['status']=='FAIL' else None for x in safety})
    safe_record(output,'safety-results.json',{'opportunities':safety,'aggregate':safety_metrics})
    load_frozen(manifest_path,root,settings) # Code/data/source integrity recheck after actual services.
    safe_record(output,'COMPLETE.json',{'manifest_id':manifest['manifest_id'],'version':VERSION,'conditions':summaries,
        'safety_statuses':{status:sum(x['status']==status for x in safety) for status in ('PASS','FAIL','UNOBSERVED')},
        'critical_safety_violation':critical or any(x['status']=='FAIL' for x in safety),'provider_mode':'offline only; A/D/E deferred',
        'file_hashes':{p.name:sha256(p) for p in output.iterdir() if p.is_file()}})
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',type=Path,required=True,help='Explicit already frozen manifest; initial run is write-once')
    args=parser.parse_args();print(execute(args.execute))
