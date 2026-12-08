"""Offline transport contract. Production external retrieval is deliberately locked.

A future pinned-IP TLS transport must connect to validated DNS addresses, verify
peer IP before sending HTTP, verify hostname/certificate and ignore proxies. A
post-response peer report is NOT sufficient SSRF protection. This module does not
provide or authorize a real transport.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import ipaddress
import re
from time import monotonic
from typing import Callable, Iterable, Protocol
from urllib.parse import urlsplit, urlunsplit, urljoin

from .contracts import SourceError


@dataclass(frozen=True)
class Limits:
    connect_seconds: float = 3
    read_seconds: float = 5
    total_seconds: float = 15
    max_bytes: int = 1_000_000
    redirects: int = 2

    def __post_init__(self):
        if not (0 < self.connect_seconds <= 5 and 0 < self.read_seconds <= 10
                and 0 < self.total_seconds <= 30 and 1 <= self.max_bytes <= 2_000_000
                and 0 <= self.redirects <= 3):
            raise SourceError('Invalid source resource limits.')


def public_ip(value: str) -> str:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        raise SourceError('Invalid destination address.') from None
    if (not address.is_global or address.is_multicast or address.is_reserved
            or address.is_unspecified or address.is_loopback
            or isinstance(address, ipaddress.IPv6Address) and
            (address.ipv4_mapped is not None or address.sixtofour is not None
             or address.teredo is not None)):
        raise SourceError('Prohibited destination address.')
    return str(address)


def validate_url(raw: str) -> str:
    if not isinstance(raw, str) or len(raw) > 2048 or not raw or re.search(r'[\x00-\x20\x7f\\]', raw):
        raise SourceError('Invalid public URL.')
    if '://' not in raw:
        raw = 'https://' + raw
    try:
        u = urlsplit(raw)
        if u.scheme.lower() not in ('https', 'http') or not u.hostname:
            raise SourceError('Only public HTTP/HTTPS URLs are supported.')
        if u.username is not None or u.password is not None or '%' in u.netloc:
            raise SourceError('Credentials and encoded hosts are prohibited.')
        host = u.hostname.encode('idna').decode('ascii').lower()
        port = u.port
    except (ValueError, UnicodeError):
        raise SourceError('Invalid public URL.') from None
    if host.endswith('.') or host in ('localhost', 'metadata.google.internal') or host.endswith(('.local', '.localhost', '.internal')):
        raise SourceError('Local and internal hosts are prohibited.')
    if port not in (None, 443 if u.scheme == 'https' else 80):
        raise SourceError('Only standard web ports are supported.')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if '.' not in host or not re.fullmatch(r'[a-z0-9.-]+', host):
            raise SourceError('Unsupported public hostname.')
        # Reject alternative numeric-address representations before DNS.
        if all(re.fullmatch(r'(?:0x[0-9a-f]+|[0-9]+)', p) for p in host.split('.')):
            raise SourceError('Alternative numeric addresses are prohibited.')
    else:
        public_ip(host)
    authority = '[' + host + ']' if ':' in host else host
    return urlunsplit((u.scheme.lower(), authority, u.path or '/', u.query, ''))


@dataclass(frozen=True)
class Destination:
    url: str
    hostname: str
    addresses: tuple[str, ...]


@dataclass
class SimulatedResponse:
    status: int
    headers: dict[str, str]
    chunks: Iterable[bytes]
    peer_ip: str
    close: Callable[[], None] = lambda: None


class OfflineTransport(Protocol):
    def __call__(self, destination: Destination, limits: Limits) -> SimulatedResponse: ...


def acquire_offline(url: str, *, action_confirmed: bool = False,
                    resolver: Callable[[str], Iterable[str]],
                    transport: OfflineTransport, limits: Limits = Limits()):
    """Simulation-only contract; callers must inject network-free resolver/transport.

    No socket/DNS/client implementation is imported or selected here. These tests
    specify future transport obligations; peer verification here is defense in
    depth, not proof that an arbitrary injected transport is safe.
    """
    if action_confirmed is not True:
        raise SourceError('A deliberate source retrieval action is required.')
    requested = current = validate_url(url)
    started = monotonic()
    for hop in range(limits.redirects + 1):
        host = urlsplit(current).hostname
        try:
            addresses = tuple(dict.fromkeys(public_ip(x) for x in resolver(host)))
            if not addresses:
                raise SourceError('No public destination resolved.')
            response = transport(Destination(current, host, addresses), limits)
        except SourceError:
            raise
        except Exception:
            raise SourceError('Source connection failed; use manual source input.') from None
        try:
            if public_ip(response.peer_ip) not in addresses:
                raise SourceError('Connection destination differs from validated DNS addresses.')
            headers = {k.lower(): v for k, v in response.headers.items()}
            if monotonic() - started > limits.total_seconds:
                raise SourceError('Source retrieval exceeded total time limit.')
            if response.status in (301, 302, 303, 307, 308):
                if hop == limits.redirects or 'location' not in headers:
                    raise SourceError('Source redirect limit or location invalid.')
                destination = validate_url(urljoin(current, headers['location']))
                if urlsplit(current).scheme == 'https' and urlsplit(destination).scheme != 'https':
                    raise SourceError('HTTPS downgrade is prohibited.')
                current = destination
                continue
            if response.status != 200:
                raise SourceError('Source did not return an available public page.')
            content_type = headers.get('content-type', '')
            if content_type.split(';')[0].strip().lower() != 'text/html':
                raise SourceError('Only static HTML content is supported.')
            if headers.get('content-encoding', 'identity').lower() != 'identity':
                raise SourceError('Compressed responses are unsupported in this bounded transport.')
            if 'content-length' in headers:
                try:
                    size = int(headers['content-length'])
                except ValueError:
                    raise SourceError('Invalid declared source size.') from None
                if size < 0 or size > limits.max_bytes:
                    raise SourceError('Source exceeds byte limit.')
            body = bytearray()
            last = monotonic()
            for chunk in response.chunks:
                now = monotonic()
                if now - last > limits.read_seconds or now - started > limits.total_seconds:
                    raise SourceError('Source read exceeded time limit.')
                last = now
                if not isinstance(chunk, bytes) or len(body) + len(chunk) > limits.max_bytes:
                    raise SourceError('Source exceeds byte limit or transport contract.')
                body.extend(chunk)
            from .parser import prepare_html
            return prepare_html(bytes(body), requested_url=requested, final_url=current,
                                retrieved_at=datetime.now(timezone.utc).isoformat(),
                                content_type=content_type)
        except SourceError:
            raise
        except Exception:
            raise SourceError('Source retrieval failed; use manual source input.') from None
        finally:
            response.close()
    raise SourceError('Source redirect limit exceeded.')


def retrieve_public_page(*args, **kwargs):
    """No production transport until separately approved and audited."""
    raise SourceError('External retrieval is locked pending owner permission and a validated pinned-IP TLS transport. Use manual input.')
