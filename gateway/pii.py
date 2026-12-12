"""PII detection & redaction — v0.5 (normalisation + rules + optional local-LLM context layer).

Handles phone, ID and IBAN formats for the Gulf, Egypt, the Levant and the Maghreb, and Arabic-Indic digits (٠١٢٣٤٥٦٧٨٩ / ۰۱۲۳۴۵۶۷۸۹).
Person names and places: rule-based layer in names.py (v0.3).
"""
import re
from dataclasses import dataclass

from .names import find_names_locations
from .normalize import normalize, to_original
from .llm_ner import llm_entities
from .secrets import find_secrets, find_terms

# Arabic-Indic and Eastern Arabic-Indic digits -> ASCII (1 char -> 1 char, so offsets stay valid)
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "0123456789" * 2)

_SEP = r"[\s.\-]?"
_CC = r"(?:966|971|974|965|973|968|20|961|962|963|964|212|213|216|218|33|32|34|39|31|49|44|55|351|1)"  # Gulf, Egypt, Levant, Maghreb, + FR/EU/UK/US
_IBAN_CC = r"(?:SA|AE|QA|KW|BH|OM|EG|LB|JO|IQ|MA|DZ|TN|LY|FR|BE|DE|GB|ES|IT|NL)"
_NUMWORDS = (r"zero|one|two|three|four|five|six|seven|eight|nine|oh|"
             r"z[ée]ro|un|deux|trois|quatre|cinq|sept|huit|neuf|"
             r"صفر|واحد|اثنين|اثنان|إثنين|ثنين|ثلاثة|ثلاثه|تلاتة|تلاتة|ثلاث|اربعة|أربعة|أربع|اربع|خمسة|خمس|ستة|ست|سبعة|سبع|"
             r"ثمانية|ثمانيه|تمانية|ثماني|تسعة|تسع|"
             r"zéro|sifr|wahed|ithnin|tnin|thletha|tlata|arb3a|arba3a|khamsa|sitta|sab3a|tmanya|tes3a|tis3a")
PATTERNS = [  # order = priority when spans overlap
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("EMAIL", re.compile(r"[\w.+-]+\s*[\[(]\s*(?:at|arobase)\s*[\])]\s*[\w-]+(?:\s*[\[(]\s*(?:dot|point)\s*[\])]\s*[\w-]+)+", re.I)),
    ("TAXID", re.compile(r"(?<![\w/])\d{6,7}\s*/?\s*[A-Za-z]\s*/\s*[A-Za-z]\s*/\s*\d{3}(?!\d)")),   # Tunisia matricule fiscal
    ("IBAN", re.compile(r"\b" + _IBAN_CC + r"\d{2}(?:\s?[A-Z0-9]){11,30}\b", re.I)),
    # Brazil: CPF / CNPJ (check digits validated below), formatted first
    ("CPF", re.compile(r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)")),
    ("CNPJ", re.compile(r"(?<!\d)\d{2}\.\d{3}\.\d{3}/\d{4}-\d{2}(?!\d)")),
    # national IDs
    ("NATID", re.compile(r"(?<!\d)784-?\d{4}-?\d{7}-?\d(?!\d)")),        # UAE Emirates ID
    ("NATID", re.compile(r"(?<!\d)[23]\d{13}(?!\d)")),                    # Egypt national ID (14)
    ("CARD", re.compile(r"(?<!\d)(?:\d" + _SEP + r"){12,18}\d(?!\d)")),
    ("RIB", re.compile(r"(?<!\d)(?:\d" + _SEP + r"){19}\d(?!\d)")),
    # phones: international, then local mobile formats
    ("PHONE", re.compile(r"(?:\+|00)" + _CC + _SEP + r"\d(?:" + _SEP + r"\d){6,10}(?!\d)")),
    ("PHONE", re.compile(r"(?<!\d)0(?:5\d|1[0125]|[67]" + _SEP + r"\d)(?:" + _SEP + r"\d){7,8}(?!\d)")),  # SA/AE 05x, EG 01x, MA 06/07
    ("NATID", re.compile(r"(?<!\d)[12]\d{9}(?!\d)")),                     # Saudi national ID / iqama (10)
    ("PHONE", re.compile(r"(?<!\d)(?!(?:19|20)\d\d[-/.]\d\d[-/.]\d\d)[2-9](?:" + _SEP + r"\d){7}(?!\d)")),  # Tunisia 8-digit (also spaced out)
    ("NATID", re.compile(r"(?<!\d)[01]\d{7}(?!\d)")),                     # Tunisia CIN (8)
    ("PHONE", re.compile(r"(?<!\d)\(\d{2}\)\s?9?\d{4}-?\d{4}(?!\d)")),             # Brazil local: (11) 91234-5678
    ("CPF", re.compile(r"(?<!\d)\d{11}(?!\d)")),                                  # raw CPF, accepted only if check digits match
    # fail-closed catch-alls: long digit runs written one digit at a time, or spelled out in words
    ("NUMSEQ", re.compile(r"(?<!\d)(?:\d[\s.\-]){7,}\d(?!\d)")),
    ("SPOKEN_NUMBER", re.compile(r"(?<![\w])(?:(?:" + _NUMWORDS + r")[\s,.\-]+){5,}(?:" + _NUMWORDS + r")(?![\w])", re.I)),
]


def _cpf_ok(d: str) -> bool:
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        total = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if int(d[n]) != (total * 10 % 11) % 10:
            return False
    return True


def _cnpj_ok(d: str) -> bool:
    if len(d) != 14 or d == d[0] * 14:
        return False
    for n, w in ((12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]), (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])):
        r = sum(int(d[i]) * w[i] for i in range(n)) % 11
        if int(d[n]) != (0 if r < 2 else 11 - r):
            return False
    return True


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


def detect(text: str, use_llm: bool = False, use_presidio: bool = False, terms: list[str] | None = None) -> list[Entity]:
    norm, idx = normalize(text)
    norm = norm.translate(_DIGITS)
    taken = [False] * len(norm)

    def ent(etype: str, s: int, e: int) -> Entity:
        os_, oe = to_original(idx, s, e)
        return Entity(etype, os_, oe, text[os_:oe])

    found: list[Entity] = []
    # secrets and the client's own terms first: they win overlaps with the number patterns
    for etype, ss, se in find_secrets(norm) + find_terms(norm, terms or []):
        if any(taken[ss:se]):
            continue
        for i in range(ss, se):
            taken[i] = True
        found.append(ent(etype, ss, se))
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
            if etype == "CPF" and not _cpf_ok(digits):
                continue
            if etype == "CNPJ" and not _cnpj_ok(digits):
                continue
            if etype == "RIB" and len(digits) != 20:
                continue
            for i in range(s, e):
                taken[i] = True
            found.append(ent(etype, s, e))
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
    if use_presidio:
        try:
            from .presidio_layer import presidio_spans
            rule_spans += [(t, s, e, True) for t, s, e in presidio_spans(norm)]
        except Exception:
            found.append(Entity("UNVERIFIED", 0, 0, ""))   # fail closed: enabled but not running
    for etype, s, e, _strong in sorted(rule_spans, key=lambda x: (x[1], -(x[2] - x[1]))):
        if any(taken[s:e]):
            continue
        for i in range(s, e):
            taken[i] = True
        found.append(ent(etype, s, e))
    return sorted(found, key=lambda x: x.start)


def redact(text: str, use_llm: bool = False, entities: list[Entity] | None = None) -> tuple[str, dict[str, str]]:
    """Replace each entity with a placeholder like [PHONE_1]; return text + mapping.

    Pass `entities` (from a previous detect()) to avoid running detection — and the LLM layer — twice."""
    counters: dict[str, int] = {}
    mapping: dict[str, str] = {}
    out, last = [], 0
    for ent in (entities if entities is not None else detect(text, use_llm)):
        if ent.type == "UNVERIFIED" or ent.start < last:
            continue
        counters[ent.type] = counters.get(ent.type, 0) + 1
        tag = f"[{ent.type}_{counters[ent.type]}]"
        mapping[tag] = ent.value
        out.append(text[last:ent.start])
        out.append(tag)
        last = ent.end
    out.append(text[last:])
    return "".join(out), mapping
