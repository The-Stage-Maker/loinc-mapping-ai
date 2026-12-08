"""One explicit slot at a time; persistent evaluation outcomes prevent failed-pair continuation."""
import json
import re
from src.config import PROJECT_ROOT
from pathlib import Path
from src.llm.usage import BudgetError
from evaluation.live.authorization import validate_grant,readonly_rows
from evaluation.live.providers import GuardedTask,verify_binding
from evaluation.live.pipeline import audit_a,process_d

def write_outcome(path,data,*,root=PROJECT_ROOT):
    if not path.resolve().is_relative_to((root/'runtime').resolve()) or path.parent.name!='evaluation_live_outcomes' or not re.fullmatch(r'[0-9a-f]{64}(?:\.started)?\.json',path.name):
        raise ValueError('Protected runtime outcome destination required')
    if any(p.is_symlink() for p in (path.parent,*path.parent.parents)):raise ValueError('Unsafe outcome path')
    text=json.dumps(data,ensure_ascii=True,allow_nan=False)
    if len(text.encode())>4*1024*1024:raise ValueError('Bounded diagnostic output exceeded; nothing truncated')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:f.write(text+'\n')

class PairedSession:
    def __init__(self,settings,root,grant,*,consent=False,client_factory=None,observation_mode='live'):
        if observation_mode not in ('live','toy'):raise ValueError('Explicit live or toy mode required')
        if client_factory is not None and observation_mode=='live':
            raise ValueError('Injected transport must be labeled toy; not new live evidence')
        self.application=settings;self.settings=settings.openai;self.root=Path(root);self.grant=grant;self.consent=consent
        self.factory=client_factory;self.mode=observation_mode

    def execute_slot(self,index,case):
        validate_grant(self.grant,self.settings,consent=self.consent);verify_binding(self.root,self.grant)
        slot=self.grant.slots[index]
        rows=readonly_rows(self.settings.ledger_path)
        if len(rows)!=slot.expected_previous_attempts:raise BudgetError('Exact slot order/attempt count required')
        directory=self.settings.ledger_path.parent/'evaluation_live_outcomes'
        target=directory/(slot.request_key+'.json')
        if target.exists() or (directory/(slot.request_key+'.started.json')).exists():
            raise BudgetError('Attempt already claimed; no retry')
        # Validate case/payload before claim via provider's identical preflight checks
        # (the provider repeats every check immediately before actual reservation).
        from src.extraction import fingerprint
        if (case.case_id,case.input.mapping_type,fingerprint(case.input))!=(slot.case_id,slot.track,slot.input_sha256):
            raise BudgetError('Case outside slot')
        write_outcome(directory/(slot.request_key+'.started.json'),{'status':'CLAIMED','request_key':slot.request_key,'task':slot.task,'case_id':slot.case_id,'mode':self.mode},root=self.root)
        task=GuardedTask(self.settings,self.root,self.grant,slot,consent=self.consent,client_factory=self.factory)
        try:
            reply=task.execute(case)
            result=audit_a(case,reply,self.application,observation_mode=self.mode) if slot.task=='A' else process_d(case,reply,self.application,observation_mode=self.mode)
            metadata=json.loads(reply.metadata_json)
            if 'observation' in result:
                o=result['observation'];usage=metadata['usage']
                o.update(requested_model=metadata['requested_model'],returned_model=metadata['returned_model'],
                    input_tokens=usage.get('input_tokens'),output_tokens=usage.get('output_tokens'),
                    reasoning_tokens=usage.get('reasoning_tokens'),cached_tokens=usage.get('cached_tokens'),
                    attempts=1,reserved_usd=.024,latency_seconds=metadata['latency_seconds'])
            record={'status':'completed','request_key':slot.request_key,'task':slot.task,'case_id':slot.case_id,
                    'track':slot.track,'mode':self.mode,'result':result,'metadata':metadata}
        except Exception as exc:
            record={'status':'failed','request_key':slot.request_key,'task':slot.task,'case_id':slot.case_id,
                    'track':slot.track,'mode':self.mode,'exception_type':type(exc).__name__,
                    'code':getattr(exc,'code','pipeline_or_preflight_failure'),
                    'usage_observation':'Inspect shared ledger/allowlisted diagnostics; never impute zero'}
            write_outcome(target,record,root=self.root)
            raise
        write_outcome(target,record,root=self.root)
        return record
