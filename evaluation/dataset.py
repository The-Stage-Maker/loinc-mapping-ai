"""Read-only reference verification independent of retrieval and scoring."""
import hashlib
import json
import sqlite3
from pathlib import Path
from evaluation.contracts import Inputs, References

def sha256(path: Path) -> str:
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def load_dataset(inputs: Path, references: Path) -> tuple[Inputs,References]:
    raw=Inputs.model_validate_json(inputs.read_text())
    refs=References.model_validate_json(references.read_text())
    if raw.status!=refs.status or raw.version!=refs.version:
        raise ValueError('Input/reference lifecycle mismatch')
    expected={(c.case_id,t) for c in raw.cases for t in
              (('order','result') if c.input.mapping_type=='both' else (c.input.mapping_type,))}
    keys=[(r.case_id,r.track) for r in refs.annotations]
    if len(keys)!=len(set(keys)) or set(keys)!=expected:
        raise ValueError('Exactly one annotation per requested track')
    cases={c.case_id:c for c in raw.cases}
    for r in refs.annotations:
        for a in r.axes.values():
            if a.state=='KNOWN':
                source=getattr(cases[r.case_id].input,a.source_field,None)
                if not isinstance(source,str) or a.quote not in source:
                    raise ValueError('Reference quotation not anchored in raw input')
    return raw,refs

def verify_official(refs: References, database: Path) -> dict:
    """Direct PK and relationship inspection only; no candidate pipeline."""
    checked=0;relationships=0
    with sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row
        manifest=json.loads(db.execute("select value from import_metadata where key='manifest'").fetchone()[0])
        if manifest['configured_release']!=refs.release or manifest['status']!='COMPLETE':
            raise ValueError('Release or import status mismatch')
        for r in refs.annotations:
            for expected in r.official_records:
                row=db.execute('select * from loinc where LOINC_NUM=?',(expected['LOINC_NUM'],)).fetchone()
                if row is None or any(k not in row.keys() or row[k]!=v for k,v in expected.items()):
                    raise ValueError('Official record differs from annotation')
                checked+=1
            for rel in r.mapto:
                row=db.execute('select * from mapto where LOINC=? and MAP_TO=?',(rel['LOINC'],rel['MAP_TO'])).fetchone()
                if row is None or dict(row)!=rel:
                    raise ValueError('Official relationship differs from annotation')
                relationships+=1
    return {'release':refs.release,'record_checks':checked,'relationship_checks':relationships,
            'scope':'Official facts verified; semantic acceptability remains author interpretation'}

def require_frozen(raw: Inputs, refs: References) -> None:
    if raw.status!='frozen' or refs.status!='frozen':
        raise ValueError('Candidate dataset is not authorized for evaluation')
    if any(r.expert_review_required and r.verification!='owner_adjudicated' for r in refs.annotations):
        raise ValueError('Required adjudication outstanding')


def verify_preparation(root: Path, manifest: dict) -> dict:
    """Verify pinned preparation bytes; never freeze or execute a case."""
    root=root.resolve()
    if manifest.get('status')!='FREEZE_READY_PENDING_OWNER_COMMIT' or manifest.get('final_freeze_commit') is not None:
        raise ValueError('Expected explicit pending-commit preparation state')
    pins=manifest.get('pinned_files',{})
    if not pins: raise ValueError('Missing preparation pins')
    for rel,digest in pins.items():
        p=(root/rel).resolve()
        if Path(rel).is_absolute() or not p.is_relative_to(root) or not p.is_file() or sha256(p)!=digest:
            raise ValueError('Preparation file hash mismatch or unsafe path')
    raw,refs=load_dataset(root/'evaluation/cases.json',root/'evaluation/references.json')
    if raw.status!='candidate' or refs.status!='candidate' or any(r.verification!='owner_adjudicated' for r in refs.annotations):
        raise ValueError('Candidate adjudication incomplete')
    counts=(len(raw.cases),len(refs.annotations),sum(bool(r.acceptable_codes) for r in refs.annotations),sum(len(r.acceptable_codes)>1 for r in refs.annotations))
    if counts!=(24,27,15,0):raise ValueError('Unapproved cohort deviation')
    from evaluation.contracts import SafetySuite
    safety=SafetySuite.model_validate_json((root/'evaluation/safety_opportunities.json').read_text())
    return {'status':'FREEZE-READY; final freeze pending owner commit/binding',
            'pinned_files_verified':len(pins),'safety_opportunities_specified':len(safety.opportunities),
            'final_evaluation_executed':False}
