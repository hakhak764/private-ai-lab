// SPDX-License-Identifier: MIT
// From the text in a message box to the list of changes that make it safe. Pure functions: no page, no browser API.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const { KIND, findTags } = DM.placeholder;

const DEFAULTS = Object.freeze({   // left alone: a bare city or country name, "restaurants in Tunis" must stay a useful question, and salaries, which an AI can't add up when it doesn't see them
  name: true, phone: true, email: true, id: true, bank: true, secret: true, birth: true, address: true, place: false, salary: false, number: true, word: true,
});
const STREET = /\d|(?:rue|avenue|av\.|boulevard|bd|street|st\.|road|villa|apt|apartment|building|tower|r[ée]sidence|cit[ée]|bloc|quartier|lotissement|immeuble|impasse|nahj)(?![a-z])|حي |شارع|نهج|عمارة|برج|طريق|فيلا|ڤيلا/i;
// "Mr" stays: it says nothing about who the person is, the answer reads better with it, and "Mr Karim Haddad" and "Karim Haddad"
// become the same tag.
const TITLE = /^(?:(?:Mrs|Ms|Mr|Miss|Mme|Mlle|Dr|MRS|MS|MR|MISS|MME|MLLE|DR|Prof|Eng|Monsieur|Madame|Mademoiselle|Sheikh)\.?|M\.|السيدة|السيد|الآنسة|الأستاذة|الأستاذ|الدكتورة|الدكتور|المهندسة|المهندس|الشيخة|الشيخ|الحاجة|الحاج)\s+(?=\S{2})/;
const untitled = (e) => { const n = e.type === "PER" ? e.value.match(TITLE)?.[0].length ?? 0 : 0; return n ? { ...e, start: e.start + n, value: e.value.slice(n) } : e; };
const YEARS = /^(?:19|20)\d\d\s*[-–/]\s*(?:19|20)\d\d$|^(?:0?[1-9]|[12]\d|3[01])([-/. ])(?:0?[1-9]|1[0-2])\1(?:19|20)\d\d$|^(?:19|20)\d\d-\d{4}$/;   // a period, a day, an invoice

function categoryOf(e) {
  if (e.type === "LOC") return e.sure || STREET.test(e.read ?? e.value) ? "address" : "place";
  return KIND[e.type]?.[1] ?? null;
}

/** What the user wants hidden among the findings. */
function wanted(text, e, settings) {
  const cat = categoryOf(e);
  if (!cat || !(settings.categories?.[cat] ?? DEFAULTS[cat])) return false;
  if (e.type === "EMAIL" && /^(?:git|hg|svn)@|@\d+(?:\.\d+){1,2}$/.test(e.value)) return false;   // git clone git@host:path, rimraf@3.0.2
  if (e.type === "PHONE" && !e.sure && YEARS.test(e.value)) return false;           // "2019-2024", "30/11/2026"
  // "token = getToken()" in pasted code, or a plain word: hidden only when named.js or the title of a column says that it is a password
  if (e.type === "SECRET" && !e.sure && !findTags(e.value, true).length && DM.codeLikeSecret(text, { ...e, value: e.value.slice(0, 200).replace(/[)\]},;]+$/, "") })) return false;
  return true;
}

/** The first place in a sorted list whose `end` is after `at`. */
function firstAfter(list, at) { let a = 0, b = list.length; while (a < b) { const m = (a + b) >> 1; if (list[m].end <= at) a = m + 1; else b = m; } return a; }

/** The text with something as long in the place of each tag, whose words are no title of a column and no name of a value: a sign, or figures, which look like the value they are in a table. */
function without(text, tags, filler) {
  if (!tags.length) return text;
  let out = "", at = 0;
  for (const t of tags) if (t.start >= at) { out += text.slice(at, t.start) + filler.repeat(t.end - t.start); at = t.end; }
  return out + text.slice(at);
}
/** A finding without the tags in it, which are never hidden again. What stands next to one still counts: "password: [SECRET_ZZZ1]hunter2X9". */
function around(tags, e) {
  let i = firstAfter(tags, e.start), from = e.start;
  if (!(tags[i]?.start < e.end)) return [e];
  const out = [];
  for (; ; i++) {
    const t = tags[i]?.start < e.end ? tags[i] : null, part = e.value.slice(from - e.start, (t ? Math.max(t.start, from) : e.end) - e.start);
    const word = part.match(/[\p{L}\p{N}](?:.*[\p{L}\p{N}])?/su);
    if (word && word[0].length >= (e.sure ? 2 : 4)) out.push({ ...e, start: from + word.index, end: from + word.index + word[0].length, value: word[0] });
    if (!t) return out;
    from = Math.max(from, t.end);
    if (from >= e.end) return out;
  }
}
/** In order, and joined where they overlap; the longest names the type, and the title of a column before a guess. parts: what was joined. paid: it can be an amount of pay too. */
function join(list, text) {
  const out = [];
  for (const e of [...list].sort((a, b) => a.start - b.start || b.end - a.end || (a.type === "AMOUNT") - (b.type === "AMOUNT") || !!b.sure - !!a.sure)) {
    const last = out.at(-1);
    if (!last || e.start >= last.end) { out.push({ ...e, size: e.end - e.start }); continue; }
    if (e.value !== last.value) (last.parts ??= [{ type: last.type, value: last.value }]).push({ type: e.type, value: e.value });
    if (e.type === "AMOUNT" || last.type === "AMOUNT") last.paid = true;
    if (e.type !== "AMOUNT" && (last.type === "AMOUNT" || e.end - e.start > last.size)) { last.type = e.type; last.size = e.end - e.start; }
    if (e.end > last.end) { last.end = e.end; last.value = text.slice(last.start, last.end); }
  }
  return out;
}

/**
 * What the user wants hidden, in order and without overlaps. tags: the placeholders to leave alone. allowed: values the user let
 * through. known: an index of values hidden before. ready: findings made earlier, when the text was read in slices (see scanLong).
 * tables: false, true, or a function that knows where the cells are (see core/document.js).
 */
function pieces(text, { settings = {}, tags = [], allowed = new Set(), known = null, tables = true, ready = null } = {}) {
  const shown = [...allowed], again = new DM.reading.Again(), plain = without(text, tags, "\u25a1");
  const own = (list) => (tags.length ? list.map((e) => ({ ...e, value: text.slice(e.start, e.end) })) : list);
  const keep = (list) => list.filter((e) => wanted(plain, e, settings)).map(untitled).flatMap((e) => around(tags, e)).filter((e) => !shown.some((v) => (e.type === "AMOUNT" ? v === e.value : v.includes(e.value))));
  const found = ready ?? own(DM.reading.findings(plain, settings.terms));
  const out = ready ? [...ready] : keep(found);
  const add = (list) => { for (const e of keep(list)) out.push(e); };   // not push(...list): a big file has more findings than a call takes arguments
  if ((settings.categories?.salary ?? DEFAULTS.salary) && typeof tables !== "function") add(own(DM.reading.earned(plain)));   // the cells of a document are read by core/document.js
  if (tables) add(typeof tables === "function" ? tables(text, found) : own(DM.reading.inTables(without(text, tags, "7"), found)));   // the title says what it is: no second thoughts about code
  for (const e of out) again.add(e.type, e.value);
  for (const index of [again, known]) if (index) add([...index.in(text)].map((e) => ({ ...e, sure: true })));
  return join(out, text);
}
const detect = (text, settings = {}) => pieces(text, { settings });

/**
 * "[NAME_KQT1] Haddad", typed after "Karim" was hidden: is what stands beside the tag of a name the rest of it? The detector is asked
 * about someone else's name in its place, never about the hidden one: which words it takes says something about what it reads, and a
 * page can try a thousand words beside a tag. All this gives away is the alphabet of the name, and whether it is one word.
 */
const BESIDE = [/(?:[\p{L}'’\-]{2,30}[ \u00a0]){1,2}$/u, /^(?:[ \u00a0][\p{L}'’\-]{2,30}){1,2}/u];
function grown(box, tag, value) {
  const [before, after] = [BESIDE[0].exec(box.slice(Math.max(0, tag.start - 62), tag.start))?.[0] ?? "", BESIDE[1].exec(box.slice(tag.end, tag.end + 62))?.[0] ?? ""];
  if (!before && !after) return null;
  const full = /\S\s+\S/.test(value) && !/^.(?:بن|ابن|بنت|ben|bin|ibn|bint|de|van|von) /iu.test(after), name = /\p{Script=Arabic}/u.test(value) ? (full ? "كريم حداد" : "كريم") : full ? "Karim Haddad" : "Karim";
  const from = before.length, to = from + name.length;
  const whole = DM.reading.findings(before + name + after).map((e) => (e.type === "PER" ? untitled(e) : e)).find((e) => e.type === "PER" && e.start <= from && e.end >= to && (e.start < from || e.end > to));
  return whole ? { type: "PER", start: tag.start - from + whole.start, end: tag.end + whole.end - to, sure: true } : null;
}
/**
 * Whether a value is one we hid before shows in what happens to it: it gets its old tag, and it is hidden without its label too. A page
 * could fill its box or the clipboard with a hundred thousand guesses and wait for the next Enter or paste, or list the guesses first and
 * wait for the value itself. So everything that is compared with the vault, in a box, a paste or a file, is counted here: the words of the
 * text, however they are parted, and the values that get a tag, by kind. What is spent comes back slowly. When there is not enough left:
 *   - words: values hidden before are found only as any others would be, not because they come back
 *   - values: this text gets tags of its own, the same words the same one, and no later text gets them
 * The user's private words are hidden however long the text is: whether they are found is not counted.
 */
// At once, and how much comes back in a second. Past WORDS a password that comes back alone goes out, so ordinary use must never get there;
// a list of every eight-digit number is nine thousand times as long. Past VALUES a value is hidden all the same, now and when it comes back, only its placeholder is a new one each time.
const WORDS = 10000, VALUES = 300, BACK = { words: 10 };
const runs = (text) => without(text, findTags(text), " ").match(/[\p{L}\p{N}]+|[^\p{L}\p{N}\s]{4,}/gu)?.length ?? 0;
const linesOf = (text) => [...new Set(text.split(/[\r\n]+/).map((p) => p.replace(/\s+/g, " ").trim()))];
class Meter {
  constructor(now = () => Date.now()) { this.now = now; this.left = new Map(); this.paid = new Map(); this.last = null; this.onTake = null; }
  take(kind, n, most) {
    const now = this.now(), old = this.left.get(kind) ?? { n: most, at: now }, there = Math.min(most, old.n + (Math.max(0, now - old.at) / 1000) * (BACK[kind] ?? 1)), enough = n <= there;
    this.left.set(kind, { n: enough ? there - n : there, at: now });
    if (enough && n) this.onTake?.([...this.left].map(([k, v]) => [k, v.n, v.at]));
    return enough;
  }
  /** What was left before a reload; what was spent since then comes off it. */
  merge(entries) {
    for (const [kind, n, at] of entries) {
      const most = kind === "words" ? WORDS : VALUES, now = this.left.get(kind);
      if (Number.isFinite(n) && Number.isFinite(at)) this.left.set(kind, { n: Math.max(0, n - (now ? most - now.n : 0)), at });
    }
  }
  /** May the words of this text be compared? A line that was compared before, in a paste for one, is not counted again: no value reaches over its end. */
  words(text) {
    if (this.last?.text === text && (this.last.yes || this.now() - this.last.at < 5000)) return this.last.yes;   // one press looks at the box several times
    const parts = linesOf(text), cost = parts.filter((p) => !this.paid.has(p)).reduce((n, p) => n + runs(p), 0);
    this.last = { text, yes: this.take("words", cost, WORDS), at: this.now() };
    return this.last.yes;
  }
  /** Lines to remember, as they are after hiding: what a paste held before that is no business of the page. The last ones only: a page could try them again on every value that comes later. */
  knows(text) {
    this.last = { text, yes: true };
    for (const p of linesOf(text)) { this.paid.delete(p); this.paid.set(p, runs(p)); }
    let all = 0;
    for (const n of this.paid.values()) all += n;
    for (const [p, n] of this.paid) { if (all <= WORDS && this.paid.size <= 5000) break; this.paid.delete(p); all -= n; }
  }
  /** (type, value, written) => tag, for the values of one text. written: as it stands there, with a tag in it perhaps; how many there are must not depend on whose name is behind it. */
  tags(vault, list) {
    const kinds = new Map(), fresh = new Map(), name = (type) => KIND[type]?.[0];
    for (const e of list) kinds.set(name(e.type), (kinds.get(name(e.type)) ?? new Set()).add(e.written));
    const own = new Set([...kinds].filter(([kind, values]) => !this.take(kind, values.size, VALUES)).map(([kind]) => kind));
    return (type, value, written) => vault.tagFor(type, value, own.has(name(type)) ? fresh : null, written);
  }
}

/**
 * Compare the box with what it should hold. The detector reads the box as it stands, with the tags in it, and never what is behind them.
 *
 * items: everything hidden or about to be, in order: { tag, type, category, value, hidden, start, end } (offsets in `box`)
 * edits: the replacements still to make: { start, end, from, to }
 * real: the text with the values of this page back in it. boxAt, realAt: a place in the box as a place in it, and back.
 * commit = false only looks: a value being typed gets no placeholder yet (tag and `to` stay null).
 * meter: counts what is compared with the vault (see Meter); null: no limit.
 */
function plan(box, vault, allowed = new Set(), settings = {}, commit = true, meter = null) {
  const compared = !meter || meter.words(box);
  const spans = [];   // the box cut in pieces, with their place in the real text
  let real = "", at = 0;
  const add = (b0, b1, text, more) => { spans.push({ b0, b1, start: b0, end: b1, r0: real.length, r1: (real += text).length, ...more }); at = b1; };
  for (const t of vault.known(box, true)) {
    if (t.start > at) add(at, t.start, box.slice(at, t.start));
    const v = vault.byTag.get(t.tag);
    add(t.start, t.end, v.value, { tag: t.tag, v });
  }
  if (at < box.length) add(at, box.length, box.slice(at));
  const mine = spans.filter((s) => s.tag);   // a tag of another page load, or one broken while editing, is not ours to fill in
  const realAt = (b, isEnd = true) => { const s = spans.find((x) => (isEnd ? b <= x.b1 : b < x.b1)); return !s ? real.length : s.tag ? (b === s.b0 ? s.r0 : s.r1) : s.r0 + (b - s.b0); };

  let found = pieces(box, { settings, tags: findTags(box), allowed, known: compared && settings.repeats !== false ? vault.repeats() : null, tables: settings.tables !== false });
  const longer = settings.categories?.name === false ? [] : mine.filter((s) => s.v.type === "PER").map((s) => grown(box, s, s.v.value)).filter(Boolean);
  if (longer.length) found = join(found.concat(longer.map((e) => ({ ...e, value: box.slice(e.start, e.end) }))), box);

  const items = [], edits = [], covered = new Set();
  found = found.map((f) => ({ ...f, value: real.slice(realAt(f.start, false), realAt(f.end)), written: box.slice(f.start, f.end) }));
  const tagOf = !commit ? () => null : meter ? meter.tags(vault, found) : (type, value) => vault.tagFor(type, value);
  for (const f of found) {
    for (let i = firstAfter(mine, f.start); mine[i]?.start < f.end; i++) covered.add(mine[i]);
    const { start, end, value, written: from } = f, tag = tagOf(f.type, value, from);
    if (commit && compared && value === from) for (const p of f.parts ?? []) vault.repeats().add(p.type, p.value);   // "BK445566" inside a longer find comes back alone
    items.push({ tag, type: f.type, value, hidden: false, start, end });
    edits.push({ start, end, from, to: tag });
  }
  // hidden by hand, or hidden earlier in a sentence that has changed since: stays hidden
  for (const s of spans) if (s.tag && !covered.has(s)) items.push({ tag: s.tag, type: s.v.type, value: s.v.value, hidden: true, start: s.b0, end: s.b1 });
  items.sort((a, b) => a.start - b.start);
  for (const i of items) i.category = categoryOf(i);
  if (meter && compared && commit) meter.knows(apply(box, edits));
  /** The place in the box that stands for a place in the real text: with realAt, it keeps the caret where it was. */
  const boxAt = (r) => { const s = spans.find((x) => r <= x.r1); return !s ? box.length : s.tag ? (r === s.r0 ? s.b0 : s.b1) : s.b0 + (r - s.r0); };
  return { items, edits, real, boxAt, realAt, compared };
}

function apply(box, edits) {
  let out = "", at = 0;
  for (const e of edits) { out += box.slice(at, e.start) + e.to; at = e.end; }
  return out + box.slice(at);
}

/**
 * A long text, such as a file, in slices, so that the page never freezes. Each slice is read with some text on both sides, and
 * never cut inside a value. pause() is awaited between slices. Tags are only given out when mask() is called.
 * What needs the whole text comes last: the titles of a table's columns, and values that come back further on.
 */
async function scanLong(text, vault, allowed, settings, pause = async () => {}, slice = 12000, margin = 600, meter = null, tables = true) {
  const compared = !meter || meter.words(text);   // the slices find no salaries: like a table, they need the whole text
  let items = [];
  const tags = findTags(text);   // those of another page load too
  for (let at = 0; at < text.length; ) {
    const from = Math.max(0, at - margin), to = Math.min(text.length, at + slice + margin);
    const found = plan(text.slice(from, to), vault, allowed, { ...settings, categories: { ...settings.categories, salary: false }, tables: false, repeats: compared && settings.repeats !== false }, false).items.map((i) => ({ ...i, start: i.start + from, end: i.end + from }));
    let cut = Math.min(text.length, at + slice);
    for (let across; cut < text.length && (across = found.find((i) => i.start < cut && cut < i.end) ?? tags[firstAfter(tags, cut)]) && across.start < cut; ) {
      if (across.start <= at) { cut = across.end; break; }
      cut = across.start;
    }
    for (const i of found) {
      const start = Math.max(i.start, at), end = Math.min(i.end, cut);
      if (start < end) items.push({ ...i, value: i.hidden || (start === i.start && end === i.end) ? i.value : text.slice(start, end), start, end });
    }
    at = cut;
    await pause();
  }
  const hidden = items.filter((i) => i.hidden), rest = pieces(text, { settings, tags, allowed, known: compared ? vault.repeats() : null, ready: items.filter((i) => !i.hidden), tables });
  await pause();
  const real = (e) => vault.restore(text.slice(e.start, e.end), true).map((p) => p.text).join("");   // a file can hold our own tags: "[NAME_KQT1] Ben Salah" stands for the whole name
  items = hidden.concat(rest.map((e) => ({ ...e, value: real(e), hidden: false, category: categoryOf(e) }))).sort((a, b) => a.start - b.start);
  const edits = () => { const list = items.filter((i) => !i.hidden).map((i) => ({ ...i, written: text.slice(i.start, i.end) })), tagOf = meter ? meter.tags(vault, list) : (type, value) => vault.tagFor(type, value); return list.map((i) => ({ ...i, to: tagOf(i.type, i.value, i.written) })); };
  return { items, compared, edits, mask: () => apply(text, edits()) };
}

DM.plan = { DEFAULTS, plan, apply, detect, categoryOf, untitled, scanLong, Meter };
})();
