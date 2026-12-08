"""Cancellable DNS subprocess. Imported safely; worker runs only when invoked."""
import json
import ipaddress
import subprocess
import sys
from time import monotonic

from .contracts import SourceError
from .retrieval import public_ip



def approved_address(value: str) -> str:
    # Conservative routing policy in addition to the pinned Python ipaddress table.
    # Exclude translation/protocol-assignment ranges even when is_global is true.
    if not isinstance(value,str) or '%' in value:
        raise SourceError('Unsupported directory DNS address.')
    canonical = public_ip(value)
    address = ipaddress.ip_address(canonical)
    if address.version == 6:
        if (address not in ipaddress.ip_network('2000::/3')
                or address in ipaddress.ip_network('2001::/23')):
            raise SourceError('Directory special-purpose destination is prohibited.')
    elif any(address in ipaddress.ip_network(block) for block in ('192.0.0.0/24','192.88.99.0/24')):
        raise SourceError('Directory special-purpose destination is prohibited.')
    return canonical


# Fixed executable code; hostname is JSON stdin data, never shell/source interpolation.
WORKER_CODE = '''import json,socket,sys
host=json.loads(sys.stdin.read(1024))
rows=socket.getaddrinfo(host,443,socket.AF_UNSPEC,socket.SOCK_STREAM,socket.IPPROTO_TCP)
addresses=sorted({r[4][0] for r in rows})
if not addresses or len(addresses)>16: raise ValueError('resolution bound')
sys.stdout.write(json.dumps(addresses))
'''


def resolve_bounded(hostname: str, seconds: float, *, popen=None) -> tuple[str, ...]:
    """A blocked system resolver can be killed, unlike an abandoned thread."""
    if seconds <= 0:
        raise SourceError('DNS deadline exceeded.')
    factory = popen or subprocess.Popen
    child = None
    started = monotonic()
    try:
        child = factory([sys.executable, '-I', '-c', WORKER_CODE], stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False,
                        close_fds=True, env={})
        remaining = seconds - (monotonic() - started)
        if remaining <= 0:
            raise subprocess.TimeoutExpired('resolver', seconds)
        output, _ = child.communicate(json.dumps(hostname).encode('ascii'), timeout=remaining)
        if child.returncode != 0 or len(output) > 4096 or monotonic() - started > seconds:
            raise SourceError('DNS failed or exceeded bounds.')
        values = json.loads(output)
        if not isinstance(values, list) or not 1 <= len(values) <= 16 or any(not isinstance(x, str) for x in values):
            raise SourceError('Invalid DNS result.')
        return tuple(sorted({approved_address(x) for x in values}))
    except SourceError:
        raise
    except Exception:
        raise SourceError('DNS failed or exceeded its deadline; use manual input.') from None
    finally:
        if child is not None:
            if child.poll() is None:
                child.kill()
            child.communicate()


if __name__ == '__main__':
    raise SystemExit('Use the guarded directory verification workflow.')
