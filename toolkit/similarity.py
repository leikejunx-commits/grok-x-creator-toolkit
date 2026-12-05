"""Character-level similarity for Chinese and mixed short texts.

Used by the originality checker to compare a draft against the creator's
own earlier posts. This is a local heuristic, not a plagiarism detector
and not a way to hide reused content.
"""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

_SPACE_RE = re.compile(r"\s+")


def _is_kept_char(ch: str) -> bool:
    """Keep letters, numbers, and CJK characters; drop punctuation and symbols."""
    if ch.isalnum():
        return True
    code = ord(ch)
    # CJK Unified Ideographs and extension blocks commonly used in short posts.
    return (
        0x3400 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0x20000 <= code <= 0x2CEAF
    )


def normalize(text: str) -> str:
    """Fold width, drop punctuation and whitespace, keep letters and CJK."""
    folded = unicodedata.normalize("NFKC", text or "").lower()
    kept = "".join(ch for ch in folded if _is_kept_char(ch))
    return _SPACE_RE.sub("", kept).strip()


def char_ngrams(text: str, n: int = 2) -> set[str]:
    if len(text) < n:
        return {text} if text else set()
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    union = len(a | b)
    return len(a & b) / union if union else 0.0


def similarity(a: str, b: str, n: int = 2) -> float:
    """Return a 0–1 score blending bigram Jaccard and sequence matching.

    Identical (after normalize) texts score 1.0. Unrelated short posts
    typically land below 0.3. Near-paraphrases of the same joke often
    land above 0.7.
    """
    na, nb = normalize(a), normalize(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    gram_score = jaccard(char_ngrams(na, n=n), char_ngrams(nb, n=n))
    seq_score = SequenceMatcher(None, na, nb).ratio()
    return round(0.6 * gram_score + 0.4 * seq_score, 4)
