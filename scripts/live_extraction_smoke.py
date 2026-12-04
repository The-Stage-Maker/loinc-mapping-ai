"""Preflight by default. --send plus transfer acknowledgement and config approval required."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import load_settings
from src.evidence_validation import validate_evidence
from src.extraction import extract_semantics
from src.llm.openai_provider import OpenAIProvider, request_payload
from src.llm.usage import UsageLedger
from src.models import AssayInput

PLAN = Path(__file__).resolve().parents[1]/'demo_data/live_extraction_smoke_plan.json'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True, help='One synthetic plan case ID; never loops over cases.')
    parser.add_argument('--send', action='store_true', help='Actually send ONE request after owner approval.')
    parser.add_argument('--confirm-external-transfer', action='store_true')
    parser.add_argument('--diagnostic-authorization',help='Existing single-use, fingerprint-bound owner authorization ID; never creates or renews one.')
    args=parser.parse_args()
    cases=json.loads(PLAN.read_text())['cases']
    case=next((c for c in cases if c['id']==args.case),None)
    if case is None: parser.error('Unknown synthetic smoke case ID.')
    settings=load_settings();config=settings.openai
    assay=AssayInput.model_validate(case['input'])
    _,estimate,_=request_payload(assay,config)
    if estimate>config.max_input_tokens: parser.error('Conservative input estimate exceeds limit; no truncation or request.')
    print(json.dumps({'mode':'preflight' if not args.send else 'live-request-requested',
                      'case':case['id'],'requested_model':config.model,'estimated_input_bound':estimate,
                      'max_output_tokens':config.max_output_tokens,
                      'estimated_reservation_usd':(config.max_input_tokens*config.input_usd_per_million+
                                                   config.max_output_tokens*config.output_usd_per_million)/1_000_000}))
    if not args.send: return 0
    if not (args.confirm_external_transfer and config.enabled and config.live_approved):
        parser.error('No request sent: transfer acknowledgement and both live configuration gates required.')
    try:
        options={'diagnostic_authorization_id':args.diagnostic_authorization} if args.diagnostic_authorization else {}
        snapshot=extract_semantics(OpenAIProvider(config,settings.project_root,consent=True,**options),assay)
        print(json.dumps({'metadata':json.loads(snapshot.metadata_json),
                          'tracks':[{'mapping_type':p.mapping_type,
                                     'validation_rule_ids':[i.rule_id for i in validate_evidence(assay,p)]}
                                    for p in snapshot.response.profiles],
                          'human_confirmed':False,'usage_summary':UsageLedger(config.ledger_path).summary()}))
    except (ValueError,OSError,sqlite3.Error):
        print('Live smoke did not produce an accepted extraction. No retry or mock substitution. Review the private usage ledger and use manual fallback.')
        return 1
    return 0


if __name__=='__main__':
    raise SystemExit(main())
