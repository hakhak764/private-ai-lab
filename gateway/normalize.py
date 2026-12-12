"""Text normalisation before PII detection, with an index map back to the original text.

Defeats trivial evasions: zero-width / bidi / soft-hyphen characters hidden inside numbers or names,
full-width and presentation-form characters (NFKC), Arabic diacritics and tatweel.
Every output character maps to the index of the original character it came from, so spans found on
the normalised text can be applied to (and redacted from) the original text.
"""
import unicodedata

_STRIP = {chr(c) for c in range(0x064B, 0x0660)} | {"ٰ", "ـ", "­"}


def normalize(text: str) -> tuple[str, list[int]]:
    out: list[str] = []
    idx: list[int] = []
    for i, ch in enumerate(text):
        if ch in _STRIP or unicodedata.category(ch) == "Cf":  # Cf: zero-width, bidi marks, etc.
            continue
        for c in unicodedata.normalize("NFKC", ch):
            out.append(c)
            idx.append(i)
    return "".join(out), idx


def to_original(idx: list[int], s: int, e: int) -> tuple[int, int]:
    """Map a span [s, e) on the normalised text back to the original text."""
    if not idx or s >= e:
        return 0, 0
    return idx[s], idx[e - 1] + 1
