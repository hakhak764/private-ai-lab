// SPDX-License-Identifier: MIT
// Everything private in a text. The detector reads a text as it stands; pasted text also holds values it can't see that way:
//   - beside its name: "Password: tournesol", DB_PASS=..., <pin>4821</pin>     (core/named.js)
//   - a person the detector doesn't know: Sophie MARTIN, "la paie de MARTIN"   (core/people.js)
//   - under the title of a column, in a table                                  (detector/tables.js)
//   - spelled another way: ada%40mail.tn in a link, \u0646 in JSON, &#1606; in HTML  (unfold)
//   - named by the link itself: ?cin=08452196, wa.me/21698452117               (inLinks)
//   - a second time, further on, without the words that gave them away         (repeats)
// Pure functions: no page, no browser API.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const MULTILINE = new Set(["SECRET", "TERM", "ENCODED"]);

// The detector takes some labels with the value: "CIN : BK445566". The label says nothing, and without it the same number gets the same tag everywhere.
const VALUE = { DOB: /\p{Nd}/u, TAXID: /\p{Nd}/u, NATID: /(?<![\p{L}\p{N}])(?:[A-Z]{1,2}\s?)?\p{Nd}/u };
const LABEL = /(?<![\p{L}\p{N}])(?:cin|cnie|dob|m\.?f\.?)(?![\p{L}\p{N}])|carte|identit|fiscal|n[ée]e? le|naissance|birth|born|بطاق|تعريف|الجبائي|ميلاد|ولاد|مواليد|المولود/iu;
function unlabelled(e) {
  const m = VALUE[e.type]?.exec(e.value);
  return m && m.index && e.value.length - m.index >= 6 && LABEL.test(e.value.slice(0, m.index)) ? { ...e, start: e.start + m.index, value: e.value.slice(m.index) } : e;
}
/** Two lines, or two cells of a row, are two values, and the tab between them has to stay. "14 220,50" above "411000" is no phone number: each part of a number has to be one by itself. */
function apart(e) {
  if (MULTILINE.has(e.type) || !/[\t\r\n|]/.test(e.value)) return [e];
  const parts = [...e.value.matchAll(/[^\s|](?:[^\t\r\n|]*[^\s|])/g)].map((m) => ({ ...e, start: e.start + m.index, end: e.start + m.index + m[0].length, value: m[0] }));
  return parts.length < 2 || e.type === "PER" || e.type === "LOC" ? parts : parts.filter((p) => DM.detect(p.value).some((x) => x.type !== "PER" && x.type !== "LOC"));
}

// ---------------------------------------------------------------- other spellings
const ESCAPE = /(?<!\\)(?:\\(?:\\\\)*(?<mark>["/])|\\+(?:u(?<high>[dD][89abAB][0-9a-fA-F]{2})\\+u(?<low>[dD][c-fC-F][0-9a-fA-F]{2})|u(?<one>[0-9a-fA-F]{4})|(?<control>[bfnrt])))/g;
// a web address; one of a server without its name (/api/users?email=..., localhost:3000/...); the body of a form (a=1&b=2)
const LINK = /(?:[a-z][a-z0-9+.\-]{1,30}:\/\/|\b(?:mailto|tel|sms|smsto|callto|viber|whatsapp|skype):|\bwww\.|(?<![\w.@\-])(?:(?:[a-z0-9\-]+\.)+[a-z]{2,24}|localhost)(?::\d{1,5})?[/?]|(?<![\w.:/])\/[\w\-./%~]{0,200}\?(?=[^\s=&]{1,80}=)|(?<![\w%.&?=\[\]\-])(?=[\w%.\[\]\-]{1,60}=[^\s&=<>"'`]{0,2000}&[\w%.\[\]\-]{1,60}=))[^\s<>"'`]*/gi;
const ENTITY = /&(?:#(?<dec>\d{1,7})|#x(?<hex>[0-9a-f]{1,6})|(?<name>amp|lt|gt|quot|apos|nbsp|[aeiou]acute|[aeiou]grave|[aeiou]circ|[aeiou]uml|ccedil|ntilde|oelig));/gi;
const LETTERS = { amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: "\u00a0", ccedil: "ç", ntilde: "ñ", oelig: "œ" }, ACCENT = { acute: "\u0301", grave: "\u0300", circ: "\u0302", uml: "\u0308" };
const letter = (name) => { const low = LETTERS[name.toLowerCase()] ?? (name[0] + ACCENT[name.slice(1).toLowerCase()]).normalize("NFC"); return /^[A-Z]/.test(name) ? low.toUpperCase() : low; };
const CELLS = /(?:\s*<\/?(?:table|thead|tbody|tr|td|th)\b[^<>]{0,500}>\s*)+/gi;   // the source of an HTML table, read as rows and cells
const CONTROL = { b: "\b", f: "\f", n: "\n", r: "\r", t: "\t" };

/** One character of UTF-8 written as %D9%85, from byte `i`: [character, how many bytes]. */
function utf8(bytes, i) {
  const size = bytes[i] < 0x80 ? 1 : bytes[i] >= 0xf0 ? 4 : bytes[i] >= 0xe0 ? 3 : bytes[i] >= 0xc0 ? 2 : 1;
  try { const c = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(Uint8Array.from(bytes.slice(i, i + size))); return [c.length === 1 ? c : "\ufffd", size]; } catch { return ["\ufffd", 1]; }
}
/** The text with the codes in it read as the characters they stand for, and where each character came from; null when there are none. */
function unfold(text) {
  const swaps = [];
  if (text.includes("\\")) for (const m of text.matchAll(ESCAPE)) {
    const { mark, high, one, control } = m.groups, code = one ? parseInt(one, 16) : 0;
    swaps.push([m.index, m.index + m[0].length, mark ?? (high ? "\ufffd" : one ? (code >= 0xd800 && code < 0xe000 ? "\ufffd" : String.fromCharCode(code)) : CONTROL[control])]);
  }
  if (/%[0-9a-f]{2}|\+/i.test(text)) for (const link of text.matchAll(LINK)) {
    for (const m of link[0].matchAll(/(?:%[0-9a-f]{2})+|(?<=\p{L})\+(?=\p{L})/giu)) {
      const from = link.index + m.index;
      if (m[0] === "+") { swaps.push([from, from + 1, " "]); continue; }
      const bytes = m[0].slice(1).split("%").map((h) => parseInt(h, 16));
      for (let i = 0; i < bytes.length; ) { const [c, size] = utf8(bytes, i); swaps.push([from + 3 * i, from + 3 * (i + size), c]); i += size; }
    }
  }
  for (const m of text.matchAll(/[A-Za-z][\u0300-\u036f]+/g)) { const one = m[0].normalize("NFC"); if (one.length === 1) swaps.push([m.index, m.index + m[0].length, one]); }   // "é" as e and an accent, from a Mac
  if (text.includes("&")) for (const m of text.matchAll(ENTITY)) {
    const { dec, hex, name } = m.groups, code = dec ? +dec : hex ? parseInt(hex, 16) : 0;
    swaps.push([m.index, m.index + m[0].length, name ? letter(name) : code > 0xffff || (code >= 0xd800 && code < 0xe000) ? "\ufffd" : String.fromCharCode(code)]);
  }
  if (/<\/t[dh]\s*>/i.test(text)) for (const m of text.matchAll(CELLS)) swaps.push([m.index, m.index + m[0].length, /<\/?t(?:r|able)\b/i.test(m[0]) ? "\n" : "\t"]);
  if (!swaps.length) return null;
  swaps.sort((a, b) => a[0] - b[0]);
  let out = "", at = 0;
  const starts = [], ends = [];
  const copy = (to) => { for (let i = at; i < to; i++) { starts.push(i); ends.push(i + 1); } out += text.slice(at, to); };
  for (const [s, e, c] of swaps) {
    if (s < at) continue;
    copy(s);
    out += c; starts.push(s); ends.push(e); at = e;
  }
  copy(text.length);
  return { text: out, starts, ends };
}

// ---------------------------------------------------------------- links that say what they hold
const digits = (v) => (v.match(/\p{Nd}/gu) ?? []).length;
const EMPTY = /^(?:true|false|null|none|undefined|yes|no|on|off|string|password|token|hidden|required|reset|change|new|\d{1,3}|[{<$[(*].*|x+|\.+)$/i;
const HOLDS = {   // does the value look like what the name of the field says?
  SECRET: (v) => v.length >= 4 && !EMPTY.test(v), EMAIL: (v) => v.includes("@"), PHONE: (v) => digits(v) >= 6, DOB: (v) => digits(v) >= 4,
  PER: (v) => /\p{L}{2}/u.test(v) && !EMPTY.test(v), LOC: (v) => /\p{L}{2}/u.test(v),
};
const read = (raw) => { try { return decodeURIComponent(raw.replaceAll("+", " ")); } catch { return raw; } };
const CALL = /(?:\bwa\.me\/|\bt\.me\/(?=\+|%2B)|(?:tel|sms|smsto|callto):(?:\/\/)?)((?:\+|%2B)?\d[\d().\-]{5,18}\d)/gi;
function* inLinks(text) {
  if (!/[=/:]/.test(text)) return;
  for (const link of text.matchAll(LINK)) {
    for (const m of link[0].matchAll(/(^|[?&#;])([^=&#;?\s]{1,80})=([^&#\s]+)/g)) {
      const start = link.index + m.index + m[1].length + m[2].length + 1, value = read(m[3]), name = read(m[2]), type = DM.titleKind(/\[([^\[\]]+)\]$/.exec(name)?.[1] ?? name);   // user[password]=
      if (type && type !== "?" && (HOLDS[type] ?? ((v) => digits(v) >= 4))(value)) yield { type, start, end: start + m[3].length, value: m[3] };
    }
    for (const m of link[0].matchAll(CALL)) { const start = link.index + m.index + m[0].length - m[1].length; yield { type: "PHONE", start, end: start + m[1].length, value: m[1] }; }
  }
}

// ---------------------------------------------------------------- addresses in an answer
// Where an address can stand: in the attribute of a tag, in the brackets of a Markdown link, or bare. A browser reads \ as /, skips
// characters nobody sees, and opens an address of four numbers, of one long number, one that ends in a dot, and one with a port.
const LABEL_CHAR = String.raw`[\p{L}\p{M}\p{N}_\-]`, DOT = "[.。．｡]";
const HELD = /\b(?:href|src|srcset|action|formaction|poster|srcdoc|(?:data|content|cite|background)(?=\s*=\s*\\?["']?[^"'>]*[:/.@])|ping|url)\s*=\s*(?:\\?(["'])(?<inside>(?:(?!\1)[^])*)|(?<open>[^\s"'>\\][^\s>]*))|\]\((?<target>[^)\n]*)|\burl\((?<css>[^)\n]*)/gid;
const BARE = new RegExp([
  String.raw`[a-z][a-z0-9+.\-]{0,30}:[/\\]`, String.raw`(?<![\w.:/\\])[/\\]{2}`, String.raw`\bwww\.`,
  String.raw`\b(?:https?|ftp|wss?|file|tel|mailto|sms|smsto|callto|javascript|vbscript|magnet|sips?|xmpp|tg|intent|market|facetime(?:-audio)?|geo|webcal):(?=\S)`, String.raw`\b(?:viber|whatsapp|skype):(?=[\w.]*[/\\?])`, String.raw`\bdata:[\w/+;=.\-]*,`,
  String.raw`(?<![\p{L}\p{M}\p{N}_.\-])(?:(?:${LABEL_CHAR}{1,63}${DOT})+(?=[\p{N}\-]*[\p{L}\p{M}])${LABEL_CHAR}{2,63}|(?:\d{1,3}\.){3}\d{1,3}|0x[0-9a-f]{2,8}|\d{8,10})\.?(?::\d*(?=\S)|[/?#\\])`,
].join("|"), "giu");
const RUNS_ON = /^(?:data|javascript|vbscript):/i;   // a program in an address: it can hold spaces, quotes and < >
const DATABASE = /^(?:postgres(?:ql)?|mysql|mariadb|mongodb|rediss?|amqps?|mssql|sqlserver|smtps?|ldaps?):/i;   // a connection string in a settings file; nobody opens it
const ALONE = /^\s*(?:tel|mailto|sms|callto):(?:\/\/)?$/i, AFTER_ALONE = /^[)\]"'.,;:!?؟،\\]*$/;
// The value as the start of an address: 98452117.other.example, 98452117-id.other.example, 98452117.com, or of a mail address there
const HOST = new RegExp(`^(?:${LABEL_CHAR}*(?:${DOT}${LABEL_CHAR}+){2}|${LABEL_CHAR}+${DOT}${LABEL_CHAR}{2,}|${DOT}${LABEL_CHAR}{2,}[/?#:\\\\]|${DOT}(?:com|net|org|io|co|info|xyz|site|online|top|app|dev|link|click|ru|cn|me|tn|fr|de|uk)(?!${LABEL_CHAR})|[^\\s@/<>]{0,100}@(?:\\[|${LABEL_CHAR}+${DOT}))`, "iu");
/** The text as a browser reads an address: without the characters nobody sees, and with codes such as &colon; or %2E read. */
const HIDING = /[\p{Cf}\p{Mn}\u115f\u1160\u3164\ufe0f]+|&(?:colon|sol|bsol|period|quest|num|commat|equals|amp|tab|newline|(?:#(?<dec>\d{1,7})|#x(?<hex>[0-9a-f]{1,6})));?|%(?<pct>2e|2f|3a|3f|40|5c|23)|\\(?<slash>[/:.?])|\\(?:u00|x)(?<uni>2e|2f|3a|3f|40|5c|23)/giu;
const SIGNS = { colon: ":", sol: "/", bsol: "\\", period: ".", quest: "?", num: "#", commat: "@", equals: "=", amp: "&", tab: "", newline: "" };
function asRead(text) {
  let out = "", at = 0;
  const cuts = [];   // [place in out, place in text] after each change
  for (const m of text.matchAll(HIDING)) {
    if (/^\p{Mn}/u.test(m[0])) continue;   // accents and vowel signs belong to their letters
    const { dec, hex, pct, slash, uni } = m.groups, code = dec ? +dec : parseInt(hex ?? pct ?? uni ?? "", 16);
    const to = slash ?? (Number.isNaN(code) ? SIGNS[/^&(\w+)/.exec(m[0])?.[1].toLowerCase()] ?? "" : code > 32 && code < 0x10000 ? String.fromCharCode(code) : "");
    out += text.slice(at, m.index) + to; at = m.index + m[0].length;
    cuts.push([out.length, at]);
  }
  if (!cuts.length) return { read: text, place: (i) => i };
  return { read: out + text.slice(at), place(i) { let a = 0, b = cuts.length; while (a < b) { const m = (a + b) >> 1; if (cuts[m][1] <= i) a = m + 1; else b = m; } return a ? cuts[a - 1][0] + i - cuts[a - 1][1] : i; } };
}
/** (start, end) => would the value there, in an answer, be part of an address that takes it somewhere? In doubt, yes. */
function linksIn(raw) {
  const { read: text, place } = asRead(raw), zones = [];   // [start, end, databases]
  for (const m of text.matchAll(HELD)) { const g = m.indices.groups, [a, b] = g.inside ?? g.open ?? g.target ?? g.css; zones.push([a, b, false]); }
  const find = (rx, from) => { rx.lastIndex = from; return rx.exec(text)?.index ?? text.length; };
  const line = /[\r\n]/g, blank = /[ \t\r\n\f\v]|<\/?[a-z!]/gi;
  let done = 0;
  for (const m of text.matchAll(BARE)) {
    const from = m.index, before = text[from - 1];
    if (from < done) continue;
    let end = find(blank, from);
    if (RUNS_ON.test(m[0])) end = find(line, from);
    else if (before === "<") { const q = text.indexOf(">", from); if (q >= 0 && q < find(line, from)) end = q; }
    else if (before === '"' || before === "'" || before === "`") {   // "https://..." ends at its closing quote, unless the next piece is put on to it: 'https://...'+x
      const q = text.indexOf(before, from), stop = find(line, from);
      if (q >= 0 && q < stop) end = /^(?:\s*(?:$|[\r\n,;:)}\]>|&]|\/?>)|\\|\s+[^+\s.])/.test(text.slice(q + 1, q + 20)) ? q : Math.max(end, stop);
    }
    const data = DATABASE.test(m[0]);
    zones.push([from, end, data]);
    if (!data) done = end;
  }
  zones.sort((a, b) => a[0] - b[0]);
  let longest = 0;
  for (const z of zones) longest = z[3] = Math.max(longest, z[1]);   // how far any zone up to here reaches
  return (first, last) => {
    const start = place(first), end = place(last), after = text.slice(end, end + 300);
    let a = 0, b = zones.length, data = false;
    while (a < b) { const m = (a + b) >> 1; if (zones[m][0] <= start) a = m + 1; else b = m; }
    for (let i = a - 1; i >= 0 && zones[i][3] > start; i--) {
      if (zones[i][1] <= start) continue;
      if (zones[i][2]) { data = true; continue; }
      if (!(ALONE.test(text.slice(zones[i][0], start)) && AFTER_ALONE.test(text.slice(end, Math.max(end, zones[i][1]))))) return true;   // tel:[PHONE_KQT1] holds the number and sends it nowhere
      data = true;
    }
    return !data && HOST.test(after);
  };
}

// ---------------------------------------------------------------- the same value again
/** Worth hiding wherever it stands? "Mehdi Trabelsi" and "98452117" are; "admin" is not, nor "iPhone 15" from a column called Phone. */
function distinctive(type, v) {
  if (v.length < 6 || v.length > 200 || /[\r\n\t]/.test(v)) return false;
  if (type === "PER") return v.trim().includes(" ") && !/\p{Nd}/u.test(v);
  if (type === "EMAIL") return v.includes("@");
  if (type === "SECRET" || type === "ENCODED") return !/\s/.test(v) && (/\p{L}/u.test(v) && /\p{Nd}/u.test(v) || v.length >= 8 && /\p{Nd}|[^\p{L}\p{N}_.,:;/()\-]/u.test(v));
  if (type === "LOC") return false;
  if (type === "AMOUNT") return digits(v) > 5 && /[.,\u066b](?![0٠]+$)\p{Nd}{2,3}$/u.test(v);
  return digits(v) >= (/^(?:NATID|STAFFID|PASSPORT|PLATE)$/.test(type) ? 5 : 6) && !/\p{L}{3}/u.test(v);
}
const WORD_START = /(?<![\p{L}\p{N}])(?=\S)|(?<=[\p{L}\p{N}])(?=[^\p{L}\p{N}\s])/gu, ALNUM = /[\p{L}\p{N}]/u;
/** The words of a name that give the person away alone: "Pour ROUSSILLON" after "Corinne Roussillon". Not Mark, Grant or Page. */
const parts = (name) => { const w = name.split(/\s+/), { isFirst, office } = DM.people; return w.length < 2 || w.length > 5 || !/^\p{Script=Latin}/u.test(name) || !w.some((x) => x.split("-").every(isFirst)) ? [] : w.filter((x) => x.length > 3 && /^\p{Lu}[\p{L}'’\-]+$/u.test(x) && !office(x) && DM.titleKind(x) === null); };
const folded = (w) => w.normalize("NFD").replace(/\p{Mn}/gu, "").toLowerCase();
/** An index of values that finds any of them in one pass over a text, however many there are. */
class Again {
  constructor() { this.values = new Map(); this.sizes = new Map(); this.words = new Set(); }
  add(type, value) {
    const bare = value.replace(/[.,;:!?؟،)]+$/u, "");   // "hunter2X9." at the end of a sentence comes back as "hunter2X9"
    if (bare !== value) this.add(type, bare);
    if (this.values.has(value) || !distinctive(type, value)) return;
    if (type === "PER") for (const w of parts(value)) this.words.add(folded(w));
    this.values.set(value, type);
    const head = value.slice(0, 6);
    if (!this.sizes.has(head)) this.sizes.set(head, new Set());
    this.sizes.get(head).add(value.length);
  }
  *in(text) {
    if (!this.values.size) return;
    if (this.words.size) for (const m of text.matchAll(/(?<![\p{L}\p{N}_@.\/\-])\p{Lu}[\p{L}\p{M}'’\-]{3,30}(?![\p{L}\p{N}_@]|\.\p{L}|['’]\p{L})/gu)) if (this.words.has(folded(m[0].replace(/['’]s$/, "")))) yield { type: "PER", start: m.index, end: m.index + m[0].length, value: m[0] };
    for (const { index: i } of text.matchAll(WORD_START)) for (const n of this.sizes.get(text.slice(i, i + 6)) ?? []) {
      const value = text.slice(i, i + n), type = value.length === n ? this.values.get(value) : null;
      if (type && !(ALNUM.test(value.at(-1)) && ALNUM.test(text[i + n] ?? " ")) && !(type === "AMOUNT" && /\p{Nd}[ .,'\u00a0\u202f]$/u.test(text.slice(Math.max(0, i - 2), i)))) yield { type, start: i, end: i + n, value };
    }
  }
}

// Two kinds of value the detector leaves out: a PIN of a few digits right after its name, and a mail address after a link in the same JSON.
const PIN = /(?<![\p{L}\p{N}])(?:pin|code pin|pin code|passcode|otp|code (?:secret|confidentiel|(?:de )?(?:confirmation|v[ée]rification))|(?:verification|confirmation) code|الرقم السري|رمز (?:الدخول|التحقق|المرور|التأكيد)|الرمز السري) (?:is |est |هو |هي )?(\p{Nd}{4,10})(?!\p{Nd}|[.,]\p{Nd})/dgiu;
const MAIL = /(?<![\p{L}\p{N}._%+\-:/@])[\p{L}\p{N}._%+\-]{1,64}@(?:[\p{L}\p{N}\-]{1,63}\.){1,8}\p{L}{2,24}(?![\p{L}\p{N}]|:\S)/gu;   // not git@host:path
/** "30/11/26 641100" in an account book, "05/12/26 98 45 21 17" in a list of calls: the year of a short date is no part of a phone number. */
function undated(text, e) {
  if (e.type !== "PHONE") return [e];
  const own = /^(?:0?[1-9]|[12]\d|3[01])([\/.\-])(?:0?[1-9]|1[0-2])\1\d\d\s+/.exec(e.value) ?? (/(?<!\d)(?:0?[1-9]|[12]\d|3[01])([\/.\-])(?:0?[1-9]|1[0-2])\1$/.test(text.slice(Math.max(0, e.start - 7), e.start)) ? /^\d\d\s+/.exec(e.value) : null);
  if (!own) return [e];
  const from = e.start + own[0].length;
  return DM.detect(text.slice(from, from + 24).split(/[\r\n]/)[0]).filter((x) => x.type === "PHONE" && x.start === 0).map((x) => ({ type: "PHONE", start: from, end: from + x.end, value: x.value }));
}
function seen(text, terms) {
  const { found, code } = DM.named.named(text);
  found.push(...DM.people.people(text));
  for (const e of DM.detect(text, terms)) {
    if (e.end <= e.start || (e.type === "SECRET" && code.has(e.start) && !DM.detect(e.value).some((x) => x.type === "SECRET"))) continue;   // sk_live_... is a key whatever stands before it
    for (const part of apart(unlabelled({ type: e.type, start: e.start, end: e.end, value: e.value })).flatMap((x) => undated(text, x))) if (!isName(text, part)) found.push(part);
  }
  return found;
}
/** "First name: Mary\nLast name: Lopez": the detector can take the next label, or the title of a column, for a name. */
const TITLED = /(?<!\p{L})(?:M|MR|Mr|MRS|Mrs|Ms|MME|Mme|MLLE|Mlle|DR|Dr|Prof|Monsieur|Madame|Mademoiselle|Maître)\.?[ \u00a0](?!(?:la|le|les) )/u;   // Mme Roussel Responsable Paie
const PRODUCT = /(?:^|\s)(?:Code|Config|Protocol|Privacy|Desktop|Studio|Cloud|API|Prompt|Context|Chat|Assistant|Mode|Settings|Menu|Browser|Extension|Plugin|Script|Framework|Library|Database|Workflow|Docs?)(?=\s|$)/;   // Claude Code, Model Context Protocol
function isName(text, e) {
  if (e.type !== "PER") return false;
  const words = e.value.split(/\s+/);
  if (PRODUCT.test(e.value) || (/^\p{Script=Latin}/u.test(e.value) && words.some(DM.people.office) && !words.some(DM.people.isFirst) && !/\p{Lu}{2}/u.test(e.value) && !TITLED.test(text.slice(Math.max(0, e.start - 12), e.start) + e.value))) return true;   // Cher Client, Service Social, Crédit Mutuel
  const label = (v) => !!(DM.named.kindOf(v) ?? DM.titleKind(v)) || /^(?:N[ée]e?|T[ée]l)$/.test(v);
  if (/^\p{L}+$/u.test(e.value) && (label(e.value) || /^(?:Mr|Mrs|Ms|Miss|Mme|Mlle|Dr|Prof|Monsieur|Madame|Mademoiselle|السيد|السيدة|الدكتور|الدكتورة|الأستاذ|الأستاذة)$/i.test(e.value))) return true;
  const rest = /^([^\n:：]{0,30})[:：]/.exec(text.slice(e.end, e.end + 32));
  return !!rest && !/[\p{L}\p{N}][^\n]*$/u.test(text.slice(text.lastIndexOf("\n", e.start - 1) + 1, e.start)) && label(e.value + rest[1]);
}

/** Everything found in `text`: [{ type, start, end, value }], in no order; spans may overlap. terms: the user's own words. */
function findings(text, terms = []) {
  const out = seen(text, terms), other = unfold(text);
  if (other) {
    const had = new Set(out.map((e) => `${e.start}-${e.end}`));
    for (const e of back(text, other, seen(other.text, terms))) if (!had.has(`${e.start}-${e.end}`)) out.push(e);
  }
  for (const e of inLinks(text)) out.push(e);
  for (const m of text.matchAll(PIN)) out.push({ type: "SECRET", start: m.indices[1][0], end: m.indices[1][1], value: m[1], sure: true });
  if (text.includes("@")) for (const m of text.matchAll(MAIL)) out.push({ type: "EMAIL", start: m.index, end: m.index + m[0].length, value: m[0] });
  return out;
}
/** Places in the unfolded text, as places in the text itself. */
const back = (text, other, list) => list.map((e) => { const start = other.starts[e.start], end = other.ends[e.end - 1]; return { ...e, start, end, value: text.slice(start, end), read: other.text.slice(e.start, e.end) }; });
/** What people earn, for those who hide it too. */
function earned(text) {
  const other = unfold(text), list = DM.salaries(other?.text ?? text);
  return (other ? back(text, other, list) : list).map((e) => ({ ...e, sure: true }));
}
/** The cells of a table under a title such as "password". found: what findings() saw in the same text. delimiters: what stands between two cells, when that is known. */
function inTables(text, found, delimiters = undefined) {
  const cells = (text, found) => DM.tableSpans(text, found.map((e) => [e.type, e.start, e.end]), true, delimiters).map(([type, start, end]) => ({ type, start, end, value: text.slice(start, end), sure: true }));
  const out = cells(text, found), other = /\\[nrtu"]|<\/t[dh]\s*>/i.test(text) ? unfold(text) : null;   // a table written inside a string of JSON, or in HTML
  return other ? out.concat(back(text, other, cells(other.text, []))) : out;
}

DM.reading = { findings, earned, unlabelled, inTables, inLinks, Again, unfold, linksIn };
})();
