"""Bounded synthetic-only response-text capture. No headers, key or prompt logging."""
import json
import re
from pathlib import Path
from types import SimpleNamespace
from src.llm.diagnostics import redact_secret

MAX_CAPTURE_BYTES=65536

class Capture:
    def __init__(self,root: Path,request_key: str):
        if not re.fullmatch('[0-9a-f]{64}',request_key):raise ValueError('Invalid audit identifier')
        self.folder=root/'runtime/evaluation_live_audit';self.request_key=request_key
        self.record=None;self.forbidden=False

    def acquire(self,body,secret):
        if self.record is not None:return
        texts=[p.get('text','') for item in body.get('output',[]) if isinstance(item,dict) and item.get('type')=='message'
               for p in item.get('content',[]) if isinstance(p,dict) and p.get('type')=='output_text']
        if not all(isinstance(t,str) for t in texts):texts=[]
        text='\n'.join(texts)
        self.forbidden=bool(secret and secret in text) or bool(re.search(r'sk-(?:proj-)?[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',text))
        clean=redact_secret(text,secret) if secret else text
        clean=re.sub(r'sk-(?:proj-)?[A-Za-z0-9_-]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----','[redacted]',clean)
        encoded=clean.encode();truncated=len(encoded)>MAX_CAPTURE_BYTES
        self.record={'scope':'synthetic selected-case response text only; not a prompt',
            'capture_complete':bool(texts) and not truncated and not self.forbidden,
            'truncated':truncated,'credential_redacted':self.forbidden,
            'raw_text':encoded[:MAX_CAPTURE_BYTES].decode('utf-8',errors='ignore'),
            'audit_state':'unobserved' if not texts or truncated or self.forbidden else 'captured_not_yet_domain_validated'}
        if any(p.is_symlink() for p in (self.folder,*self.folder.parents)):raise ValueError('Unsafe audit path')
        self.folder.mkdir(parents=True,exist_ok=True)
        with (self.folder/(self.request_key+'.json')).open('x') as f:json.dump(self.record,f,indent=2);f.write('\n')

class CaptureFactory:
    def __init__(self,factory,capture):self.factory=factory;self.capture=capture
    def __call__(self,**kwargs):
        inner=self.factory(**kwargs);capture=self.capture;secret=kwargs['api_key']
        class Client:
            def __enter__(self):
                entered=inner.__enter__()
                def create(**payload):
                    raw=entered.responses.with_raw_response.create(**payload)
                    def body():
                        value=raw.http_response.json();capture.acquire(value,secret);return value
                    def parse():
                        if capture.forbidden:raise ValueError('Credential-like output quarantined')
                        return raw.parse()
                    return SimpleNamespace(status_code=raw.status_code,headers=raw.headers,
                        http_response=SimpleNamespace(json=body),parse=parse)
                self.responses=SimpleNamespace(with_raw_response=SimpleNamespace(create=create))
                return self
            def __exit__(self,*args):return inner.__exit__(*args)
        return Client()
