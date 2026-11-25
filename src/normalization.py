"""Query-only lexical normalization. Never rewrites official terminology."""
import re
import unicodedata
from dataclasses import dataclass

# Lexical expansion hints only: not validated semantic synonym relationships.
LEXICAL_ALIASES: dict[str, tuple[str, ...]] = {
    'hgb': ('hemoglobin',), 'hb': ('hemoglobin',),
    'haemoglobin': ('hemoglobin',), 'glu': ('glucose',), 'na': ('sodium',),
}
MAX_QUERY_CHARACTERS = 256
MAX_QUERY_TOKENS = 12


@dataclass(frozen=True)
class NormalizedQuery:
    original: str
    normalized: str
    groups: tuple[tuple[str, ...], ...]
    expansions: tuple[str, ...]

    @property
    def fts_expression(self) -> str:
        # Tokens contain only Unicode letters/numbers; quotation also makes
        # words such as OR/NOT literal instead of FTS operators.
        return ' AND '.join('(' + ' OR '.join(f'"{token}"' for token in group) + ')'
                            for group in self.groups)


def normalize_query(query: str) -> NormalizedQuery:
    if len(query) > MAX_QUERY_CHARACTERS:
        raise ValueError(f'Use at most {MAX_QUERY_CHARACTERS} characters.')
    if '\x00' in query:
        raise ValueError('The query must not contain NUL characters.')
    normalized = unicodedata.normalize('NFKC', query).casefold()
    tokens = tuple(dict.fromkeys(re.findall(r'[^\W_]+', normalized, flags=re.UNICODE)))
    if len(tokens) > MAX_QUERY_TOKENS:
        raise ValueError(f'Use at most {MAX_QUERY_TOKENS} distinct query tokens.')
    expansions = tuple(f'{token} → {", ".join(LEXICAL_ALIASES[token])}'
                       for token in tokens if token in LEXICAL_ALIASES)
    return NormalizedQuery(query, ' '.join(tokens),
                           tuple((token, *LEXICAL_ALIASES.get(token, ())) for token in tokens),
                           expansions)


def normalize_code(query: str) -> str:
    if len(query) > MAX_QUERY_CHARACTERS:
        raise ValueError(f'Use at most {MAX_QUERY_CHARACTERS} characters.')
    # Permit pasted typographic dashes but never repair/invent digits.
    code = unicodedata.normalize('NFKC', query).strip().translate(
        str.maketrans({'–': '-', '—': '-', '−': '-', '‑': '-'}))
    if code and not re.fullmatch(r'[0-9]+-[0-9]', code):
        raise ValueError('Enter a complete LOINC code in digits-checkdigit form, for example from the official dataset.')
    return code
