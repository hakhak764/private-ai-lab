"""PII detection & redaction — v0.4 (rules + optional local-LLM context layer).

Handles phone, ID and IBAN formats for the Gulf, Egypt, the Levant and the Maghreb, and Arabic-Indic digits (٠١٢٣٤٥٦٧٨٩ / ۰۱۲۳۴۵۶۷۸۹).
Person names and places: rule-based layer in names.py (v0.3).
"""
import re
from dataclasses import dataclass

from .names import find_names_locations
from .llm_ner import llm_entities

# Arabic-Indic and Eastern Arabic-Indic digits -> ASCII (1 char -> 1 char, so offsets stay valid)
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)

_SEP = r"[\s.\-]?"
_CC = r"(?:966|971|974|965|973|968|20|961|962|963|964|212|213|216|218)"  # Gulf, Egypt, Levant, Maghreb
_IBAN_CC = r"(?:SA|AE|QA|KW|BH|OM|EG|LB|JO|IQ|MA|DZ|TN|LY|FR|BE|DE|GB|ES|IT|NL)"
PATTERNS = [  # order = priority when spans overlap
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("IBAN", re.compile(r"\b" + _IBAN_CC + r"\d{2}(?:\s?[A-Z0-9]){11,30}\b", re.I)),
    # national IDs
    ("NATID", re.compile(r"(?<!\d)784-?\d{4}-?\d{7}-?\d(?!\d)")),        # UAE Emirates ID
    ("NATID", re.compile(r"(?<!\d)[23]\d{13}(?!\d)")),                    # Egypt national ID (14)
    ("CARD", re.compile(r"(?<!\d)(?:\d" + _SEP + r"){12,18}\d(?!\d)")),
    ("RIB", re.compile(r"(?<!\d)(?:\d" + _SEP + r"){19}\d(?!\d)")),
    # phones: international, then local mobile formats
    ("PHONE", re.compile(r"(?:\+|00)" + _CC + _SEP + r"\d(?:" + _SEP + r"\d){6,10}(?!\d)")),
    ("PHONE", re.compile(r"(?<!\d)0(?:5\d|1[0125]|[67]\d)(?:" + _SEP + r"\d){7,8}(?!\d)")),  # SA/AE 05x, EG 01x, MA 06/07
    ("NATID", re.compile(r"(?<!\d)[12]\d{9}(?!\d)")),                     # Saudi national ID / iqama (10)
    ("PHONE", re.compile(r"(?<!\d)[2-9]\d(?:" + _SEP + r"\d){6}(?!\d)")),  # Tunisia 8-digit
    ("NATID", re.compile(r"(?<!\d)[01]\d{7}(?!\d)")),                     # Tunisia CIN (8)
]


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


@dataclass
class Entity:
    type: str
    start: int
    end: int
    value: str


def detect(text: str, use_llm: bool = False) -> list[Entity]:
    norm = text.translate(_DIGITS)
    taken = [False] * len(norm)
    found: list[Entity] = []
    for etype, rx in PATTERNS:
        for m in rx.finditer(norm):
            s, e = m.span()
            if any(taken[s:e]):
                continue
            digits = re.sub(r"\D", "", m.group())
            if etype == "IBAN" and len(re.sub(r"\D", "", digits)) < 10:
                continue
            if etype == "CARD" and not (13 <= len(digits) <= 19 and _luhn_ok(digits)):
                continue
            if etype == "RIB" and len(digits) != 20:
                continue
            for i in range(s, e):
                taken[i] = True
            found.append(Entity(etype, s, e, text[s:e]))
    # names / places come last: numbers and structured IDs keep priority on overlaps
    rule_spans = find_names_locations(norm)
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
    for etype, s, e, _strong in sorted(rule_spans, key=lambda x: (x[1], -(x[2] - x[1]))):
        if any(taken[s:e]):
            continue
        for i in range(s, e):
            taken[i] = True
        found.append(Entity(etype, s, e, text[s:e]))
    return sorted(found, key=lambda x: x.start)


def redact(text: str, use_llm: bool = False) -> tuple[str, dict[str, str]]:
    """Replace each entity with a placeholder like [PHONE_1]; return text + mapping."""
    counters: dict[str, int] = {}
    mapping: dict[str, str] = {}
    out, last = [], 0
    for ent in detect(text, use_llm):
        if ent.type == "UNVERIFIED":
            continue
        counters[ent.type] = counters.get(ent.type, 0) + 1
        tag = f"[{ent.type}_{counters[ent.type]}]"
        mapping[tag] = ent.value
        out.append(text[last:ent.start])
        out.append(tag)
        last = ent.end
    out.append(text[last:])
    return "".join(out), mapping
