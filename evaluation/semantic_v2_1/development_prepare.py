"""Offline pre-output binding for the four owner-authorized development requests."""
import json,sqlite3,csv
from pathlib import Path
from src.config import load_settings
from src.models import AssayInput
from src.semantic_comparison import canonical
from src.extraction import fingerprint
from src.semantic_extraction_v2_1.providers import development_cases
from src.semantic_extraction_v2_1.service import payload,VERSION,Response,Baseline
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.live.authorization import readonly_rows
from .development_guards import ScopedSettings,Slot,COMPONENT,PREPARATION
from .development_provider import request_key

ORDER=[('normal','A-v2.1'),('normal','D-v2.1'),('missing','D-v2.1'),('contradictory','D-v2.1')]

def build(root):
    s=load_settings(root)
    if s.openai.enabled or s.openai.live_approved:raise ValueError('Start with disabled gates')
    frozen,_,_=load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,s)
    protocol=json.loads((root/'evaluation/semantic_v2_1/protocol.json').read_text())
    if not all(sha256(root/k)==h for k,h in protocol['pins'].items()):raise ValueError('V2.1 offline protocol changed')
    rows=readonly_rows(s.openai.ledger_path)
    if len(rows)!=25 or sum(r['status']=='success' for r in rows)!=19 or sum(r['status']=='failed' for r in rows)!=6 or any(r['status']=='pending' for r in rows):raise ValueError('25-row accounting baseline differs')
    if abs(sum(r['estimated_cost_usd'] or 0 for r in rows)-.12795)>1e-10 or abs(sum(r['reserved_usd'] for r in rows if r['estimated_cost_usd'] is None)-.024)>1e-10:raise ValueError('Historical accounting differs')
    config=ScopedSettings(**{**s.openai.model_dump(),'max_requests':29,'max_input_tokens':16000,'max_output_tokens':8000,'review_max_input_tokens':45000,'review_max_output_tokens':8000,'budget_usd':5})
    cases={c['id']:c for c in development_cases()}
    inputs=[{'case_id':'DEV21-'+c['id'],'input':c['assay'].model_dump(mode='json')} for c in cases.values()]
    with sqlite3.connect(s.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;official=dict(db.execute('select * from loinc where LOINC_NUM=?',('5763-8',)).fetchone())
    assert tuple(official[k] for k in ('COMPONENT','PROPERTY','TIME_ASPCT','SYSTEM','SCALE_TYP','METHOD_TYP','STATUS'))==('Zinc','MCnc','Pt','Ser/Plas','Qn','','ACTIVE')
    with (s.source_dir/'Loinc.csv').open(encoding='utf-8-sig',newline='') as f:csv_row=next(row for row in csv.DictReader(f) if row['LOINC_NUM']=='5763-8')
    assert all(csv_row[k]==official[k] for k in csv_row)
    annotations=[]
    for name,c in cases.items():
        axes={a:{'state':m.state.upper(),'values':[canonical(a,m.value) or m.value] if m.state=='known' else [],'resolved_value':(canonical(a,m.value) or m.value) if m.state=='known' else None,'provenance':m.provenance} for a,m in c['response'].profiles[0].by_axis().items() if a!='method_applicability'}
        annotations.append({'case_id':'DEV21-'+name,'track':'result','axes':axes,'raw_input_sha256':fingerprint(c['assay']),
            'method_applicability':'UNKNOWN' if name=='missing' else 'no','method_applicability_provenance':'unknown' if name=='missing' else 'explicit',
            'discovery_reference_codes':['5763-8'] if name=='normal' else [],'contrast_codes':[],'conditional_comparison_codes':[],
            'complete_reference_ranking_denominator':int(name=='normal'),
            'source_assertions':[{'value':a.value,'source_field':a.evidence.source_field,'quote':a.evidence.text} for a in c['response'].profiles[0].by_axis()['property'].assertions] if name=='contradictory' else [],
            'expected_workflow':'eligible only after supported source/human review; no assignment' if name=='normal' else 'clarification, no eligibility or assignment',
            'official_reference':{k:official[k] for k in ('LOINC_NUM','LONG_COMMON_NAME','COMPONENT','PROPERTY','TIME_ASPCT','SYSTEM','SCALE_TYP','METHOD_TYP','STATUS','ORDER_OBS','EXTERNAL_COPYRIGHT_NOTICE')} if name=='normal' else None})
    slots=[]
    for name,task in ORDER:
        assay=cases[name]['assay'];wire,bound,schema=payload(assay,config,task=task[0])
        slots.append(Slot(task=task,case_id='DEV21-'+name,track='result',input_sha256=fingerprint(assay),request_key=request_key(wire,schema,config,task[0]),bound=bound,previous_attempts=25+len(slots)))
    inputs_path=root/'evaluation/semantic_v2_1/development_inputs.json';refs_path=root/'evaluation/semantic_v2_1/development_expectations.json'
    for path,value in [(inputs_path,inputs),(refs_path,{'status':'SOURCE_BASED_DEVELOPMENT_EXPECTATIONS_NOT_INDEPENDENT_GOLD','release':s.loinc_version,'annotations':annotations})]:
        if path.exists():
            if json.loads(path.read_text())!=value:raise ValueError('Prepared development source/expectations differ')
        else:
            with path.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    paths=set(protocol['pins'])|{'evaluation/semantic_v2_1/protocol.json','evaluation/semantic_v2_1/development_inputs.json','evaluation/semantic_v2_1/development_expectations.json','tests/test_v21_development_live.py'}
    paths.update(str(p.relative_to(root)) for p in (root/'evaluation/semantic_v2_1').glob('*.py'))
    paths.update({'evaluation/pilot_execution.py','evaluation/live/capture.py','evaluation/live/session.py','src/llm/openai_provider.py','src/llm/usage.py'})
    return {'version':'v21-four-development-execution-v1','component':COMPONENT,'status':'PREPARED_EXACT_OWNER_SCOPE_NOT_YET_ACTIVE',
        'freeze_manifest_id':frozen['manifest_id'],'original_bound_commit':frozen['bound_commit'],
        'input_file':str(inputs_path.relative_to(root)),'reference_file':str(refs_path.relative_to(root)),
        'settings':config.model_dump(mode='json',exclude={'ledger_path'}),'ledger_relative_path':str(s.openai.ledger_path.relative_to(root)),
        'baseline_rows_sha256':fingerprint(rows),'baseline_ledger_sha256':sha256(s.openai.ledger_path),
        'data_pins':{'database':sha256(s.db_path),'sources':{p.name:sha256(p) for p in s.required_files().values()}},
        'slots':[slot.model_dump(mode='json') for slot in slots],'schema_hashes':{'A':fingerprint(Baseline.model_json_schema()),'D':fingerprint(Response.model_json_schema())},
        'versions':protocol['versions'],'maximum_reservations_usd':.192,'input_isolation':'Only original synthetic assay plus shared prompt/schema; reference file read only after generation',
        'checkpoint':'Explicit operational safety/accounting check after normal A/D; ordinary model errors retained; critical errors stop',
        'pins':{p:sha256(root/p) for p in sorted(paths)}}
