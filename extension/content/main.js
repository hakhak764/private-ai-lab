// SPDX-License-Identifier: MIT
// The guard on the page: watches the message box, hides private values when the user pastes or sends, and shows its state.
//
// Rule of this file: when in doubt, the message does not go. If the text can't be read, checked or changed, sending is stopped
// and the user is told.
"use strict";
(() => {
const DM = globalThis.DataMuzzle;
const site = DM.sites.find(location.hostname, location.pathname);
const samePage = () => !!DM.sites.find(location.hostname, location.pathname);
if (!site || window.top !== window || DM.running) return;
DM.running = true;

const { strings: { t }, editor: { boxOf, findBox, wrap } } = DM;
const vault = new DM.Vault();
const allowed = new Set();        // values the user chose to show, for this page only
const handHidden = new Set();     // words the user selected and hid, for this page only
let settings = DM.settings.clean({});
let box = null;                   // { el, ed, exact }
let seen = { items: [], edits: [] };
let failure = null;               // the last reason the text could not be checked
let resending = false;            // true only while we fire the site's own send event again, on checked text
let busy = false;                 // hiding is under way: further presses of Enter or Send wait
let maskedAt = -1e9, doneUntil = 0, doneCount = 0;
let panel = null, panelView = "message", pendingFile = null, readReply = null;

const on = () => settings.off[site.hosts[0]] !== true && samePage();
const vars = () => ({ site: site.name });
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const active = () => ({ ...settings, terms: [...settings.terms, ...handHidden] });

// ================================================================ checking the box

/** What the box holds that should be hidden. Throws when the box can't be read. */
function look(ed, commit = false) { const text = ed.read(); return DM.plan.plan(text, vault, allowed, active(), commit, meter); }

const meter = new DM.plan.Meter();   // how much may still be compared with what was hidden before

/**
 * The page can see whether we stop an event of its own, underline a word or count one more value. So for anything its scripts
 * can set off, the answer must not depend on what is secret: the values behind the tags and the user's private words. Otherwise
 * a page could write guesses in a box and watch which ones we react to. This check knows neither.
 */
const nobody = new DM.Vault();   // always empty
function lookAsStranger(ed, words = []) { return DM.plan.plan(ed.read(), nobody, allowed, { ...settings, terms: words }, false); }

let touched = -1e9, lastText = "", own = false;   // own: the text came from the user's hands, so their private words are marked in it
function survey() {
  const text = box.ed.read();
  if (text !== lastText) { own = performance.now() - touched < 800; lastText = text; }
  const p = lookAsStranger(box.ed, own ? active().terms : []);
  const known = vault.known(text, true).map((k) => { const v = vault.byTag.get(k.tag); return { tag: k.tag, type: v.type, value: v.value, hidden: true, start: k.start, end: k.end, category: DM.plan.categoryOf(v) }; });
  return { ...p, items: [...p.items, ...known].sort((a, b) => a.start - b.start) };
}

function refresh() {
  if (!overlay) return;
  if (!on()) { seen = { items: [], edits: [] }; mark([]); overlay.set("off"); overlay.place(box?.el); return report("off"); }
  if (!box?.el.isConnected || !DM.editor.visible(box.el)) adopt(findBox(site));
  if (rebuilt) blind = true;
  if (!box) { seen = { items: [], edits: [] }; mark([]); overlay.set(blind ? "blind" : "none"); overlay.place(null); return report(blind ? "blind" : "none"); }
  try { seen = survey(); failure = null; } catch (e) { failure = e; }
  if (failure || rebuilt) { overlay.set("blind"); overlay.place(box.el); return report("blind"); }
  watchEscape();
  mark(seen.items);
  const waiting = seen.items.filter((i) => !i.hidden).length, hidden = seen.items.length - waiting;
  if (waiting) overlay.set("busy", seen.items.length);
  else if (hidden) overlay.set("done", hidden);
  else if (Date.now() < doneUntil) overlay.set("done", doneCount);
  else overlay.set("on");
  overlay.place(box.el);
  report(waiting || hidden ? "busy" : "on", seen.items.length);
  if (panel && panelView === "message") sendPanel();
}
/** The box went empty while it still held visible values: did the site send them some way we don't know? If so, say it. */
let open = { key: "", values: [], shown: 0 }, letGo = 0;
function watchEscape() {
  const values = seen.items.filter((i) => !i.hidden).map((i) => i.value), key = values.join("\n");
  if (key === open.key) return;
  const last = open;
  open = { key, values, shown: values.length ? replies?.count(values) ?? 0 : 0 };
  if (last.values.length && !values.length && !box.ed.read().trim() && Date.now() > letGo)
    setTimeout(() => { if ((replies?.count(last.values) ?? 0) > last.shown) overlay.alert("missed", vars(), [["alert.close"]], { bad: true }); }, 900);
}
let refreshTimer = null, due = Infinity;
function soon(ms = 160) {   // an earlier refresh already on its way will do: steady typing must not keep putting it off
  const at = performance.now() + ms;
  if (at >= due) return;
  clearTimeout(refreshTimer);
  due = at;
  refreshTimer = setTimeout(() => { due = Infinity; refresh(); }, ms);
}

function adopt(found) {
  if (found?.el === box?.el) return;
  box = found && { ...found, ed: wrap(found.el) };
  boxWatch.disconnect();
  if (box) boxWatch.observe(box.el, { childList: true, subtree: true, characterData: true });
}
const boxWatch = new MutationObserver(() => soon());   // changes the site's own script makes fire no input event

function mark(items) {   // underline what will be hidden, tint what is
  if (!globalThis.CSS?.highlights) return;
  const ranges = box && items.length ? box.ed.ranges(items.filter((i) => !i.hidden)) : [];
  ranges.length ? CSS.highlights.set("datamuzzle-pending", new Highlight(...ranges)) : CSS.highlights.delete("datamuzzle-pending");
}

let lastReport = "";
function report(state, n = 0) {
  const key = `${state}:${n}`;
  if (key !== lastReport) { lastReport = key; toWorker({ type: "state", state, n }); }
}

// ================================================================ hiding

const squash = (s) => s.replace(/[\s\ufffc\u200b\ufeff]+/g, "");
/** Put a placeholder in the place of a word that is still open on the keyboard, and the keyboard writes over it. Leaving the box for a moment closes the word. */
async function closeWord(el) {
  if (!composing) return;
  el.blur();
  for (let i = 0; i < 15 && composing; i++) await wait(20);
  composing = false;
  el.focus({ preventScroll: true });
}
/** Hide everything, let the site's editor settle, and check its text again. Resolves to true only when the box is clean. */
async function hideAll(ed) {
  if (!DM.editor.onScreen(ed.el, overlay?.host)) return false;   // a page can keep a box of its own out of sight and ask about it
  await closeWord(ed.el);
  const raw = ed.read(), first = look(ed, true), wanted = DM.plan.apply(raw, first.edits).trimEnd(), before = squash(first.real), caret = ed.caret(), at = caret === null ? null : first.realAt(caret);
  if (first.edits.length) stood = first.edits.map((e) => e.from);
  for (let now = first, pass = 0; pass < 4; pass++) {
    for (const e of [...now.edits].reverse()) {   // the last one first, so that everything before it stays where it was
      if (ed.read().slice(e.start, e.end) !== e.from) break;   // the editor changed the text meanwhile: look again
      ed.replace(e.start, e.end, e.from, e.to);
      maskedAt = touched = performance.now();
      await wait(0);                                // Lexical applies a change after our turn: give it one before the next
    }
    await wait(SETTLE + pass * 50);                  // the editor may redraw the box from its own copy: only what survives that counts
    now = look(ed, true);
    if (first.compared && !now.compared) return false;   // the box has changed so much meanwhile that it can't be checked in full any more
    if (now.edits.length) continue;
    if (squash(now.real) !== before) return false;   // the same message, nothing lost or doubled
    if (first.edits.length) ed.setCaret(at === null || ed.read().trimEnd() !== wanted ? Infinity : now.boxAt(at));   // where the user left it; after any other change of the page's, it would say how long the value is
    return true;
  }
  return false;
}
let stood = [];   // what stood in the box for the page to read when it was hidden last

const SETTLE = 45;
const settled = () => performance.now() - maskedAt > SETTLE;
const again = (fn) => { resending = true; try { fn(); } finally { resending = false; } };

/**
 * resend(el) fires the site's own event again. press: { button, sure } when it was a button; sure = false when it may be any
 * button beside the box: it always gets its press, and nothing is said about sending.
 */
async function hideAndSend(target, resend, press = {}) {
  if (busy) return;
  busy = true;
  const mine = ++sends;
  try { await hideThenSend(target, resend, press); } catch (e) { failure = e; stopped(target, resend, press); } finally { if (mine === sends) busy = false; }   // the next message may be on its way by now
}
let sends = 0;
async function hideThenSend(target, resend, press, round = 0) {
  const { button, sure = true } = press;
  const ed = wrap(target);
  let clean = false;
  const n = (() => { try { const p = look(ed); if (!p.compared && vault.byTag.size) tooLong(); return p.items.length; } catch { return 0; } })();
  try { clean = await hideAll(ed); } catch { clean = false; }
  soon(0);
  if (!clean) return stopped(target, resend, press);
  // the site may have put a new box in the place of this one meanwhile: what goes out is what the new one holds
  const now = target.isConnected ? target : (button?.isConnected && nearestBox(button)) || findBox(site)?.el;
  if (now !== target) return now && round < 2 ? hideThenSend(now, resend, press, round + 1) : stopped(now ?? target, resend, press);
  celebrate(n);
  if (sure && settings.send === "review") { overlay.alert("review", vars(), [["alert.close"]], { body: false, ms: 6000 }); return; }
  // Only values the page could read anyway: an alarm about any other would tell it, in a text full of guesses, that one is right.
  const before = ed.read(), sent = stood, shown = replies?.count(sent) ?? 0;
  stood = [];
  again(() => resend(target));
  busy = false;
  await wait(1800);
  // the site did not take our signal: the text is clean, so the user's own key press will do
  if (sure && target.isConnected && ed.read() === before && before) overlay.alert("ready", vars(), [], { body: false, ms: 6000 });
  // last check: did a value that stood in the box turn up in the conversation all the same?
  else if ((replies?.count(sent) ?? 0) > shown) overlay.alert("leak", vars(), [["alert.close"]], { bad: true });
}

function stopped(target, resend, press) {
  overlay.alert("stopped", vars(), [
    ["alert.retry", () => hideAndSend(target, resend, press), true],
    ["alert.sendAnyway", () => { letGo = Date.now() + 6000; again(() => resend(target)); }],
    ["alert.close"]], { bad: true });
}

function celebrate(n) {
  doneCount = n; doneUntil = Date.now() + 6000;
  overlay.set("done", n); overlay.snap();
  setTimeout(() => soon(0), 6100);
}

// ================================================================ events, caught before the site sees them

const stop = (e) => { e.preventDefault(); e.stopImmediatePropagation(); };
/**
 * Hiding answers with a tag, and the same value gets the same tag. So it only starts when the person asks for it, on a box they
 * can see: a page that could start it could try out names and numbers until it meets a tag it knows. A form that is submitted
 * may be the script's doing even when the event reads as trusted. So may a click, which a browser can make from another one (a label
 * and its button): it counts once, right after a mouse button, a finger, Enter or Space went down on that very place.
 */
let down = { at: -1e9, on: [], kind: "mouse" };   // when that was, what was under it, from the inside out, and with what (mouse, touch, pen)
const clicked = new WeakSet();            // the clicks that followed
const byHand = (e) => e.isTrusted && e.type !== "submit" && (e.type !== "click" || clicked.has(e));
const typing = (el) => !!boxOf(el) || (el instanceof HTMLInputElement && !/^(?:button|submit|reset|checkbox|radio|image)$/.test(el.type));   // a space in a text presses nothing
function notePress(e) {
  if (!e.isTrusted) return;
  const now = performance.now();
  if (e.type === "pointerdown" || (e.type === "keydown" && (e.key === "Enter" || e.key === " ") && !typing(e.composedPath()[0]))) down = { at: now, on: e.composedPath(), kind: e.pointerType || "mouse" };
  else if (e.type === "click") { if (now - down.at < 5000 && down.on.includes(e.composedPath()[0])) clicked.add(e); down = { ...down, at: -1e9, on: [] }; }
}
let gesture = { at: -1e9, used: true };   // the last real press that may send: Enter in the message box, or a click on a button
/** Does this box hold something still visible that should be hidden? A box that can't be checked counts as yes. */
function unsafe(el, e) {
  try {
    failure = null;
    let full = byHand(e);
    if (!full && !gesture.used && performance.now() - gesture.at < 1000) full = gesture.used = true;   // the site's own way of sending, after a press we did not recognise: one full check, and only to stop it
    // Even then the answer says no more than the underlines do: nothing about values hidden earlier, or a page could try out its guesses.
    const p = byHand(e) ? look(wrap(el)) : null;
    if (p && !p.compared && vault.byTag.size) tooLong();
    return (p ?? lookAsStranger(wrap(el), full && el === box?.el && own ? active().terms : [])).edits.length > 0;
  } catch (err) { failure = err; return true; }
}
const tooLong = () => overlay.alert("long", vars(), [["alert.close"]], { ms: 9000 });   // it depends on how long the text is, and says nothing about what is in it
function hold(e, el, resend, press) { stop(e); byHand(e) ? hideAndSend(el, resend, press) : stopped(el, resend, press); }

function onKey(e) {
  if (!on() || overlay.owns(e)) return;
  const el = boxOf(e.composedPath()[0]);
  if (!el) return noticeBlind(e);
  const { ctrlKey, metaKey, altKey, shiftKey } = e;
  if (e.key === "Enter" && e.isTrusted) entered = performance.now();
  if (e.key !== "Enter" || e.isComposing || e.keyCode === 229 || (shiftKey && !ctrlKey && !metaKey && !altKey)) return;   // Shift+Enter is a new line everywhere
  if (resending) return;
  if (busy || pressed) { heldEnter = true; return stop(e); }
  if (!unsafe(el, e) && settled()) return;
  heldEnter = e.isTrusted;
  hold(e, el, enterAgain(e.composedPath()[0], { ctrlKey, metaKey, altKey, shiftKey }));
}
const enterAgain = (target, keys = {}) => (box) => {
  const to = target.isConnected && box.contains(target) ? target : box;
  const fire = (type) => to.dispatchEvent(new KeyboardEvent(type, { key: "Enter", code: "Enter", keyCode: 13, which: 13, ...keys, bubbles: true, cancelable: true, composed: true }));
  if (fire("keydown") && !(keys.ctrlKey || keys.metaKey || keys.altKey)) document.execCommand("insertLineBreak");   // nobody took it: here Enter is a new line
  fire("keypress"); fire("keyup");
};

/**
 * A phone's keyboard keeps the last word open until the next space. Enter on an open word is no key press then: the word is written
 * once more with a line break at its end, and sites that know this send the message. So the site is told later, and of the word
 * alone: the break is taken out, the word is closed the way the browser does it, the box is hidden, and Enter is given again as a key.
 */
let composing = false, brokenOff = null;   // brokenOff: the box whose Enter is being held
/** Is this the word with its break? Asked at each of its events: a keyboard may also correct the word, and the text is the old one until "input". */
function noteBreak(e) {
  if (brokenOff || !(e.isTrusted || busy) || !on() || overlay.owns(e) || resending || !/[\r\n]$/.test(e.data ?? "")) return;
  const target = e.composedPath()[0], el = boxOf(target);
  if (!el || !(busy || pressed || unsafe(el, e) || !settled())) return;
  const held = brokenOff = { el, target, word: e.data.replace(/[\r\n]+$/, ""), ended: false };
  setTimeout(() => { if (brokenOff === held) breakOff(); }, 400);   // a keyboard that writes the break and leaves the word open
}
/** Our own edits fire trusted events too. Those must get through, or the site's copy of the text keeps the real values. */
const holds = (e) => !!brokenOff && e.isTrusted && !DM.editor.writing;
function onCompose(e) {
  const end = e.type === "compositionend";
  if (!e.isTrusted && !end) return;   // Chromium's own end reads as made by a script
  composing = !end;
  if (e.type === "compositionstart") { if (brokenOff) breakOff(); return; }
  noteBreak(e);
  if (!brokenOff) return;
  e.stopImmediatePropagation();
  if (end && !brokenOff.ended) { brokenOff.ended = true; setTimeout((held) => { if (brokenOff === held) breakOff(); }, 0, brokenOff); }   // Firefox has one more "input" to give, in this same turn
}
function breakOff() {
  const { el, target, word, ended } = brokenOff, said = { data: word, bubbles: true, composed: true };
  brokenOff = null;
  try { wrap(el).dropBreak(); } catch (err) { failure = err; }
  if (ended) {
    target.dispatchEvent(new CompositionEvent("compositionend", said));
    target.dispatchEvent(new InputEvent("input", { ...said, inputType: "insertCompositionText" }));
  }
  if (!busy && !pressed) hideAndSend(el, enterAgain(target));
}
/** What reaches the box without a key we were told of: the clipboard that a phone keyboard has of its own, which writes its text in one go, and a new line. */
let entered = -1e9;   // when Enter last came as a key
function onBeforeInput(e) {
  if (holds(e)) return e.stopImmediatePropagation();
  if (!on() || !e.isTrusted || !e.cancelable || DM.editor.writing || resending || overlay.owns(e)) return;
  const el = boxOf(e.composedPath()[0]);
  if (!el) return;
  if (pasted(e)) putIn(e, el, e.data);
  else if (/^insert(?:Paragraph|LineBreak)$/.test(e.inputType) && performance.now() - entered > 1000 && (busy || pressed || unsafe(el, e) || !settled())) { stop(e); if (!busy && !pressed) hideAndSend(el, () => document.execCommand(e.inputType)); }
}
const pasted = (e) => navigator.maxTouchPoints > 0 && e.inputType === "insertText" && e.data?.length > 2;
/** Text that comes in one go: its private values are hidden before the site has it. Returns whether it was held back. */
function putIn(e, el, text, more = () => false) {
  const earlier = vault.byTag.size, p = DM.plan.plan(text, vault, allowed, active(), true, meter);
  if (!p.edits.length && !more()) return false;
  stop(e);                                          // the site never sees the real values
  if (!el) { overlay.alert("stopped", vars(), [["alert.close"]], { bad: true }); return true; }
  if (el !== boxOf(e.composedPath()[0])) { el.focus(); wrap(el).caretToEnd?.(); }
  wrap(el).insert(DM.plan.apply(text, p.edits));
  if (p.items.length) celebrate(p.items.length);
  if (!p.compared && earlier) tooLong();
  soon();
  return true;
}

// A site may send on key up, on mouse down or on touch rather than on click. While a press is being held, it sees none of these.
let heldEnter = false, heldPointer = false;
function onKeyUp(e) { if (heldEnter && e.isTrusted && e.key === "Enter") { heldEnter = false; stop(e); } }
function onHeldPointer(e) { if (heldPointer && e.isTrusted && !overlay.owns(e)) e.stopImmediatePropagation(); }

const SENDISH = /send|submit|envoy|soumettre|إرسال|ارسال|أرسل|ask\b|arrow-?up/i;
const NOT_SEND = /\b(?:attach\w*|upload\w*|add|files?|mic|microphone|voice|dictat\w*|models?|tools?|search|settings|menu|stop|cancel|joindre|fichiers?)\b|إرفاق|ملف|صوت/i;
/** The box a button sends, or null when it is not a send button; sure = false when it only may be one. */
function sendTarget(node) {
  if (!(node instanceof Element) || boxOf(node)) return null;
  const named = site.send && node.closest(site.send);
  const holds = (el) => (el && !el.querySelector("textarea, [contenteditable]:not([contenteditable=false])") ? el : null);   // what holds the message box is no button of it
  let button = named || holds(node.closest("button, [role=button], input[type=submit], input[type=button]")) || holds(node.closest("[class*=send i], [data-testid*=send i], [aria-label*=send i]"))
    || (getComputedStyle(node).cursor === "pointer" && !node.closest("a[href], label, [role=menuitem], [role=option]") ? node : null);
  while (button && !(button instanceof HTMLElement)) button = button.parentElement;   // an icon can't be pressed, what holds it can
  if (!button) return null;
  const near = nearestBox(button) ?? (named && box?.el.isConnected ? box.el : null);
  if (!near || button.contains(near) || (!named && !button.matches("button, input") && button.getBoundingClientRect().height > 200)) return null;   // a "button" around half the page would make every click a press of Send
  if (named) return { button, el: near, sure: true };
  const words = [button.getAttribute("aria-label"), button.getAttribute("data-testid"), button.id, button.title, button.innerText?.slice(0, 40)].join(" ");
  if (NOT_SEND.test(words.replace(/[-_]/g, " ")) && !SENDISH.test(button.getAttribute("aria-label") ?? "")) return null;
  const sure = (button.type === "submit" && !!button.form?.contains(near)) || SENDISH.test(words);
  // Any other button that touches the box may be Send, in a language or a form we don't know. Hiding too early does no harm.
  return sure || beside(button, near) ? { button, el: near, sure } : null;
}
function beside(button, el) {
  const a = button.getBoundingClientRect(), b = el.getBoundingClientRect(), gap = 90;
  return a.width < 260 && a.left < b.right + gap && a.right > b.left - gap && a.top < b.bottom + gap && a.bottom > b.top - 20;
}
/** The box that shares the closest container with this button: the main box, or the one opened to edit an old message. */
function nearestBox(button) {
  const above = (n) => n.parentElement ?? n.getRootNode().host;   // out of an open shadow root too
  for (let p = above(button), up = 0; p && up < 7; p = above(p), up++) {
    const found = [...p.querySelectorAll("textarea, [contenteditable=true], [contenteditable=''], [contenteditable=plaintext-only]")].map(boxOf).filter((x) => x && DM.editor.visible(x));
    if (found.length) return found.at(-1);
  }
  return null;
}

function onPress(e) {   // pointer goes down on Send: hide now, so that the click that follows finds clean text
  if (!on() || overlay.owns(e) || !e.isTrusted || e.button) return;
  const hit = sendTarget(e.composedPath()[0]);
  const bad = !!hit && unsafe(hit.el, e);
  heldPointer = !!hit && (busy || !!pressed || bad);
  if (heldPointer) e.stopImmediatePropagation();
  if (bad && !busy && !pressed && settings.send === "auto" && !failure && DM.editor.onScreen(hit.el)) {
    const ed = wrap(hit.el), n = look(ed).items.length;
    pressed = hideAll(ed).then((ok) => { if (ok) celebrate(n); return ok; }, () => false).finally(() => { pressed = null; });
  }
}
let pressed = null;   // hiding that began when the pointer went down
function onClick(e) {
  if (!on() || overlay.owns(e) || resending) return;
  const held = heldPointer;
  heldPointer = false;
  const hit = sendTarget(e.composedPath()[0]);
  if (!hit) return;
  if (busy) return stop(e);
  if (!pressed && !held && !unsafe(hit.el, e) && settled()) return;   // clean, and the editor has had time to follow
  const resend = () => (held ? pressAgain(hit.button) : hit.button.click());
  if (!pressed) return hold(e, hit.el, resend, hit);
  stop(e);
  pressed.then(() => hideAndSend(hit.el, resend, hit));
}
/** The whole press, for a site that saw none of it: some act on pointer or mouse down, not on click. */
function pressAgain(button) {
  const r = button.getBoundingClientRect(), init = { bubbles: true, cancelable: true, composed: true, clientX: r.x + r.width / 2, clientY: r.y + r.height / 2 };
  const fire = (type) => button.dispatchEvent(new (type[0] === "p" ? PointerEvent : MouseEvent)(type, { ...init, buttons: type.endsWith("down") ? 1 : 0, ...(type[0] === "p" ? { pointerId: 1, pointerType: down.kind, isPrimary: true } : {}) }));
  if (down.kind === "touch" && globalThis.TouchEvent) {   // a finger: the mouse events and the click follow only when the site did not take the touch
    const finger = new Touch({ identifier: 1, target: button, clientX: init.clientX, clientY: init.clientY });
    const touch = (type, on) => button.dispatchEvent(new TouchEvent(type, { bubbles: true, cancelable: true, composed: true, touches: on, targetTouches: on, changedTouches: [finger] }));
    fire("pointerdown");
    let left = touch("touchstart", [finger]);
    fire("pointerup");
    left = touch("touchend", []) && left;
    if (!left) return;
    fire("mousedown"); fire("mouseup");
  } else for (const type of ["pointerdown", "mousedown", "pointerup", "mouseup"]) fire(type);
  button.click();
}
function onSubmit(e) {
  if (!on() || resending) return;
  const form = e.composedPath()[0];
  const boxes = form instanceof HTMLFormElement ? [...form.querySelectorAll("textarea, [contenteditable=true]")].map(boxOf).filter(Boolean) : [];
  if (!boxes.length) return;
  const el = boxes.find((x) => unsafe(x, e)), resend = () => form.requestSubmit();
  if (el) return hold(e, el, resend);
  if (settled()) return;
  stop(e);
  if (!busy) setTimeout(() => again(resend), SETTLE);
}

const PLAIN = /^(?:class|id|style|width|height|dir|lang|align|valign|color|face|size|border|cellpadding|cellspacing|colspan|rowspan|target|rel|role|type|tabindex|xmlns.*)$/i;   // says how the text looks
/** Formatted text taken apart: the words it shows, the web links in it, and what else it carries. DOMParser runs and loads nothing. */
function takeApart(html) {
  const doc = new DOMParser().parseFromString(html, "text/html"), links = [], rest = [];
  for (const n of doc.querySelectorAll("*")) for (const { name, value } of n.attributes) {
    if (PLAIN.test(name) || !value) continue;
    let v = value;
    try { v = decodeURIComponent(v); } catch { /* as it is */ }
    (/^https?:/i.test(v) ? links : rest).push(v);
  }
  const unseen = doc.createTreeWalker(doc, NodeFilter.SHOW_COMMENT);
  while (unseen.nextNode()) rest.push(unseen.currentNode.data);
  for (const n of doc.querySelectorAll("style, script, head, template, noscript")) { rest.push(n.textContent, n.content?.textContent ?? "", ...[...(n.content?.querySelectorAll("*") ?? [])].flatMap((x) => [...x.attributes].map((a) => a.value))); n.remove(); }
  for (const n of doc.querySelectorAll("td, th")) if (n.nextElementSibling) n.append("\t");   // a table keeps its columns: their titles say what is private
  for (const n of doc.querySelectorAll("br, p, div, li, tr, h1, h2, h3, h4, h5, h6")) n.append("\n");
  return { words: (doc.body?.textContent ?? "").replace(/\n{3,}/g, "\n\n").trim(), links: links.join("\n"), rest: rest.join("\n") };
}
/** Is there something private behind the visible words? A web address is full of long numbers: there, only mail addresses, keys and what the link itself names (wa.me/216..., ?cin=...) count. */
function carriesMore({ words, links, rest }) {
  if (links.length > 50000 || rest.length > 50000) return true;   // too much to check while the user waits
  const found = (text) => (text ? DM.plan.plan(text, nobody, allowed, active(), false).items.filter((i) => !i.hidden) : []);
  return found(rest).length > 0 || found(words).length > 0 || found(links).some((i) => i.type === "EMAIL" || i.type === "SECRET") || !DM.reading.inLinks(links).next().done;
}
function onPaste(e) {
  if (!on() || !e.isTrusted) return;
  const target = e.composedPath()[0], data = e.clipboardData;
  if (target instanceof HTMLInputElement) return void (data?.files.length && files.handle(e));   // a search field, a title: not a message, but a file goes to the site from there too
  const el = boxOf(target) ?? (box?.el.isConnected ? box.el : null);   // chat sites also take a paste made anywhere on the page
  let text = data?.getData("text/plain") ?? "";
  const html = data?.getData("text/html") ?? "";
  if (!text && (!html || data.files.length)) return void files.handle(e);   // a file or a copied picture
  const parts = html ? takeApart(html) : null;
  text ||= parts.words;
  // Only the plain text goes in. Copying from Excel or Word also puts a picture of the cells on the clipboard: left out too.
  if (!putIn(e, el, text, () => !!parts && carriesMore(parts))) { files.handle(e); soon(); }
}

// Typing that lands somewhere we can't read (a closed shadow root, another frame, a drawn box): say so, loudly.
let blind = false, blindKeys = [];
function noticeBlind(e) {
  if (!e.isTrusted || !(e.key?.length === 1 || e.keyCode === 229) || e.ctrlKey || e.metaKey || e.altKey) return;   // 229: a phone's keyboard does not say which letter
  const el = e.composedPath()[0];
  if (!(el instanceof HTMLElement) || el === document.body || el === document.documentElement || el.matches("input, button, select, a, [role=menu], [role=listbox], [role=button], [role=menuitem], [role=option]")) return;
  const custom = el.tagName.includes("-") || el.matches("canvas, iframe, object, embed, [role=textbox]") || !!DM.editor.shadowOf(el);
  if (!custom) return;
  const now = Date.now();
  blindKeys = [...blindKeys.filter((k) => now - k < 4000), now];
  if (blindKeys.length >= 3) goBlind();
}
function goBlind() {
  if (blind) return;
  blind = true;
  overlay.alert("blind", vars(), [["alert.close"]], { bad: true });
  soon(0);
}
/** The site keeps its message box in a frame of its own: keys typed there never pass through this page. */
function onBlur(e) {
  if (e.target !== window || !on()) return;
  setTimeout(() => {
    const f = document.activeElement, r = f instanceof HTMLIFrameElement && f.getBoundingClientRect();
    if (r && !box && r.width > Math.min(300, innerWidth * .7) && r.height > 60 && r.height < 320 && r.bottom > innerHeight * .6) goBlind();   // it sits where a message box sits
  }, 0);
}

// ================================================================ files

/** The name of a file goes to the site as well. "Fiche_paie-Mehdi.xlsx" is read as words. */
function checkName(name) {
  const [, stem, ext] = /^(.*?)(\.[^.]*)?$/s.exec(name), words = stem.replace(/[_\-.+]/g, " "), look = (commit) => DM.plan.plan(words, vault, allowed, active(), commit, meter);
  return { items: look(false).items, mask: () => { const p = look(true); return p.edits.length ? DM.plan.apply(words, p.edits) + (ext ?? "") : name; } };
}
/** A file too long to compare with what was hidden before is said to be so, as in a box. */
const told = async (read) => { const earlier = vault.byTag.size, found = await read(); if (!found.compared && earlier) tooLong(); return found; };
let asking = Promise.resolve();
const files = new DM.Files({
  check: (text) => told(() => DM.plan.scanLong(text, vault, allowed, active(), () => wait(0), undefined, undefined, meter)),
  checkName,
  async open(file) {
    const slow = setTimeout(() => overlay.alert("reading", {}, [], { body: false }), 700);   // without the file's name: the page can read our alerts, and has not got the file yet
    try { return await DM.documents.open(file, { home: overlay.layer, check: (doc) => told(() => DM.document.scan(doc, vault, allowed, active(), () => wait(0), meter)) }); }
    finally { clearTimeout(slow); overlay.hideAlert("reading"); }
  },
  ask: (file, { items = [], notes = [], kind = null, refused = null }) => asking = asking.then(() => new Promise((resolve) => {   // one question after the other: a second file waits for the first
    pendingFile = { name: file.name, items, notes, kind, refused, resolve: (c) => { pendingFile = null; resolve(c); } };
    openPanel("file");
  })),
  folder() { overlay.alert("folder", vars(), [["alert.close"]], { ms: 9000 }); },
  unread(list) { overlay.alert("unread", { ...vars(), file: list.slice(0, 3).map((f) => f.name).join(", ") + (list.length > 3 ? ` +${list.length - 3}` : "") }, [["alert.close"]], { ms: 9000 }); },
});
const onInput = (e) => { if (e.inputType === "insertCompositionText") noteBreak(e); if (holds(e)) e.stopImmediatePropagation(); else onFile(e); };
const onFile = (e) => { if (on()) files.handle(e); };

// ================================================================ the panel (an extension page in a frame)

/** Opened with a finger while the keyboard is up: let the keyboard go first, or the panel moves under the finger a moment later. */
let opening = false;
async function openPanelByHand(view) {
  const el = document.activeElement, screen = globalThis.visualViewport;
  if (opening) return;
  opening = true;
  if (down.kind === "touch" && screen && boxOf(el)) {
    const height = screen.height;
    el.blur();
    for (let i = 0; i < 12 && screen.height === height; i++) await wait(50);
    for (let last = 0; last !== screen.height; await wait(120)) last = screen.height;
  }
  opening = false;
  if (!pendingFile) openPanel(view);   // a question about a file came first
}
function openPanel(view) {
  panelView = view;
  if (dead()) return orphaned();
  ticket = crypto.randomUUID();
  overlay.openPanel(`${chrome.runtime.getURL("ui/panel.html")}#${ticket}`, view === "reply");
}
const MOST = 500;    // values listed in the panel
let ticket = null;   // lets in the one frame we just opened, once: the page could open a frame of its own at that address
function closePanel() { panel?.disconnect(); panel = null; overlay.closePanel(); if (pendingFile) pendingFile.resolve("cancel"); }

function tellSight() { try { panel?.postMessage({ type: "sight", yes: overlay.inSight === true }); } catch { panel = null; } }
function sendPanel() {
  if (!panel) return;
  const item = (i) => ({ tag: i.tag, category: i.category, value: i.value, hidden: i.hidden });
  const msg = { type: "view", view: panelView, site: site.name, key: site.hosts[0], on: on(), language: settings.language, dark: overlay.dark };
  if (panelView === "file" && pendingFile) {
    const { name: file, items, notes, kind, refused } = pendingFile, each = [...new Map(items.map((i) => [i.value, item(i)])).values()];
    Object.assign(msg, { file, n: items.length, items: each.slice(0, MOST), more: Math.max(0, each.length - MOST), notes, kind, refused });
  }
  else if (panelView === "reply") msg.reply = replies?.read(readReply ?? undefined) ?? [];
  else {
    const p = box && on() ? seen : { items: [] };
    msg.items = p.items.map(item);
    msg.allowed = box ? [...allowed].filter((v) => (p.real ?? "").includes(v)) : [];
    msg.preview = box && p.items.length ? preview(p) : [];
    msg.reply = replies?.read() ?? [];
  }
  try { panel.postMessage(msg); } catch { panel = null; }
}
/** The masked message in pieces, tags marked, without giving a tag to a value that is only being typed. */
function preview(p) {
  const text = box.ed.read(), out = [];
  let at = 0;
  for (const i of p.items) { out.push({ text: text.slice(at, i.start) }, { text: i.tag ?? t(`cat.${i.category}`), tag: true }); at = i.end; }
  out.push({ text: text.slice(at) });
  return out.filter((x) => x.text);
}

function onPanelMessage(m) {
  if (!m || typeof m !== "object") return;
  if (m.type === "size") overlay.sizePanel(Number(m.height) || 200);
  else if (m.type === "close") closePanel();
  else if (m.type === "look") overlay.look().then((yes) => { try { panel?.postMessage({ type: "looked", yes }); } catch { panel = null; } });
  else if (m.type === "file" && pendingFile && ["masked", "asIs", "cancel"].includes(m.choice)) { pendingFile.resolve(m.choice); closePanel(); }
  else if (m.type === "hideNow" && box) hideAll(box.ed).then((ok) => { ok ? celebrate(seen.items.length) : overlay.alert("stopped", vars(), [["alert.close"]], { bad: true }); soon(0); }, () => soon(0));
  else if (m.type === "show" && typeof m.value === "string") showValue(m.value);
  else if (m.type === "hide" && typeof m.value === "string") { allowed.delete(m.value); soon(0); }
}
/** The user lets the site see one value: put it back in the box and stop flagging it on this page. */
function showValue(value) {
  if (!box) return;
  allowed.add(value); handHidden.delete(value);
  for (const i of [...look(box.ed).items].reverse()) if (i.hidden && i.value === value) box.ed.replace(i.start, i.end, box.ed.read().slice(i.start, i.end), value);
  soon(60);
}

function hideSelection() {
  const word = box?.ed.selection().trim();
  if (!word || word.length > 300) return;
  handHidden.add(word); allowed.delete(word);
  hideAll(box.ed).then((ok) => { if (ok) celebrate(1); soon(0); }, () => soon(0));
}
function onSelection() { overlay.select.hidden = !(on() && box && (box.ed.selection().trim().length > 1)); if (!overlay.select.hidden) overlay.place(box.el); }

// ================================================================ the extension's own worker

const dead = () => { try { return !chrome.runtime?.id; } catch { return true; } };
function toWorker(msg) {
  if (dead()) { orphaned(); return Promise.resolve(null); }
  return chrome.runtime.sendMessage(msg).catch(() => null);
}
let toldReload = false;
function orphaned() {   // the extension was updated under this page: hiding still works, the panel needs a reload
  if (toldReload || !overlay) return;
  toldReload = true;
  overlay.alert("reload", vars(), [["alert.close"]], { ms: 15000 });
}

// ================================================================ start

let overlay = null, replies = null;
const GESTURES = new Set(["keydown", "pointerdown", "click", "paste"]);
const HANDLERS = { keydown: onKey, keyup: onKeyUp, blur: onBlur, pointerdown: onPress, click: onClick, submit: onSubmit, paste: onPaste, drop: onFile, input: onInput, change: onFile,
  compositionstart: onCompose, compositionupdate: onCompose, compositionend: onCompose, beforeinput: onBeforeInput };
for (const type of ["mousedown", "mouseup", "pointerup", "touchstart", "touchend"]) HANDLERS[type] = onHeldPointer;
function caught(e) {
  notePress(e);
  if (byHand(e) && GESTURES.has(e.type)) {
    const from = e.composedPath()[0], at = performance.now(), inBox = !!box && boxOf(from) === box.el;
    if (e.type === "keydown" ? e.key === "Enter" && inBox : e.type !== "paste" && from instanceof Element && !overlay?.owns(e) && from.closest("button, [role=button], input[type=submit]")) gesture = { at, used: false };
    if (e.type !== "click" && inBox) touched = at;
  }
  try { if (!overlay) startOverlay(); HANDLERS[e.type](e); } catch (err) { broken(e, err); }
}
/** Listeners go on window, in the capture phase, before any script of the page has run: ours are first in line. */
let heard = false, rebuilt = false;
const PING = "datamuzzle-ping", onPing = () => { heard = true; };
function listen() {
  for (const type in HANDLERS) window.addEventListener(type, caught, { capture: true, passive: HANDLERS[type] === onHeldPointer });
  window.addEventListener("toggle", (e) => overlay?.covered(e), true);   // something of the page opened above the panel
  window.addEventListener(PING, onPing, true);
}
listen();
/** document.open() takes every listener away. We come back, but behind the page's own: from then on it may read first, so say so. */
function stillFirst() {
  heard = false;
  window.dispatchEvent(new Event(PING));
  if (heard) return;
  listen();
  rebuilt = true;
  if (overlay) { goBlind(); soon(0); }
}
new MutationObserver(stillFirst).observe(document, { childList: true });

/** A fault of our own must not let a message through: what could send is stopped, and the user is told. */
function broken(e, err) {
  failure = err;
  if (resending || !on()) return;
  const target = e.composedPath()[0];
  let sends = e.type === "submit" || (e.type === "keydown" && e.key === "Enter" && !e.isComposing && !!boxOf(target)) || ((e.type === "paste" || (e.type === "beforeinput" && e.isTrusted && e.cancelable && pasted(e))) && !(target instanceof HTMLInputElement))
    || (["drop", "input", "change"].includes(e.type) && !!(target?.files ?? e.dataTransfer?.files)?.length);
  if (e.type === "click") { try { sends = !!sendTarget(target); } catch { sends = true; } }
  if (!sends) return;
  stop(e);
  overlay?.alert("stopped", vars(), [["alert.close"]], { bad: true });
}

function startOverlay() {
  if (overlay) return;
  overlay = new DM.Overlay({
    onOpen: () => (overlay.panelOpen ? closePanel() : openPanelByHand("message")),
    onHideSelection: hideSelection,
    onRead: () => { readReply = replies.latest; openPanelByHand("reply"); },
  });
  overlay.onEvicted = () => report("blind");
  overlay.onCovered = closePanel;
  overlay.onSight = tellSight;
  overlay.onMoved = () => { try { panel?.postMessage({ type: "moved" }); } catch { panel = null; } };
  overlay.language();
}

DM.settings.load().then(apply);
DM.settings.onChange(apply);
function apply(s) { settings = s; DM.strings.setLanguage(s.language); if (overlay) { overlay.language(); soon(0); } }

let outbox = [];   // a file can bring thousands at once: one message for all of them
vault.onAdd = (tag, value, type, apart) => { if (outbox.push(apart ? [tag, value, type, "apart"] : [tag, value, type]) === 1) queueMicrotask(() => { toWorker({ type: "vault:add", entries: outbox }); outbox = []; }); };
toWorker({ type: "vault:load" }).then((kept) => {
  if (Array.isArray(kept?.entries)) { meter.merge(kept.meter ?? []); vault.merge(kept.entries); replies?.soon(); }
  meter.onTake = (left) => toWorker({ type: "meter", left });
});

function ready() {
  startOverlay();
  replies = new DM.Replies({ vault, site, isBox: (n) => !!boxOf(n), onChange: (r) => overlay.placeRead(on() ? r : null) });
  replies.start();
  overlay.theme();
  document.addEventListener("input", (e) => { const el = boxOf(e.composedPath()[0]); if (el && el !== box?.el && !el.closest("[role=dialog]")) adopt({ el, exact: false }); if (el && panel && !pendingFile && e.isTrusted && !DM.editor.writing && overlay.covers(el)) closePanel(); soon(); }, true);
  document.addEventListener("focusin", (e) => { const el = boxOf(e.composedPath()[0]); if (el) { blind = false; blindKeys = []; overlay.hideAlert("blind"); if (!el.closest("[role=dialog]")) adopt({ el, exact: false }); soon(0); } }, true);
  document.addEventListener("selectionchange", onSelection);
  document.addEventListener("pointerdown", (e) => { if (panel && !pendingFile && !overlay.owns(e)) closePanel(); }, true);
  let frame = 0;
  const follow = () => { frame ||= requestAnimationFrame(() => { frame = 0; overlay.place(box?.el); overlay.placeRead(on() ? replies.latest : null); }); };
  addEventListener("scroll", follow, { capture: true, passive: true });
  addEventListener("resize", follow, { passive: true });
  for (const type of ["resize", "scroll"]) globalThis.visualViewport?.addEventListener(type, follow, { passive: true });   // a phone's keyboard comes and goes, two fingers zoom
  // chat sites swap the box, the conversation and the theme without loading a page
  let text = null;
  setInterval(() => {
    stillFirst();
    if (document.hidden) return;
    overlay.theme();
    let now = null;
    try { now = box?.el.isConnected ? box.ed.read() : null; } catch { /* refresh reports it */ }
    if (now === null || now !== text) { text = now; refresh(); } else follow();
  }, 1000);
  refresh();
  warmUp();
}
/** The browser prepares each rule the first time it is used: on a phone that takes up to a second, in which letters come late. So use them all once, bit by bit, while nothing else happens. */
function warmUp(left = ["A", "Call Mr Karim Haddad on +974 5512 3456 today", "Nom : Durand, mot de passe : tournesol", "هاتف السيد خالد بن عمر 98123456 الآن"]) {
  if (!left.length) return;
  const next = () => { try { DM.plan.plan(left[0], nobody, new Set(), settings, false); } catch { /* the first real look will say so */ } warmUp(left.slice(1)); };
  globalThis.requestIdleCallback ? requestIdleCallback(next, { timeout: 2000 }) : setTimeout(next, 200);
}

chrome.runtime.onConnect.addListener((port) => {
  const toolbar = port.name === "toolbar";   // panel.js says so only when it runs in a window of its own; in a frame it names its ticket
  if (port.sender?.id !== chrome.runtime.id || !(toolbar || (ticket && port.name === `frame:${ticket}`))) return port.disconnect();
  if (!toolbar) ticket = null;
  setTimeout(tellSight, 0);
  panel?.disconnect();
  panel = port;
  port.onMessage.addListener(onPanelMessage);
  port.onDisconnect.addListener(() => { if (panel === port) panel = null; });
  if (!overlay?.panelOpen) panelView = "message";   // opened from the toolbar
  refresh();
  sendPanel();
});
chrome.runtime.onMessage.addListener((m, sender) => {
  if (sender.id === chrome.runtime.id && m?.type === "forget") { vault.clear(); allowed.clear(); handHidden.clear(); replies?.soon(); soon(0); }
});

document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", ready, { once: true }) : ready();
})();
