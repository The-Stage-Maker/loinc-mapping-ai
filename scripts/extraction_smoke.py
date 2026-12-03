"""Offline mock/software smoke checks, NOT measured AI performance or final evaluation."""
import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime,timezone
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from src.config import APP_TITLE,ATTRIBUTION,load_settings
from src.evidence_validation import validate_evidence
from src.extraction import extract_semantics
from src.extraction_review import confirmation_token,review_profile,to_comparison_profile
from src.llm.mock_provider import MockLLMProvider,load_mock_cases
from src.models import AssayInput
from src.scoring_models import AXES
from src.scoring import load_scoring_config,score_pool
from src.search import search_candidates
from src.loinc_db import inspect_database,sha256_file


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--with-database',action='store_true',help='Exercise local read-only retrieval/scoring too; no API calls.')
    args=parser.parse_args();settings=load_settings()
    if args.output and (args.output.exists() or args.output.suffix!='.json' or args.output.resolve().is_relative_to(settings.source_dir.resolve())):
        parser.error('Choose a new .json output outside original sources; existing files are not overwritten.')
    before=None
    if args.with_database:
        if not inspect_database(settings,verify_hashes=True)['ok']:
            parser.error('Local source/database validation failed.')
        before=sha256_file(settings.db_path)
    reports=[]
    for case in load_mock_cases():
        assay=AssayInput.model_validate(case['input'])
        item={'case':case['id'],'input':assay.model_dump(),'mode':'mock',
              'review_actions':'SIMULATED confirmations to test software gates; not actual human review.'}
        try:
            snapshot=extract_semantics(MockLLMProvider(case['id']),assay)
            item['status']='STRUCTURED_RESPONSE';item['original_extraction']=snapshot.response.model_dump()
            item['tracks']=[]
            for profile in snapshot.response.profiles:
                confirmations={axis:confirmation_token(snapshot,profile,axis) for axis in (*AXES,'method_applicability')}
                review=review_profile(snapshot,assay,profile,confirmations,notices_reviewed=True)
                adapted,issues=to_comparison_profile(snapshot,assay,review)
                record={'track':profile.mapping_type,'issues':[asdict(i) for i in issues],
                        'adapted_profile':adapted.model_dump()}
                if args.with_database:
                    query=' '.join(part for part in [adapted.component.value or assay.component_hint or assay.local_name,assay.specimen] if part)[:256]
                    pool=search_candidates(settings,query,profile.mapping_type)
                    scored=score_pool(adapted,pool,load_scoring_config(settings.scoring_config_path))
                    record['retrieval_query']=query;record['retrieval_strategy']=pool.strategy
                    record['retrieved_count']=len(pool.candidates)
                    record['shortlist']=[candidate.model_dump() for candidate in scored.shortlist]
                    record['clarification_required']=bool(issues or scored.missing_information or not scored.shortlist)
                    record['recommended_loinc']=scored.recommended_loinc
                item['tracks'].append(record)
        except ValueError as exc:
            item['status']=type(exc).__name__;item['message']=str(exc)
        reports.append(item)
    after=sha256_file(settings.db_path) if args.with_database else None
    if before!=after:
        parser.error('Database changed during read-only smoke checks.')
    result={'application':APP_TITLE,'purpose':'Synthetic offline mock workflow tests; NOT live AI performance or independent final evaluation',
            'run_at_utc':datetime.now(timezone.utc).isoformat(),'prompt_version':'semantic_extraction_v1',
            'configured_release':settings.loinc_version,'attribution':ATTRIBUTION,
            'database_checked':args.with_database,'database_sha256_before':before,'database_sha256_after':after,'cases':reports}
    rendered=json.dumps(result,indent=2,ensure_ascii=False)+'\n'
    if args.output:
        args.output.write_text(rendered,encoding='utf-8')
        print(f'Recorded {len(reports)} synthetic mock cases; no live AI calls. Database check: '
              + ('hash unchanged' if args.with_database else 'not performed (use --with-database)'))
    else:
        print(rendered,end='')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
