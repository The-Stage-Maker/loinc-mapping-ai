"""Hypothetical semantic profiles against official records; not final evaluation."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.retrieval_smoke import TARGETS
from src.config import APP_TITLE, ATTRIBUTION, load_settings
from src.loinc_db import inspect_database, sha256_file
from src.scoring import load_scoring_config, score_pool
from src.scoring_models import ComparisonProfile, SemanticValue
from src.search import search_candidates
from src.semantic_comparison import RULES_VERSION


def value(text, provenance='explicit'):
    return SemanticValue(value=text, provenance=provenance, source='Synthetic development case',
                          supporting_text='Hypothetical protocol specifies: ' + text)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args=parser.parse_args()
    settings=load_settings()
    if args.output and (args.output.exists() or args.output.suffix!='.json' or args.output.resolve().is_relative_to(settings.source_dir.resolve())):
        parser.error('Choose a new .json report path outside the official source directory.')
    state=inspect_database(settings,verify_hashes=True)
    if not state['ok']:
        parser.error('Source/database validation failed; run verify_setup.py --verify-hashes.')
    before=sha256_file(settings.db_path)
    # Recheck full official axes before treating the development target as expected.
    with closing(sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        for code,axes in TARGETS.items():
            actual=db.execute('SELECT COMPONENT,PROPERTY,TIME_ASPCT,SYSTEM,SCALE_TYP,METHOD_TYP FROM loinc WHERE LOINC_NUM=?',(code,)).fetchone()
            if actual!=axes:
                parser.error('An official development target or its axes changed; review smoke definitions.')
    config=load_scoring_config(settings.scoring_config_path)
    base=ComparisonProfile(mapping_type='result',component=value('Glucose'),property=value('MCnc'),
        time_aspect=value('Pt'),system=value('Ser/Plas'),scale=value('Qn'),
        method_distinguishing='no',method_context_evidence='Synthetic case explicitly assumes no clinically distinguishing method.')
    mass_query='glucose serum plasma mass volume'
    cases=[
        ('complete_core_method_optional',mass_query,base,'2345-7'),
        ('serum_compatible',mass_query,base.model_copy(update={'system':value('serum')}),'2345-7'),
        ('property_conflict','glucose serum plasma moles volume',base,'14749-6'),
        ('specimen_conflict',mass_query,base.model_copy(update={'system':value('whole blood')}),'2345-7'),
        ('missing_property',mass_query,base.model_copy(update={'property':SemanticValue()}),'2345-7'),
        ('inferred_property',mass_query,base.model_copy(update={'property':value('SCnc','inferred')}),'2345-7'),
        ('distinguishing_method',mass_query,base.model_copy(update={'method':value('Hexokinase'),
            'method_distinguishing':'yes','method_context_evidence':'Synthetic hypothetical protocol requires method-specific meaning; not a clinical assertion about glucose methods.'}),'2345-7'),
        ('unrecognized_method',mass_query,base.model_copy(update={'method':value('Synthetic unrecognized method')}),'2345-7'),
        ('panel_membership_limit','metabolic panel',base.model_copy(update={'complex_panel':True}),None),
        ('order_track',mass_query,base.model_copy(update={'mapping_type':'order'}),'2345-7'),
        ('empty_pool','zzznosuchsyntheticterm',base,None),
    ]
    results=[]
    for label,query,profile,expected in cases:
        retrieved=search_candidates(settings,query,profile.mapping_type)
        report=score_pool(profile,retrieved,config)
        target=next((item for item in report.ranked_active+report.other_status if item.candidate.loinc_num==expected),None)
        results.append({'case':label,'query':query,'profile':profile.model_dump(),'strategy':retrieved.strategy,
            'retrieved_count':len(retrieved.candidates),'retrieval_limited':retrieved.limited,
            'ranked_active_count':len(report.ranked_active),'other_status_count':len(report.other_status),
            'rejected_count':len(report.rejected),'shortlist':[item.model_dump() for item in report.shortlist],
            'top_ranked_active':[item.model_dump() for item in report.ranked_active[:3]],
            'other_status_sample':[item.model_dump() for item in report.other_status[:1]],
            'expected_target':target.model_dump() if target else None,
            'missing_information':report.missing_information,'limitations':report.limitations,
            'requires_human_review':report.requires_human_review,'recommended_loinc':report.recommended_loinc})
    after=sha256_file(settings.db_path)
    if before!=after:
        parser.error('Database changed; scoring must remain read-only.')
    rendered=json.dumps({'application':APP_TITLE,'purpose':'Development smoke only, NOT independent final evaluation; profiles are synthetic',
        'run_at_utc':datetime.now(timezone.utc).isoformat(),'configured_release':settings.loinc_version,
        'attribution':ATTRIBUTION,'rules_version':RULES_VERSION,'config':config.model_dump(),'database_sha256_before':before,
        'database_sha256_after':after,'cases':results},indent=2,ensure_ascii=False)+'\n'
    if args.output:
        args.output.write_text(rendered,encoding='utf-8')
        print(f'Recorded {len(results)} synthetic-profile / official-record cases; database unchanged.')
    else:
        print(rendered,end='')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
