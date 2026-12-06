"""Conservative lexical overlap checks; cannot prove conceptual independence."""
import hashlib
import re
from difflib import SequenceMatcher
from pathlib import Path

def normalized(text: str) -> str:
    return ' '.join(re.findall(r'\w+',text.casefold()))

def inventory(paths: list[Path], root: Path) -> list[dict]:
    return [{'path':str(p.relative_to(root)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
            for p in sorted(paths) if p.is_file()]

def overlaps(raw: str, historic: list[str], threshold: float=.85) -> dict:
    a=normalized(raw)
    normalized_history=[normalized(b) for b in historic]
    exact=any(a==b for b in normalized_history)
    best=1.0 if exact else 0.0
    for b in normalized_history:
        # Length and quick-ratio bounds cannot exceed the true maximum already
        # observed: skip only provably noncompetitive comparisons.
        if not a and not b:
            best=1.0;break
        bound=2*min(len(a),len(b))/(len(a)+len(b)) if a or b else 1
        if bound<=best:continue
        matcher=SequenceMatcher(None,a,b)
        if matcher.quick_ratio()<=best:continue
        best=max(best,matcher.ratio())
    return {'exact_normalized':exact,'max_similarity':best,
            'near_duplicate':best>=threshold,
            'limitation':'Lexical screen only; author family/meaning inspection also required'}
