// SPDX-License-Identifier: MIT
// What DataMuzzle draws on the site itself: the pill next to the message box, alerts, and the frame that holds the panel.
//
// A website can read text inside a closed shadow root (window.find and "select all" both reach it), so NOTHING drawn here
// ever contains a hidden value: only counts, the site's name and file names. Real values are shown in the panel, a page of the
// extension in an <iframe>, which the browser keeps out of the website's reach.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const { strings: { t } } = DM;

const CSS_TEXT = `
:host { all: initial; }
* { box-sizing: border-box; }
.layer { font: 500 13px/1.35 system-ui, "Segoe UI", "Noto Sans Arabic", Tahoma, sans-serif; --ink: #0b1020; --paper: #ffffff; --line: #d7e0e4;
  --teal: #0b7f7c; --soft: #e6f5f4; --red: #b3261e; --fox-ink: var(--ink); color: var(--ink); }
.layer.dark { --ink: #eef4f5; --paper: #141b24; --line: #2f3b47; --teal: #3fd6c6; --soft: #12322f; --red: #ff8a80; }
button { font: inherit; color: inherit; cursor: pointer; }
.pill { position: fixed; display: flex; align-items: center; gap: 6px; height: 28px; padding: 0 11px 0 6px; border: 1px solid var(--line); border-radius: 14px;
  background: var(--paper); box-shadow: 0 1px 4px rgba(11, 16, 32, .14); white-space: nowrap; user-select: none; }
[dir=rtl] .pill, .pill[dir=rtl] { padding: 0 6px 0 11px; }
.pill:hover { border-color: var(--teal); }
button:focus-visible { outline: 2px solid var(--teal); outline-offset: 2px; }
.pill[data-state=busy] { background: var(--soft); border-color: var(--teal); }
.pill[data-state=off], .pill[data-state=none] { color: color-mix(in srgb, var(--ink) 70%, transparent); }
.pill[data-state=blind] { background: var(--red); border-color: var(--red); color: var(--paper); --fox-ink: var(--paper); }
.pill .fox { flex: none; }
.fox-shackle { transition: transform .22s cubic-bezier(.3, 1.6, .5, 1); transform-box: fill-box; transform-origin: 100% 100%; }
.pill[data-state=off] .fox-shackle, .pill[data-state=none] .fox-shackle, .pill[data-state=blind] .fox-shackle { transform: translateY(-2.5px) rotate(24deg); }
.pill.snap .fox-shackle { animation: snap .5s; }
.pill.snap .fox-lock { animation: thud .5s; }
@keyframes snap { 0% { transform: translateY(-4px) rotate(24deg); } 45% { transform: translateY(-3px); } 62%, 100% { transform: none; } }
@keyframes thud { 0%, 55% { transform: none; } 68% { transform: translateY(1px); } 100% { transform: none; } }
@media (prefers-reduced-motion: reduce) { .pill.snap .fox-shackle, .pill.snap .fox-lock { animation: none; } .fox-shackle { transition: none; } }
.hidesel { position: fixed; height: 28px; padding: 0 12px; border: 0; border-radius: 14px; background: var(--ink); color: var(--paper); box-shadow: 0 1px 4px rgba(11, 16, 32, .2); }
.read { background: var(--teal); }
.dark .read { color: #06201e; }
.alert { position: fixed; transform: translateX(-50%); width: 440px; padding: 14px 16px; border-radius: 12px;
  background: var(--paper); border: 1px solid var(--line); border-top: 4px solid var(--teal); box-shadow: 0 8px 28px rgba(11, 16, 32, .22); overflow: auto; }
.alert.bad { border-top-color: var(--red); }
.alert strong { display: block; font-weight: 650; font-size: 14px; }
.alert p { margin: 4px 0 0; font-weight: 400; text-wrap: pretty; }
.alert div { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.alert button { height: 32px; padding: 0 14px; border-radius: 8px; border: 1px solid var(--line); background: transparent; }
.alert button.main { background: var(--ink); color: var(--paper); border-color: var(--ink); }
iframe { position: fixed; border: 0; border-radius: 14px; width: 372px; max-width: calc(100vw - 24px); height: 300px; box-shadow: 0 12px 40px rgba(11, 16, 32, .28);
  background: var(--paper); color-scheme: normal; }
.finger .pill, .finger .hidesel { height: 36px; border-radius: 18px; }
.finger .alert button { height: 44px; }
[hidden] { display: none !important; }
`;
// The host is the one element of ours the page can see and touch. These win over any page style sheet, and over the browser's
// own style for a popover: the host is one, because that puts it in the "top layer", above everything a page can stack and out
// of reach of a see-through or shifted parent.
const HOST_STYLE = "all: initial !important; position: fixed !important; inset: 0 auto auto 0 !important; width: 0 !important; height: 0 !important; " +
  "z-index: 2147483647 !important; display: block !important; opacity: 1 !important; visibility: visible !important; transform: none !important; filter: none !important; pointer-events: auto !important;";

const make = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };

class Overlay {
  constructor({ onOpen, onHideSelection, onRead }) {
    this.host = document.createElement("datamuzzle-overlay");
    this.host.style.cssText = HOST_STYLE;   // through the style object: a site's CSP can't forbid that
    this.ownStyle = this.host.style.cssText;
    const root = this.host.attachShadow({ mode: "closed" });
    const style = make("style", { textContent: CSS_TEXT });
    this.finger = navigator.maxTouchPoints > 0;
    this.layer = make("div", { className: this.finger ? "layer finger" : "layer" });
    this.label = make("span");
    this.pill = make("button", { className: "pill", type: "button", hidden: true }, DM.fox(20), this.label);
    this.pill.setAttribute("aria-haspopup", "dialog");
    this.select = make("button", { className: "hidesel", type: "button", hidden: true });
    this.read = make("button", { className: "hidesel read", type: "button", hidden: true });
    this.alertBox = make("div", { className: "alert", hidden: true });
    this.alertBox.setAttribute("role", "alert");
    this.frame = null;
    root.append(style, this.layer);
    this.layer.append(this.pill, this.select, this.read, this.alertBox);
    // only a real click by the person counts: a script on the page can't press these
    this.pill.addEventListener("click", (e) => e.isTrusted && onOpen());
    this.select.addEventListener("mousedown", (e) => e.preventDefault());   // keep the selection in the message box
    this.select.addEventListener("click", (e) => e.isTrusted && onHideSelection());
    this.read.addEventListener("click", (e) => e.isTrusted && onRead());
    // a page that removes, restyles or closes the host gets it back; if it insists, the toolbar icon says so
    this.restored = [];
    this.watch = new MutationObserver(() => this.attach());
    this.watch.observe(document, { childList: true });   // the page can replace even <html>
    this.watch.observe(this.host, { attributes: true });
    this.host.addEventListener("toggle", () => this.attach());
    this.attach();
    if (getComputedStyle(this.pill).position !== "fixed") {   // the site's CSP blocked the <style> (Firefox): use a sheet object instead
      const sheet = new CSSStyleSheet();
      sheet.replaceSync(CSS_TEXT);
      root.adoptedStyleSheets = [sheet];
    }
  }

  /** Put the host where and how it belongs, if it is not. */
  attach() {
    const { host } = this, root = document.documentElement;
    if (!root || this.evicted) return;
    const foreign = [...host.attributes].filter((a) => a.name !== "style" && a.name !== "popover");
    if (host.parentNode === root && host.style.cssText === this.ownStyle && !foreign.length && host.popover === "manual" && host.matches(":popover-open")) return;
    const now = performance.now();
    this.restored = [...this.restored.filter((t) => now - t < 10000), now];
    if (this.restored.length > 50) { this.evicted = true; this.watch.disconnect(); this.onEvicted?.(); return; }
    for (const a of foreign) host.removeAttribute(a.name);
    if (host.style.cssText !== this.ownStyle) host.style.cssText = this.ownStyle;
    if (host.popover !== "manual") host.popover = "manual";
    this.watch.observe(root, { childList: true });
    if (host.parentNode !== root) root.append(host);
    this.raise();
  }
  /** To the top of the top layer. A page can make this fail (by removing the host while it opens): never let that stop the guard. */
  raise() {
    try { if (this.host.matches(":popover-open")) this.host.hidePopover(); this.host.showPopover(); }
    catch { /* the observer sees the host is gone and puts it back */ }
  }
  /** Something else entered the top layer while the panel is open: go back above it, or close for a real dialog. */
  covered(e) {
    if (!this.frame || e.target === this.host || e.newState !== "open") return;
    if (e.target instanceof HTMLDialogElement || ++this.raises > 20) return this.onCovered?.();
    this.raise();
  }

  language() {
    this.layer.dir = DM.strings.dir;
    this.layer.lang = DM.strings.lang;
    this.select.textContent = t("pill.selection");
    this.read.textContent = t("pill.read");
    this.pill.title = t("pill.open");
  }

  /** Follow the site's own light or dark look, not the system's. */
  theme() {
    let node = document.body, dark = matchMedia("(prefers-color-scheme: dark)").matches;
    for (const el of [node, document.documentElement]) {
      const m = el && getComputedStyle(el).backgroundColor.match(/[\d.]+/g)?.map(Number);
      if (m && (m[3] ?? 1) > 0.5) { dark = (m[0] * 299 + m[1] * 587 + m[2] * 114) / 1000 < 110; break; }
    }
    this.dark = dark;
    this.layer.classList.toggle("dark", dark);
  }

  /** The "read with real values" button, on the top far corner of the newest answer that holds a placeholder. */
  placeRead(reply) {
    const r = reply?.isConnected ? reply.getBoundingClientRect() : null;
    const show = !!r && r.height > 0 && r.bottom > 60 && r.top < innerHeight - 160;
    this.read.hidden = !show;
    if (show) this.move(this.read, DM.strings.dir === "rtl" ? Math.max(8, r.left) : Math.min(r.right, document.documentElement.clientWidth - 8) - this.read.offsetWidth, Math.max(64, r.top - 32));
  }

  /** state: on | busy | done | off | none | blind */
  set(state, n = 0) {
    const text = { on: t("pill.on"), busy: t("pill.toHide", { n }), done: t("pill.hidden", { n }), off: t("pill.off"), none: t("pill.none"), blind: t("pill.blind") }[state];
    if (this.label.textContent !== text) this.label.textContent = text;
    this.pill.dataset.state = state;
    this.pill.hidden = false;
  }
  snap() { this.pill.classList.remove("snap"); void this.pill.offsetWidth; this.pill.classList.add("snap"); }

  /** The part of the page that is on the screen. On a phone the keyboard covers a piece of the page, and two fingers zoom into it. */
  view() {
    const v = globalThis.visualViewport, W = document.documentElement.clientWidth;
    if (!v?.width) return { left: 0, top: 0, right: W, bottom: innerHeight };
    return { left: v.offsetLeft, top: v.offsetTop, right: Math.min(W, v.offsetLeft + v.width), bottom: v.offsetTop + v.height };
  }

  /** Put the pill just above the message box, at its far end; or in the bottom corner when there is no box. */
  place(box) {
    this.anchor = box;
    const { left: L, top: T, right: W, bottom: H } = this.view(), w = this.pill.offsetWidth || 110, h = this.pill.offsetHeight || 28;
    let x = W - w - 16, y = H - h - 16;
    if (box) {
      const r = box.getBoundingClientRect();
      if (r.width) {
        x = Math.max(L + 8, Math.min(DM.strings.dir === "rtl" ? r.left : r.right - w, W - w - 8));
        y = r.top - h - 14;
        if (y < T + 8) y = r.height > 100 ? T + 8 : Math.min(r.bottom + 10, H - h - 8);   // no room above: on the first line of a tall box, for below it is where Send sits
      }
    }
    this.move(this.pill, x, y);
    const s = this.select.offsetWidth || 110;
    if (this.finger && y - h - 8 >= T + 8) this.move(this.select, DM.strings.dir === "rtl" ? x : Math.max(L + 8, x + w - s), y - h - 8);   // Android puts its own Cut and Copy beside the pill
    else this.move(this.select, x - s - 8 >= L + 8 ? x - s - 8 : Math.min(x + w + 8, W - s - 8), y);
    if (!this.alertBox.hidden) {
      this.alertBox.style.maxWidth = `${Math.round(W - L - 32)}px`;
      const gap = H - T > 200 ? 16 : 2;   // a phone on its side with its keyboard open leaves a strip
      this.alertBox.style.maxHeight = `${Math.round(H - T - 2 * gap)}px`;
      this.move(this.alertBox, (L + W) / 2, T + gap);
    }
    if (this.frame) {   // above the pill, so that the message box stays in view; it scrolls inside when there is little room
      this.frame.style.maxWidth = `${Math.round(W - L - 24)}px`;
      const fw = this.frame.offsetWidth, fh = Math.min(Math.max(120, this.wanted), Math.max(y - T - 16, 300), H - T - 16);
      const fx = Math.max(L + 12, Math.min(x + w - fw, W - fw - 12)), fy = y - fh - 8 >= T + 8 ? y - fh - 8 : Math.max(T + 8, H - fh - 8);
      const at = [fx, fy, fh].map(Math.round).join();
      if (at === this.frameAt) return;
      this.frameAt = at;
      this.frame.style.height = `${Math.round(fh)}px`;
      this.move(this.frame, fx, fy);
      this.onMoved?.();   // its buttons moved: a click already under way was not meant for them
    }
  }
  move(el, x, y) { el.style.left = `${Math.round(x)}px`; el.style.top = `${Math.round(y)}px`; }

  // ---- alerts
  alert(kind, vars = {}, buttons = [], { bad = false, body = true, ms = 0 } = {}) {
    clearTimeout(this.alertTimer);
    this.alertKind = kind;
    const row = make("div");
    for (const [key, fn, main] of buttons) {
      const b = make("button", { type: "button", textContent: t(key), className: main ? "main" : "" });
      b.addEventListener("click", (e) => { if (e.isTrusted) { this.hideAlert(); fn?.(); } });
      row.append(b);
    }
    this.alertBox.replaceChildren(make("strong", { textContent: t(`alert.${kind}.title`, vars) }), ...(body ? [make("p", { textContent: t(`alert.${kind}.body`, vars) })] : []),
      ...(buttons.length ? [row] : []));
    this.alertBox.classList.toggle("bad", bad);
    this.alertBox.hidden = false;
    this.place(this.anchor);
    if (ms) this.alertTimer = setTimeout(() => this.hideAlert(), ms);
  }
  hideAlert(kind) { if (!kind || kind === this.alertKind) { this.alertBox.hidden = true; this.alertKind = null; } }

  // ---- the panel frame
  openPanel(url, wide = false) {
    this.closePanel();   // a fresh frame each time: nothing of the last one stays behind
    this.frame = make("iframe", { title: "DataMuzzle", src: url });
    this.frame.allow = "clipboard-write";
    this.frame.style.width = wide ? "600px" : "372px";
    this.wanted = 300; this.frameAt = ""; this.raises = 0;
    this.layer.append(this.frame);
    this.raise();   // above whatever is in the top layer already
    this.place(this.anchor);
    // Is anything drawn over it? Asked here as well as inside the frame; the panel takes clicks only when both say no.
    this.inSight = !("isVisible" in IntersectionObserverEntry.prototype);   // a browser that can't tell (Firefox) counts as yes
    this.sight = new IntersectionObserver((list) => {
      const yes = list.at(-1).isVisible ?? true;
      if (yes !== this.inSight) { this.inSight = yes; this.onSight?.(); }
    }, { trackVisibility: true, delay: 100 });
    this.sight.observe(this.frame);
    // The browser works that out when the page's layout changes. On an idle page nothing changes, so shift the frame by a
    // fiftieth of a pixel, back and forth: too little to see, enough to be asked again.
    let n = 0;
    this.pulse = setInterval(() => { if (this.frame && !document.hidden) this.frame.style.marginLeft = ++n % 2 ? "0.02px" : "0px"; }, 100);
  }
  /** Is anything drawn over the panel at this moment? A new observer always answers with a fresh look. */
  look() {
    return new Promise((resolve) => {
      if (!this.frame) return resolve(false);
      const io = new IntersectionObserver((list) => { io.disconnect(); resolve(list.at(-1).isVisible ?? list.at(-1).isIntersecting); }, { trackVisibility: true, delay: 100 });
      io.observe(this.frame);
    });
  }
  sizePanel(h) { this.wanted = h; if (this.frame) this.place(this.anchor); }
  closePanel() { clearInterval(this.pulse); this.sight?.disconnect(); this.frame?.remove(); this.frame = null; }
  get panelOpen() { return !!this.frame; }
  /** On a small screen the panel lies over the box: who goes on writing wants to see the box. */
  covers(el) {
    if (!this.frame) return false;
    const a = this.frame.getBoundingClientRect(), b = el.getBoundingClientRect();
    return Math.min(a.right, b.right) - Math.max(a.left, b.left) > 20 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 12;
  }
  owns(event) { return event.composedPath().includes(this.host); }
}

DM.Overlay = Overlay;
})();
