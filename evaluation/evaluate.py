"""Phase5B preparation CLI. Validates only; no final-evaluation execution option."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from evaluation.dataset import load_dataset, verify_official, verify_preparation
from src.config import load_settings

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--validate',action='store_true',required=True)
    args=p.parse_args()
    raw,refs=load_dataset(Path('evaluation/cases.json'),Path('evaluation/references.json'))
    facts=verify_official(refs,load_settings().db_path)
    preparation=verify_preparation(Path.cwd(),json.loads(Path('evaluation/candidate_manifest.json').read_text()))
    print(json.dumps({'preparation':preparation,
        'scenarios':len(raw.cases),'tracks':len(refs.annotations),'official_verification':facts,
        'pending_adjudication':sum(r.expert_review_required and r.verification!='owner_adjudicated' for r in refs.annotations)},indent=2))
    return 0
if __name__=='__main__':raise SystemExit(main())
