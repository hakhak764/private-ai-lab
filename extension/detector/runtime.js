// SPDX-License-Identifier: AGPL-3.0-only
// The few Python behaviours that detector.js (compiled from gateway/*.py) relies on, plus the port of gateway/normalize.py.
// Text rule used everywhere here: after normalize(), one JavaScript string unit is one character, as in Python.
"use strict";
(() => {
const root = globalThis.DataMuzzle ??= {};

class Entity {
  constructor(type, start, end, value) { this.type = type; this.start = start; this.end = end; this.value = value; }
}

// ---------------------------------------------------------------- regex results with Python's Match methods
class Match {
  constructor(m) { this.m = m; }
  group(g = 0) { return (typeof g === "string" ? this.m.groups[g] : this.m[g]) ?? null; }
  span(g = 0) { return (typeof g === "string" ? this.m.indices.groups[g] : this.m.indices[g]) ?? [-1, -1]; }
}
// Every regex in detector.js carries the flags d, g and u; lastIndex is always set before use, so nothing leaks between calls.
// The detector's own are written when they are first used, most of them never: a page without a payslip needs none of the rules for one.
class Lazy {
  constructor(source, sets) { this.source = source; this.sets = sets; this.made = null; }
  get rx() { return (this.made ??= new RegExp(this.source.replace(/\\p\{([wld])\}/g, (_, k) => this.sets[k]), "dgu")); }
}
const ready = (rx) => (rx instanceof Lazy ? rx.rx : rx);
// match() and fullmatch() start at the first character: without the flag y, one that fails would be tried again from every other.
const FIRST = new WeakMap();
function first(rx) { rx = ready(rx); if (!FIRST.has(rx)) FIRST.set(rx, new RegExp(rx.source, `${rx.flags}y`)); return FIRST.get(rx); }
function exec(rx, text, from = 0) { rx = ready(rx); rx.lastIndex = from; const m = rx.exec(text); return m && new Match(m); }

const SPACE = "\\t-\\r\\x1c-\\x20\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
const WS_RUN = new RegExp(`[${SPACE}]+`, "u");
const BLANK = new RegExp(`[${SPACE}]`, "u");
const ZEROS = [];   // code points of the digit zero in every BMP script except ASCII, filled on first use

function digitValue(ch) {   // unicodedata.decimal for a BMP decimal digit
  if (!ZEROS.length) {
    const nd = /\p{Nd}/u;
    for (let c = 0x80; c < 0x10000; c++) {   // decimal digits always come in runs of ten, zero first
      if (c >= 0xd800 && c < 0xe000) continue;
      if (nd.test(String.fromCharCode(c))) { ZEROS.push(c); c += 9; }
    }
  }
  const c = ch.charCodeAt(0);
  for (const z of ZEROS) if (c >= z && c < z + 10) return c - z;
  return -1;
}

const py = {
  Entity,
  words: (s) => new Set(s.split(" ")),
  truth(x) {
    if (x === null || x === undefined || x === false || x === 0 || x === "") return false;
    if (Array.isArray(x)) return x.length > 0;
    if (x instanceof Set || x instanceof Map) return x.size > 0;
    return true;
  },
  and: (a, b) => (py.truth(a) ? b() : a),
  or: (a, b) => (py.truth(a) ? a : b()),
  has(box, x) {
    if (box instanceof Set || box instanceof Map) return box.has(x);
    return box.includes(x);
  },
  add: (a, b) => (Array.isArray(a) ? a.concat(b) : a + b),
  union: (a, b) => new Set([...a, ...b]),
  repeat(x, n) {
    if (typeof x === "string") return n > 0 ? x.repeat(n) : "";
    const out = [];
    for (let i = 0; i < n; i++) out.push(...x);
    return out;
  },
  len: (x) => (x instanceof Set || x instanceof Map ? x.size : x.length),
  item(x, i) {
    const v = x instanceof Map ? x.get(i) : x[i < 0 ? x.length + i : i];
    if (v === undefined) throw new RangeError("index");
    return v;
  },
  get: (map, k, d = null) => (map.has(k) ? map.get(k) : d),
  *range(a, b) { for (let i = b === undefined ? 0 : a, e = b === undefined ? a : b; i < e; i++) yield i; },
  *enumerate(x) { let i = 0; for (const v of x) yield [i++, v]; },
  *zip(a, b) { const n = Math.min(a.length, b.length); for (let i = 0; i < n; i++) yield [a[i], b[i]]; },
  reversed: (x) => [...x].reverse(),
  list: (x) => [...x],
  set: (x) => new Set(x),
  any: (x) => { for (const v of x) if (py.truth(v)) return true; return false; },
  all: (x) => { for (const v of x) if (!py.truth(v)) return false; return true; },
  sum: (x) => { let t = 0; for (const v of x) t += Number(v); return t; },
  max: (...x) => Math.max(...x),
  bool: (x) => py.truth(x),
  str: (x) => String(x),
  chr: (n) => String.fromCodePoint(n),
  int(s, base = 10) {
    if (typeof s === "number") return Math.trunc(s);
    const n = parseInt(s, base);
    if (Number.isNaN(n)) throw new RangeError("int");
    return n;
  },
  mod: (a, b) => ((a % b) + b) % b,
  modOfDecimal(s, m) {   // int(s) % m for a string of digits too long for a number
    let r = 0;
    for (const c of s) { const d = c.charCodeAt(0) - 48; if (d < 0 || d > 9) throw new RangeError("int"); r = (r * 10 + d) % m; }
    return r;
  },
  sorted(x, key = (v) => v) {   // stable, tuples compared item by item
    const cmp = (a, b) => {
      if (!Array.isArray(a)) return a < b ? -1 : a > b ? 1 : 0;
      for (let i = 0; i < Math.min(a.length, b.length); i++) { const c = cmp(a[i], b[i]); if (c) return c; }
      return a.length - b.length;
    };
    return [...x].map((v) => [key(v), v]).sort((a, b) => cmp(a[0], b[0])).map((p) => p[1]);
  },

  // ---- strings
  split: (s) => py.strip(s).split(WS_RUN).filter((w, i, all) => w !== "" || all.length > 1),
  strip(s) { let a = 0, b = s.length; while (a < b && BLANK.test(s[a])) a++; while (b > a && BLANK.test(s[b - 1])) b--; return s.slice(a, b); },   // /\s+$/ would start over at every space
  rstrip(s, chars) { let n = s.length; while (n && chars.includes(s[n - 1])) n--; return s.slice(0, n); },
  join: (sep, x) => [...x].join(sep),
  lower: (s) => s.toLowerCase(),
  upper: (s) => s.toUpperCase(),
  count: (s, x) => s.split(x).length - 1,
  isdigit: (s) => /^\p{Nd}+$/u.test(s),
  isalpha: (s) => /^\p{L}+$/u.test(s),
  isalnum: (s) => /^[\p{L}\p{N}]+$/u.test(s),
  isupper: (s) => s !== s.toLowerCase() && s === s.toUpperCase(),
  islower: (s) => s !== s.toUpperCase() && s === s.toLowerCase(),
  isascii: (s) => /^[\0-\x7f]*$/.test(s),
  isprintable: (s) => !/[\p{C}\p{Z}]/u.test(s.replaceAll(" ", "")),
  b64decode(s, altchars) {
    const t = altchars ? s.replaceAll("-", "+").replaceAll("_", "/") : s;
    return Uint8Array.from(atob(t), (c) => c.charCodeAt(0));   // throws on a bad length, like Python
  },
  unhexlify: (s) => Uint8Array.from(s.match(/../g), (h) => parseInt(h, 16)),
  encode: (s) => new TextEncoder().encode(s),
  decode: (bytes) => new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes),

  // ---- regexes
  rx: (source, sets) => new Lazy(source, sets),
  groupindex: (rx) => (rx.source.includes("(?<v>") ? new Set(["v"]) : new Set()),
  pick(table, key) { for (const [k, rx] of table) if (k === key) return rx; throw new RangeError("regex"); },
  *finditer(rx, text) {
    let at = 0;
    for (let m; at <= text.length && (m = exec(rx, text, at)); ) {
      const [s, e] = m.m.indices[0];
      yield m;
      at = e > s ? e : e + 1;
    }
  },
  findall(rx, text) { const out = []; for (const m of py.finditer(rx, text)) out.push(m.group()); return out; },
  search: (rx, text) => exec(rx, text),
  match: (rx, text) => exec(first(rx), text),
  fullmatch: (rx, text) => py.match(rx, text),
  sub: (rx, repl, text) => { rx = ready(rx); rx.lastIndex = 0; return text.replace(rx, typeof repl === "string" ? () => repl : (...a) => repl({ m: a })); },
  group: (m, g = 0) => (m instanceof Match ? m.group(g) : m.m[g] ?? null),
  span: (m, g = 0) => m.span(g),
  start: (m, g = 0) => m.span(g)[0],
  end: (m, g = 0) => m.span(g)[1],

  // ---- gateway.pii._fold_digits: digits of every script become ASCII
  foldDigits: (s) => s.replace(/(?![0-9])\p{Nd}/gu, (c) => String(digitValue(c))),
};

// ---------------------------------------------------------------- urllib.parse.unquote (invalid bytes become U+FFFD)
py.unquote = (s) => s.replace(/(?:%[0-9A-Fa-f]{2})+/g, (run) =>
  new TextDecoder("utf-8", { ignoreBOM: true }).decode(Uint8Array.from(run.slice(1).split("%"), (h) => parseInt(h, 16))));

// ---------------------------------------------------------------- gateway/normalize.py
// Python counts a character outside the BMP (an emoji, a mathematical digit) as one; JavaScript as two. So such a character
// is reduced here to one unit: its NFKC form when that is in the BMP, else a stand-in letter or symbol the rules ignore.
const STRIP = /[\u064b-\u065f\u0670\u0640\u00ad\ufe0f\u20e3]|\p{Cf}/u;
const SPACED = /(?<![\p{L}])\p{L}(?: \p{L}){3,}(?!\p{L})/gu;
const PLAIN = /^[\n\r\t -~]*$/;
// Letters of the scripts the rules know nothing of become one letter, so that \w needs 80 ranges and not 700 (see SETS in detector.js).
const FAR = /(?=[\u0900-\u1dff\u2000-\uffff])(?!\p{Nd})[\p{L}\p{N}]/gu;
const last = { text: "", whole: "" };   // the same text with its letters, for the user's own words

py.normalize = (text) => {
  const out = [], start = [], end = [];
  const plain = PLAIN.test(text);
  for (let i = 0; i < text.length; ) {
    const ch = plain ? text[i] : String.fromCodePoint(text.codePointAt(i));
    const next = i + ch.length;
    if (!plain && ch >= "\u0300" && ch <= "\u036f" && out.length) {   // "e" and a combining accent are one letter; a mark that joins nothing is dropped
      const whole = (out[out.length - 1] + ch).normalize("NFC");
      if (whole.length === 1) out[out.length - 1] = whole;
    } else if (plain || !STRIP.test(ch)) {
      for (let c of plain ? ch : ch.normalize("NFKC")) {
        if (c.length > 1) {
          const cp = c.codePointAt(0);
          c = /\p{Nd}/u.test(c) ? String(astralDigit(cp)) : /[\p{L}\p{N}]/u.test(c) ? "\ua000" : "\u25a0";
        }
        out.push(c); start.push(i); end.push(next);
      }
    }
    i = next;
  }
  let joined = out.join("");
  const idx = { start, end };
  if (joined.includes(" ")) {   // "K a r i m": four or more single letters separated by single spaces are one word
    const drop = new Set();
    for (const m of joined.matchAll(SPACED)) for (let i = m.index; i < m.index + m[0].length; i++) if (joined[i] === " ") drop.add(i);
    if (drop.size) {
      joined = out.filter((_, i) => !drop.has(i)).join("");
      idx.start = start.filter((_, i) => !drop.has(i));
      idx.end = end.filter((_, i) => !drop.has(i));
    }
  }
  last.whole = joined;
  if (!plain) joined = joined.replace(FAR, (c) => "\ua000".repeat(c.length));
  last.text = joined;
  return [joined, idx];
};
function astralDigit(cp) {   // decimal digit outside the BMP: runs of ten, zero first
  let z = cp;
  while (cp - z < 10 && /\p{Nd}/u.test(String.fromCodePoint(z - 1))) z--;
  return (cp - z) % 10;
}
py.toOriginal = (idx, s, e) => (s >= e || !idx.start.length ? [0, 0] : [idx.start[s], idx.end[e - 1]]);

// ---------------------------------------------------------------- gateway.secrets.find_terms: the user's own words
py.findTerms = (text, terms) => {
  const low = (s) => [...s].map((c) => { const l = c.toLowerCase(); return l.length === c.length ? l : c; }).join("");
  const hay = low(text === last.text ? last.whole : text), out = [];
  const word = /[A-Za-z0-9_]/;
  for (const term of terms) {
    const t = low(term);
    if (!t) continue;
    for (let i = hay.indexOf(t); i >= 0; i = hay.indexOf(t, i + t.length)) {
      const e = i + t.length;
      if (word.test(t[0]) && i > 0 && word.test(hay[i - 1])) continue;
      if (word.test(t[t.length - 1]) && e < hay.length && word.test(hay[e])) continue;
      out.push(["TERM", i, e]);
    }
  }
  return out;
};

root.py = py;
})();
