"""One pinned HTTPS connection. Internal primitive; guarded entry is in directory_verification.

No HTTP library sessions, environment proxies, cookie store, retries or redirects.
No function runs on import. All network boundaries can be intercepted offline.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
import ipaddress
import re
import socket
import ssl
from time import monotonic
from typing import Callable
from urllib.parse import urlsplit

from .contracts import SourceError
from .directory_dns import resolve_bounded, approved_address
from .directory_policy import DirectoryPolicy
from .parser import prepare_html
from .retrieval import public_ip


@dataclass(frozen=True)
class TransportLimits:
    dns_seconds: float = 3
    connect_seconds: float = 3
    read_seconds: float = 5
    overall_seconds: float = 20
    max_headers: int = 32768
    max_body: int = 1_000_000

    def __post_init__(self):
        if (not all(type(v) in (int, float) and 0 < v <= 30 for v in
                    (self.dns_seconds,self.connect_seconds,self.read_seconds,self.overall_seconds))
                or type(self.max_headers) is not int or not 512 <= self.max_headers <= 32768
                or type(self.max_body) is not int or not 1 <= self.max_body <= 1_000_000):
            raise SourceError('Invalid directory resource limits.')


def verified_tls_context():
    # Avoid create_default_context's SSLKEYLOGFILE side effect. No client cert/auth.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_default_certs(ssl.Purpose.SERVER_AUTH)
    return context


@dataclass(frozen=True)
class Boundaries:
    """Dependency injection is for trusted tests, never data from a webpage or config."""
    resolver: Callable = resolve_bounded
    socket_factory: Callable = socket.socket
    tls_context: Callable = verified_tls_context
    clock: Callable = monotonic


class Deadline:
    def __init__(self, seconds, clock):
        self.clock = clock
        self.end = clock() + seconds

    def remaining(self, stage):
        left = self.end - self.clock()
        if left <= 0:
            raise SourceError('Directory overall deadline exceeded.')
        return min(stage, left)


class WireReader:
    def __init__(self, stream, limits, deadline):
        self.stream, self.limits, self.deadline = stream, limits, deadline
        self.buffer = bytearray()
        self.received = 0

    def receive(self):
        self.stream.settimeout(self.deadline.remaining(self.limits.read_seconds))
        data = self.stream.recv(16384)
        self.deadline.remaining(self.limits.read_seconds)
        self.received += len(data)
        if self.received > self.limits.max_headers + self.limits.max_body + 65536:
            raise SourceError('Directory wire response exceeds bounds.')
        self.buffer.extend(data)
        return bool(data)

    def until(self, marker, maximum):
        while True:
            self.deadline.remaining(self.limits.read_seconds)
            i = self.buffer.find(marker)
            if i >= 0:
                if i + len(marker) > maximum:
                    raise SourceError('Directory header or framing limit exceeded.')
                data = bytes(self.buffer[:i])
                del self.buffer[:i+len(marker)]
                return data
            if len(self.buffer) >= maximum:
                raise SourceError('Directory header or framing limit exceeded.')
            if not self.receive():
                raise SourceError('Directory response ended unexpectedly.')

    def exact(self, size):
        if size < 0 or size > self.limits.max_body + 2:
            raise SourceError('Directory body exceeds bounds.')
        while len(self.buffer) < size:
            if not self.receive():
                raise SourceError('Directory response ended unexpectedly.')
        self.deadline.remaining(self.limits.read_seconds)
        data = bytes(self.buffer[:size])
        del self.buffer[:size]
        return data


def read_html(stream, limits, deadline):
    reader = WireReader(stream, limits, deadline)
    raw = reader.until(b'\r\n\r\n', limits.max_headers)
    lines = raw.split(b'\r\n')
    if not lines or not re.fullmatch(rb'HTTP/1\.[01] 200(?: [\x20-\x7e]*)?', lines[0]):
        # Includes all redirect, informational, authentication, blocked/error statuses.
        raise SourceError('Directory requires a direct HTTP 200 response; redirect/error rejected.')
    if len(lines) > 101:
        raise SourceError('Directory header count exceeds bounds.')
    headers = {}
    for line in lines[1:]:
        if len(line) > 8192 or b':' not in line:
            raise SourceError('Directory response headers are unsupported.')
        name, value = line.split(b':', 1)
        if not re.fullmatch(rb"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name) or re.search(rb'[\x00-\x08\x0a-\x1f\x7f-\xff]', value):
            raise SourceError('Directory response headers are unsupported.')
        key = name.decode('ascii').lower()
        if key in headers and key in ('content-length','transfer-encoding','content-type','content-encoding'):
            raise SourceError('Ambiguous directory response headers.')
        headers[key] = value.decode('ascii').strip()
    content_type = headers.get('content-type', '')
    if not re.fullmatch(r'text/html(?:\s*;\s*charset\s*=\s*(?:"(?:utf-8|us-ascii)"|utf-8|us-ascii))?\s*', content_type, re.I):
        raise SourceError('Only UTF-8/ASCII static HTML is supported.')
    if headers.get('content-encoding','identity').lower() != 'identity' or 'content-disposition' in headers:
        raise SourceError('Compressed or downloadable directory content is unsupported.')
    transfer = headers.get('transfer-encoding')
    length = headers.get('content-length')
    if transfer is not None and (transfer.lower() != 'chunked' or length is not None):
        raise SourceError('Ambiguous or unsupported directory response framing.')
    body = bytearray()
    if transfer:
        for _ in range(4096):
            line = reader.until(b'\r\n', 128)
            if not re.fullmatch(rb'[0-9A-Fa-f]{1,8}', line):
                raise SourceError('Unsupported directory chunk framing.')
            size = int(line,16)
            if len(body)+size > limits.max_body:
                raise SourceError('Directory body exceeds bounds.')
            if size == 0:
                if reader.until(b'\r\n', 2) != b'':
                    raise SourceError('Directory trailers are unsupported.')
                break
            body.extend(reader.exact(size))
            if reader.exact(2) != b'\r\n':
                raise SourceError('Invalid directory chunk termination.')
        else:
            raise SourceError('Directory chunk count exceeds bounds.')
    elif length is not None:
        if not re.fullmatch(r'[0-9]{1,10}', length) or int(length) > limits.max_body:
            raise SourceError('Directory body exceeds bounds or length is invalid.')
        body.extend(reader.exact(int(length)))
    else:
        # HTTP/1.x close-delimited response, bounded through EOF and TLS truncation checks.
        while True:
            if len(body) + len(reader.buffer) > limits.max_body:
                raise SourceError('Directory body exceeds bounds.')
            body.extend(reader.buffer)
            reader.buffer.clear()
            if not reader.receive():
                break
    if reader.buffer:
        raise SourceError('Unexpected extra directory response content.')
    return bytes(body), content_type


def _fetch_once(policy: DirectoryPolicy, raw_url: str, *, limits=TransportLimits(),
                boundaries=Boundaries()):
    """Internal I/O primitive. Not an authorization boundary or app entry point."""
    url = policy.detail_url(raw_url)  # Before resolver/connection.
    deadline = Deadline(limits.overall_seconds, boundaries.clock)
    raw = tls = None
    try:
        addresses = boundaries.resolver(policy.hostname, deadline.remaining(limits.dns_seconds))
        if not isinstance(addresses, (list,tuple)) or not 1 <= len(addresses) <= 16:
            raise SourceError('Directory DNS result exceeds bounds.')
        if any(not isinstance(a,str) or '%' in a for a in addresses):
            raise SourceError('Unsupported directory DNS address.')
        addresses = tuple(sorted({approved_address(a) for a in addresses}))
        deadline.remaining(limits.connect_seconds)
        selected = addresses[0]  # One attempt only; no fallback to other addresses.
        ip = ipaddress.ip_address(selected)
        family = socket.AF_INET6 if ip.version == 6 else socket.AF_INET
        raw = boundaries.socket_factory(family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
        raw.settimeout(deadline.remaining(limits.connect_seconds))
        # Numeric, validated IP, not create_connection(hostname) or second DNS.
        raw.connect((selected,443,0,0) if family==socket.AF_INET6 else (selected,443))
        if public_ip(raw.getpeername()[0]) != selected:
            raise SourceError('Directory connected peer differs from pinned address.')
        context = boundaries.tls_context()
        if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
            raise SourceError('Directory TLS verification cannot be disabled.')
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.set_alpn_protocols(['http/1.1'])
        raw.settimeout(deadline.remaining(limits.connect_seconds))
        tls = context.wrap_socket(raw, server_hostname=policy.hostname,
                                  do_handshake_on_connect=False, suppress_ragged_eofs=False)
        tls.settimeout(deadline.remaining(limits.connect_seconds))
        tls.do_handshake()
        if public_ip(tls.getpeername()[0]) != selected:
            raise SourceError('Directory TLS peer differs from pinned address.')
        if tls.selected_alpn_protocol() not in (None,'http/1.1'):
            raise SourceError('Directory HTTP protocol is unsupported.')
        tls.settimeout(deadline.remaining(limits.read_seconds))
        request = ('GET '+urlsplit(url).path+' HTTP/1.1\r\nHost: '+policy.hostname+
                   '\r\nUser-Agent: EducationalLOINCPrototype/0.1 (single-page verification)'
                   '\r\nAccept: text/html\r\nAccept-Encoding: identity\r\nConnection: close\r\n\r\n')
        tls.sendall(request.encode('ascii'))
        body,content_type = read_html(tls,limits,deadline)
        deadline.remaining(limits.read_seconds)
        doc = prepare_html(body, requested_url=raw_url, final_url=url,
                           retrieved_at=datetime.now(timezone.utc).isoformat(),content_type=content_type)
        deadline.remaining(limits.read_seconds)
        return doc
    except SourceError:
        raise
    except Exception:
        raise SourceError('Directory DNS/connection/TLS/read failed; no retry. Use manual input.') from None
    finally:
        for resource in (tls,raw):
            if resource is not None:
                try:
                    resource.close()
                except Exception:
                    pass  # Close remaining resources; never expose raw transport errors.
