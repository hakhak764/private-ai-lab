// SPDX-License-Identifier: MIT
// The panel: a page of the extension, shown in a frame on the chat site or from the toolbar button. It is the only place
// where real values are drawn. It talks to the page's guard through the browser's extension messaging, never through the page.
"use strict";
(async () => {
const DM = globalThis.DataMuzzle;
const { t } = DM.strings;
const $ = (id) => document.getElementById(id);
const framed = window.top !== window;
const make = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };   // text only, never HTML

let port = null, last = null;
const send = (msg) => { try { port?.postMessage(msg); } catch { /* the tab is gone */ } };

// ---------------------------------------------------------------- a click counts only when the window is really in view
// A hostile page could cover this frame, or slide it under the pointer, to trick the user into revealing a value. So a button
// works only when the frame has been in plain view and unmoved for long enough to be noticed, and is still in plain view when
// the guard looks again after the click. IntersectionObserver v2 (Chromium) reports "in plain view": not covered, not faded,
// not transformed. A browser without it (Firefox) reports only "on screen"; there the frame relies on sitting in the top layer.
const REST = 350;             // ms in plain view and unmoved before a button works
const views = { inside: false, outside: false };   // as reported in this frame, and by the guard on the page
let since = Infinity, arming = 0, answer = null, drawn = "";
const body = document.body;
function arm(moved = false) {
  if (!framed) return;
  if (moved || !views.inside || !views.outside) since = Infinity;
  if (views.inside && views.outside && since === Infinity) since = performance.now();
  clearTimeout(arming);
  body.classList.remove("armed");
  if (since < Infinity) arming = setTimeout(() => body.classList.add("armed"), since + REST - performance.now());   // the look of the buttons; real() decides
}
function watch() {
  const seen = new Map();
  const io = new IntersectionObserver((list) => {
    for (const e of list) seen.set(e.target, (e.isVisible ?? true) && e.isIntersecting);
    const yes = seen.size === 2 && [...seen.values()].every(Boolean);
    if (yes !== views.inside) { views.inside = yes; arm(); }
  }, { trackVisibility: true, delay: 100 });
  io.observe($("title")); io.observe($("main"));
}
const lookAgain = () => new Promise((resolve) => { answer?.(false); answer = resolve; send({ type: "look" }); setTimeout(() => resolve(false), 2500); });
async function real(e) {
  if (!e.isTrusted) return false;
  if (!framed) return true;
  const rested = () => performance.now() - since >= REST;
  if (rested() && await lookAgain() && rested()) return true;
  $("again").textContent = t("panel.again"); $("again").hidden = false; fit();   // the person sees it; a hidden panel gives nothing away
  return false;
}

const button = (key, fn, main = false, vars) => {
  const b = make("button", { type: "button", textContent: t(key, vars), className: main ? "main" : "" });
  b.addEventListener("click", async (e) => { if (await real(e)) fn(b); });
  return b;
};
const pieces = (parts, asTags) => parts.map((p) => (p.tag ? (asTags || p.kept ? make("span", { className: "tag", textContent: p.text }) : make("mark", { textContent: p.text })) : p.text));
const plain = (parts) => parts.map((p) => p.text).join("");

function row(i, vars) {
  const li = make("li", {}, make("span", { className: "kind", textContent: t(`cat.${i.category}`) }),
    i.tag ? make("span", { className: "tag", textContent: i.tag }) : "", make("span", { className: "value", textContent: i.value }));
  if (last.view === "message") li.append(i.hidden ? button("panel.show", () => send({ type: "show", value: i.value }), false, vars) : "");
  return li;
}

/** "Hidden sheets: Prêts, Archives", "Comments (3)" */
const note = ({ key, n, names }) => make("li", {}, make("span", { className: "value", textContent: t(`left.${key}`) + (names.length ? `: ${names.join(", ")}${n > names.length ? " …" : ""}` : n > 1 ? ` (${n})` : "") }));

function draw() {
  const m = last, vars = { site: m.site }, main = [];
  DM.strings.setLanguage(m.language);
  document.documentElement.dir = DM.strings.dir;
  document.documentElement.lang = DM.strings.lang;
  document.documentElement.classList.toggle("dark", !!m.dark);
  $("close").hidden = !framed; $("close").setAttribute("aria-label", t("panel.close"));
  $("settings").textContent = t("panel.settings");
  $("private").textContent = framed ? t("panel.private") : "";
  $("footer").hidden = false; $("again").hidden = true;
  $("power").hidden = m.view !== "message"; $("power").checked = m.on; $("power").setAttribute("aria-label", t("panel.protect", vars));

  if (m.view === "file") {
    const choice = (key, choice, first) => button(key, () => send({ type: "file", choice }), first);
    $("title").textContent = t(m.refused ? "file.refused" : m.n ? "file.title" : "file.none", { file: m.file, n: m.n });
    if (m.refused) {
      main.push(make("p", { className: "lead", textContent: t(`why.${m.refused}`, vars) }), make("p", { className: "lead", textContent: t("file.unsure", vars) }));
      main.push(make("div", { className: "row" }, choice("file.cancel", "cancel", true), choice("file.unchecked", "asIs")));
    } else {
      if (m.items.length) main.push(make("ul", {}, ...m.items.map((i) => row(i, vars))));
      if (m.more) main.push(make("p", { className: "note muted", textContent: t("file.more", { n: m.more }) }));
      if (m.kind) main.push(make("p", { className: "note", textContent: t(`file.copy.${m.kind}`) }));
      if (m.notes.length) main.push(make("section", { className: "left" }, make("h2", { textContent: t("file.left", vars) }), make("ul", {}, ...m.notes.map(note))));
      main.push(make("p", { className: "note muted", textContent: t("file.whole") }));
      main.push(make("div", { className: "row" }, choice(m.n ? "file.masked" : "file.clean", "masked", true), choice("file.asIs", "asIs"), choice("file.cancel", "cancel")));
    }
  } else if (m.view === "reply") {
    $("title").textContent = t("panel.reply");
    main.push(reply(m.reply));
  } else if (!m.on) {
    $("title").textContent = t("panel.protect", vars);
    main.push(make("p", { className: "lead", textContent: t("panel.offLead", vars) }));
  } else {
    $("title").textContent = t("panel.title", vars);
    const waiting = m.items.some((i) => !i.hidden);
    main.push(make("p", { className: "lead", textContent: m.items.length ? t(waiting ? "panel.pending" : "panel.lead", vars) : t("panel.empty") }));
    if (m.items.length) {
      main.push(make("ul", {}, ...unique(m.items).map((i) => row(i, vars))));
      if (waiting) main.push(make("div", { className: "row" }, button("panel.hideNow", () => send({ type: "hideNow" }), true)));
      main.push(make("section", {}, make("h2", { textContent: t("panel.preview", vars) }), make("div", { className: "text" }, ...pieces(m.preview, true))));
    }
    if (m.allowed.length) main.push(make("section", {}, make("h2", { textContent: t("panel.visible") }),
      make("ul", {}, ...m.allowed.map((v) => make("li", { className: "kept" }, make("span", { className: "value", textContent: v }), "", button("panel.hide", () => send({ type: "hide", value: v })))))));
    if (m.reply.some((p) => p.tag)) main.push(make("section", {}, make("h2", { textContent: t("panel.reply") }), reply(m.reply)));
    main.push(make("p", { className: "note muted", textContent: t("panel.missed") }));
  }
  $("main").replaceChildren(...main);
  $("main").className = m.view;
  fit();
}
const unique = (items) => items.filter((i, n) => items.findIndex((x) => (x.tag || i.tag ? x.tag === i.tag : x.value === i.value)) === n);   // the page can count the rows: two tags stay two, whether or not they hold the same value

function reply(parts) {
  const copy = button("panel.copy", async (b) => {
    await navigator.clipboard.writeText(plain(parts));
    b.textContent = t("panel.copied");
    setTimeout(() => { b.textContent = t("panel.copy"); }, 1500);
  }, true);
  const text = make("div", { className: "text" }, ...pieces(parts, false));
  // The page wrote this text and can measure the frame. Its height comes from the text with the tags in it: from the real one, the
  // page could work out how wide a value is, and so check a guess.
  const wide = Math.floor((innerWidth - 56) / 7.4), lines = parts.map((p) => p.tag ?? p.text).join("").split("\n").reduce((n, l) => n + Math.max(1, Math.ceil(l.length / wide)), 0);
  text.style.height = `calc(${lines}lh + 20px)`;
  return make("div", { className: "reply" }, text, parts.some((p) => p.kept) ? make("p", { className: "note muted", textContent: t("panel.kept") }) : "", make("div", { className: "row" }, copy));
}
function fit() { if (framed) send({ type: "size", height: Math.ceil(document.body.getBoundingClientRect().height) }); }

function elsewhere() {   // the toolbar button on a page where the guard does not run
  DM.strings.setLanguage(settings.language);
  document.documentElement.dir = DM.strings.dir;
  $("title").textContent = "DataMuzzle";
  $("main").replaceChildren(make("p", { className: "lead", textContent: t("panel.elsewhere") }), make("div", { className: "sites" }, ...DM.sites.SITES.map((s) => {
      const b = make("button", { type: "button", textContent: s.name });
      b.addEventListener("click", () => { chrome.tabs.create({ url: `https://${s.hosts[0]}${s.path ?? "/"}` }); window.close(); });
      return b;
    })), make("p", { className: "note muted", textContent: t("panel.reload") }));
  $("settings").textContent = t("panel.settings"); $("footer").hidden = false;
}

// ---------------------------------------------------------------- start
$("fox").append(DM.fox(28));
body.classList.toggle("popup", !framed);
body.classList.toggle("phone", /Android/.test(navigator.userAgent));
body.classList.toggle("finger", navigator.maxTouchPoints > 0);
if (framed) watch(); else body.classList.add("armed");
const settings = await DM.settings.load();
document.documentElement.classList.toggle("dark", !framed && matchMedia("(prefers-color-scheme: dark)").matches);
$("settings").addEventListener("click", async (e) => { if (await real(e)) chrome.tabs ? chrome.runtime.openOptionsPage() : chrome.runtime.sendMessage({ type: "options" }); });
$("close").addEventListener("click", (e) => { if (e.isTrusted) send({ type: "close" }); });
addEventListener("keydown", (e) => { if (e.key === "Escape") send({ type: "close" }); });
$("power").addEventListener("change", async (e) => {
  const want = e.target.checked;
  if (!(await real(e))) { $("power").checked = !want; return; }
  const s = await DM.settings.load();
  if (want) delete s.off[last.key]; else s.off[last.key] = true;
  await DM.settings.save(s);
});

// The guard hands each frame it opens a ticket, good for one connection: a copy of this frame opened by the page gets nothing.
const ticket = `frame:${location.hash.slice(1)}`;
if (framed && !chrome.tabs) {   // Firefox: a page of ours in a website's frame may only talk to our own worker, which passes everything on
  port = chrome.runtime.connect({ name: ticket });
  setInterval(() => send({ type: "stay" }), 10000);   // a worker that hears nothing is put to sleep, and the line with it
} else {
  const own = await chrome.tabs.getCurrent();   // the tab this page is in; none for the toolbar window
  if (!framed && own) return elsewhere();        // a site opened this page as a tab: there it could be put under a second click
  const tab = framed ? own : (await chrome.tabs.query({ active: true, currentWindow: true }))[0];
  if (tab?.id === undefined) return elsewhere();
  port = chrome.tabs.connect(tab.id, { name: framed ? ticket : "toolbar", frameId: 0 });
}
port.onMessage.addListener((m) => {
  if (m?.type === "view") {
    const shown = JSON.stringify([m.view, m.on, m.items, m.allowed, m.file, m.refused]);
    if (shown !== drawn) { drawn = shown; arm(true); }   // the rows changed: a click already under way was meant for another one
    last = m; draw();
  }
  else if (m?.type === "moved") arm(true);
  else if (m?.type === "sight") { if (views.outside !== (m.yes === true)) { views.outside = m.yes === true; arm(); } }
  else if (m?.type === "looked") { answer?.(m.yes === true); answer = null; }
});
port.onDisconnect.addListener(() => { void chrome.runtime.lastError; port = null; if (!last) elsewhere(); });
})();
