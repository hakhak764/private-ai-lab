"""The browser extension's detector must find exactly what the Python detector finds.

extension/detector/detector.js is compiled from gateway/*.py by extension-tools/py2js.py. These tests fail if the committed
file is stale, or if the two detectors disagree on any benchmark line, example, test literal or seeded fuzz text.
"""
import ast
import json
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from demo.playground.examples import SCENARIOS  # noqa: E402
from gateway.pii import detect, salaries  # noqa: E402

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node is not installed")
TAG = re.compile(r"\[([A-Z_]+):([^\]]*)\]")


def corpus() -> list[str]:
    texts = [s["text"] for s in SCENARIOS]
    for f in sorted((ROOT / "bench").iterdir()):
        if f.suffix in {".txt", ".tsv", ".json", ".py"}:
            lines = [TAG.sub(lambda m: m.group(2), ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            texts += lines
            texts += ["\n".join(lines[i:i + 25]) for i in range(0, len(lines), 25)]   # context across lines
    for f in sorted((ROOT / "tests").glob("*.py")):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip():
                texts.append(n.value)
    return sorted({t for t in texts if len(t) <= 6000})


# Characters that behave differently in the two languages if the port is careless: marks, joiners, other digits, astral letters.
TRICKY = ["\u200b", "\u200f", "\u0640", "\u0301", "\u064b", "\u0670", "\ufe0f", "\u20e3", "\xa0", "\u2028", "\x1c", "İ", "ı", "ß",
          "ſ", "K", "ﬁ", "²", "Ⅷ", "٣", "۷", "०", "０", "Ａ", "ﷺ", "😀", "𝟗", "𝐀", "𐤀", "𑁦", "一", "中文", "가", "ა", "Ꭰ", "ก", "ក", "ℵ", "〇", "ʼ", "’", "_", "O", "l", "\n", "\t",
          " ", ".", "-", "/", ",", "(", "[", "]", "+", "@", "%41", "ال", "بن", "و"]


def fuzz(texts: list[str], n: int, seed: int = 20261223) -> list[str]:
    rng, out = random.Random(seed), []
    pool = [t for t in texts if 4 < len(t) < 400]
    for _ in range(n):
        t = rng.choice(pool)
        for _ in range(rng.randint(1, 5)):
            i, op = rng.randrange(len(t) + 1), rng.random()
            if op < 0.45:
                t = t[:i] + rng.choice(TRICKY) + t[i:]
            elif op < 0.65:
                t = t[:i] + t[i + rng.randint(1, 4):]
            elif op < 0.8:
                other = rng.choice(pool)
                j = rng.randrange(len(other))
                t = t[:i] + other[j:j + rng.randint(3, 60)] + t[i:]
            elif op < 0.9:
                t = t[:i] + t[i:].swapcase()
            else:
                t = t[:i] + t[i:i + 12][::-1] + t[i + 12:]
        out.append(t)
    return out


def js(texts: list[str], what: str = "detect") -> list:
    r = subprocess.run([NODE, str(ROOT / "extension-tools" / "detect_stdin.mjs"), what], input=json.dumps(texts).encode(),
                       capture_output=True, timeout=300)
    assert r.returncode == 0, r.stderr.decode()[-2000:]
    return json.loads(r.stdout)


def compare(texts: list[str], find=detect) -> list[str]:
    diffs = []
    for t, got in zip(texts, js(texts, find.__name__), strict=True):
        want = [[e.type, e.start, e.end] for e in (find(t) if find is salaries else find(t, tables=False))]
        if want != got:
            diffs.append(f"{t[:200]!r}\n   python {want}\n   js     {got}")
    return diffs


def table_cases(texts: list[str], n: int, seed: int = 20261223) -> list:
    """Tables with odd titles, quotes, widths and line ends, mixed at random, and every text of the MCP server's own tests."""
    rng = random.Random(seed)
    titles = ["password", "**Mot de passe**", "N° CIN", "passport_number", "رقم الجواز", "userPassword", "Token", "IBAN", "كلمة السر", "case password",
              "CVV", "Clé API", "PIN", "Tel", "Email", "الاسم", "Full name", "Client", "Date de naissance", "Adresse", "Nom", "Montant [DT]", "Heure (HH:MM)",
              "id", "login", "Notes", "2025", "Room 101", "Type", "", "case id", "*Ville", "pass", "fail", "Product name", "string"]
    cells = ["contact", "client", "mobile", "email", "Sfax", "12", "2026-12-01", "08:30", "Ada Obi", "", "N/A", "450,5", "token", "phone", "https://x.tn/a",
             'a "b" c', '24"', "x;y", "Mot de passe oublié", "return x;", "password", "Karim Haddad", "tournesol", "BK 44 55 66"]
    extra = ["", " ", ";;;", "Total", "# Passwords", "Password: abc", "- Code PIN : 7788", '{"num_cin": "BK445566"}']
    out = []
    for _ in range(n):
        d, width, rows = rng.choice("\t;|,,│"), rng.randrange(1, 7), []
        for k in range(rng.randrange(1, 9)):
            pool = titles if k == 0 or rng.random() < .15 else cells
            row = [rng.choice(pool) if rng.random() > .1 else "".join(rng.choices("bcdfghklm9 ", k=7))
                   for _ in range(max(1, width + rng.choice([0, 0, 0, 0, 1, -1])))]
            line = (", " if d == "," and rng.random() < .3 else d).join(f'"{c}"' if rng.random() < .1 else c for c in row)
            rows.append(f"| {line} |" if d == "|" and rng.random() < .7 else line)
            rows += ["|---" * width + "|"] if d == "|" and k == 0 and rng.random() < .6 else []
            rows += [rng.choice(extra)] if rng.random() < .1 else []
        above = [rng.choice(["Export du 12 mars", "Bonjour,", "Client;ACME", "2026-12-23 10:00:01,100 INFO", "\ufeff"]) for _ in range(rng.randrange(3))]
        out.append(rng.choice(["\n", "\n", "\r\n", "\r"]).join(above + rows))
    out += [t for t in texts if max(t, default="") < "\U00010000"]
    return [[t, [[e.type, e.start, e.end] for e in detect(t, tables=False)]] for t in out]


def test_the_same_cells_of_tables_are_hidden():
    from gateway.rules.tables import table_spans
    cases = table_cases(corpus(), 5000)
    r = subprocess.run([NODE, str(ROOT / "extension-tools" / "tables_stdin.mjs")], input=json.dumps(cases).encode(), capture_output=True, timeout=300)
    assert r.returncode == 0, r.stderr.decode()[-2000:]
    diffs, hits = [], 0
    for (text, found), got in zip(cases, json.loads(r.stdout), strict=True):
        want = sorted([k, s, e] for k, s, e in table_spans(text, "full", [tuple(x) for x in found]))
        hits += bool(want)
        if want != sorted(got):
            diffs.append(f"{text[:300]!r}\n   python {want}\n   js     {sorted(got)}")
    assert hits > 2000
    assert not diffs, f"{len(diffs)} of {len(cases)} differ:\n" + "\n".join(diffs[:5])


def test_generated_file_is_current():
    r = subprocess.run([sys.executable, str(ROOT / "extension-tools" / "py2js.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr + r.stdout


def test_same_result_on_every_benchmark_line_example_and_test_string():
    texts = corpus()
    assert len(texts) > 2500
    diffs = compare(texts)
    assert not diffs, f"{len(diffs)} of {len(texts)} differ:\n" + "\n".join(diffs[:10])


def test_same_result_on_fuzzed_text():
    texts = fuzz(corpus(), 6000)
    diffs = compare(texts)
    assert not diffs, f"{len(diffs)} of {len(texts)} differ:\n" + "\n".join(diffs[:10])


def test_the_same_salaries_are_found():
    texts = corpus()
    texts += fuzz([t for t in texts if salaries(t)], 3000)
    assert sum(bool(salaries(t)) for t in texts) > 1500
    diffs = compare(texts, salaries)
    assert not diffs, f"{len(diffs)} of {len(texts)} differ:\n" + "\n".join(diffs[:10])
