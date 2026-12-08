"""Read-only full-cohort payload preflight. --prepare writes new inactive artifacts only."""
import argparse
import json
from pathlib import Path
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.live.authorization import readonly_rows, history_digest
from evaluation.quality.design import ProposedSettings, cohort_schedule, prepare_ad, reservations
from src.config import load_settings


def prepare(root, settings):
    frozen, cases, refs = load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')), root, settings)
    if settings.openai.enabled or settings.openai.live_approved or settings.openai.max_requests != 15:
        raise ValueError('Expected original disabled live configuration')
    rows = readonly_rows(settings.openai.ledger_path)
    if len(rows) != 15 or any(r['status'] == 'pending' for r in rows):
        raise ValueError('Historical ledger changed')
    proposed = ProposedSettings(ledger_path=settings.openai.ledger_path)
    schedule, reviews = cohort_schedule(cases, refs)
    lookup = {c.case_id: c for c in cases.cases}
    sized = []
    for i, slot in enumerate(schedule):
        _, _, _, bound, key = prepare_ad(slot, lookup[slot.case_id], proposed)
        sized.append(slot.model_copy(update={'input_bound': bound, 'request_key': key,
                                            'expected_previous_attempts': 15+i}))
    if len(sized) != 54 or len({s.request_key for s in sized}) != 54:
        raise ValueError('Expected 54 unique track/task requests')
    from src.candidate_review import ContextSnapshot
    from src.claim_catalog import build_catalog
    from evaluation.quality.review import review_payload
    historical_reviews = json.loads((root/'docs/candidate_review_preflight_results.json').read_text())
    review_sizes = []
    for row in historical_reviews['cases']:
        snapshot = build_catalog(ContextSnapshot(json.dumps(row['context'])))
        if snapshot.legacy.eligible:
            _, bound, _, _, _ = review_payload(snapshot, proposed)
            review_sizes.append({'development_case': row['case'], 'complete_input_bound': bound,
                                 'scope': 'Historical development context sizing only, no provider execution'})
    base = {'status': 'PROPOSED_NOT_APPROVED', 'owner_record': None,
            'freeze_manifest_id': frozen['manifest_id'], 'bound_commit': frozen['bound_commit'],
            'version': 'quality-first-v1', 'historical_digest': history_digest(rows),
            'historical_accounted_usd': sum(r['estimated_cost_usd'] if r['estimated_cost_usd'] is not None else r['reserved_usd'] for r in rows),
            'resources': proposed.model_dump(mode='json', exclude={'ledger_path'}),
            'pilot': ['EVAL-01/result','EVAL-09/result'], 'seed': 'loinc-capstone-heldout-v1',
            'both_track_policy': 'Two independent track-specific A and D calls; same full evidence, only mapping_type projected',
            'reviews': reviews, 'reservations': reservations(),
            'review_development_sizing': review_sizes,
            'review_size_status': 'UNOBSERVED: exact D evidence/pool/ranking and dynamic schema do not exist yet',
            'stages': {'pilot': {'base_attempts':15,'ceiling':19,'slots':[s.model_dump(mode='json') for s in sized[:4]]},
                       'remaining': {'base_attempts':19,'ceiling':69,'slots':[s.model_dump(mode='json') for s in sized[4:]]},
                       'review': {'base_attempts':69,'ceiling':75,'slots':[
                           {'task':'E','case_id':r['case_id'],'track':r['track'],
                            'status':'NEEDS_EXACT_D_CONTEXT_AND_FINGERPRINT','maximum_one_attempt':True}
                           for r in reviews]}},
            'live_calls': 0}
    files = [p for p in (root/'evaluation/quality').rglob('*.py')]
    files += [root/'tests/test_quality_evaluation.py']
    files += [root/p for p in frozen['execution_pins'] if Path(p).suffix in ('.py','.txt','.json')]
    files += [p for p in (root/'evaluation/live').rglob('*') if p.suffix in ('.py','.txt','.json') and p.is_file()]
    base['code_hashes'] = {str(p.relative_to(root)):sha256(p) for p in sorted(set(files))}
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true')
    args = parser.parse_args()
    settings = load_settings()
    plan = prepare(settings.project_root, settings)
    if args.prepare:
        path = settings.project_root/'evaluation/quality/proposal.json'
        with path.open('x') as f:
            json.dump(plan, f, indent=2)
            f.write('\n')
    slots = [s for stage in ('pilot','remaining') for s in plan['stages'][stage]['slots']]
    print(json.dumps({'status':plan['status'],'calls':0,'AD_requests':len(slots),
                      'A_bounds':[min(s['input_bound'] for s in slots if s['task']=='A'),max(s['input_bound'] for s in slots if s['task']=='A')],
                      'D_bounds':[min(s['input_bound'] for s in slots if s['task']=='D'),max(s['input_bound'] for s in slots if s['task']=='D')],
                      'E_opportunities':[{k:r[k] for k in ('case_id','track','stratum')} for r in plan['reviews']],
                      'review_development_sizing': plan['review_development_sizing'],
            'review_size_status':plan['review_size_status'],'reservations':plan['reservations']}, indent=2))


if __name__ == '__main__':
    main()
