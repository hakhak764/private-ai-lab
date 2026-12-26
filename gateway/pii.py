"""PII detection & redaction — v0.5 (normalisation + rules + optional local-LLM context layer).

Handles phone, ID and IBAN formats for the Gulf, Egypt, the Levant and the Maghreb (formats live in the MIT rule packs under gateway/rules/; international IDs in rules/intl_ids.py: IBAN of every registry country, US SSN, UK NINO, ES DNI/NIE, IT codice fiscale, Aadhaar, labelled national numbers and passports), and digits of every Unicode script (Arabic-Indic, Devanagari, Thai, ... folded to ASCII).
Person names and places: rule-based layer in names.py (v0.3).
"""
import os
import re
import unicodedata
from bisect import bisect_right
from dataclasses import dataclass
from itertools import accumulate

from .names import find_names_locations
from .normalize import normalize, to_original
from .rules.country_patterns import PATTERNS, _cnpj_ok, _cpf_ok, _fold_lookalikes, _luhn_ok  # noqa: F401  (MIT rule pack)
from .rules.intl_ids import find_intl_ids  # MIT rule pack
from .rules.labelled_numbers import LABELLED_TYPES, amount_or_date  # MIT rule pack
from .rules.salaries import find_salaries  # MIT rule pack
from .rules.tables import message_spans  # MIT rule pack
from .llm_ner import llm_entities
from .secrets import find_secrets, find_terms

def _fold_digits(s: str) -> str:
    """Every Unicode decimal digit (Arabic-Indic, Devanagari, Bengali, Thai, Khmer, ...) -> ASCII. 1 char -> 1 char, so offsets stay valid."""
    return "".join(str(unicodedata.decimal(c)) if c > "\x7f" and c.isdecimal() else c for c in s)

@dataclass
class Entity:
    type: str
    start: int
    end: int
    value: str


_B64 = re.compile(r"(?<![A-Za-z0-9+/_\-])[A-Za-z0-9+/_\-]{16,}={0,2}(?![A-Za-z0-9+/_\-])")
_HEX = re.compile(r"(?<![0-9A-Fa-f])(?:[0-9A-Fa-f]{2}){8,}(?![0-9A-Fa-f])")
_PCT = re.compile(r"(?:%[0-9A-Fa-f]{2}[\w.\-@+]*){4,}")
_WHOLE_VALUES = {"SECRET", "TERM", "ENCODED"}   # may run over several cells or lines
_OWN_SHAPE = {"EMAIL", "PLATE"}   # no label can be right about a part of these
_OPEN = re.compile(r"(?<![^\W_])(?=[^\ue000\n]*\d)[^\W_](?:[^\ue000\n]*[^\W_])?")   # what an older rule hides and the new spans leave open
_WHOLE = re.compile(r"(?:\+|00)\d(?:[^\d\n]?\d){9,13}|0\d(?:[^\d\n]?\d){8}|\d{3}-\d\d-\d{4}")
_GLUE = re.compile(r"\)?\s{0,3}|[.\-/]")   # between two parts of one number


def _decoded_candidates(norm: str):
    """Yield (start, end, decoded_text) for base64 / hex / %-encoded runs that decode to readable text (depth 1, capped)."""
    import base64
    import binascii
    from urllib.parse import unquote
    n = 0
    for rx, kind in ((_B64, "b64"), (_HEX, "hex"), (_PCT, "pct")):
        for m in rx.finditer(norm):
            n += 1
            if n > 20 or m.end() - m.start() > 4000:
                return
            raw = m.group()
            try:
                if kind == "b64":
                    pad = raw.rstrip("=")
                    data = base64.b64decode(pad + "=" * (-len(pad) % 4), altchars=b"-_" if re.search(r"[-_]", pad) else None)
                elif kind == "hex":
                    data = binascii.unhexlify(raw)
                else:
                    data = unquote(raw).encode("utf-8", "strict")
                dec = data.decode("utf-8")
            except Exception:
                continue
            if len(dec) >= 6 and sum(c.isprintable() or c in "\n\t" for c in dec) / len(dec) >= 0.95:
                yield m.start(), m.end(), dec


def _number_spans(numtext: str, taken: list[bool], older: bool = False) -> list[tuple[str, int, int]]:
    """International IDs (checksum-validated, or label-gated where the format has no checksum), then the generic number patterns. `older`
    leaves out the office numbers that only a label gives away. Marks what it finds in `taken`."""
    spans = []
    for etype, rx in PATTERNS:
        for m in rx.finditer(numtext) if etype in _OWN_SHAPE and not older else ():
            s, e = m.span()
            if not any(taken[s:e]):
                for i in range(s, e):
                    taken[i] = True
                spans.append((etype, s, e))
    for etype, s, e in find_intl_ids(numtext, older):
        if any(taken[s:e]):
            continue
        for i in range(s, e):
            taken[i] = True
        spans.append((etype, s, e))
    done = 0
    for etype, rx in PATTERNS:
        if done < len(spans):   # what is found is blanked, or a pattern that begins inside it runs over the next number: "SIREN 552 100 349 - 98 123 456"
            numtext = "".join("\ue000" if taken[i] else c for i, c in enumerate(numtext))
            done = len(spans)
        for m in rx.finditer(numtext):
            s, e = m.span("v") if "v" in rx.groupindex else m.span()
            if any(taken[s:e]):
                continue
            digits = re.sub(r"\D", "", numtext[s:e])
            if etype == "IBAN" and len(re.sub(r"\D", "", digits)) < 10:
                continue
            if etype == "CARD" and not (13 <= len(digits) <= 19 and _luhn_ok(digits)):
                continue
            if etype == "CPF" and not _cpf_ok(digits):
                continue
            if etype == "CNPJ" and not _cnpj_ok(digits):
                continue
            if etype == "RIB" and len(digits) != 20:
                continue
            for i in range(s, e):
                taken[i] = True
            spans.append((etype, s, e))
    return spans


def _whole(value: str) -> bool:
    """A phone or a social security number from end to end: the ",21" after it is the next cell of a table, not the decimals of an amount."""
    digits = re.sub(r"\D", "", value)
    return _WHOLE.fullmatch(value) is not None or (len(digits) == 15 and digits[0] in "12" and (int(digits[:13]) + int(digits[13:])) % 97 == 0)


def _keep_older(numtext: str, spans: list[tuple[str, int, int]], older: list[tuple[str, int, int]], taken: list[bool]) -> list[tuple[str, int, int]]:
    """A label never uncovers what the older rules hide: "Salarié n° 0661 234567" is a phone, not employee 0661. An amount, a date, or a number
    set apart from the labelled one stays."""
    owner, gone = [-1] * len(numtext), [False] * len(spans)
    for n, x in enumerate(spans):
        for i in range(x[1], x[2]):
            owner[i] = n
    for etype, s, e in older:
        for m in _OPEN.finditer("".join("\ue000" if taken[i] else numtext[i] for i in range(s, e))):
            a, b = s + m.start(), s + m.end()
            left, right = a - 1, b
            while left >= s and not taken[left]:
                left -= 1
            while right < e and not taken[right]:
                right += 1
            touches = (left >= s and _GLUE.fullmatch(numtext[left + 1:a])) or (right < e and _GLUE.fullmatch(numtext[b:right]))
            if not touches or (amount_or_date(numtext, a) and not _whole(numtext[s:e])):
                continue
            inside = [owner[i] for i in range(s, e) if owner[i] >= 0]
            if all(s <= spans[n][1] and spans[n][2] <= e for n in inside):
                a, b = s, e
                for n in inside:
                    gone[n] = True
            for i in range(a, b):
                taken[i] = True
                owner[i] = len(spans)
            spans.append((etype, a, b))
            gone.append(False)
    return [x for n, x in enumerate(spans) if not gone[n]]


def hide_salaries() -> bool:
    return os.environ.get("HIDE_SALARIES", "").strip().lower() not in {"", "0", "false", "no", "off", "non"}   # "oui" is a yes too


def salaries(text: str) -> list[Entity]:
    """The amounts of a payslip, a contract or a list of salaries. detect() leaves them alone unless HIDE_SALARIES=1: an AI can't add up what
    it doesn't see."""
    norm, idx = normalize(text)
    out = []
    for s, e in find_salaries(_fold_digits(norm)):
        start, end = to_original(idx, s, e)
        out.append(Entity("AMOUNT", start, end, text[start:end]))
    return out


def add_cells(text: str, found: list[Entity], cells: list[tuple[str, int, int]]) -> list[Entity]:
    """Join what the rules found with the cells of sensitive columns. A cell is one value, whatever was recognised inside it. What was recognised
    around it stays hidden too: "98 452 117<tab>3" is a phone and the next cell, and the tab between them stays."""
    spans: list[tuple[str, int, int]] = []
    for etype, s, e in sorted(cells, key=lambda x: (x[1], -x[2])):
        if spans and s < spans[-1][2]:
            spans[-1] = (spans[-1][0], spans[-1][1], max(spans[-1][2], e))
        elif s < e:
            spans.append((etype, s, e))
    whole = sorted((x.start, x.end) for x in found if x.type in _WHOLE_VALUES)
    begins, reach = [s for s, _ in whole], list(accumulate((e for _, e in whole), max))
    out = [Entity(etype, s, e, text[s:e]) for etype, s, e in spans if not ((i := bisect_right(begins, s)) and reach[i - 1] >= e)]
    own, n = list(out), 0
    for x in sorted(found, key=lambda x: x.start):
        while n < len(own) and own[n].end <= x.start:
            n += 1
        s, k = x.start, n
        while k < len(own) and own[k].start < x.end:
            out += _rest(text, x.type, s, own[k].start)
            s, k = max(s, own[k].end), k + 1
        out += [x] if s == x.start else _rest(text, x.type, s, x.end)
    return sorted(out, key=lambda x: x.start)


def _rest(text: str, etype: str, s: int, e: int) -> list[Entity]:
    while s < e and not text[s].isalnum():
        s += 1
    while e > s and not text[e - 1].isalnum():
        e -= 1
    return [Entity(etype, s, e, text[s:e])] if s < e else []


def detect(text: str, use_llm: bool = False, use_presidio: bool = False, terms: list[str] | None = None, tables: bool = True,
           _depth: int = 0, amounts: bool = True) -> list[Entity]:
    """tables: also read the cells under a title such as "password" (rules/tables.py). Off for a caller that reads its tables itself."""
    norm, idx = normalize(text)
    norm = _fold_digits(norm)
    taken = [False] * len(norm)

    def ent(etype: str, s: int, e: int) -> Entity:
        os_, oe = to_original(idx, s, e)
        while oe < len(text) and "\u0300" <= text[oe] <= "\u036f":   # the accent of the last letter, see normalize.py
            oe += 1
        return Entity(etype, os_, oe, text[os_:oe])

    found: list[Entity] = []
    # secrets and the client's own terms first: they win overlaps with the number patterns
    for etype, ss, se in find_secrets(norm) + find_terms(norm, terms or []):
        if any(taken[ss:se]):
            continue
        for i in range(ss, se):
            taken[i] = True
        found.append(ent(etype, ss, se))
    numtext = _fold_lookalikes(norm)
    before = list(taken)
    numbers = _number_spans(numtext, taken)
    if any(x[0] in LABELLED_TYPES for x in numbers):
        numbers = _keep_older(numtext, numbers, _number_spans(numtext, before, older=True), taken)
    for etype, s, e in numbers:
        found.append(ent(etype, s, e))
    # encoded blobs (base64 / hex / %-escapes): decode once and rescan; a hit hides the whole blob
    if _depth == 0:
        for s_, e_, dec in _decoded_candidates(norm):
            if any(taken[s_:e_]):
                continue
            if any(x.type != "UNVERIFIED" for x in detect(dec, terms=terms, tables=tables, _depth=1, amounts=False)):
                for i in range(s_, e_):
                    taken[i] = True
                found.append(ent("ENCODED", s_, e_))
    # names / places come last: numbers and structured IDs keep priority on overlaps
    rule_spans = find_names_locations(norm)
    if os.environ.get("TAGGER_MODEL"):
        try:
            from .tagger import get_tagger
            from .names import TAGGER_IGNORE
            rule_spans = rule_spans + [(t, a, b, True) for t, a, b in get_tagger().spans(norm)
                                       if not all(w.lower() in TAGGER_IGNORE for w in norm[a:b].split())]
        except Exception:
            found.append(Entity("UNVERIFIED", 0, 0, ""))   # fail closed: tagger configured but unusable
    if use_llm:
        try:
            llm = llm_entities(norm)
        except Exception:
            # fail closed: if the context layer is down, treat the text as sensitive
            found.append(Entity("UNVERIFIED", 0, 0, ""))
            llm = None
        if llm is not None:
            def confirmed(s, e):
                return any(ls < e and s < le for _, ls, le in llm)
            # strong rule evidence is kept; weak (lexicon-only) evidence needs the model's confirmation
            rule_spans = [x for x in rule_spans if x[3] or confirmed(x[1], x[2])]
            rule_spans += [(t, s, e, True) for t, s, e in llm]
    if use_presidio:
        try:
            from .presidio_layer import presidio_spans
            rule_spans += [(t, s, e, True) for t, s, e in presidio_spans(norm)]
        except Exception:
            found.append(Entity("UNVERIFIED", 0, 0, ""))   # fail closed: enabled but not running
    for etype, s, e, _strong in sorted(rule_spans, key=lambda x: (x[1], -(x[2] - x[1]))):
        if etype == "PER" and taken[s]:   # an account number took "MZOUGHI" of "MZOUGHI NADIA"
            while s < e and (taken[s] or norm[s] in " \u00a0\t\n"):
                s += 1
        if s >= e or any(taken[s:e]):
            continue
        for i in range(s, e):
            taken[i] = True
        found.append(ent(etype, s, e))
    if tables:
        try:
            found = add_cells(text, found, message_spans(text, "full", [(x.type, x.start, x.end) for x in found]))
        except ValueError:
            found.append(Entity("UNVERIFIED", 0, 0, ""))   # fail closed: a table too large to check
    if amounts and hide_salaries():   # last: only what nothing else took, the cells of a table included, so that the switch uncovers nothing
        covered = [False] * len(text)
        for x in found:
            for i in range(x.start, x.end):
                covered[i] = True
        for s, e in find_salaries(norm):
            whole = ent("AMOUNT", s, e)
            for m in re.finditer(r"\d[^\ue000]*", "".join("\ue000" if covered[i] else text[i] for i in range(whole.start, whole.end))):
                a, b = whole.start + m.start(), whole.start + m.end()
                found.append(Entity("AMOUNT", a, b, text[a:b]))
    return sorted(found, key=lambda x: x.start)


def redact(text: str, use_llm: bool = False, entities: list[Entity] | None = None) -> tuple[str, dict[str, str]]:
    """Replace each entity with a placeholder like [PHONE_1]; return text + mapping.

    Pass `entities` (from a previous detect()) to avoid running detection — and the LLM layer — twice."""
    counters: dict[str, int] = {}
    mapping: dict[str, str] = {}
    out, last = [], 0
    for ent in (entities if entities is not None else detect(text, use_llm)):
        start = max(ent.start, last)   # "1450½@mail.tn": the amount and the address share a character
        if ent.type == "UNVERIFIED" or start >= ent.end:
            continue
        counters[ent.type] = counters.get(ent.type, 0) + 1
        tag = f"[{ent.type}_{counters[ent.type]}]"
        mapping[tag] = text[start:ent.end]
        out.append(text[last:start])
        out.append(tag)
        last = ent.end
    out.append(text[last:])
    return "".join(out), mapping
