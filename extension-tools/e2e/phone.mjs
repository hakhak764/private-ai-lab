// A phone, driven from outside the browser: taps and keys go through Android itself (adb), so they arrive in Firefox the way a
// finger and the on-screen keyboard bring them. Used by android.mjs.
import { execFileSync } from "node:child_process";
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";

export const adb = (...args) => execFileSync("adb", args, { encoding: "utf8", maxBuffer: 1 << 26, stdio: ["ignore", "pipe", "pipe"] }).trim();
export const shell = (...args) => adb("shell", ...args);
export const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** What stands on the screen, as Android's own accessibility service sees it: text, name, place. */
export function screen(...how) {
  let xml = "";
  for (let i = 0; i < 4 && !xml.includes("<node"); i++) {
    try { shell("uiautomator", "dump", ...how, "/sdcard/ui.xml"); xml = adb("exec-out", "cat", "/sdcard/ui.xml"); } catch { /* the screen was moving */ }
  }
  const plain = (s) => s.replace(/&#(\d+);/g, (m, n) => String.fromCodePoint(n)).replace(/&quot;/g, '"').replace(/&apos;/g, "'").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&");
  return [...xml.matchAll(/<node ([^>]*)>/g)].map(([, a]) => {
    const get = (k) => plain(new RegExp(` ${k}="([^"]*)"`).exec(` ${a}`)?.[1] ?? "");
    const [x0, y0, x1, y1] = (get("bounds").match(/-?\d+/g) ?? [0, 0, 0, 0]).map(Number);
    return { text: get("text"), name: get("content-desc"), id: get("resource-id"), kind: get("class"), app: get("package"), x: (x0 + x1) / 2, y: (y0 + y1) / 2, box: [x0, y0, x1, y1] };
  });
}
export const find = (what, nodes = screen()) => nodes.find((n) => what.test(n.text) || what.test(n.name));
export const tapAt = (x, y) => shell("input", "tap", String(Math.round(x)), String(Math.round(y)));
export async function tapOn(what, seconds = 15) {
  const end = Date.now() + seconds * 1000;
  let nodes = [];
  do { nodes = screen(); const hit = find(what, nodes); if (hit) { tapAt(hit.x, hit.y); await wait(700); return hit; } await wait(500); } while (Date.now() < end);
  throw new Error(`not on the screen: ${what}\n     it shows ${nodes.map((n) => n.text || n.name).filter(Boolean).join(" | ").slice(0, 900)}`);
}
export async function scrollTo(what) { for (let i = 0; i < 8 && !find(what); i++) { shell("input", "swipe", "540", "1900", "540", "900", "300"); await wait(700); } }

// Google's keyboard in English, on a screen of 1080 x 2400. Its letters are not in the screen's list, so they are found by their place.
export const KEY = { " ": [594, 2182], "\n": [993, 2182], "\b": [993, 2025], ".": [861, 2182] };
for (const [y, x0, letters] of [[1715, 58, "qwertyuiop"], [1868, 112, "asdfghjkl"], [2025, 218, "zxcvbnm"]]) [...letters].forEach((c, i) => { KEY[c] = [Math.round(x0 + i * 106.9), y]; });
/** Type as a thumb does. The keyboard keeps the last word open (underlined) until a space or another tap. */
export const typeOn = (text) => shell([...text].map((c) => `input tap ${KEY[c].join(" ")}`).join("; "));

export const keyboardUp = () => /mInputShown=true/.test(shell("dumpsys", "input_method"));

/** What the overlay draws can't be asked for (a closed shadow root), but it can be seen: the middle of every stretch of this colour, at least so wide, on the rows from y0 to y1. */
export function look([r, g, b], wide, y0, y1) {
  const raw = execFileSync("adb", ["exec-out", "screencap"], { maxBuffer: 1 << 26 }), w = raw.readUInt32LE(0), h = raw.readUInt32LE(4), start = raw.length - w * h * 4, found = [];
  for (let y = Math.max(0, Math.round(y0)); y < Math.min(h, y1); y++) for (let x = 0, run = 0; x <= w; x++) {
    const i = start + (y * w + x) * 4;
    if (x < w && Math.abs(raw[i] - r) + Math.abs(raw[i + 1] - g) + Math.abs(raw[i + 2] - b) < 12) run++;
    else { if (run >= wide) found.push({ x: x - run / 2, y, wide: run }); run = 0; }
  }
  return found;
}

let shots = 0;
export function picture(name) {
  mkdirSync("out/android", { recursive: true });
  const file = join("out/android", `${String(++shots).padStart(2, "0")}-${name}.png`);
  writeFileSync(file, execFileSync("adb", ["exec-out", "screencap", "-p"], { maxBuffer: 1 << 26 }));
  return file;
}
