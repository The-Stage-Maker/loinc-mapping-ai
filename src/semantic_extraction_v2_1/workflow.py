"""Application/evaluation share comparison behavior; evidence confirmation differs explicitly."""
import re,sqlite3
from src.scoring import score_pool,load_scoring_config
from src.search import search_candidates,CANDIDATE_COLUMNS,SearchResult
from src.models import Candidate
from .review import comparison,source_only_comparison

VERSION='semantic-application-adapter-v2.1'

def compare(snapshot,settings,track,*,confirmations=None,simulated=False,query=None):
    if simulated:
        if confirmations is not None:raise ValueError('Simulation cannot be called human confirmation')
        profile,audit=source_only_comparison(snapshot,track)
    else:profile,audit=comparison(snapshot,snapshot.assay,track,confirmations or {},origin='human_review')
    assay=snapshot.assay
    query=query if query is not None else (assay.component_hint or assay.local_name)
    pool=search_candidates(settings,query,track)
    report=score_pool(profile,pool,load_scoring_config(settings.scoring_config_path))
    return {'comparison':profile,'audit':audit,'retrieval':pool,'scoring':report,'query':query,
        'assigned_code':None,'requires_human_review':True,'adapter_version':VERSION}


def audit_identifiers(codes,settings):
    """No stripping, repairs or retrieval backfill; raw order remains authoritative."""
    result=[]
    with sqlite3.connect(settings.db_path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        for code in codes:
            valid_format=bool(re.fullmatch(r'[0-9]{1,8}-[0-9]',code))
            exists=bool(db.execute('select 1 from loinc where LOINC_NUM=?',(code,)).fetchone())
            result.append({'raw':code,'classification':'malformed_identifier' if not valid_format else 'nonexistent_exact_identifier' if not exists else 'valid_identifier_requires_semantic_review','exists_exactly':exists})
    return result
