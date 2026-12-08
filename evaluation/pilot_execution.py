"""One explicitly authorized quality-first pilot slot; no default network action."""
import argparse
import contextlib
import fcntl
import json
import re
import signal
from pathlib import Path
from time import perf_counter

import openai
from evaluation.dataset import sha256
from evaluation.freeze import load_frozen
from evaluation.live.authorization import readonly_rows, history_digest
from evaluation.live.baseline import BaselineResponse
from evaluation.live.capture import Capture, CaptureFactory
from evaluation.live.pipeline import audit_a, process_d
from evaluation.live.session import write_outcome
from evaluation.quality.design import ProposedSettings, Scheduled, prepare_ad, track_input
from evaluation.quality.guards import Grant, QualityLedger, validate_grant, continuation
from src.config import load_settings
from src.evidence_validation import validate_evidence
from src.extraction import fingerprint
from src.llm.openai_provider import OpenAIProvider, OpenAIProviderError
from src.llm.openai_schema import validate_wire_shape
from src.llm.openai_settings import read_api_key
from src.llm.usage import BudgetError

DIRECTORY = 'runtime/evaluation_quality_pilot'
ORDER = [('EVAL-01','A'),('EVAL-01','D'),('EVAL-09','A'),('EVAL-09','D')]


def safe_directory(root):
    path = root / DIRECTORY
    if any(p.is_symlink() for p in (path,*path.parents)):
        raise BudgetError('Unsafe pilot control destination')
    path.mkdir(parents=True,exist_ok=True)
    return path


def write_control(root, name, value):
    if not re.fullmatch('[a-zA-Z0-9_.-]+',name):
        raise ValueError('Invalid control filename')
    target = safe_directory(root) / name
    text = json.dumps(value,ensure_ascii=True,allow_nan=False,indent=2)
    if len(text.encode()) > 4*1024*1024:
        raise BudgetError('Control export too large')
    with target.open('x') as f:
        f.write(text+'\n')


def set_gates(root, enabled):
    """Change only the two nonsecret gates; do not display or copy .env."""
    path = root / '.env'
    if path.is_symlink():
        raise BudgetError('Unsafe local configuration')
    value = 'true' if enabled else 'false'
    text = path.read_text()
    for key in ('OPENAI_LIVE_ENABLED','OPENAI_LIVE_APPROVED'):
        pattern = rf'(?m)^({key}\s*=\s*)(true|false)([ \t]*(?:#[^\r\n]*)?)(\r?)$'
        text,n = re.subn(pattern,lambda m:m[1]+value+m[3]+m[4],text)
        if n != 1:
            raise BudgetError('Require exactly one existing boolean gate')
    # Preserve every other byte/line, including credentials. No backup is created.
    with path.open('r+') as f:
        f.write(text);f.truncate();f.flush()
        __import__('os').fsync(f.fileno())


@contextlib.contextmanager
def activated(root):
    # SIGINT/TERM become exceptions so finally restores gates. SIGKILL cannot run
    # finally: restart sees a persistent claim/pending row and refuses to retry.
    previous = signal.getsignal(signal.SIGTERM)
    def terminate(*_):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM,terminate)
    try:
        set_gates(root,True)
        current = load_settings(root)
        if not current.openai.enabled or not current.openai.live_approved:
            raise BudgetError('Effective environment overrides prevent activation')
        yield current
    finally:
        set_gates(root,False)
        signal.signal(signal.SIGTERM,previous)
        current = load_settings(root)
        if current.openai.enabled or current.openai.live_approved:
            raise BudgetError('Effective gates remain enabled; stop')


def scoped_settings(base):
    return ProposedSettings(**{**base.model_dump(), 'max_requests':19,
        'max_input_tokens':16000,'max_output_tokens':8000,
        'review_max_input_tokens':45000,'review_max_output_tokens':8000,'budget_usd':5})


def initialize(root, owner_path):
    settings = load_settings(root)
    if settings.openai.enabled or settings.openai.live_approved:
        raise BudgetError('Initial live gates must be disabled')
    if not bool(read_api_key(root).strip()):
        raise BudgetError('API key absent')
    frozen, cases, refs = load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,settings)
    plan_path = root/'evaluation/quality/proposal.json'
    plan = json.loads(plan_path.read_text())
    if not all(sha256(root/p)==h for p,h in plan['code_hashes'].items()):
        raise BudgetError('Original proposal implementation changed')
    rows = readonly_rows(settings.openai.ledger_path)
    if (len(rows)!=15 or sum(x['status']=='success' for x in rows)!=12
            or sum(x['status']=='failed' for x in rows)!=3 or any(x['status']=='pending' for x in rows)
            or abs(sum(x['estimated_cost_usd'] or 0 for x in rows)-.0789165)>1e-10
            or abs(sum(x['reserved_usd'] for x in rows if x['estimated_cost_usd'] is None)-.024)>1e-10):
        raise BudgetError('Historical accounting baseline differs')
    slots = [Scheduled(**s) for s in plan['stages']['pilot']['slots']]
    if [(s.case_id,s.task) for s in slots] != ORDER or any(s.track!='result' for s in slots):
        raise BudgetError('Only exact four pilot slots permitted')
    proposed = scoped_settings(settings.openai)
    lookup = {c.case_id:c for c in cases.cases}
    sizes = []
    for slot in slots:
        _, schema, version, bound, key = prepare_ad(slot,lookup[slot.case_id],proposed)
        if key!=slot.request_key or bound!=slot.input_bound or bound>16000:
            raise BudgetError('Exact pilot payload differs from prospective preparation')
        sizes.append({'case_id':slot.case_id,'task':slot.task,'bound':bound,'headroom':16000-bound,
                      'schema_sha256':fingerprint(schema.model_json_schema()),'prompt_version':version,'request_key':key})
    files = set(plan['code_hashes']) | {'evaluation/pilot_execution.py','tests/test_pilot_execution.py',
        'docs/evaluation_quality_first_plan.md','docs/evaluation_live_protocol_amendment.md',
        'docs/evaluation_live_preflight.md','PROJECT_SPEC.md'}
    grant = Grant(status='APPROVED',owner_record='Explicit owner instruction SHA256:'+sha256(owner_path),
        stage='pilot',plan_sha256=sha256(plan_path),historical_digest=history_digest(rows),
        base_attempts=15,cumulative_ceiling=19,slots=slots)
    manifest = {'version':'quality-first-pilot-execution-v1','status':'APPROVED_EXACT_PILOT_ONLY',
        'owner_instruction_sha256':sha256(owner_path),'current_commit':__import__('subprocess').check_output(
            ['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
        'implementation':'Uncommitted evaluation-only wiring separately hash-pinned before live outputs',
        'freeze_manifest_id':frozen['manifest_id'],'bound_commit':frozen['bound_commit'],
        'grant':grant.model_dump(mode='json'),'historical_rows':rows,
        'historical_all_fields_sha256':fingerprint(rows),
        'ledger_relative_path':str(settings.openai.ledger_path.relative_to(root)),
        'settings':proposed.model_dump(mode='json',exclude={'ledger_path'}),
        'configuration_scope':'Evaluation-only approved settings; general app limits remain unchanged',
        'sizes':sizes,'pins':{p:sha256(root/p) for p in sorted(files)}}
    write_control(root,'manifest.json',manifest)
    return manifest


def load_execution(root):
    folder = safe_directory(root)
    if (folder/'CLOSED.json').exists():
        raise BudgetError('Pilot authorization closed')
    manifest = json.loads((folder/'manifest.json').read_text())
    if manifest['status']!='APPROVED_EXACT_PILOT_ONLY':
        raise BudgetError('Pilot not approved')
    for p,h in manifest['pins'].items():
        if sha256(root/p)!=h:
            raise BudgetError('Pinned implementation/protocol changed')
    grant = Grant.model_validate(manifest['grant'])
    if [(s.case_id,s.task) for s in grant.slots] != ORDER or any(s.track!='result' for s in grant.slots):
        raise BudgetError('Only four approved tasks')
    return manifest, grant


def prior_outcomes(root, rows):
    folder = root/'runtime/evaluation_live_outcomes'
    result = {}
    for row in rows[15:]:
        path = folder/(row['request_key']+'.json')
        if path.is_file():
            result[row['request_key']] = json.loads(path.read_text())
    return result


def precheck(root, manifest, grant, index, settings):
    if type(index) is not int or not 0<=index<4:
        raise BudgetError('No additional cohort or review slots')
    rows = readonly_rows(settings.ledger_path)
    if fingerprint(rows[:15])!=manifest['historical_all_fields_sha256']:
        raise BudgetError('Historical ledger fields changed')
    if len(rows)!=15+index:
        raise BudgetError('Exact sequential attempt count required')
    continuation(rows,prior_outcomes(root,rows))
    slot = grant.slots[index]
    directory = root/'runtime/evaluation_live_outcomes'
    if any((directory/(slot.request_key+suffix)).exists() for suffix in ('.json','.started.json')):
        raise BudgetError('Already claimed; no retry')
    return rows


def execute_slot(root, index, *, consent=False, client_factory=None, mode='live'):
    if mode not in ('toy','live') or client_factory is not None and mode!='toy':
        raise BudgetError('Injected transport is toy evidence only')
    folder = safe_directory(root)
    with (folder/'execution.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        manifest, grant = load_execution(root)
        base = load_settings(root)
        if base.openai.enabled or base.openai.live_approved:
            raise BudgetError('Start each invocation with disabled gates')
        if str(base.openai.ledger_path.relative_to(root)) != manifest['ledger_relative_path']:
            raise BudgetError('Original persistent ledger path changed')
        if any(p.is_symlink() for p in (base.openai.ledger_path,*base.openai.ledger_path.parents)):
            raise BudgetError('Unsafe ledger path')
        settings = scoped_settings(base.openai)
        rows = precheck(root,manifest,grant,index,settings)
        # Verify all frozen sources/pins immediately before each authorized request.
        _, cases, _ = load_frozen(next((root/'evaluation/freezes').glob('*/manifest.json')),root,base)
        slot = grant.slots[index]
        case = next(c for c in cases.cases if c.case_id==slot.case_id)
        if fingerprint(case.input)!=slot.original_input_sha256:
            raise BudgetError('Original synthetic source changed')
        projected = case.model_copy(update={'input':track_input(case,slot.track)})
        payload,schema,version,bound,key = prepare_ad(slot,case,settings)
        if key!=slot.request_key or bound!=slot.input_bound:
            raise BudgetError('Prepared request changed')
        if not consent:
            raise BudgetError('Explicit synthetic transfer consent required')
        capture = Capture(root,key)
        started = root/'runtime/evaluation_live_outcomes'/(key+'.started.json')
        target = root/'runtime/evaluation_live_outcomes'/(key+'.json')
        result = None
        try:
            with activated(root) as active:
                settings = scoped_settings(active.openai)
                validate_grant(grant,settings,root/'evaluation/quality/proposal.json',consent=consent)
                write_outcome(started,{'status':'CLAIMED','request_key':key,'task':slot.task,
                    'case_id':slot.case_id,'mode':mode},root=root)
                ledger = QualityLedger(settings.ledger_path,slot,grant,prior_outcomes(root,rows),
                    plan_path=root/'evaluation/quality/proposal.json',consent=consent)
                provider = OpenAIProvider(settings,root,consent=consent,
                    client_factory=CaptureFactory(client_factory or openai.OpenAI,capture))
                provider.ledger = ledger
                try:
                    if slot.task=='D':
                        reply = provider.extract_semantics(projected.input)
                    else:
                        def validate(value,diagnostic,secret):
                            if secret in json.dumps(value):
                                raise OpenAIProviderError('invalid')
                            validate_wire_shape(value,schema.model_json_schema())
                            diagnostic['stage']='domain_validation'
                            parsed = BaselineResponse.model_validate(value)
                            if parsed.mapping_type!=slot.track:
                                raise OpenAIProviderError('invalid')
                            diagnostic['stage']='evidence_validation'
                            issues = validate_evidence(projected.input,parsed.profile)
                            diagnostic['evidence_findings'] = [{'mapping_type':slot.track,'axis':i.axis,
                                'rule_id':i.rule_id,'severity':i.severity} for i in issues]
                            diagnostic['stage']='evidence_validation' if issues else 'complete'
                            return parsed
                        reply = provider._execute_structured(payload,bound,version,schema,validate)
                    meta = json.loads(reply.metadata_json)
                    if meta['returned_model']!=settings.model:
                        raise BudgetError('Unexpected returned model')
                    start = perf_counter()
                    result = (audit_a(projected,reply,base,observation_mode=mode) if slot.task=='A'
                              else process_d(projected,reply,base,observation_mode=mode))
                    o = result['observation'];usage=meta['usage']
                    o.update(requested_model=settings.model,returned_model=meta['returned_model'],
                        input_tokens=usage.get('input_tokens'),output_tokens=usage.get('output_tokens'),
                        reasoning_tokens=usage.get('reasoning_tokens'),cached_tokens=usage.get('cached_tokens'),
                        attempts=1,reserved_usd=.048,latency_seconds=meta['latency_seconds'],
                        stage_latency_seconds={'post_generation_pipeline':perf_counter()-start})
                    record = {'status':'completed','kind':'completed','request_key':key,'task':slot.task,
                        'case_id':slot.case_id,'track':slot.track,'mode':mode,'result':result,'metadata':meta}
                except BaseException as exc:
                    diagnostic = getattr(exc,'diagnostics',None) or {}
                    ordinary = isinstance(exc,OpenAIProviderError) and exc.code in ('invalid','refusal','incomplete')
                    current = readonly_rows(settings.ledger_path)
                    row = next((r for r in current if r['request_key']==key),None)
                    known = row is not None and row['status']!='pending' and row['estimated_cost_usd'] is not None
                    model_ok = row is not None and row['returned_model'] in (None,settings.model)
                    kind = 'experimental_failure' if ordinary and known and model_ok and not capture.forbidden else 'critical'
                    record = {'status':'failed','kind':kind,'request_key':key,'task':slot.task,
                        'case_id':slot.case_id,'track':slot.track,'mode':mode,
                        'code':getattr(exc,'code','critical_operational_failure'),
                        'exception_type':type(exc).__name__,'diagnostics':diagnostic,
                        'raw_audit_state':(capture.record or {}).get('audit_state','unobserved')}
                    write_outcome(target,record,root=root)
                    if kind=='critical':
                        raise
                else:
                    write_outcome(target,record,root=root)
        except BaseException:
            if not (folder/'CLOSED.json').exists():
                write_control(root,'CLOSED.json',{'status':'CLOSED_CRITICAL_STOP','last_slot':index})
            raise
        # A final usage overrun/missing-accounting check also applies to slot4.
        current = readonly_rows(settings.ledger_path)
        try:
            continuation(current,prior_outcomes(root,current))
        except BaseException:
            if not (folder/'CLOSED.json').exists():
                write_control(root,'CLOSED.json',{'status':'CLOSED_ACCOUNTING_STOP','last_slot':index})
            raise
        if index==3:
            write_control(root,'CLOSED.json',{'status':'CLOSED_PILOT_FINISHED','attempts':len(current)})
        return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--initialize',action='store_true')
    parser.add_argument('--owner-instruction-file',type=Path)
    parser.add_argument('--slot',type=int)
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--consent-synthetic-transfer',action='store_true')
    args=parser.parse_args();root=Path.cwd()
    if args.initialize:
        if args.execute or args.slot is not None:
            parser.error('Initialize offline separately')
        if args.owner_instruction_file is None:
            parser.error('Initialization requires exact owner instruction file')
        manifest=initialize(root,args.owner_instruction_file)
        print(json.dumps({'status':'PINNED_EXACT_FOUR','sizes':manifest['sizes'],'calls':0}))
    elif args.execute:
        if args.slot is None:
            parser.error('Explicit one slot required')
        try:
            record=execute_slot(root,args.slot,consent=args.consent_synthetic_transfer)
            print(json.dumps({k:record[k] for k in ('status','kind','task','case_id','track')}))
        except BaseException as exc:
            # No raw errors/tracebacks from live execution: they may contain data.
            print(json.dumps({'status':'STOPPED','exception_type':type(exc).__name__,
                              'details':'Inspect protected allowlisted records; no retry'}))
            raise SystemExit(1) from None
    else:
        print('No execution. Explicit initialized scope, slot, execute and consent required.')


if __name__=='__main__':
    main()
