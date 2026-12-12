"""Secrets and client-specific terms: treated like PII in routing (local only; redacted if ever shown to an external model).

Why: a prompt with source code, a contract or a config file can contain no personal name at all and still be
confidential (API keys, passwords, project and customer code names). This module adds:
  * find_secrets(text)  — API keys / tokens / private keys / credentials in URLs / "password: value" assignments / high-entropy strings
  * load_terms(client)  — a per-client term list from TERMS_DIR (_all.txt + <client>.txt, one term per line, '#' comments)
  * find_terms(text, terms)
Pattern-based: it finds known key formats and labelled secrets, NOT every secret. Measured in bench/secrets_terms_v1.txt.
All spans are computed on normalised text (see pii.detect).
"""
import math
import os
import re
from pathlib import Path

_PEM = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", re.S)
_TOKENS = [re.compile(p) for p in (
    r"\bsk-ant-[A-Za-z0-9_\-]{20,}",
    r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{20,}",
    r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b",
    r"\bgh[pousr]_[A-Za-z0-9]{30,}",
    r"\bgithub_pat_[A-Za-z0-9_]{30,}",
    r"\bxox[abprs]-[A-Za-z0-9\-]{10,}",
    r"\bAIza[0-9A-Za-z_\-]{35}\b",
    r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{16,}",
    r"\beyJ[A-Za-z0-9_\-]{8,}\.eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}",   # JWT
    r"(?i)\bbearer\s+[A-Za-z0-9._~+/=\-]{20,}",
)]
_URL_CRED = re.compile(r"\b[a-z][a-z0-9+.\-]*://[^\s:/@]+:([^\s@/]+)@")          # scheme://user:PASSWORD@host
_LABEL = re.compile(
    r"(?i)(?:pass(?:word|wd)?|pwd|secret|api[_\- ]?key|apikey|access[_\- ]?key|auth[_\- ]?token|token|"
    r"mot de passe|mdp|clé api|"
    r"كلمة (?:ال)?(?:مرور|سر)|الرقم السري|مفتاح)\s*(?:is|est|هي|هو|:|=|=>|->|：)\s*[\"'`]?([^\s\"'`,;]{4,})")
_PLACEHOLDER = re.compile(r"(?i)^(?:<.*>|\[.*\]|\{.*\}|\$\{.*|\*+|x+|\.+|your[_\-].*|example.*|changeme|null|none|true|false|string|password|"
    r"incorrect|wrong|required|invalid|missing|empty|expired|stored|hashed|encrypted|optional|hidden|secure|weak|strong|"
    r"case-sensitive|too|not|the|your|my|a|an|at|least|between|مطلوبة|خاطئة|incorrecte|requis|invalide|expiré)$")
_ENTROPY_CAND = re.compile(r"(?<![A-Za-z0-9+/_\-])[A-Za-z0-9+/_\-]{32,}(?![A-Za-z0-9+/_\-])")


def _entropy(s: str) -> float:
    return -sum(s.count(c) / len(s) * math.log2(s.count(c) / len(s)) for c in set(s))


def find_secrets(text: str) -> list[tuple[str, int, int]]:
    spans: list[tuple[int, int]] = []
    for m in _PEM.finditer(text):
        spans.append(m.span())
    for rx in _TOKENS:
        spans += [m.span() for m in rx.finditer(text)]
    spans += [m.span(1) for m in _URL_CRED.finditer(text)]
    for m in _LABEL.finditer(text):
        if not _PLACEHOLDER.match(m.group(1)):
            spans.append(m.span(1))
    for m in _ENTROPY_CAND.finditer(text):
        v = m.group()
        # mixed letters+digits, high entropy; plain hex hashes/UUIDs and long words are not flagged
        if (re.search(r"[A-Za-z]", v) and re.search(r"\d", v) and not re.fullmatch(r"[0-9a-fA-F\-]+", v)
                and _entropy(v) >= 4.2):
            spans.append(m.span())
    return [("SECRET", s, e) for s, e in sorted(set(spans))]


_CACHE: dict[str, tuple[float, list[str]]] = {}


def _read_terms(path: Path) -> list[str]:
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return []
    hit = _CACHE.get(str(path))
    if hit and hit[0] == mtime:
        return hit[1]
    terms = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
             if ln.strip() and not ln.lstrip().startswith("#")]
    _CACHE[str(path)] = (mtime, terms)
    return terms


def load_terms(client: str) -> list[str]:
    """Terms for this client: TERMS_DIR/_all.txt + TERMS_DIR/<client>.txt. Re-read when the file changes."""
    d = os.getenv("TERMS_DIR")
    if not d:
        return []
    safe = re.sub(r"[^A-Za-z0-9_.\-]", "_", client or "")
    return _read_terms(Path(d) / "_all.txt") + (_read_terms(Path(d) / f"{safe}.txt") if safe else [])


def find_terms(text: str, terms: list[str]) -> list[tuple[str, int, int]]:
    """Case-insensitive; Latin terms need word boundaries ('Falcon' is not found inside 'falconry')."""
    out = []
    low = text.casefold()
    for term in terms:
        t = term.casefold()
        if not t:
            continue
        pat = re.escape(t)
        if re.match(r"\w", t[0]) and t[0].isascii():
            pat = r"(?<![A-Za-z0-9_])" + pat
        if t[-1].isascii() and re.match(r"\w", t[-1]):
            pat += r"(?![A-Za-z0-9_])"
        out += [("TERM", m.start(), m.end()) for m in re.finditer(pat, low)]
    return out
