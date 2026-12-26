// SPDX-License-Identifier: MIT
// Reading and changing the text of a message box, whatever it is made of: a <textarea>, or a contenteditable box run by
// ProseMirror (ChatGPT, Claude, Grok), Quill (Gemini) or Lexical (Perplexity, Meta AI, Kimi).
//
// Those editors keep their own copy of the text and send that copy, so the page's HTML is never edited directly. A change is
// made the way a person makes it: select the characters, then "insert text" over them. The editor sees ordinary typing, its
// copy follows, and Ctrl+Z works.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const isBox = (el) => el instanceof HTMLTextAreaElement || (el instanceof HTMLElement && el.isContentEditable);
/** One editing command of ours. "writing" says so while it runs: it fires the same events as a keyboard. */
let writing = false;
function write(doc, command, text) {
  writing = true;
  try { return doc.execCommand(command, false, text); } finally { writing = false; }
}
const BLOCK = /^(?:P|DIV|LI|UL|OL|PRE|BLOCKQUOTE|H[1-6]|TABLE|TR)$/;

/** The box an event happened in: the outermost contenteditable, or the textarea. Works inside open shadow roots. */
function boxOf(node) {
  let el = node instanceof Element ? node : node?.parentElement;
  if (!el) return null;
  if (el instanceof HTMLTextAreaElement) return el.readOnly || el.disabled ? null : el;
  if (!el.isContentEditable) return null;
  while (el.parentElement?.isContentEditable) el = el.parentElement;
  return el;
}

function visible(el) {
  const r = el.getBoundingClientRect();
  return r.width > 60 && r.height > 8 && getComputedStyle(el).visibility !== "hidden";
}

/** Could the person see this box just now? A page can keep one off screen or transparent. What lies over it may be our own panel (ours). */
function onScreen(el, ours) {
  const r = el.getBoundingClientRect();
  let opacity = 1;
  for (let n = el; n; n = n.parentElement ?? n.getRootNode().host) opacity *= Number(getComputedStyle(n).opacity);
  if (!visible(el) || r.bottom <= 0 || r.right <= 0 || r.top >= innerHeight || r.left >= innerWidth || opacity <= 0.4) return false;
  const [x0, x1, y0, y1] = [Math.max(r.left, 0), Math.min(r.right, innerWidth), Math.max(r.top, 0), Math.min(r.bottom, innerHeight)];
  for (const x of [.5, .15, .85]) for (const y of [.5, .2, .8]) {   // and nothing lies over it, at one place at least
    const n = el.getRootNode().elementsFromPoint(x0 + (x1 - x0) * x, y0 + (y1 - y0) * y).find((n) => n !== ours);
    if (n && (el.contains(n) || n.contains(el))) return true;
  }
  return false;
}
/** The shadow root of an element, a closed one too: only extensions can ask. */
function shadowOf(el) {
  try { return globalThis.chrome?.dom?.openOrClosedShadowRoot?.(el) ?? el.openOrClosedShadowRoot ?? el.shadowRoot; } catch { return null; }
}

/** The page's message box: the site's own selector first, then the largest visible multi-line box, lowest on the page. */
function findBox(site, doc = document) {
  if (site?.box) for (const el of doc.querySelectorAll(site.box)) if (isBox(el) && visible(el)) return { el: boxOf(el) ?? el, exact: true };
  let best = null, score = -1;
  for (const el of doc.querySelectorAll("textarea, [contenteditable=true], [contenteditable=''], [contenteditable=plaintext-only]")) {
    if (!isBox(el) || el.closest("[role=dialog]") || !visible(el) || boxOf(el) !== el) continue;
    const r = el.getBoundingClientRect(), s = r.width + r.bottom;
    if (s > score) { best = el; score = s; }
  }
  return best && { el: best, exact: false };
}

// ---------------------------------------------------------------- textarea
class PlainBox {
  constructor(el) { this.el = el; }
  read() { return this.el.value; }
  replace(start, end, from, to) {
    const { el } = this;
    if (el.value.slice(start, end) !== from) return false;
    const caret = [el.selectionStart, el.selectionEnd].map((p) => (p >= end ? p + to.length - (end - start) : p > start ? start + to.length : p));
    el.focus({ preventScroll: true });
    el.setSelectionRange(start, end);
    if (!write(el.ownerDocument, "insertText", to) || el.value.slice(start, start + to.length) !== to) {
      el.setRangeText(to, start, end, "end");   // no typing command here: set the value and say so, which frameworks listen for
      el.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertReplacementText", data: to }));
    }
    el.setSelectionRange(...caret);
    return true;
  }
  insert(text) {
    const { el } = this;
    if (write(el.ownerDocument, "insertText", text)) return;
    el.setRangeText(text, el.selectionStart, el.selectionEnd, "end");
    el.dispatchEvent(new InputEvent("input", { bubbles: true, inputType: "insertFromPaste", data: text }));
  }
  /** Take out the line break just before the caret, one the site has not been told of yet. */
  dropBreak() {
    const at = this.el.selectionEnd;
    if (this.el.value[at - 1] === "\n") this.el.setRangeText("", at - 1, at, "end");
  }
  caret() { return this.el.selectionEnd; }
  setCaret(at) { this.el.setSelectionRange(at, at); }
  selection() { return this.el.value.slice(this.el.selectionStart, this.el.selectionEnd); }
  ranges() { return []; }   // a textarea has no inner nodes to highlight
}

// ---------------------------------------------------------------- contenteditable
class RichBox {
  constructor(el) { this.el = el; }

  /** The text as a person reads it (one line per paragraph), and where each run of characters sits in the page. */
  model() {
    const runs = [];
    let text = "";
    const newline = () => { if (text && !text.endsWith("\n")) text += "\n"; };
    const walk = (node) => {
      for (let n = node.firstChild; n; n = n.nextSibling) {
        if (n.nodeType === Node.TEXT_NODE) {
          if (n.data) { runs.push({ node: n, start: text.length, end: text.length + n.data.length }); text += n.data; }
        } else if (n.nodeType === Node.ELEMENT_NODE) {
          if (n.tagName === "BR") { if (n.nextSibling && !n.classList.contains("ProseMirror-trailingBreak")) text += "\n"; continue; }
          if (n.getAttribute("contenteditable") === "false") { text += "\ufffc"; continue; }   // a file or mention chip
          const block = BLOCK.test(n.tagName);
          if (block) newline();
          walk(n);
          if (block) newline();
        }
      }
    };
    walk(this.el);
    return { runs, text: text.replace(/\n$/, "") };
  }
  read() { return this.model().text; }

  range(start, end, model = this.model()) {
    const a = model.runs.find((r) => r.start <= start && start < r.end), b = model.runs.find((r) => r.start < end && end <= r.end);
    if (!a || !b) return null;
    const range = this.el.ownerDocument.createRange();
    range.setStart(a.node, start - a.start);
    range.setEnd(b.node, end - b.start);
    return range;
  }
  ranges(spans) {
    const m = this.model();
    return spans.map((s) => this.range(s.start, s.end, m)).filter(Boolean);
  }
  replace(start, end, from, to) {
    const model = this.model();
    if (model.text.slice(start, end) !== from) return false;
    const range = this.range(start, end, model);
    if (!range) return false;
    this.el.focus({ preventScroll: true });
    this.select(range);
    return write(this.el.ownerDocument, "insertText", to);
  }
  select(range) {
    const s = this.el.getRootNode().getSelection?.() ?? this.el.ownerDocument.getSelection();
    s.removeAllRanges();
    s.addRange(range);
  }
  dropBreak() {
    const s = this.el.getRootNode().getSelection?.() ?? this.el.ownerDocument.getSelection(), n = s?.focusNode, at = s?.focusOffset;
    if (n?.nodeType === Node.TEXT_NODE && this.el.contains(n) && n.data[at - 1] === "\n") n.deleteData(at - 1, 1);
  }
  /** Where the caret is in the text, or null when it is outside or in an empty line. */
  caret() {
    const s = this.el.getRootNode().getSelection?.() ?? this.el.ownerDocument.getSelection();
    const run = s?.focusNode && this.model().runs.find((r) => r.node === s.focusNode);
    return run ? run.start + s.focusOffset : null;
  }
  setCaret(at) {
    const m = this.model(), run = at < m.text.length && m.runs.find((r) => r.start <= at && at <= r.end);
    if (!run) return this.caretToEnd();
    const r = this.el.ownerDocument.createRange();
    r.setStart(run.node, at - run.start);
    r.collapse(true);
    this.select(r);
  }
  /** Inside the last line. Behind it, at the end of the box itself, Firefox would start a new one. */
  caretToEnd() {
    let line = this.el;
    while (line.lastElementChild?.isContentEditable && BLOCK.test(line.lastElementChild.tagName)) line = line.lastElementChild;
    const doc = this.el.ownerDocument, r = doc.createRange(), walker = doc.createTreeWalker(line, NodeFilter.SHOW_TEXT);
    let last = null;
    while (walker.nextNode()) last = walker.currentNode;
    if (last && !last.parentElement.isContentEditable) last = null;   // the name on a file or mention chip
    if (line.lastChild?.nodeName === "BR") { r.setStartBefore(line.lastChild); r.collapse(true); }   // it only holds the last, empty line open
    else { r.selectNodeContents(last ?? line); r.collapse(false); }
    this.select(r);
  }
  /** Paste plain text through the editor's own paste handling, so line breaks become its kind of line breaks. */
  insert(text) {
    const doc = this.el.ownerDocument, data = new DataTransfer();
    data.setData("text/plain", text);
    const target = doc.getSelection()?.anchorNode;
    const from = target && this.el.contains(target) ? (target instanceof Element ? target : target.parentElement) : this.el;
    const event = new ClipboardEvent("paste", { clipboardData: data, bubbles: true, cancelable: true, composed: true });
    let carried = "";
    try { carried = event.clipboardData.getData("text/plain"); } catch { /* not readable: typed below */ }
    if (carried === text && !from.dispatchEvent(event)) return;
    text.split(/\r?\n/).forEach((line, i) => {   // no editor took it: type it, line by line
      if (i) write(doc, "insertLineBreak");
      if (line) write(doc, "insertText", line);
    });
  }
  selection() {
    const s = this.el.ownerDocument.getSelection();
    return s && !s.isCollapsed && this.el.contains(s.anchorNode) && this.el.contains(s.focusNode) ? s.toString() : "";
  }
}

DM.editor = { get writing() { return writing; }, boxOf, findBox, visible, onScreen, shadowOf, wrap: (el) => (el instanceof HTMLTextAreaElement ? new PlainBox(el) : new RichBox(el)) };
})();
