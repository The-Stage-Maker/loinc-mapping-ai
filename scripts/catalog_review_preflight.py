"""OFFLINE v2 request sizing and simulated selections. No send option/API client."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.config import load_settings,ATTRIBUTION
from src.candidate_review import ContextSnapshot
from src.claim_catalog import build_catalog,run_catalog_review,VERSION,PROMPT_VERSION
from src.llm.catalog_review_provider import MockCatalogReviewProvider,catalog_payload,catalog_fingerprint
from src.loinc_db import inspect_database,sha256_file


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();settings=load_settings()
    if args.output.exists() or args.output.suffix!='.json' or args.output.resolve().is_relative_to(settings.source_dir):parser.error('Choose a new JSON output outside official sources.')
    if not inspect_database(settings,verify_hashes=True)['ok']:parser.error('Source/database verification failed.')
    before=sha256_file(settings.db_path)
    old=json.loads((settings.project_root/'docs/candidate_review_preflight_results.json').read_text())
    cases=[]
    for previous in old['cases']:
        snapshot=build_catalog(ContextSnapshot(json.dumps(previous['context'])))
        payload,bound,model,schema=catalog_payload(snapshot,settings.openai)
        result=run_catalog_review(snapshot,MockCatalogReviewProvider())
        cases.append({'case':previous['case'],'previous_input_bound':previous['conservative_input_bound'],
            'revised_input_bound':bound,'reduction_percent':round((1-bound/previous['conservative_input_bound'])*100,2),
            'fits_configured_review_limit':bound<=settings.openai.review_max_input_tokens,
            'wire_context_bytes':len(snapshot.wire_json.encode()),'strict_schema_bytes':len(json.dumps(schema,separators=(',',':')).encode()),
            'provider_needed':bool(snapshot.legacy.eligible),'selection_count':len(snapshot.options),
            'request_fingerprint':catalog_fingerprint(snapshot,settings.openai),'wire_context':snapshot.wire,
            'strict_schema':schema,'simulated_selection':json.loads(result.selection_json),
            'mock_visible_output_bytes':len(result.selection_json.encode()),'execution_mode':result.mode,'validation':'PASS'})
    after=sha256_file(settings.db_path)
    if before!=after:raise ValueError('Database changed; preflight must be read-only.')
    args.output.write_text(json.dumps({'purpose':'Offline software/sizing verification; NOT actual generative AI performance or independent evaluation',
        'attribution':ATTRIBUTION,'contract_version':VERSION,'prompt_version':PROMPT_VERSION,
        'model':settings.openai.model,'input_limit':settings.openai.review_max_input_tokens,
        'output_limit':settings.openai.review_max_output_tokens,'database_sha256_before':before,
        'database_sha256_after':after,'cases':cases},indent=2)+'\n')
    for row in cases:print(row['case'],row['previous_input_bound'],'->',row['revised_input_bound'],str(row['reduction_percent'])+'%',row['execution_mode'])
    return 0

if __name__=='__main__':raise SystemExit(main())
