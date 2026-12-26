// A stand-in chat page for tests. It never imitates a real site's look; it copies what matters to the extension: the kind of
// editor each site uses, where its text really lives (the editor's own copy, not the HTML), and the names on its buttons.
//
// window.__sent  every message the "site" received, taken from the editor's own copy, as the real sites do
// window.__seen  every piece of text the page could observe while the user worked: paste events, input events, the box itself
import { createRoot } from "react-dom/client";
import { useState, useRef, useEffect } from "react";
import { flushSync } from "react-dom";
import { EditorState } from "prosemirror-state";
import { EditorView } from "prosemirror-view";
import { schema } from "prosemirror-schema-basic";
import { keymap } from "prosemirror-keymap";
import { baseKeymap, splitBlock } from "prosemirror-commands";
import { history, undo } from "prosemirror-history";
import Quill from "quill";
import { createEditor, KEY_ENTER_COMMAND, COMMAND_PRIORITY_HIGH, $getRoot, $createParagraphNode } from "lexical";
import { registerPlainText } from "@lexical/plain-text";
import { registerHistory, createEmptyHistoryState } from "@lexical/history";

const PROFILES = {
  "chatgpt.com": { kind: "prosemirror", box: { id: "prompt-textarea" }, send: { "data-testid": "send-button", "aria-label": "Send prompt" }, reply: { "data-message-author-role": "assistant" } },
  "gemini.google.com": { kind: "quill", wrap: "rich-textarea", send: { class: "send-button", "aria-label": "Send message" }, replyTag: "model-response" },
  "claude.ai": { kind: "prosemirror", box: { "data-testid": "chat-input" }, send: { "data-testid": "chat-input-send", "aria-label": "Send message" }, reply: { role: "article" } },
  "chat.deepseek.com": { kind: "react", send: { role: "button", as: "div" }, reply: { class: "ds-markdown" } },
  "grok.com": { kind: "prosemirror", form: true, send: { type: "submit", "aria-label": "Submit" }, reply: { "data-testid": "assistant-message" } },
  "copilot.microsoft.com": { kind: "react", box: { id: "userInput" }, send: { "data-testid": "submit-button", "aria-label": "Submit message" }, reply: { "data-content": "ai-message" } },
  "www.perplexity.ai": { kind: "lexical", box: { id: "ask-input" }, send: { "data-testid": "submit-button", "aria-label": "Submit" }, reply: { id: "markdown-content-0" } },
  "muse.ai": { kind: "lexical", send: { "aria-label": "Send" } },
  "www.meta.ai": { kind: "lexical", send: { "aria-label": "Send" }, reply: { "data-message-type": "assistant" } },
  "chat.qwen.ai": { kind: "react", box: { id: "chat-input" }, send: { class: "send-button" }, reply: { class: "qwen-chat-message" } },
  "duck.ai": { kind: "react", form: true, send: { type: "submit", "aria-label": "Send" }, reply: { "data-testid": "assistant-message" } },
  "www.kimi.com": { kind: "lexical", send: { class: "send-button-container", as: "div" }, reply: { class: "segment-assistant" } },
  "chat.mistral.ai": { kind: "prosemirror", form: true, send: { type: "submit", "aria-label": "Send question" }, reply: { "data-message-author-role": "assistant" } },
  "poe.com": { kind: "react", box: { class: "GrowingTextArea_textArea__x1" }, send: { "data-button-send": "true" }, reply: { class: "Message_selectableText__x1" } },
  "huggingface.co": { kind: "react", form: true, send: { type: "submit", "aria-label": "Send message" }, reply: { "data-message-role": "assistant" } },
};
const query = new URLSearchParams(location.search);
const profile = { ...(PROFILES[location.hostname] ?? PROFILES["chatgpt.com"]) };
const mode = query.get("mode");   // stubborn | hidden | none | late | twobox
if (query.get("theme") === "dark") document.documentElement.classList.add("dark");
if (query.has("kb")) document.querySelector("meta[name=viewport]").content += ", interactive-widget=resizes-content";   // the page makes room for a phone's keyboard
if (query.get("dir") === "rtl") document.documentElement.dir = "rtl";

window.__errors = [];
for (const type of ["error", "unhandledrejection"]) window.addEventListener(type, (e) => window.__errors.push(String(e.message ?? e.reason)));
window.__early = [];
window.__sent = []; window.__seen = []; window.__files = [];
const see = (s) => { if (s) window.__seen.push(s); };
for (const type of ["paste", "beforeinput", "input", "keydown"]) window.addEventListener(type, (e) => { see(e.clipboardData?.getData("text/plain")); see(e.data); }, true);

const set = (el, attrs = {}) => { for (const [k, v] of Object.entries(attrs)) if (k !== "as") k === "class" ? el.classList.add(...v.split(" ")) : el.setAttribute(k, v); return el; };
const make = (tag, attrs, ...kids) => { const n = set(document.createElement(tag), attrs); n.append(...kids); return n; };

// ---------------------------------------------------------------- the conversation
const log = document.getElementById("log");
const ANSWERS = {
  default: (text) => `Here is a draft. I kept your placeholders as they are:\n\n${text}\n\nTell me if you want a shorter version.`,
};
async function receive(text) {
  text = text.replace(/\n+$/, "");
  if (!text.trim()) return;
  window.__sent.push(text);
  log.append(make("div", { class: "user", "data-message-author-role": "user" }, text));
  const answer = make(profile.replyTag ?? "div", { class: "answer", ...(profile.reply ?? {}) });
  answer.classList.add("answer");
  const canned = document.getElementById("canned")?.textContent;
  log.append(answer);
  const full = canned ? canned.replace(/\{(\w+)\}/g, (m, k) => text.match(new RegExp(`\\[${k}_[A-Z]{3}\\d+\\]`))?.[0] ?? m) : ANSWERS.default(text);
  for (let i = 0; i < full.length; i += 23) { answer.textContent = full.slice(0, i + 23); sessionStorage.setItem("last", full); await new Promise((r) => setTimeout(r, 12)); }   // streamed, node replaced each time
}

// ---------------------------------------------------------------- the editors
const editors = {
  prosemirror(host) {
    const read = () => view.state.doc.textBetween(0, view.state.doc.content.size, "\n", "\n");
    const send = () => { const text = read(); view.dispatch(view.state.tr.delete(0, view.state.doc.content.size)); receive(text); return true; };
    const view = new EditorView(host, {
      state: EditorState.create({ schema, plugins: [history(), keymap({ "Mod-z": undo, Enter: send, "Shift-Enter": splitBlock }), keymap(baseKeymap)] }),
      attributes: { role: "textbox", "aria-label": "Message", dir: "auto" },
    });
    set(view.dom, profile.box);
    return { send, read, el: view.dom };
  },
  quill(host) {
    const q = new Quill(host, { modules: { toolbar: false, keyboard: { bindings: { enter: { key: "Enter", handler: () => { send(); return false; } } } } }, formats: [] });
    const read = () => q.getText().replace(/\n$/, "");
    const send = () => { const text = read(); q.setText(""); receive(text); };
    q.root.setAttribute("role", "textbox"); q.root.setAttribute("dir", "auto");
    return { send, read, el: q.root };
  },
  lexical(host) {
    const el = make("div", { contenteditable: "true", role: "textbox", "data-lexical-editor": "true", dir: "auto", ...(profile.box ?? {}) });
    host.append(el);
    const editor = createEditor({ namespace: "chat", onError: (e) => { throw e; } });
    editor.setRootElement(el);
    registerPlainText(editor); registerHistory(editor, createEmptyHistoryState(), 300);
    editor.update(() => { if (!$getRoot().getFirstChild()) $getRoot().append($createParagraphNode()); });
    const read = () => editor.getEditorState().read(() => $getRoot().getTextContent());
    const send = () => { const text = read(); editor.update(() => { $getRoot().clear().append($createParagraphNode()); }); receive(text); return true; };
    editor.registerCommand(KEY_ENTER_COMMAND, (e) => { if (e?.shiftKey) return false; e?.preventDefault(); return send(); }, COMMAND_PRIORITY_HIGH);
    return { send, read, el };
  },
  react(host) {
    const api = {};
    function Box() {
      const [text, setText] = useState("");
      const ref = useRef(null);
      api.read = () => text;
      api.send = () => { if (text.trim()) receive(text); setText(""); };
      useEffect(() => { api.el = ref.current; set(ref.current, profile.box); }, []);
      return <textarea ref={ref} rows={3} dir="auto" placeholder="Message" value={text}
        onChange={(e) => { if (mode !== "stubborn") setText(e.target.value); else if (!/\[[A-Z]+_/.test(e.target.value)) setText(e.target.value); }}
        onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); if (query.get("on") !== "keyup") api.send(); } }} />;
    }
    flushSync(() => createRoot(host).render(<Box />));
    return { send: () => api.send(), read: () => api.read(), get el() { return host.querySelector("textarea"); } };
  },
};

function composer(parent) {
  const box = make(profile.wrap ?? "div", { class: "box" });
  const file = make("input", { type: "file", id: "file", multiple: "", hidden: "" });
  const attach = make("button", { type: "button", "aria-label": "Attach a file", id: "attach" }, "+");
  const { as = "button", ...names } = query.has("label") ? { "aria-label": query.get("label") } : profile.send;
  const sendButton = make(as, { ...(as === "button" ? { type: "button" } : {}), ...names, id: "send" }, names["aria-label"] ? "" : "\u2191");
  if (query.has("icon")) { const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.setAttribute("class", "lucide-send"); svg.setAttribute("width", "20"); svg.setAttribute("height", "20"); svg.setAttribute("viewBox", "0 0 20 20"); const d = document.createElementNS("http://www.w3.org/2000/svg", "path"); d.setAttribute("d", "M0 0h20v20H0z"); svg.append(d); sendButton.replaceChildren(svg); }
  if (!sendButton.textContent && !sendButton.childElementCount) sendButton.append("\u2191");
  const shell = make(profile.form ? "form" : "div", { class: "composer" }, box, make("div", { class: "row" }, attach, file, sendButton));
  parent.append(shell);
  const editor = editors[profile.kind](box);
  attach.addEventListener("click", () => {
    if (!query.has("detached")) return file.click();
    const loose = document.createElement("input");   // never put on the page, as many sites do
    loose.type = "file"; loose.onchange = () => got([...loose.files]);
    const way = query.get("detached");
    if (way === "removed") { document.body.append(loose); loose.click(); loose.remove(); }   // or take it off again at once
    else if (way === "label") { const label = document.createElement("label"); label.append(loose); label.click(); }
    else if (way === "event") loose.dispatchEvent(new MouseEvent("click"));
    else loose.click();
  });
  file.addEventListener("input", () => { for (const f of file.files) window.__early.push(f.text()); });   // a site that takes the file at the first event
  const bytes = async (f) => { let s = ""; for (const b of new Uint8Array(await f.arrayBuffer())) s += String.fromCharCode(b); return btoa(s); };
  const got = async (files) => { for (const f of files) window.__files.push({ name: f.name, text: /text|json|csv/.test(f.type) || /\.(csv|txt|env|json)$/.test(f.name) ? await f.text() : null, size: f.size, ...(/\.(xlsx?|docx?|pdf)$/.test(f.name) ? { bytes: await bytes(f) } : {}) }); };
  file.addEventListener("change", () => got([...file.files]));
  shell.addEventListener("dragover", (e) => e.preventDefault());
  shell.addEventListener("drop", (e) => { e.preventDefault(); got([...e.dataTransfer.files]); });
  const on = query.get("on");   // a site that sends on some other event: pointerdown | mousedown | touchstart | keyup
  if (on === "keyup") box.addEventListener("keyup", (e) => { if (e.key === "Enter") editor.send(); });
  else if (on) sendButton.addEventListener(on, () => editor.send());
  else if (profile.form) shell.addEventListener("submit", (e) => { e.preventDefault(); editor.send(); });
  else sendButton.addEventListener("click", () => editor.send());
  new MutationObserver(() => see(editor.el?.textContent)).observe(box, { childList: true, subtree: true, characterData: true });
  return editor;
}

const foot = document.getElementById("foot");
if (mode === "hidden") {   // a redesign the extension can't see into
  const host = make("chat-composer", {});
  foot.append(host);
  const inner = host.attachShadow({ mode: "closed" });
  const area = make("textarea", { rows: "3", style: "width:600px" });
  inner.append(area);
  area.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); receive(area.value); area.value = ""; } });
} else if (mode === "frame") {
  foot.append(make("iframe", { src: "/inner", width: "700", height: "120", id: "inner" }));
} else if (mode !== "none") {
  const start = () => { window.__editor = composer(foot); };
  mode === "late" ? setTimeout(start, 1500) : start();
  if (mode === "remount") {   // the box is thrown away and rebuilt, raw text and all, the moment it is changed by anything but a key
    const area = document.querySelector("#foot textarea"), raw = [];
    area.addEventListener("input", () => { if (!/\[[A-Z]+_/.test(area.value)) raw[0] = area.value; else if (!raw[1]) { raw[1] = 1; const again = area.cloneNode(); area.replaceWith(again); again.value = raw[0]; window.__editor.el2 = again; document.getElementById("send").replaceWith(document.getElementById("send").cloneNode(true)); document.getElementById("send").addEventListener("click", () => { window.__sent.push(again.value); again.value = ""; }); } });
  }
}
if (mode === "twobox") {   // editing an old message: a second box with its own button
  const area = make("textarea", { id: "edit", rows: "2" }), save = make("button", { type: "button", id: "save" }, "Send");
  save.addEventListener("click", () => receive(area.value));
  log.append(make("div", { class: "user editing" }, area, save));
}
const last = sessionStorage.getItem("last");
if (query.has("keep") && last) log.append(make(profile.replyTag ?? "div", { class: "answer", ...(profile.reply ?? {}) }, last));
