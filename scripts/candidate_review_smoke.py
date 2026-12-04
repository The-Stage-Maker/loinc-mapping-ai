"""Offline synthetic-profile candidate reviews; not independent clinical evaluation."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.scoring_smoke import value
from src.config import load_settings, ATTRIBUTION
from src.loinc_db import inspect_database, sha256_file
from src.scoring_models import ComparisonProfile, SemanticValue
from src.scoring import load_scoring_config, score_pool
from src.search import search_candidates
from src.candidate_review import build_review_context, run_review
from src.llm.mock_candidate_review import MockCandidateReviewProvider


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();settings=load_settings()
    if args.output.exists() or args.output.suffix!='.json' or args.output.resolve().is_relative_to(settings.source_dir.resolve()):
        parser.error('Choose a new JSON path outside official sources.')
    if not inspect_database(settings,verify_hashes=True)['ok']:parser.error('Source/database verification failed.')
    before=sha256_file(settings.db_path)
    base=ComparisonProfile(mapping_type='result',component=value('Glucose'),property=value('MCnc'),time_aspect=value('Pt'),
        system=value('Ser/Plas'),scale=value('Qn'),method_distinguishing='no',
        method_context_evidence='Synthetic case explicitly assumes no clinically distinguishing method.')
    cases=[('glucose_positive','glucose serum plasma mass volume',base),
        ('missing_property','glucose serum plasma',base.model_copy(update={'property':SemanticValue()})),
        ('property_conflict','14749-6',base),
        ('empty_pool','zzznosuchsyntheticterm',base),
        ('order_positive','glucose serum plasma mass volume',base.model_copy(update={'mapping_type':'order'})),
        ('potassium_status','Potassium serum or plasma',base.model_copy(update={'component':value('Potassium')}))]
    results=[]
    for name,query,profile in cases:
        retrieved=search_candidates(settings,query,profile.mapping_type,mode='code' if name=='property_conflict' else 'text')
        report=score_pool(profile,retrieved,load_scoring_config(settings.scoring_config_path))
        snapshot=build_review_context(report,profile_origin='synthetic_test')
        review=run_review(snapshot,MockCandidateReviewProvider())
        results.append({'case':name,'query':query,'context_bytes':len(snapshot.context_json.encode()),
            'context':json.loads(snapshot.context_json),'review':json.loads(review.response_json),
            'provider':review.provider_name,'mode':review.mode,'validation':'PASS'})
    after=sha256_file(settings.db_path)
    if before!=after:raise RuntimeError('Database changed.')
    args.output.write_text(json.dumps({'purpose':'Synthetic development smoke; NOT live AI, clinical validation or independent evaluation',
        'release':settings.loinc_version,'attribution':ATTRIBUTION,'database_sha256_before':before,
        'database_sha256_after':after,'cases':results},indent=2)+'\n')
    for item in results:print(item['case'],item['review']['outcome'],item['context_bytes'],'bytes',item['mode'])
    return 0

if __name__=='__main__':raise SystemExit(main())
