"""Version binding and write-once freeze; no case execution or network access."""
import hashlib
import json
import subprocess
from datetime import datetime,timezone
from pathlib import Path
from evaluation.dataset import load_dataset,sha256,require_frozen,verify_official

VERSION='phase5c1-wiring-v1'

def digest(value: dict) -> str:
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def create_freeze(root: Path, settings, authorization: Path) -> Path:
    root=root.resolve();candidate=json.loads((root/'evaluation/candidate_manifest.json').read_text())
    head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip()
    # Compare original93 pins to committed bytes, not a fictional clean wiring commit.
    for rel,h in candidate['pinned_files'].items():
        committed=subprocess.check_output(['git','show',head+':'+rel],cwd=root)
        if hashlib.sha256(committed).hexdigest()!=h:raise ValueError('Committed preparation differs')
        if rel!='evaluation/harness.py' and sha256(root/rel)!=h:raise ValueError('Unexpected baseline modification')
    raw,refs=load_dataset(root/'evaluation/cases.json',root/'evaluation/references.json')
    if (len(raw.cases),len(refs.annotations),sum(bool(r.acceptable_codes) for r in refs.annotations),sum(len(r.acceptable_codes)>1 for r in refs.annotations))!=(24,27,15,0):raise ValueError('Cohort mismatch')
    if any(r.verification!='owner_adjudicated' for r in refs.annotations):raise ValueError('Adjudication incomplete')
    verify_official(refs,settings.db_path)
    if sha256(settings.db_path)!=candidate['database_sha256']:raise ValueError('Database differs')
    for p in settings.required_files().values():
        if sha256(p)!=candidate['source_hashes'][p.name]:raise ValueError('Protected source differs')
    if settings.openai.enabled or settings.openai.live_approved:raise ValueError('Live gates must be disabled')
    files=[root/'app.py',*list((root/'src').rglob('*.py')),*list((root/'evaluation').glob('*.py')),
           *list((root/'tests').glob('*.py')),*list((root/'prompts').glob('*.txt')),
           root/'config/scoring.json',root/'src/semantic_rules.json',root/'requirements-lock.txt',
           root/'evaluation/safety_opportunities.json',root/'evaluation/run_rules.json',
           root/'evaluation/adjudication_history.json',root/'evaluation/cases.json',root/'evaluation/references.json',root/'docs/evaluation_execution_design.md']
    frozen_raw=json.loads((root/'evaluation/cases.json').read_text());frozen_raw['status']='frozen'
    frozen_refs=json.loads((root/'evaluation/references.json').read_text());frozen_refs['status']='frozen'
    payloads={'cases.json':json.dumps(frozen_raw,indent=2)+'\n',
              'references.json':json.dumps(frozen_refs,indent=2)+'\n',
              'authorization.txt':authorization.read_text()}
    manifest={'status':'FROZEN','version':VERSION,'created_at_utc':datetime.now(timezone.utc).isoformat(),
        'bound_commit':head,'bound_commit_scope':'Committed application and Phase5B preparation; NOT newly generated freeze or uncommitted execution wiring',
        'execution_wiring':'Uncommitted evaluation-only wiring, pinned by exact hashes before first final run',
        'baseline_preparation':candidate,'baseline_manifest_sha256':sha256(root/'evaluation/candidate_manifest.json'),
        'cohort':{'scenarios':24,'tracks':27,'reference_bearing':15,'without_reference':12,'multiple_reference':0},
        'frozen_files':{n:hashlib.sha256(t.encode()).hexdigest() for n,t in payloads.items()},
        'lifecycle_change_only':'Typed copies of adjudicated candidate payloads; status candidate→frozen only, no input/reference value changes',
        'execution_pins':{str(p.relative_to(root)):sha256(p) for p in sorted(set(files))},
        'conditions':['B','C'],'safety':'14 predefined opportunities; simulated test actions; actual services; no production-policy patches',
        'live_conditions':['A','D','E deferred; zero requests authorized'],
        'original_source_hashes':candidate['source_hashes'],'database_sha256':candidate['database_sha256']}
    manifest['manifest_id']=digest(manifest)
    target=root/'evaluation/freezes'/manifest['manifest_id'];target.mkdir(parents=True,exist_ok=False)
    for name,text in payloads.items():
        with (target/name).open('x') as f:f.write(text)
    with (target/'manifest.json').open('x') as f:json.dump(manifest,f,indent=2);f.write('\n')
    return target/'manifest.json'

def load_frozen(path: Path, root: Path, settings):
    manifest=json.loads(path.read_text());body={k:v for k,v in manifest.items() if k!='manifest_id'}
    if manifest['status']!='FROZEN' or digest(body)!=manifest['manifest_id']:raise ValueError('Invalid frozen manifest')
    for rel,h in manifest['execution_pins'].items():
        p=(root/rel).resolve()
        if not p.is_relative_to(root.resolve()) or sha256(p)!=h:raise ValueError('Execution pin changed')
    for name,h in manifest['frozen_files'].items():
        if Path(name).name!=name or sha256(path.parent/name)!=h:raise ValueError('Frozen payload changed')
    if sha256(settings.db_path)!=manifest['database_sha256']:raise ValueError('Database hash changed')
    for p in settings.required_files().values():
        if sha256(p)!=manifest['original_source_hashes'][p.name]:raise ValueError('Source changed')
    raw,refs=load_dataset(path.parent/'cases.json',path.parent/'references.json');require_frozen(raw,refs)
    if settings.openai.enabled or settings.openai.live_approved:raise ValueError('Live gates enabled')
    return manifest,raw,refs
