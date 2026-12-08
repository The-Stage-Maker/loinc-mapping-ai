"""Conservative static HTML preview; no clinical interpretation, rendering or I/O."""
from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from hashlib import sha256
from html.parser import HTMLParser
import re
import unicodedata

from .contracts import Block, PublishedMapping, SourceDocument, SourceError

CODE = re.compile(r'(?<!\w)\d{3,8}\s*[-‐‑–−]\s*\d(?!\w)')
MAPPING = re.compile(r'loinc|terminology|existing mapping|assigned code|mapping name|official term', re.I)
SKIP = {'script', 'style', 'template', 'noscript', 'svg', 'iframe', 'object', 'head'}
BOILER = {'nav', 'footer', 'aside'}
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
HEADINGS = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
LEAVES = {'p', 'li', 'dd', 'dt', 'div', 'section', 'article', 'span'}


@dataclass
class Node:
    tag: str
    attrs: dict[str, str | None]
    location: str
    children: list = field(default_factory=list)

    def text(self):
        # Whitespace between DOM nodes is normalized; source bytes are separately hashed.
        return ' '.join(' '.join(c.text() if isinstance(c, Node) else c for c in self.children).split())

    def visible_text(self):
        if self.tag in SKIP or 'hidden' in self.attrs or self.attrs.get('aria-hidden') == 'true' or re.search(r'display\s*:\s*none|visibility\s*:\s*hidden', self.attrs.get('style') or '', re.I):
            return ''
        return ' '.join(' '.join(c.visible_text() if isinstance(c, Node) else c for c in self.children).split())

    def nodes(self):
        yield self
        for child in self.children:
            if isinstance(child, Node):
                yield from child.nodes()


class Tree(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node('root', {}, 'root')
        self.stack = [self.root]
        self.count = 0

    def handle_starttag(self, tag, attrs):
        self.count += 1
        if self.count > 20000 or len(self.stack) > 80:
            raise SourceError('HTML structure exceeds parser limits.')
        line, col = self.getpos()
        node = Node(tag, dict(attrs), f'line:{line}:column:{col}:node:{self.count}')
        self.stack[-1].children.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def codes(text):
    text = unicodedata.normalize('NFKC', text)
    return tuple(dict.fromkeys(re.sub(r'\s*[-‐‑–−]\s*', '-', m.group()) for m in CODE.finditer(text)))


def mapping_like(text):
    return bool(codes(text) or MAPPING.search(unicodedata.normalize('NFKC', text)))


def prepare_html(body: bytes, *, requested_url=None, final_url=None,
                 retrieved_at=None, content_type='text/html; charset=utf-8') -> SourceDocument:
    if len(body) > 1_000_000 or not body:
        raise SourceError('Empty or oversized HTML; use manual input.')
    # Fail rather than decode corrupt text or guess an encoding.
    charset = re.search(r'charset\s*=\s*["\']?([\w-]+)', content_type, re.I)
    encoding = charset.group(1).lower() if charset else 'utf-8'
    if encoding not in ('utf-8', 'utf8', 'us-ascii'):
        raise SourceError('Unsupported HTML encoding; use reviewed manual text.')
    try:
        text = body.decode(encoding, errors='strict')
    except UnicodeError:
        raise SourceError('HTML cannot be decoded safely; use manual input.') from None
    tree = Tree()
    try:
        tree.feed(text)
        tree.close()
    except (RecursionError, ValueError) as exc:
        raise SourceError('Unsupported HTML structure; use manual input.') from exc
    all_nodes = list(tree.root.nodes())
    title = next((n.text() for n in all_nodes if n.tag == 'title'), '')
    blocks, mappings, limitations = [], [], [
        'Static synthetic/offline preparation only; actual website compatibility unverified.',
        'Human section/component/scope selection and independent-evidence review required.',
        'Normalized DOM whitespace; source hash identifies original bytes, not publisher authenticity.',
        'No semantic interpretation: turnaround, schedule, units and page-wide facts need independent review.',
        'Unknown answer-like labels cannot be recognized reliably; isolation requires human review.',
    ]
    heading = ''

    def emit(node, text, component=None, selectable=True, reason=''):
        if text.strip():
            blocks.append(Block(f'b{len(blocks)+1}', heading, text, node.location,
                                component, selectable, reason))

    def mapped(node, text, component=None, label=''):
        if not label:
            match = CODE.search(unicodedata.normalize('NFKC', text))
            if match:
                label = text[match.end():].lstrip(' :—-')
        for code in codes(text):
            mappings.append(PublishedMapping(code, label, component, node.location, text))

    def walk(node, hidden=False):
        nonlocal heading
        attrs = node.attrs
        hidden = hidden or 'hidden' in attrs or attrs.get('aria-hidden') == 'true' or bool(
            re.search(r'display\s*:\s*none|visibility\s*:\s*hidden', attrs.get('style') or '', re.I))
        if node.tag in SKIP or node.tag in BOILER or attrs.get('role') in ('navigation', 'banner', 'contentinfo') or re.search(r'cookie|consent-banner', attrs.get('id') or '', re.I):
            if codes(node.text()):
                mapped(node, node.text())
                emit(node, node.text(), selectable=False, reason='Non-visible/boilerplate mapping quarantine')
            return
        if hidden:
            mapped(node, node.text())
            emit(node, node.text(), selectable=False, reason='Hidden content; not independent evidence')
            return
        if node.tag in HEADINGS:
            heading = node.visible_text()
            emit(node, heading, selectable=not mapping_like(heading), reason='Mapping heading' if mapping_like(heading) else '')
            mapped(node, heading)
            return
        if node.tag == 'table':
            rows = [n for n in node.nodes() if n.tag == 'tr']
            header = [n.visible_text() for n in rows[0].children if isinstance(n, Node) and n.tag in ('th', 'td')] if rows else []
            mapping_cols = {i for i, h in enumerate(header) if MAPPING.search(h)}
            component_cols = [i for i, h in enumerate(header) if re.fullmatch(r'(?:resultable |test )?component|analyte', h, re.I)]
            label_cols = {i for i, h in enumerate(header) if re.search(r'(?:loinc|mapping|official).*(?:name|label|term)', h, re.I)}
            mapping_cols |= label_cols
            if not header or any(n.tag == 'table' for n in list(node.nodes())[1:]) or any(n.attrs.get('rowspan') or n.attrs.get('colspan') for n in node.nodes()):
                mapped(node, node.text())
                emit(node, node.text(), selectable=False, reason='Unsupported merged/nested/ambiguous table')
                limitations.append('Ambiguous table requires manual transcription and review.')
                return
            for row in rows[1:]:
                cells = [n for n in row.children if isinstance(n, Node) and n.tag in ('td', 'th')]
                if len(cells) != len(header):
                    mapped(row, row.text())
                    emit(row, row.text(), selectable=False, reason='Ambiguous table row')
                    continue
                component = cells[component_cols[0]].visible_text() if len(component_cols) == 1 else None
                labels = ' | '.join(cells[i].visible_text() for i in sorted(label_cols))
                mapped(row, row.text(), component, labels)
                for i, cell in enumerate(cells):
                    quarantined = i in mapping_cols or mapping_like(cell.visible_text()) or MAPPING.search(heading)
                    emit(cell, header[i] + ': ' + cell.visible_text(), component,
                         not bool(quarantined), 'Published mapping/answer-like text' if quarantined else '')
            return
        children = [c for c in node.children if isinstance(c, Node)]
        if node.tag in LEAVES and not any(c.tag in HEADINGS | LEAVES | {'table'} for c in children):
            raw = node.visible_text()
            for nested in node.nodes():
                if nested is not node and nested.text() != nested.visible_text() and codes(nested.text()):
                    mapped(nested, nested.text())
            quarantine = mapping_like(raw) or bool(MAPPING.search(heading))
            mapped(node, raw)
            emit(node, raw, selectable=not quarantine,
                 reason='Mapping-bearing or mapping-section text' if quarantine else '')
            return
        # Bare unknown text is retained for manual fallback rather than silently trusted.
        for c in node.children:
            if isinstance(c, Node):
                walk(c)
            elif c.strip():
                emit(node, ' '.join(c.split()), selectable=False, reason='Unrecognized document structure')
                mapped(node, c)

    walk(tree.root)
    labels = [m.label for m in mappings if len(m.label.strip()) >= 4]
    blocks = [replace(b, selectable=False, reason='Repeated published mapping label')
              if b.selectable and any(label.casefold() in b.text.casefold() for label in labels) else b for b in blocks]
    if not any(b.selectable for b in blocks):
        limitations.append('No recognized independent selectable sections; manual input required.')
    if len({b.component for b in blocks if b.component}) > 1:
        limitations.append('Multiple components: choose exactly one; page-wide applicability is not assumed.')
    return SourceDocument(requested_url, final_url, retrieved_at or datetime.now(timezone.utc).isoformat(),
                          'static_html', title, tuple(blocks), tuple(mappings), sha256(body).hexdigest(), tuple(dict.fromkeys(limitations)))


def prepare_manual(text: str, *, title='Human-provided supporting source', source_type='manual') -> SourceDocument:
    if not text.strip() or len(text.encode('utf-8')) > 100_000:
        raise SourceError('Manual source is empty or oversized.')
    # Each line remains a distinct selectable literal passage. No URL fetching.
    blocks = tuple(Block(f'b{i+1}', '', line, f'line:{i+1}', selectable=not mapping_like(line),
                         reason='Mapping-bearing line' if mapping_like(line) else '')
                   for i, line in enumerate(text.splitlines()) if line.strip())
    mappings = tuple(PublishedMapping(code, '', None, b.location, b.text)
                     for b in blocks for code in codes(b.text))
    return SourceDocument(None, None, datetime.now(timezone.utc).isoformat(), source_type, title,
                          blocks, mappings, sha256(text.encode()).hexdigest(),
                          ('Human source identity, independent-label isolation and scope review required.',))
