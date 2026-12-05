"""Offline official potassium investigation using the preserved synthetic profile; no workbook output."""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.config import load_settings,ATTRIBUTION
from src.scoring import score_pool,load_scoring_config
from src.scoring_models import ComparisonProfile
from src.search import search_candidates
from src.mapto import direct_review,validate_binding
from src.loinc_db import sha256_file


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    s=load_settings()
    if args.output.exists() or args.output.suffix!='.json' or args.output.resolve().is_relative_to(s.source_dir):parser.error('Use a new JSON output outside official sources.')
    before=sha256_file(s.db_path)
    old=json.loads((s.project_root/'docs/candidate_review_smoke_results.json').read_text())
    case=next(x for x in old['cases'] if x['case']=='potassium_status')
    p=ComparisonProfile.model_validate(case['context']['profile'])
    report=score_pool(p,search_candidates(s,case['query'],p.mapping_type),load_scoring_config(s.scoring_config_path))
    review=direct_review(s,report);validate_binding(report,review)
    assert sha256_file(s.db_path)==before
    output={'purpose':'Synthetic development investigation; not independent or clinical validation',
        'attribution':ATTRIBUTION,'configured_release':s.loinc_version,'original_report':report.model_dump(mode='json'),
        'mapto':review.model_dump(mode='json'),'database_sha256_before':before,'database_sha256_after':sha256_file(s.db_path),
        'conclusion':'Direct relationship does not establish semantic equivalence or global terminology absence.'}
    args.output.write_text(json.dumps(output,indent=2)+'\n')
    print('Direct rows',len(review.relationships),'target shortlist',len(review.target_report.shortlist))
    for x in review.target_report.ranked_active+review.target_report.other_status:
        print(x.candidate.loinc_num,x.candidate.long_common_name,x.candidate.status,x.weighted_score,x.compared_axes,[h.rule_id for h in x.hard_conflicts])
    return 0
if __name__=='__main__':raise SystemExit(main())
