// The guard's own files on a page without a browser (jsdom), with a phone keyboard that can be made to misbehave: words left open,
// ends that come late, a break in the middle of a hide. A real keyboard can't be told to do that, and the emulator is too slow to hit
// the moment. The events are those Firefox for Android was seen to give with Gboard.
import { JSDOM } from "jsdom";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const EXT = join(dirname(fileURLToPath(import.meta.url)), "../../extension");
const inside = createRequire(import.meta.url)(join(dirname(fileURLToPath(import.meta.resolve("jsdom"))), "generated/idl/webidl2js-internals.js"));   // lets a test make an event that reads as the person's own
const SCRIPTS = JSON.parse(readFileSync(join(EXT, "manifest.json"))).content_scripts.find((c) => c.world !== "MAIN").js;
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** sendsOn: what the site takes for "send" beside the Enter key: "compositionend" or "input" whose word ends with a break. */
export async function page({ sendsOn = null, trustedEnd = true, before = () => {} } = {}) {
  const w = new JSDOM(`<!doctype html><body><textarea></textarea><button aria-label="Send">Go</button>`, { url: "https://chat.deepseek.com/", runScripts: "outside-only", pretendToBeVisual: true }).window, d = w.document;
  const box = d.querySelector("textarea"), button = d.querySelector("button"), site = { copy: "", sent: [], saw: [] };
  // what jsdom has not got: a layout, the top layer, fingers
  const rect = (x, y, width, height) => ({ x, y, left: x, top: y, right: x + width, bottom: y + height, width, height });
  w.Element.prototype.getBoundingClientRect = function () { return this === box ? rect(10, 600, 300, 60) : this === button ? rect(315, 610, 40, 40) : rect(0, 0, 100, 30); };
  Object.assign(w, { innerWidth: 360, innerHeight: 740, IntersectionObserver: class { observe() {} disconnect() {} }, IntersectionObserverEntry: class {}, matchMedia: () => ({ matches: false }), requestIdleCallback: (f) => w.setTimeout(f, 1),
    Touch: class { constructor(i) { Object.assign(this, i); } }, TouchEvent: class extends w.UIEvent {}, visualViewport: Object.assign(new w.EventTarget(), { width: 360, height: 740, offsetLeft: 0, offsetTop: 0 }) });
  w.PointerEvent ??= class extends w.MouseEvent {};
  Object.defineProperty(w.navigator, "maxTouchPoints", { value: 5 });
  d.elementsFromPoint = () => [box];
  Object.assign(w.HTMLElement.prototype, { showPopover() {}, hidePopover() {} });
  const matches = w.Element.prototype.matches;
  w.Element.prototype.matches = function (s) { return s === ":popover-open" || matches.call(this, s); };
  w.chrome = { runtime: { id: "x", getURL: (u) => u, sendMessage: async () => null, onConnect: { addListener() {} }, onMessage: { addListener() {} } },
    storage: { local: { get: async () => ({ settings: { language: "en" } }), set: async () => {} }, onChanged: { addListener() {} } } };

  const trusted = (target, e) => { const i = inside.implForWrapper(e); i.isTrusted = true; inside.implForWrapper(target)._dispatch(i); return !e.defaultPrevented; };
  const give = (Kind, type, more) => trusted(box, new w[Kind](type, { bubbles: true, composed: true, ...more }));
  const put = (text, from, to) => box.setRangeText(text, from, to, "end");
  const insert = (data) => { if (!give("InputEvent", "beforeinput", { data, inputType: "insertText", cancelable: true })) return; put(data, box.selectionStart, box.selectionEnd); give("InputEvent", "input", { data, inputType: "insertText" }); };
  d.execCommand = (inputType, _, data) => { insert(inputType === "insertText" ? data : "\n"); return true; };   // Firefox fires both events for an add-on's edit
  let open = null;   // the word the keyboard has open: where it starts, and what it is
  const keyboard = {
    /** Letter by letter, each a word of its own at once. */
    type(text) { for (const c of text) if (give("KeyboardEvent", "keydown", { key: c, cancelable: true })) insert(c); },
    /** Write the open word anew. */
    word(data) {
      if (!open) { give("CompositionEvent", "compositionstart", { data: "" }); open = { at: box.selectionStart, text: "" }; }
      give("CompositionEvent", "compositionupdate", { data });
      give("InputEvent", "beforeinput", { data, inputType: "insertCompositionText" });
      put(data, open.at, open.at + open.text.length); open.text = data;
      give("InputEvent", "input", { data, inputType: "insertCompositionText" });
    },
    /** Take the last word of the text up again. */
    reopen() { give("CompositionEvent", "compositionstart", { data: "" }); const at = box.value.search(/\S+$/); open = { at, text: box.value.slice(at) }; },
    close() {
      if (!open) return;
      const data = open.text; open = null;
      const e = new w.CompositionEvent("compositionend", { data, bubbles: true, composed: true });
      trustedEnd ? trusted(box, e) : box.dispatchEvent(e);
      give("InputEvent", "input", { data, inputType: "insertCompositionText" });
    },
    enter() { return give("KeyboardEvent", "keydown", { key: "Enter", keyCode: 13, cancelable: true }); },
    clipboard: insert,
    newLine() { if (give("InputEvent", "beforeinput", { inputType: "insertParagraph", cancelable: true })) { put("\n", box.selectionStart, box.selectionEnd); give("InputEvent", "input", { inputType: "insertParagraph" }); } },
  };
  const blur = w.HTMLElement.prototype.blur;
  w.HTMLElement.prototype.blur = function () { if (this === box) keyboard.close(); blur.call(this); };

  before(w);
  for (const f of SCRIPTS) w.eval(readFileSync(join(EXT, f), "utf8"));
  // the site, in line behind the guard: it keeps its own copy of the text, as React does, and sends that
  const send = () => { if (site.copy.trim()) site.sent.push(site.copy.trim()); site.copy = box.value = ""; };
  box.addEventListener("input", () => { site.copy = box.value; site.saw.push(box.value); });
  box.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); send(); } });
  if (sendsOn) box.addEventListener(sendsOn, (e) => { if (/\n$/.test(e.data ?? "")) send(); });
  button.addEventListener("click", send);
  box.focus();
  await wait(250);
  return { ...keyboard, site, box, w, async done(ms = 900) { await wait(ms); w.close(); return site.sent.map((s) => s.replace(/\[([A-Z]+)_[A-Z]{3}(\d+)\]/g, "[$1_$2]")); },
    tapSend() { for (const [Kind, type] of [["PointerEvent", "pointerdown"], ["PointerEvent", "pointerup"], ["MouseEvent", "mousedown"], ["MouseEvent", "mouseup"], ["MouseEvent", "click"]]) trusted(button, new w[Kind](type, { bubbles: true, cancelable: true, composed: true })); } };
}
