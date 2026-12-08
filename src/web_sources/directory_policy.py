"""One local directory configuration; no site discovery or network side effects."""
from dataclasses import asdict, dataclass, field
from hashlib import sha256
import json
import ipaddress
from pathlib import Path
import re
from urllib.parse import urlsplit

from .contracts import SourceError
from .retrieval import validate_url

VERSION = 'single-directory-https-v1'
LOCAL_POLICY = Path(__file__).resolve().parents[2] / 'runtime/web_sources/directory.json'


@dataclass(frozen=True)
class DirectoryPolicy:
    hostname: str = field(repr=False)
    path_prefix: str = field(repr=False)
    homepage: str = field(repr=False)
    identifier_min_digits: int = 7
    identifier_max_digits: int = 7
    enabled: bool = False

    def __post_init__(self):
        if (not isinstance(self.hostname, str) or len(self.hostname) > 253
                or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+', self.hostname)
                or any(len(label) > 63 for label in self.hostname.split('.'))):
            raise SourceError('Configure one valid ASCII directory hostname.')
        try:
            ipaddress.ip_address(self.hostname)
        except ValueError:
            pass
        else:
            raise SourceError('Configure a DNS hostname, not an address literal.')
        # Apply inherited local/internal/numeric-host defenses, without DNS.
        validate_url('https://' + self.hostname)
        if not isinstance(self.path_prefix, str) or not re.fullmatch(r'/(?:[A-Za-z][A-Za-z0-9_-]*/)+', self.path_prefix):
            raise SourceError('Configure one literal test-detail path prefix.')
        if self.homepage != 'https://' + self.hostname + '/':
            raise SourceError('Directory homepage must be separate from test-detail scope.')
        if (type(self.enabled) is not bool or type(self.identifier_min_digits) is not int
                or type(self.identifier_max_digits) is not int
                or not 1 <= self.identifier_min_digits <= self.identifier_max_digits <= 16):
            raise SourceError('Invalid directory policy values.')

    @property
    def binding(self):
        return sha256(json.dumps([VERSION, asdict(self)], sort_keys=True).encode()).hexdigest()

    def detail_url(self, raw: str) -> str:
        if (not isinstance(raw, str) or len(raw) > 2048 or not raw.isascii()
                or any(c in raw for c in ('%', '?', '#', '\\'))):
            raise SourceError('Only the configured HTTPS test-detail URL is permitted.')
        normalized = validate_url(raw)
        u = urlsplit(raw)
        if (u.scheme != 'https' or u.hostname != self.hostname or u.netloc not in (self.hostname, self.hostname+':443')
                or u.username is not None or u.password is not None or u.query or u.fragment
                or not re.fullmatch(re.escape(self.path_prefix) + r'[0-9]{' + str(self.identifier_min_digits)
                                    + ',' + str(self.identifier_max_digits) + '}', u.path)):
            raise SourceError('URL is outside the configured directory test-detail scope.')
        # No trailing slash, dot-segment, query or encoded-path ambiguity.
        return normalized


def load_policy(path: Path = LOCAL_POLICY) -> DirectoryPolicy:
    try:
        if path.stat().st_size > 8192:
            raise SourceError('Directory configuration is oversized.')
        data = json.loads(path.read_text(encoding='utf-8'))
        return DirectoryPolicy(**data)
    except (OSError, ValueError, TypeError):
        raise SourceError('Directory local configuration is missing or invalid; use manual input.') from None
