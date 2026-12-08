"""Distinct, single-use verification gate. No active grants are created here."""
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re

from .contracts import SourceError
from .directory_policy import DirectoryPolicy, LOCAL_POLICY, load_policy, VERSION
from .directory_transport import _fetch_once, Boundaries, TransportLimits

LOCAL_GRANT = LOCAL_POLICY.parent / 'verification_grant.json'
CLAIMS = LOCAL_POLICY.parent / 'verification_claims'


def implementation_binding():
    """Future permission binds exact transport and reused preparation code."""
    files = ['directory_policy.py','directory_dns.py','directory_transport.py','directory_verification.py',
             'retrieval.py','contracts.py','parser.py','adapter.py']
    values = [(p,sha256(Path(__file__).with_name(p).read_bytes()).hexdigest()) for p in files]
    return sha256(json.dumps([VERSION,values],sort_keys=True).encode()).hexdigest()


def inspect_grant(policy: DirectoryPolicy, raw_url: str, path: Path, *, now=None):
    url = policy.detail_url(raw_url)
    if not policy.enabled:
        raise SourceError('Directory retrieval remains locally disabled.')
    try:
        if path.stat().st_size > 8192:
            raise SourceError('Directory authorization is invalid.')
        grant = json.loads(path.read_text())
        required = {'version','id','status','exact_url','policy_binding','implementation_binding',
                    'request_allowance','expires_at','owner_approval_record'}
        if not isinstance(grant,dict) or set(grant) != required:
            raise SourceError('Directory authorization fields are invalid.')
        expires = datetime.fromisoformat(grant['expires_at'])
        if expires.tzinfo is None or expires <= (now or datetime.now(timezone.utc)):
            raise SourceError('Directory authorization is expired or lacks timezone.')
        if (grant['version'] != VERSION or grant['status'] != 'OWNER_APPROVED_ONE_GET'
                or not re.fullmatch(r'[0-9a-f]{64}',grant['id'])
                or type(grant['request_allowance']) is not int or grant['request_allowance'] != 1
                or grant['exact_url'] != url or grant['policy_binding'] != policy.binding
                or grant['implementation_binding'] != implementation_binding()
                or not isinstance(grant['owner_approval_record'],str) or len(grant['owner_approval_record'].strip()) < 12):
            raise SourceError('Directory exact-URL authorization does not match current configuration/code.')
        return grant
    except SourceError:
        raise
    except (OSError,TypeError,ValueError,KeyError):
        raise SourceError('Directory authorization is missing or invalid.') from None


def verify_authorized_page(raw_url: str, *, action_confirmed: bool = False,
                           policy_path: Path = LOCAL_POLICY, grant_path: Path = LOCAL_GRANT,
                           claim_root: Path = CLAIMS, boundaries=Boundaries()):
    """One request only after separate permission; no granting/activation helper.

    Owner-local files are approval records, not cryptographic authentication.
    claim_root/dependency overrides exist for isolated offline tests only.
    Never call from typing, startup or an automatic rerun.
    """
    if action_confirmed is not True:
        raise SourceError('A deliberate authorized import action is required.')
    policy = load_policy(policy_path)
    grant = inspect_grant(policy,raw_url,grant_path)
    # Fixed limits; a grant/webpage cannot increase resources or authorize retries.
    limits = TransportLimits()
    try:
        claim_root.mkdir(parents=True,exist_ok=True)
    except OSError:
        raise SourceError('Directory claim storage is unavailable; no request sent.') from None
    path = claim_root/(grant['id']+'.json')
    receipt = {'version':VERSION,'grant_id':grant['id'],'status':'CLAIMED_ATTEMPT_SPENT',
               'claimed_at':datetime.now(timezone.utc).isoformat(),
               'implementation_binding':implementation_binding(),'policy_binding':policy.binding,
               'maximum_GET_attempts':1,'limits':asdict(limits)}
    try:
        fd = os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        raise SourceError('Directory authorization already claimed; no duplicate or retry permitted.') from None
    except OSError:
        raise SourceError('Directory claim storage is unavailable; no request sent.') from None
    try:
        with os.fdopen(fd,'w') as stream:
            json.dump(receipt,stream,sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        # Read/check again after persistent claim. Failure still spends allowance.
        inspect_grant(load_policy(policy_path),raw_url,grant_path)
        result = _fetch_once(policy,raw_url,limits=limits,boundaries=boundaries)
    except BaseException:
        try:
            _finish(path,'FAILED_OR_CANCELLED_NO_RETRY')
        except OSError:
            pass  # Claim remains spent even when outcome storage fails.
        raise
    else:
        try:
            _finish(path,'COMPLETED_NO_MORE_ALLOWANCE')
        except OSError:
            raise SourceError('Directory outcome recording failed; claim remains spent. Do not retry.') from None
        return result


def _finish(path, status):
    # Never alter/remove the spent claim, even if recording outcome is interrupted.
    destination = path.with_suffix('.outcome.json')
    with destination.open('x',encoding='utf-8') as stream:
        json.dump({'status':status,'finished_at':datetime.now(timezone.utc).isoformat()},stream)
