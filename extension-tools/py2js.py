"""Compile DataMuzzle's Python detector to plain JavaScript for the browser extension.

    python extension-tools/py2js.py            # rewrite extension/detector/detector.js
    python extension-tools/py2js.py --check    # fail if the committed file is stale (CI)

Why a compiler and not a second detector: there is one source of truth, gateway/*.py. This script starts at
ENTRIES, follows every function and constant it uses, and writes the same logic as JavaScript:

  * functions   are translated statement by statement from the Python syntax tree (a small subset; anything it does
                not know stops the build with the file and line, it never guesses);
  * constants   (word lists, tables, country lengths) are exported from the imported Python modules, already evaluated;
  * regexes     are parsed with Python's own regex parser and written back as JavaScript regexes. Every place where the
                two languages disagree (what \\w, \\d, \\s, \\b, $ and ignore-case mean outside ASCII) is spelled out from
                Python's behaviour, so Arabic text matches the same way in both.

Optional layers that need a server (learned tagger, local model, Presidio, term files) are switched off in ASSUME and are
not compiled at all: the generated file has no network, file or model code in it.

normalize.py is the one exception: Python indexes text by code point and JavaScript by UTF-16 unit, so it is ported by hand
in extension/detector/runtime.js. HAND_PORTED holds the hash of the Python file it was ported from; if normalize.py changes,
the build stops until the port is updated. tests/test_extension_parity.py compares both detectors on every bench file, every
example and seeded fuzz text.
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import inspect
import json
import re
import sys
import types
import unicodedata
from pathlib import Path

try:
    from re import _constants as sre, _parser as sre_parse
except ImportError:   # Python 3.10
    import sre_constants as sre
    import sre_parse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "extension" / "detector" / "detector.js"

# What the extension calls: the detector, the amounts of a payslip, and the coding-agent plugin's test for "this secret is only source code".
ENTRIES = {"detect": ("gateway.pii", "detect"), "salaries": ("gateway.pii", "salaries"), "codeLikeSecret": ("integrations.agent_core", "_code_like_secret")}
# Values known at build time: branches that depend on them are dropped.
ASSUME = {"use_llm": False, "use_presidio": False, "os.environ.get('TAGGER_MODEL')": False, "hide_salaries()": False,
          "tables": False}   # the extension reads tables with its own port, see TABLES
# Python functions replaced by a hand-written one in runtime.js.
HAND_PORTED = {
    "gateway.normalize": ("gateway/normalize.py", "fb922e3baff2", {"normalize": "py.normalize", "to_original": "py.toOriginal"}),
}
RUNTIME_FUNCS = {
    ("gateway.secrets", "find_terms"): "py.findTerms",     # builds a regex from the user's words; ported, tested for parity
    ("gateway.pii", "_fold_digits"): "py.foldDigits",
}
# Functions of no arguments whose result is a constant: called once here, result exported.
FOLD_CALLS = {("gateway.names", "_place_rx")}


class Unsupported(Exception):
    pass


# ================================================================ regexes

_BMP = "".join(chr(c) for c in range(0x10000) if not 0xD800 <= c < 0xE000)
_WORD = r"\p{L}\p{N}_"
_SPACE = r"\t-\r\x1c-\x20\x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000"
_DIGIT = r"\p{Nd}"


def _js_char(cp: int, in_class: bool) -> str:
    c = chr(cp)
    if c in (r"\^$.*+?()[]{}|/" if not in_class else r"\^]-["):
        return "\\" + c
    if 0x20 < cp < 0x7F or (cp > 0xA0 and c.isalnum() and not unicodedata.combining(c)):
        return c
    if c == " ":
        return " "
    return f"\\u{cp:04x}" if cp < 0x10000 else f"\\u{{{cp:x}}}"


def _kind(cp: int) -> str:
    """Runs stop between digits, letters and signs, so that a person reads [/0-9] and not the equal [/-9]."""
    c = chr(cp)
    return "0" if "0" <= c <= "9" else "A" if "A" <= c <= "Z" else "a" if "a" <= c <= "z" else "." if cp < 128 else ""


def _ranges(cps: list[int]) -> str:
    out, i = [], 0
    while i < len(cps):
        j = i
        while j + 1 < len(cps) and cps[j + 1] == cps[j] + 1 and _kind(cps[j + 1]) == _kind(cps[j]):
            j += 1
        a, b = _js_char(cps[i], True), _js_char(cps[j], True)
        out.append(a if i == j else a + b if j == i + 1 else f"{a}-{b}")
        i = j + 1
    return "".join(out)


_icase_cache: dict = {}


def _icase(item) -> list[int]:
    """Every character Python matches for this literal or range under IGNORECASE: asked of Python itself."""
    key = tuple(item) if isinstance(item, (list, tuple)) else item
    if key not in _icase_cache:
        lo, hi = item if isinstance(item, tuple) else (item, item)
        rx = re.compile("[" + re.escape(chr(lo)) + "-" + re.escape(chr(hi)) + "]", re.I)
        _icase_cache[key] = [ord(c) for c in rx.findall(_BMP)]
    return _icase_cache[key]


_POSSESSIVE = [getattr(sre, n) for n in ("POSSESSIVE_REPEAT", "ATOMIC_GROUP") if hasattr(sre, n)]


def _walk(tree):
    """Every (operation, argument) of a parsed regex, at any depth."""
    for op, av in tree:
        yield op, av
        for sub in av if isinstance(av, tuple) else [av]:
            for part in sub if isinstance(sub, list) and sub and isinstance(sub[0], sre_parse.SubPattern) else [sub]:
                if isinstance(part, sre_parse.SubPattern):
                    yield from _walk(part)


class RegexWriter:
    def __init__(self, pattern: str, flags: int, short: bool = False):
        self.word, self.digit = (r"\p{w}", r"\p{d}") if short else (_WORD, _DIGIT)   # short: see SETS
        self.short = short
        self.tree = sre_parse.parse(pattern, flags)
        self.flags = self.tree.state.flags
        if self.flags & (re.A | re.L):
            raise Unsupported(f"regex flags {self.flags} in {pattern[:60]!r}")
        self.names = {v: k for k, v in self.tree.state.groupdict.items()}
        # JavaScript has no possessive repeats (*+): written as (?=(?<p1>x*))\k<p1>, which never gives back what it took. These
        # helper groups would shift the numbers of the others, so then every group gets a name: g1, g2, ...
        self.held = 0
        if any(op in _POSSESSIVE for op, _ in _walk(self.tree)):
            self.names = {i: self.names.get(i, f"g{i}") for i in range(1, self.tree.state.groups)}

    def write(self) -> str:
        return self.seq(self.tree, self.flags)

    def seq(self, tree, flags) -> str:
        items = list(tree)
        return "".join(self.node(op, av, flags, items, i) for i, (op, av) in enumerate(items))

    def cls(self, items, flags) -> str:
        negate, parts, cps = False, [], set()
        for op, av in items:
            if op is sre.NEGATE:
                negate = True
            elif op is sre.LITERAL:
                cps.update(_icase(av) if flags & re.I else [av])
            elif op is sre.RANGE:
                cps.update(_icase(tuple(av)) if flags & re.I else range(av[0], av[1] + 1))
            elif op is sre.CATEGORY:
                parts.append(self.category(av))
            else:
                raise Unsupported(f"class item {op}")
        return "[" + ("^" if negate else "") + "".join(parts) + _ranges(sorted(cps)) + "]"

    def category(self, av) -> str:
        table = {sre.CATEGORY_WORD: self.word, sre.CATEGORY_DIGIT: self.digit, sre.CATEGORY_SPACE: _SPACE,
                 sre.CATEGORY_NOT_DIGIT: r"\P{Nd}"}
        if av not in table:
            raise Unsupported(f"category {av} inside a class with other items")
        return table[av]

    def in_(self, items, flags) -> str:
        if len(items) == 1 and items[0][0] is sre.CATEGORY:   # a bare \w \W \d \D \s \S
            av = items[0][1]
            neg = {sre.CATEGORY_NOT_WORD: self.word, sre.CATEGORY_NOT_DIGIT: self.digit, sre.CATEGORY_NOT_SPACE: _SPACE}
            return f"[^{neg[av]}]" if av in neg else f"[{self.category(av)}]"
        nots = [av for op, av in items if op is sre.CATEGORY and av in (sre.CATEGORY_NOT_WORD, sre.CATEGORY_NOT_SPACE)]
        if nots:
            rest = [x for x in items if not (x[0] is sre.CATEGORY and x[1] in nots)]
            if any(op is sre.NEGATE for op, _ in items):   # [^\W\d_]: a word character that is none of the rest
                if len(nots) > 1:
                    raise Unsupported("negated class holding two negated categories")
                rest = [x for x in rest if x[0] is not sre.NEGATE]
                if self.short and nots[0] is sre.CATEGORY_NOT_WORD and (sre.LITERAL, 95) in rest and set(rest) <= {(sre.LITERAL, 95), (sre.CATEGORY, sre.CATEGORY_DIGIT)}:
                    return r"[\p{l}]" if len(set(rest)) == 2 else r"[\p{l}\p{d}]"
                return "(?:" + (f"(?!{self.cls(rest, flags)})" if rest else "") + f"[{self.word if nots[0] is sre.CATEGORY_NOT_WORD else _SPACE}])"
            alts = [f"[^{self.word if a is sre.CATEGORY_NOT_WORD else _SPACE}]" for a in nots]
            return "(?:" + "|".join(alts + ([self.cls(rest, flags)] if rest else [])) + ")"
        return self.cls(items, flags)

    def _starts_with_word(self, items, i, step) -> bool | None:
        """Is the neighbour of a \\b always a word character (True), never one (False), or unknown (None)?"""
        j = i + step
        if not 0 <= j < len(items):
            return None
        op, av = items[j]
        if op is sre.LITERAL:
            return bool(re.match(r"\w", chr(av)))
        if op is sre.IN and all(o in (sre.LITERAL, sre.RANGE) for o, _ in av):
            if all(re.match(r"\w", chr(x)) for o, a in av for x in ((a,) if o is sre.LITERAL else a)):
                return True
        if op is sre.SUBPATTERN and av[0] is None:
            return self._starts_with_word(list(av[3]), -1 if step > 0 else len(list(av[3])), step)
        if op is sre.BRANCH:
            vals = {self._starts_with_word(list(b), -1 if step > 0 else len(list(b)), step) for b in av[1]}
            return vals.pop() if len(vals) == 1 else None
        if op in (sre.MAX_REPEAT, sre.MIN_REPEAT) and av[0] >= 1:
            return self._starts_with_word(list(av[2]), -1 if step > 0 else len(list(av[2])), step)
        return None

    def node(self, op, av, flags, items, i) -> str:
        if op is sre.LITERAL:
            if flags & re.I:
                cps = _icase(av)
                return _js_char(av, False) if cps == [av] else "[" + _ranges(sorted(cps)) + "]"
            return _js_char(av, False)
        if op is sre.NOT_LITERAL:
            return "[^" + _ranges(sorted(_icase(av)) if flags & re.I else [av]) + "]"
        if op is sre.ANY:
            return "[^]" if flags & re.S else r"[^\n]"
        if op is sre.IN:
            return self.in_(av, flags)
        if op is sre.BRANCH:
            return "(?:" + "|".join(self.seq(b, flags) for b in av[1]) + ")"
        if op is sre.SUBPATTERN:
            group, add, drop, sub = av
            inner = self.seq(sub, (flags | add) & ~drop)
            if group is None:
                return f"(?:{inner})"
            return f"(?<{self.names[group]}>{inner})" if group in self.names else f"({inner})"
        if op in _POSSESSIVE:
            self.held += 1
            name = f"p{self.held}"
            inner = self.seq(av, flags) if len(av) != 3 or isinstance(av, sre_parse.SubPattern) else self.node(sre.MAX_REPEAT, av, flags, items, i)
            return f"(?=(?<{name}>{inner}))\\k<{name}>"
        if op in (sre.MAX_REPEAT, sre.MIN_REPEAT):
            lo, hi, sub = av
            body = self.seq(sub, flags)
            first = list(sub)[0][0] if len(list(sub)) == 1 else None
            if first not in (sre.LITERAL, sre.NOT_LITERAL, sre.IN, sre.ANY, sre.SUBPATTERN, sre.BRANCH):
                body = f"(?:{body})"
            q = ("*" if (lo, hi) == (0, sre.MAXREPEAT) else "+" if (lo, hi) == (1, sre.MAXREPEAT) else "?" if (lo, hi) == (0, 1)
                 else f"{{{lo}}}" if lo == hi else f"{{{lo},{'' if hi is sre.MAXREPEAT else hi}}}")
            return body + q + ("?" if op is sre.MIN_REPEAT else "")
        if op in (sre.ASSERT, sre.ASSERT_NOT):
            direction, sub = av
            mark = ("?=" if op is sre.ASSERT else "?!") if direction > 0 else ("?<=" if op is sre.ASSERT else "?<!")
            return f"({mark}{self.seq(sub, flags)})"
        if op is sre.AT:
            if av is sre.AT_BEGINNING and flags & re.M:
                return r"(?<![^\n])"
            if av is sre.AT_END and flags & re.M:
                return r"(?![^\n])"
            if av in (sre.AT_BEGINNING, sre.AT_BEGINNING_STRING):
                return "^"
            if av is sre.AT_END:
                return r"(?=\n?$)"
            if av is sre.AT_END_STRING:
                return "$"
            if av is sre.AT_BOUNDARY:
                before, after = self._starts_with_word(items, i, -1), self._starts_with_word(items, i, 1)
                w = f"[{self.word}]"
                if after is True:
                    return f"(?<!{w})"
                if before is True:
                    return f"(?!{w})"
                return f"(?:(?<={w})(?!{w})|(?<!{w})(?={w}))"
        if op is sre.FAILURE:
            return "(?!)"
        raise Unsupported(f"regex node {op}")


# Patterns that find the same things without reading the text again from every place. As they were, 100 KB of "a.a.a.", "sk-sk-sk-"
# or empty lines after "born on" took three to five seconds in a message box, and the page stood still.
_FASTER = [
    (r"[a-z][a-z0-9+.\-]*://", r"[a-z][a-z0-9+.\-]{0,30}://"),
    (r"\s*:?\s*", r"\s*(?::\s*)?"),
    (r"(?:ant-)?[A-Za-z0-9_\-]{4,}(?:[ \t]+", r"(?:ant-)?[A-Za-z0-9_\-]{4,300}(?:[ \t]+"),
    (r"\beyJ[A-Za-z0-9_\-]{8,}\.", r"\beyJ[A-Za-z0-9_\-]{8,1000}\."),
]


def js_regex(pattern: str, flags: int, full: bool = False, short: bool = False) -> str:
    for slow, fast in _FASTER:
        pattern = pattern.replace(slow, fast)
    src = RegexWriter(pattern, flags, short).write()
    if full:
        src = f"(?:{src})$"
    if short:
        return "String.raw`" + src.replace("`", r"\x60").replace("${", r"\x24{") + "`"
    return f"/{src or '(?:)'}/dgu"


# ================================================================ values

def js_str(s: str) -> str:
    return re.sub(r"[\u2028\u2029\u200b-\u200f\u202a-\u202e\u2066-\u2069\ufeff\u00ad\u0300-\u036f\ufe0f\u20e3]",
                  lambda m: f"\\u{ord(m.group()):04x}", json.dumps(s, ensure_ascii=False))


class Compiler:
    def __init__(self):
        self.regexes: dict[tuple, str] = {}
        self.regex_src: list[str] = []
        self.consts: list[str] = []
        self.funcs: list[str] = []
        self.done: dict[tuple[str, str], str] = {}
        self.queue: list[tuple[str, str]] = []
        self.short = True

    # ---- regex table: one entry per distinct (pattern, flags, fullmatch)
    def rx(self, pattern: str, flags: int = 0, full: bool = False) -> str:
        flags &= re.I | re.S | re.M
        key = (pattern, flags, full, self.short)
        if key not in self.regexes:
            self.regexes[key] = f"RX[{len(self.regex_src)}]"
            self.regex_src.append(js_regex(pattern, flags, full, self.short))
        return self.regexes[key]

    def value(self, v) -> str:
        if v is None:
            return "null"
        if v is True or v is False:
            return str(v).lower()
        if isinstance(v, (int, float)):
            return repr(v)
        if isinstance(v, str):
            return js_str(v)
        if isinstance(v, re.Pattern):
            return self.rx(v.pattern, v.flags)
        if isinstance(v, (set, frozenset)):
            items = sorted(v)
            if all(isinstance(x, str) and x and not re.search(r"\s", x) for x in items):
                return f"py.words({js_str(' '.join(items))})"
            return f"new Set([{', '.join(self.value(x) for x in items)}])"
        if isinstance(v, (list, tuple)):
            return "[" + ", ".join(self.value(x) for x in v) + "]"
        if isinstance(v, dict):
            return "new Map([" + ", ".join(f"[{self.value(k)}, {self.value(x)}]" for k, x in v.items()) + "])"
        if isinstance(v, types.FunctionType):
            return self.ref(v.__module__, v.__name__)
        raise Unsupported(f"constant of type {type(v)}")

    # ---- names
    def ref(self, module: str, name: str) -> str:
        """The JavaScript name of a module-level Python name; compiles it on first use."""
        mod = importlib.import_module(module)
        obj = getattr(mod, name)
        if module in HAND_PORTED and name in HAND_PORTED[module][2]:
            return HAND_PORTED[module][2][name]
        if isinstance(obj, (types.FunctionType, type)) and obj.__module__ != module:
            return self.ref(obj.__module__, obj.__name__)
        if (module, name) in RUNTIME_FUNCS:
            return RUNTIME_FUNCS[(module, name)]
        key = (module, name)
        if key in self.done:
            return self.done[key]
        short = module.rsplit(".", 1)[-1]
        js = f"{short}_{name.lstrip('_')}"
        while js in self.done.values():
            js += "_"
        self.done[key] = js
        if isinstance(obj, types.FunctionType):
            self.funcs.append("")
            slot = len(self.funcs) - 1
            self.funcs[slot] = FunctionCompiler(self, mod, obj).compile(js)
        elif isinstance(obj, type):
            if name != "Entity":
                raise Unsupported(f"class {name}")
            js = self.done[key] = "py.Entity"
        else:
            text = f"const {js} = {self.value(obj)};"
            self.consts.append(text)
        return js


# ================================================================ functions

_BOOL_CALLS = {"any", "all", "bool", "startswith", "endswith", "isdigit", "isalpha", "isupper", "isascii", "isalnum", "islower",
               "isdecimal", "isprintable"}


class FunctionCompiler:
    def __init__(self, compiler: Compiler, module, func, parent=None, node=None):
        self.c, self.mod, self.parent = compiler, module, parent
        if node is None:
            src = inspect.getsource(func)
            node = ast.parse(src).body[0]
            self.line0 = inspect.getsourcelines(func)[1] - 1
        else:
            self.line0 = parent.line0
        self.node = node
        self.args = [a.arg for a in node.args.args]
        self.is_gen = any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in ast.walk(node))
        self.locals = set(self.args) | self.assigned(node.body)
        self.known: dict[str, str] = {}   # local names that hold one constant string (pattern pieces)
        self.tmp = 0

    def fail(self, node, why):
        raise Unsupported(f"{self.mod.__file__}:{self.line0 + getattr(node, 'lineno', 0)}: {why}: {ast.unparse(node)[:120]}")

    @staticmethod
    def assigned(body) -> set[str]:
        names, globs = set(), set()

        def visit(n):
            if isinstance(n, ast.FunctionDef):
                names.add(n.name)
                return
            if isinstance(n, (ast.Lambda, ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
                return
            if isinstance(n, ast.Global):
                globs.update(n.names)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                names.add(n.id)
            for ch in ast.iter_child_nodes(n):
                visit(ch)
        for s in body:
            visit(s)
        return names - globs

    def is_local(self, name) -> bool:
        return name in self.locals or (self.parent is not None and self.parent.is_local(name))

    # ---- constants known at build time
    def const(self, e):
        """The build-time value of an expression made of literals, module constants and constant locals, else None."""
        if isinstance(e, ast.Constant) and isinstance(e.value, (str, int)):
            return e.value
        if isinstance(e, ast.Name):
            f = self
            while f is not None:
                if e.id in f.known:
                    return f.known[e.id]
                if e.id in f.locals:
                    return None
                f = f.parent
            v = getattr(self.mod, e.id, None)
            return v if isinstance(v, (str, int, re.Pattern)) else None
        if isinstance(e, ast.BinOp) and isinstance(e.op, ast.Add):
            a, b = self.const(e.left), self.const(e.right)
            return a + b if isinstance(a, str) and isinstance(b, str) else None
        if isinstance(e, ast.Subscript) and isinstance(self.const(e.value), str):
            if not any(isinstance(n, (ast.Name, ast.Call)) for n in ast.walk(e.slice)):   # AR_WORD[1:-1]: literal bounds only
                sub = ast.fix_missing_locations(ast.Expression(ast.Subscript(ast.Constant(self.const(e.value)), e.slice, ast.Load())))
                return eval(compile(sub, "<slice>", "eval"), {"__builtins__": {}})
        return None

    def assumed(self, e):
        key = ast.unparse(e)
        if key in ASSUME:
            return ASSUME[key]
        return None

    # ---- function
    def compile(self, name: str) -> str:
        defaults = self.node.args.defaults
        params = []
        for i, a in enumerate(self.args):
            d = i - (len(self.args) - len(defaults))
            if a in ASSUME:
                continue
            params.append(a if d < 0 else f"{a} = {self.expr(defaults[d])}")
        body = self.node.body
        if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
            body = body[1:]
        inner = self.block(body, 1)
        decl = sorted(self.locals - set(self.args) - {n.name for n in ast.walk(self.node) if isinstance(n, ast.FunctionDef)})
        decl = [d for d in decl if re.search(rf"(?<![\w.$]){re.escape(d)}\b", inner)]
        head = f"function{'*' if self.is_gen else ''} {name}({', '.join(params)}) {{\n"
        return head + (f"  let {', '.join(decl)};\n" if decl else "") + inner + "}"

    def forget(self, node):
        """A name stored somewhere inside `node` no longer has a build-time value."""
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                self.known.pop(n.id, None)

    def block(self, stmts, depth) -> str:
        return "".join(self.stmt(s, depth) for s in stmts)

    def stmt(self, s, d) -> str:
        pad = "  " * d
        if isinstance(s, ast.Expr):
            if isinstance(s.value, ast.Constant):
                return ""
            if isinstance(s.value, ast.Yield):
                return f"{pad}yield {self.expr(s.value.value)};\n"
            return f"{pad}{self.expr(s.value)};\n"
        if isinstance(s, ast.Assign):
            const = self.const(s.value) if len(s.targets) == 1 and isinstance(s.targets[0], ast.Name) else None
            v = self.expr(s.value)
            self.forget(s)
            if isinstance(const, str) and d == 1:   # a pattern piece: folded into the regexes that use it, so nothing to emit
                self.known[s.targets[0].id] = const
                return ""
            out = ""
            for t in s.targets:
                out += f"{pad}{self.target(t)} = {v};\n"
            if isinstance(s.targets[0], ast.Tuple):   # "[a, b] = ..." after a line without ";" hazards: always terminated
                out = f"{pad}{self.target(s.targets[0])} = {v};\n"
            return out
        if isinstance(s, ast.AnnAssign):
            return f"{pad}{self.target(s.target)} = {self.expr(s.value)};\n" if s.value else ""
        if isinstance(s, ast.AugAssign):
            t = self.target(s.target)
            if isinstance(s.op, ast.Add):
                return f"{pad}{t} = {self.add(self.as_load(s.target), s.value)};\n"
            if isinstance(s.op, ast.Sub):
                return f"{pad}{t} -= {self.expr(s.value)};\n"
            self.fail(s, "augmented assignment")
        if isinstance(s, ast.Return):
            return f"{pad}return{' ' + self.expr(s.value) if s.value else ''};\n"
        if isinstance(s, ast.If):
            known = self.assumed(s.test)
            if known is False:
                return self.block(s.orelse, d)
            if known is True:
                return self.block(s.body, d)
            if all(isinstance(x, ast.Pass) for x in s.body) and not s.orelse:
                return ""
            out = f"{pad}if ({self.test(s.test)}) {{\n{self.block(s.body, d + 1)}{pad}}}"
            if s.orelse:
                out += f" else {{\n{self.block(s.orelse, d + 1)}{pad}}}"
            return out + "\n"
        if isinstance(s, (ast.For, ast.While, ast.If, ast.Try)):
            self.forget(s)
        if isinstance(s, ast.For):
            head = self.for_head(s.target, s.iter, declare=False)
            return f"{pad}{head} {{\n{self.block(s.body, d + 1)}{pad}}}\n"
        if isinstance(s, ast.While):
            return f"{pad}while ({self.test(s.test)}) {{\n{self.block(s.body, d + 1)}{pad}}}\n"
        if isinstance(s, ast.Break):
            return f"{pad}break;\n"
        if isinstance(s, ast.Continue):
            return f"{pad}continue;\n"
        if isinstance(s, ast.Pass):
            return ""
        if isinstance(s, (ast.Import, ast.ImportFrom)):   # base64, binascii, unquote: provided by the runtime
            for a in s.names:
                if a.name not in {"base64", "binascii", "unquote"}:
                    self.fail(s, "import")
            return ""
        if isinstance(s, ast.Global):
            self.fail(s, "global")
        if isinstance(s, ast.Try):
            if s.finalbody or s.orelse or len(s.handlers) != 1:
                self.fail(s, "try shape")
            return (f"{pad}try {{\n{self.block(s.body, d + 1)}{pad}}} catch {{\n"
                    f"{self.block(s.handlers[0].body, d + 1)}{pad}}}\n")
        if isinstance(s, ast.FunctionDef):
            sub = FunctionCompiler(self.c, self.mod, None, parent=self, node=s)
            text = sub.compile(s.name)
            return "".join(pad + ln + "\n" for ln in text.split("\n"))
        self.fail(s, "statement")

    def as_load(self, t):
        return ast.Name(t.id, ast.Load(), lineno=t.lineno) if isinstance(t, ast.Name) else t

    def target(self, t) -> str:
        if isinstance(t, ast.Name):
            return t.id
        if isinstance(t, (ast.Tuple, ast.List)):
            return "[" + ", ".join(self.target(x) for x in t.elts) + "]"
        if isinstance(t, ast.Subscript) and not isinstance(t.slice, ast.Slice):
            i = t.slice
            if isinstance(i, ast.UnaryOp):
                return f"{self.expr(t.value)}[{self.expr(t.value)}.length - {self.expr(i.operand)}]"
            return f"{self.expr(t.value)}[{self.expr(i)}]"
        self.fail(t, "assignment target")

    def for_head(self, target, it, declare=True) -> str:
        kw = "const " if declare else ""
        if isinstance(it, ast.Call) and isinstance(it.func, ast.Name) and it.func.id == "range":
            a = [self.expr(x) for x in it.args]
            lo, hi = ("0", a[0]) if len(a) == 1 else a[:2]
            if len(a) > 2:
                self.fail(it, "range step")
            v = self.target(target)
            if declare:
                return f"for (let {v} = {lo}, _n{v} = {hi}; {v} < _n{v}; {v}++)"
            return f"for ({v} of py.range({lo}, {hi}))"
        return f"for ({kw}{self.target(target)} of {self.expr(it)})"

    # ---- expressions
    def test(self, e) -> str:
        """An expression used as a condition: Python truth (empty string, list, dict, set and None are false)."""
        if isinstance(e, ast.BoolOp):
            op = " && " if isinstance(e.op, ast.And) else " || "
            parts = []
            for v in e.values:
                k = self.assumed(v)
                if k is not None:
                    if k == isinstance(e.op, ast.Or):
                        return "true" if k else "false"
                    continue
                parts.append(self.test(v))
            return "(" + op.join(parts) + ")"
        if isinstance(e, ast.UnaryOp) and isinstance(e.op, ast.Not):
            return f"!{self.test(e.operand)}"
        if isinstance(e, ast.Compare):
            return f"({self.expr(e)})"
        if isinstance(e, ast.Constant):
            return "true" if e.value else "false"
        if isinstance(e, ast.Call):
            n = e.func.id if isinstance(e.func, ast.Name) else e.func.attr if isinstance(e.func, ast.Attribute) else ""
            if n in _BOOL_CALLS:
                return self.expr(e)
        return f"py.truth({self.expr(e)})"

    def add(self, left, right) -> str:
        def kind(x):
            if isinstance(x, ast.Constant):
                return "num" if isinstance(x.value, int) else "str"
            if isinstance(x, ast.Call) and isinstance(x.func, ast.Name) and x.func.id in ("len", "int"):
                return "num"
            if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in ("start", "end"):
                return "num"
            return "?"
        if "num" in (kind(left), kind(right)) or "str" in (kind(left), kind(right)):
            return f"{self.expr(left)} + {self.expr(right)}"
        return f"py.add({self.expr(left)}, {self.expr(right)})"

    def comp(self, generators, body, i=0) -> str:
        """The nested loops of a comprehension around `body` (a statement)."""
        if i == len(generators):
            return body
        g = generators[i]
        conds = "".join(f"if (!{self.test(c)}) continue; " for c in g.ifs)
        saved = self.locals
        self.locals = self.locals | {n.id for n in ast.walk(g.target) if isinstance(n, ast.Name)}
        conds = "".join(f"if (!{self.test(c)}) continue; " for c in g.ifs)
        inner = self.comp(generators, body, i + 1)
        head = self.for_head(g.target, g.iter)
        self.locals = saved
        return f"{head} {{ {conds}{inner} }}"

    def with_targets(self, gens, fn):
        saved = self.locals
        self.locals = self.locals | {n.id for g in gens for n in ast.walk(g.target) if isinstance(n, ast.Name)}
        try:
            return fn()
        finally:
            self.locals = saved

    def expr(self, e) -> str:
        c = self.const(e) if not isinstance(e, ast.Constant) else None
        if isinstance(c, str) and not isinstance(e, ast.Name):
            return js_str(c)
        if isinstance(e, ast.Constant):
            if isinstance(e.value, bytes):
                return js_str(e.value.decode("ascii"))
            return self.c.value(e.value)
        if isinstance(e, ast.Name):
            if isinstance(c, str) and not self.is_module_const(e.id):
                return js_str(c)
            if self.is_local(e.id):
                return e.id
            if hasattr(self.mod, e.id):
                return self.c.ref(self.mod.__name__, e.id)
            self.fail(e, "unknown name")
        if isinstance(e, (ast.Tuple, ast.List)):
            return "[" + ", ".join(self.expr(x) for x in e.elts) + "]"
        if isinstance(e, ast.Set):
            return "new Set([" + ", ".join(self.expr(x) for x in e.elts) + "])"
        if isinstance(e, ast.Dict):
            return "new Map([" + ", ".join(f"[{self.expr(k)}, {self.expr(v)}]" for k, v in zip(e.keys, e.values)) + "])"
        if isinstance(e, ast.BoolOp):
            # value context: only used with operands whose Python and JS truth agree after py.truth
            parts = [v for v in e.values]
            out = self.expr(parts[-1])
            for v in reversed(parts[:-1]):
                a = self.expr(v)
                out = f"py.{'and' if isinstance(e.op, ast.And) else 'or'}({a}, () => {out})"
            return out
        if isinstance(e, ast.UnaryOp):
            if isinstance(e.op, ast.Not):
                return f"!{self.test(e.operand)}"
            if isinstance(e.op, ast.USub):
                return f"-{self.expr(e.operand)}"
        if isinstance(e, ast.IfExp):
            return f"({self.test(e.test)} ? {self.expr(e.body)} : {self.expr(e.orelse)})"
        if isinstance(e, ast.BinOp):
            return self.binop(e)
        if isinstance(e, ast.Compare):
            return self.compare(e)
        if isinstance(e, ast.Subscript):
            return self.subscript(e)
        if isinstance(e, ast.JoinedStr):
            return " + ".join(js_str(v.value) if isinstance(v, ast.Constant) else f"py.str({self.expr(v.value)})" for v in e.values) or '""'
        if isinstance(e, ast.ListComp):
            return self.with_targets(e.generators, lambda: "(() => { const _r = []; " + self.comp(e.generators, f"_r.push({self.expr(e.elt)});") + " return _r; })()")
        if isinstance(e, ast.SetComp):
            return self.with_targets(e.generators, lambda: "(() => { const _r = new Set(); " + self.comp(e.generators, f"_r.add({self.expr(e.elt)});") + " return _r; })()")
        if isinstance(e, ast.GeneratorExp):
            return self.expr(ast.copy_location(ast.ListComp(e.elt, e.generators), e))
        if isinstance(e, ast.Lambda):
            args = [a.arg for a in e.args.args]
            saved = self.locals
            self.locals = self.locals | set(args)
            out = f"(({', '.join(args)}) => {self.expr(e.body)})"
            self.locals = saved
            return out
        if isinstance(e, ast.Attribute):
            if e.attr in ("type", "start", "end", "value"):
                return f"{self.expr(e.value)}.{e.attr}"
            if e.attr == "groupindex":
                return f"py.groupindex({self.expr(e.value)})"
            self.fail(e, "attribute")
        if isinstance(e, ast.Call):
            return self.call(e)
        self.fail(e, "expression")

    def is_module_const(self, name):
        return not self.is_local(name)

    def binop(self, e) -> str:
        if isinstance(e.op, ast.Add):
            return "(" + self.add(e.left, e.right) + ")"
        a, b = self.expr(e.left), self.expr(e.right)
        if isinstance(e.op, ast.Mod):
            if isinstance(e.left, ast.Call) and isinstance(e.left.func, ast.Name) and e.left.func.id == "int" and len(e.left.args) == 1:
                return f"py.modOfDecimal({self.expr(e.left.args[0])}, {b})"   # int("…60 digits…") % 97
            if isinstance(e.left, ast.UnaryOp):
                return f"py.mod({a}, {b})"   # -5 % 4 is 3 in Python, -1 in JavaScript
            return f"({a} % {b})"   # other operands are never negative in the detector; checked by parity tests
        if isinstance(e.op, ast.Mult):
            if isinstance(e.left, (ast.List, ast.Constant)) and not (isinstance(e.left, ast.Constant) and isinstance(e.left.value, int)) \
                    or isinstance(e.left, ast.Subscript) and isinstance(e.right, ast.Constant) and self.looks_str(e.left):
                return f"py.repeat({a}, {b})"
            return f"({a} * {b})"
        if isinstance(e.op, ast.BitOr):
            return f"py.union({a}, {b})"
        ops = {ast.Sub: "-", ast.Div: "/"}
        if type(e.op) in ops:
            return f"({a} {ops[type(e.op)]} {b})"
        self.fail(e, "operator")

    @staticmethod
    def looks_str(e) -> bool:
        return isinstance(e.value, ast.Name) and e.value.id in {"d", "s", "digits"}

    def compare(self, e) -> str:
        parts, left = [], e.left
        for op, right in zip(e.ops, e.comparators):
            a, b = self.expr(left), self.expr(right)
            if isinstance(op, (ast.In, ast.NotIn)):
                parts.append(f"{'!' if isinstance(op, ast.NotIn) else ''}py.has({b}, {a})")
            elif isinstance(op, (ast.Is, ast.Eq)):
                parts.append(f"{a} === {b}")
            elif isinstance(op, (ast.IsNot, ast.NotEq)):
                parts.append(f"{a} !== {b}")
            else:
                sym = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">="}[type(op)]
                parts.append(f"{a} {sym} {b}")
            left = right
        return "(" + " && ".join(parts) + ")" if len(parts) > 1 else parts[0]

    def subscript(self, e) -> str:
        v = self.expr(e.value)
        if isinstance(e.slice, ast.Slice):
            if e.slice.step:
                self.fail(e, "slice step")
            lo = self.expr(e.slice.lower) if e.slice.lower else "0"
            return f"{v}.slice({lo}{', ' + self.expr(e.slice.upper) if e.slice.upper else ''})"   # negative and out-of-range bounds: same as Python
        i = e.slice
        if isinstance(i, ast.Constant) and isinstance(i.value, int) and i.value >= 0 and isinstance(e.value, ast.Name) and self.is_local(e.value.id):
            return f"{v}[{i.value}]"
        return f"py.item({v}, {self.expr(i)})"

    # ---- calls
    def no_keywords(self, e, allowed=frozenset()):
        if any(k.arg not in allowed for k in e.keywords):
            self.fail(e, "keyword argument")

    def call(self, e) -> str:
        f = e.func
        if isinstance(f, ast.Name) and not self.is_local(f.id):
            return self.builtin(e, f.id)
        if isinstance(f, ast.Name):
            return f"{f.id}({', '.join(self.expr(a) for a in e.args)})"
        if isinstance(f, ast.Attribute):
            if isinstance(f.value, ast.Name) and f.value.id == "re" and not self.is_local("re"):
                return self.re_call(e, f.attr)
            if isinstance(f.value, ast.Name) and f.value.id in ("math", "base64", "binascii", "unicodedata"):
                return self.lib(e, f.value.id, f.attr)
            return self.method(e, f)
        self.fail(e, "call")

    def rx_of(self, node, flags_node, full=False) -> str:
        p = self.const(node)
        fl = 0
        if flags_node is not None:
            fl = {"re.I": re.I, "re.S": re.S}.get(ast.unparse(flags_node))
            if fl is None:
                self.fail(flags_node, "regex flags")
        if isinstance(p, re.Pattern):
            return self.c.rx(p.pattern, p.flags, full)
        if isinstance(p, str):
            return self.c.rx(p, fl, full)
        return ""

    def re_call(self, e, name) -> str:
        self.no_keywords(e)
        if name == "escape":
            self.fail(e, "re.escape")
        if name == "sub":
            rx = self.rx_of(e.args[0], None)
            repl = self.expr(e.args[1])
            return f"py.sub({rx}, {repl}, {self.expr(e.args[2])})"
        flags_node = e.args[2] if len(e.args) > 2 else (e.args[1] if name == "compile" and len(e.args) > 1 else None)
        rx = self.rx_of(e.args[0], flags_node, full=name == "fullmatch")
        if not rx:
            values = self.loop_values(e.args[0])
            if values is None:
                self.fail(e, "regex not known at build time")
            table = ", ".join(f"[{js_str(k)}, {self.c.rx(p, 0, name == 'fullmatch')}]" for k, p in values)
            rx = f"py.pick([{table}], {self.pick_key})"
        if name == "compile":
            return rx
        return f"py.{name}({rx}, {self.expr(e.args[1])})"

    def loop_values(self, node):
        """A pattern that contains one loop variable over constant strings: every (value, whole pattern) pair."""
        for n in ast.walk(node):
            if isinstance(n, ast.Name) and self.is_local(n.id) and n.id not in self.known:
                for loop in ast.walk(self.node):
                    if isinstance(loop, ast.For) and isinstance(loop.iter, (ast.Tuple, ast.List)):
                        names = loop.target.elts if isinstance(loop.target, ast.Tuple) else [loop.target]
                        for pos, t in enumerate(names):
                            if isinstance(t, ast.Name) and t.id == n.id:
                                vals = [self.const(x.elts[pos] if isinstance(x, ast.Tuple) else x) for x in loop.iter.elts]
                                if all(isinstance(v, str) for v in vals):
                                    out = []
                                    for v in vals:
                                        self.known[n.id] = v
                                        out.append((v, self.const(node)))
                                        del self.known[n.id]
                                    self.pick_key = n.id
                                    return out if all(isinstance(p, str) for _, p in out) else None
        return None

    def builtin(self, e, name) -> str:
        a = e.args
        if (self.mod.__name__, name) in FOLD_CALLS or getattr(self.mod, name, None) is not None and \
                (getattr(getattr(self.mod, name), "__module__", ""), name) in FOLD_CALLS:
            return self.c.value(getattr(self.mod, name)())
        if hasattr(self.mod, name):
            kw = {k.arg: self.expr(k.value) for k in e.keywords if k.arg not in ASSUME}
            fn = getattr(self.mod, name)
            args = [self.expr(x) for x in a]
            if kw:
                order = [p for p in inspect.signature(fn).parameters if p not in ASSUME]
                full = args + ["undefined"] * (max(order.index(k) for k in kw) + 1 - len(args))
                for k, v in kw.items():
                    full[order.index(k)] = v
                args = full
            target = self.c.ref(self.mod.__name__, name)
            return f"{'new ' if isinstance(fn, type) else ''}{target}({', '.join(args)})"
        self.no_keywords(e, {"key"} if name == "sorted" else frozenset())
        x = [self.expr(v) for v in a] if name not in ("any", "all", "sum", "set", "sorted") else None
        if name == "len":
            return f"py.len({x[0]})"
        if name in ("any", "all") and isinstance(a[0], ast.GeneratorExp):
            g = a[0]
            stop, end = ("true", "false") if name == "any" else ("false", "true")
            cond = self.with_targets(g.generators, lambda: self.test(g.elt))
            body = f"if ({'' if name == 'any' else '!'}{cond}) return {stop};"
            return f"(() => {{ {self.comp(g.generators, body)} return {end}; }})()"
        if name in ("any", "all", "sum", "set"):
            return f"py.{name}({self.expr(a[0])})" if a else "new Set()"
        if name == "sorted":
            key = next((self.expr(k.value) for k in e.keywords if k.arg == "key"), "")
            return f"py.sorted({self.expr(a[0])}{', ' + key if key else ''})"
        if name in ("enumerate", "zip", "reversed", "str", "int", "chr", "bool", "list", "max", "range", "unquote"):
            return f"py.{name}({', '.join(x)})"
        self.fail(e, "builtin")

    def lib(self, e, lib, name) -> str:
        args = [self.expr(x) for x in e.args] + [self.expr(k.value) for k in e.keywords if k.arg == "altchars"]
        self.no_keywords(e, {"altchars"})
        if (lib, name) == ("math", "log2"):
            return f"Math.log2({args[0]})"
        if (lib, name) == ("base64", "b64decode"):
            return f"py.b64decode({', '.join(args)})"
        if (lib, name) == ("binascii", "unhexlify"):
            return f"py.unhexlify({args[0]})"
        self.fail(e, "library call")

    _METHODS = {"append": "push", "startswith": "startsWith", "endswith": "endsWith"}
    _RUNTIME = {"split", "lower", "upper", "strip", "rstrip", "count", "isdigit", "isalpha", "isalnum", "isupper", "islower", "isascii",
                "isprintable", "decode", "encode", "group", "span", "start", "end", "finditer", "match", "search", "sub", "fullmatch", "get"}

    def method(self, e, f) -> str:
        args = [self.expr(x) for x in e.args]
        self.no_keywords(e)
        if f.attr == "join":
            return f"py.join({self.expr(f.value)}, {args[0]})"
        if f.attr in self._METHODS:
            return f"{self.expr(f.value)}.{self._METHODS[f.attr]}({', '.join(args)})"
        if f.attr == "sub":   # compiled.sub(repl, text)
            return f"py.sub({self.expr(f.value)}, {args[0]}, {args[1]})"
        if f.attr == "fullmatch":
            p = self.const(f.value)
            if not isinstance(p, re.Pattern):
                self.fail(e, "fullmatch on a runtime regex")
            return f"py.match({self.c.rx(p.pattern, p.flags, True)}, {args[0]})"
        if f.attr in self._RUNTIME:
            return f"py.{f.attr}({', '.join([self.expr(f.value)] + args)})"
        self.fail(e, "method")


# ================================================================ output

# The rules for tables (gateway/rules/tables.py, MIT) are code about positions in a text more than patterns, so the code
# is ported by hand in extension/detector/tables.js. Its patterns are not: they are written here, from the Python ones.
# TABLES_PORTED is the hash of the file the port was made from; when that file changes, the build stops until the port follows.
TABLES = "gateway/rules/tables.py"
TABLES_PORTED = "70a64981c5d4"
TABLES_OUT = ROOT / "extension" / "detector" / "table-rules.js"
# The patterns written inside its functions: name -> pattern. Every constant one must be listed.
TABLES_INLINE = {
    "CAMEL": r"(?<=[^\W\d_A-Z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[^\W\d_])(?=\d)",
    "NOT_WORD": r"[\W_]+",
    "MD_LINK": r"!?\[([^\]]*)\]\([^)]*\)",
    "HTML_TAG": r"<[^<>]*>",
    "BRACKETS": r"\([^)]*\)?|\[[^\]]*\]?|\{[^}]*\}*",
    "LINE_ENDS": r"(?:\r\n|\r|\n)*",
    "SEPARATED": r"[,;|│\t]",
    "HEADING_LIST": r"[^\r\n]*[\r\n]+[ \t]*(?:[-*•+]|\d+[.)])[ \t]",
    "QUOTED": r'"[^"]*"',
    "SPACE": r"\s",
    "YEAR": "(?:19|20)\\d\\d",
    "TAB_CODE": r"[{;]\Z|\t= ",
    "TEST_RESULT": "(?:fail|skip)(?:ed|s)?",
    "SENTENCE_END": r"\w{5}[.:;!?]\Z",
    "PUNCTUATED": r"[.:;!?,](?: |\Z)",
    "AND_OR": r", (?:or|and|ou|et|و) ",
    "FOLLOWING_END": r"\w{4}[.!?]\Z",
    "TWO_SENTENCES": r"[.!?:] \w",
}
TABLES_FULL = {"YEAR", "TEST_RESULT", "_FIGURES", "_TYPES", "_NOT_BESIDE", "_CERTAIN", "_SEPARATOR"}   # used with fullmatch


def build_tables() -> str:
    path = ROOT / TABLES
    if hashlib.sha256(path.read_bytes()).hexdigest()[:12] != TABLES_PORTED:
        raise SystemExit(f"{TABLES} changed. Update its port in extension/detector/tables.js, run the parity tests, then put the new "
                         f"hash in TABLES_PORTED.")
    mod = importlib.import_module("gateway.rules.tables")
    port = (TABLES_OUT.parent / "tables.js").read_text(encoding="utf-8")   # the Python file has more patterns, for its reading of messages
    inline = {n.args[0].value for f in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(f, ast.FunctionDef)
              for n in ast.walk(f) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
              and n.func.value.id == "re" and n.args and isinstance(n.args[0], ast.Constant)}
    if inline != set(TABLES_INLINE.values()):
        raise Unsupported(f"patterns in {TABLES} and TABLES_INLINE differ: {inline ^ set(TABLES_INLINE.values())}")
    rows = [f"  {name}: {js_regex(rx, 0, name in TABLES_FULL)}," for name, rx in TABLES_INLINE.items()]
    for name, v in vars(mod).items():
        if not re.search(rf"\bR\.{name}\b", port):
            continue
        if isinstance(v, re.Pattern):
            rows.append(f"  {name}: {js_regex(v.pattern, v.flags, name in TABLES_FULL)},")
        elif isinstance(v, dict) and v and all(isinstance(x, re.Pattern) for x in v.values()):
            rows.append(f"  {name}: new Map([" + ", ".join(f"[{js_str(k)}, {js_regex(x.pattern, x.flags)}]" for k, x in v.items()) + "]),")
    rows.append(f"  _NO_VALUE: new Set({json.dumps(sorted(mod._NO_VALUE), ensure_ascii=False)}),")
    rows.append(f"  _SURE_KINDS: new Set({json.dumps(mod._SURE_KINDS)}),")
    rows.append(f"  _OFFICE: new Set({json.dumps(sorted(mod._OFFICE))}),")
    rows.append(f"  _LEAST_DIGITS: new Map({json.dumps(list(mod._LEAST_DIGITS.items()))}),")
    rows.append("  _FOLD: new Map([" + ", ".join(f"[{js_str(chr(k))}, {js_str(chr(v) if isinstance(v, int) else v or '')}]" for k, v in mod._FOLD.items()) + "]),")
    rows.append("  _SAME: new Map([" + ", ".join(f"[{js_str(chr(k))}, {js_str(chr(v))}]" for k, v in mod._SAME.items()) + "]),")
    return (f"// SPDX-License-Identifier: MIT\n// GENERATED by extension-tools/py2js.py from {TABLES}. Do not edit.\n"
            f"// Source hash: {TABLES_PORTED}\n\"use strict\";\nglobalThis.DataMuzzle.tableRules = {{\n" + "\n".join(rows) + "\n};\n")


HEADER = """// SPDX-License-Identifier: AGPL-3.0-only
// GENERATED by extension-tools/py2js.py from gateway/*.py. Do not edit: change the Python detector, then run
//     python extension-tools/py2js.py
// Same rules, same word lists, same order as the Python detector. No network, no storage, no eval.
// Source hash: {hash}
"use strict";
(() => {{
const py = globalThis.DataMuzzle.py;
"""


def zero_digits() -> list[int]:
    return [c for c in range(0x80, 0x10000) if not 0xD800 <= c < 0xE000 and unicodedata.decimal(chr(c), -1) == 0]


def letters() -> str:
    """What \\w, \\d and [^\\W\\d_] match in a text that normalize() made: written once and not as \\p{L}, whose characters above U+FFFF cost
    Chrome 7 KB of machine code at each of three thousand places, 24 MB in every page."""
    low = [*range(0x900), *range(0x1E00, 0x2000), 0xA000]   # the letters runtime.js leaves in the text; it writes U+A000 for every other one
    digits = [c for c in range(0x10000) if not 0xD800 <= c < 0xE000 and re.match(r"\d", chr(c))]
    word = [c for c in low if re.match(r"\w", chr(c))]
    letter = [c for c in word if re.match(r"[^\W\d_]", chr(c))]
    rows = {"w": sorted({*word, *digits}), "l": letter, "d": digits}
    return "const SETS = {\n" + "".join(f'  {k}: String.raw`{_ranges(v)}`,\n' for k, v in rows.items()) + "};"


def sources(c: Compiler) -> list[Path]:
    mods = {m for m, _ in c.done} | set(HAND_PORTED)
    return sorted(Path(importlib.import_module(m).__file__) for m in mods)


def build() -> str:
    for module, (path, digest, _) in HAND_PORTED.items():
        got = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
        if not got.startswith(digest):
            raise SystemExit(f"{path} changed (sha256 {got[:4]}…). Update its port in extension/detector/runtime.js, run the parity "
                             f"tests, then put the new hash in HAND_PORTED.")
    c = Compiler()
    entries = {}
    for js, py in ENTRIES.items():
        c.short = js != "codeLikeSecret"   # the other one reads the text as it is, not what normalize() made of it
        entries[js] = c.ref(*py)
    digest = hashlib.sha256(b"".join(p.read_bytes() for p in sources(c)) + Path(__file__).read_bytes()).hexdigest()[:16]
    parts = [HEADER.format(hash=digest)]
    parts.append(letters())
    parts.append("const RX = [\n" + "".join(f"  {r},   // {i}\n" for i, r in enumerate(c.regex_src)) + "].map((x) => (typeof x === \"string\" ? py.rx(x, SETS) : x));\n")
    parts += [x + "\n" for x in c.consts]
    parts += [x + "\n" for x in c.funcs]
    parts.append(f"Object.assign(globalThis.DataMuzzle, {{ {', '.join(f'{k}: {v}' for k, v in entries.items())} }});\n}})();\n")
    return "\n".join(parts)


if __name__ == "__main__":
    for path, text in ((OUT, build()), (TABLES_OUT, build_tables())):
        if "--check" not in sys.argv:
            path.write_text(text, encoding="utf-8")
            print(f"wrote {path.relative_to(ROOT)} ({len(text.encode()) // 1024} KB)")
        elif not path.exists() or path.read_text(encoding="utf-8") != text:
            raise SystemExit(f"{path.relative_to(ROOT)} is out of date: run python extension-tools/py2js.py")
        else:
            print(f"{path.name} is up to date")
