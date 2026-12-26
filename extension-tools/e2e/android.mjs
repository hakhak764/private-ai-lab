// The real extension in the real Firefox for Android, on Google's phone emulator. The chat hosts are pointed at a local server
// (network.dns.localDomains), so no live site is contacted.
// Run: npm run android -- install | write | panel | files | arabic   (needs a running emulator, adb, geckodriver, openssl and Firefox installed on the emulator)
import { createServer } from "node:https";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { execFileSync, spawn } from "node:child_process";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import assert from "node:assert/strict";
import { Builder, By, Capabilities } from "selenium-webdriver";
import { adb, shell, wait, screen, find, tapAt, tapOn, scrollTo, keyboardUp, typeOn, KEY, look, picture } from "./phone.mjs";

const here = dirname(fileURLToPath(import.meta.url)), root = join(here, "../..");
const APP = process.env.FIREFOX_APP ?? "org.mozilla.firefox";
const PART = process.argv[2] ?? "write";
const LANG = PART === "arabic" ? "ar" : "en";
const HOSTS = ["chatgpt.com", "gemini.google.com", "www.perplexity.ai", "copilot.microsoft.com"];
execFileSync("python3", [join(root, "extension-tools/build.py"), "--pack"], { stdio: "inherit" });
const addon = join(root, "dist", execFileSync("ls", [join(root, "dist")]).toString().split("\n").find((f) => f.startsWith("datamuzzle-firefox")));

const dir = mkdtempSync(join(tmpdir(), "dm-"));
execFileSync("openssl", ["req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=localhost", "-addext", `subjectAltName=${HOSTS.map((h) => `DNS:${h}`).join(",")}`,
  "-keyout", join(dir, "k.pem"), "-out", join(dir, "c.pem")], { stdio: "ignore" });
const f = (n) => readFileSync(join(here, "../fixtures", n));
const CSP = "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; frame-src 'none'; connect-src 'none'; base-uri 'none'";
const server = createServer({ key: readFileSync(join(dir, "k.pem")), cert: readFileSync(join(dir, "c.pem")) }, (req, res) => {
  const path = req.url.split("?")[0];
  if (path === "/fixture.js") return res.writeHead(200, { "content-type": "text/javascript" }).end(f("app.bundle.js"));
  if (path === "/fixture.css") return res.writeHead(200, { "content-type": "text/css" }).end(f("page.css"));
  res.writeHead(200, { "content-type": "text/html; charset=utf-8", "content-security-policy": CSP }).end(f("page.html"));
}).listen(8443);
if (LANG === "ar") {   // the whole phone in Arabic
  shell("setprop", "persist.sys.locale", "ar-TN"); shell("setprop", "sys.boot_completed", "0"); shell("stop"); await wait(2000); shell("start");
  for (let i = 0; i < 90 && shell("getprop", "sys.boot_completed") !== "1"; i++) await wait(1000);
  await wait(8000);
}
adb("reverse", "tcp:8443", "tcp:8443");

const gecko = spawn("geckodriver", ["--port", "4545", "--allow-system-access"], { stdio: ["ignore", "inherit", "inherit"] });
await wait(1500);
const start = () => new Builder().usingServer("http://127.0.0.1:4545").withCapabilities(new Capabilities({
  browserName: "firefox", acceptInsecureCerts: true,
  "moz:firefoxOptions": { androidPackage: APP, androidIntentArguments: ["-a", "android.intent.action.VIEW", "-d", "about:blank", "--ez", "performancetest", "true"],
    prefs: { "network.dns.localDomains": HOSTS.join(","), "network.proxy.type": 0, "dom.events.testing.asyncClipboard": true, "xpinstall.signatures.required": false } },
})).build();
const driver = await start().catch((e) => { console.log("once more:", e.message); return wait(5000).then(start); });   // a phone that has only just started may not be ready

const plain = (s) => s.replace(/\[([A-Z]+)_[A-Z]{3}(\d+)\]/g, "[$1_$2]");
const js = (code, ...args) => driver.executeScript(code, ...args);
const sent = () => js("return window.__sent");
const box = () => js("return window.__editor.read()");
const state = () => js(`const v = visualViewport, r = window.__editor?.el.getBoundingClientRect(); return { box: window.__editor?.read(), sent: window.__sent, seen: window.__seen?.slice(-4), errors: window.__errors, ours: document.querySelectorAll('datamuzzle-overlay').length,
  inner: [innerWidth, innerHeight], visual: [v.width, v.height, v.offsetTop, v.pageTop, v.scale].map((n) => Math.round(n * 100) / 100), rect: r && [r.left, r.top, r.right, r.bottom].map(Math.round), ratio: devicePixelRatio, at: [mozInnerScreenX, mozInnerScreenY] }`);
const eventually = async (fn, want, note) => { let got; for (let i = 0; i < 25; i++) { got = await fn(); try { assert.deepEqual(got, want); return; } catch { await wait(200); } } throw new Error(`${note ?? ""} wanted ${JSON.stringify(want)}\n     got ${JSON.stringify(got)}`); };
let failed = 0;
const check = async (name, fn) => {
  const t = Date.now();
  try { await fn(); console.log("ok  ", name, `${Math.round((Date.now() - t) / 100) / 10} s`); }
  catch (e) { failed++; await driver.switchTo().defaultContent().catch(() => {}); console.log("FAIL", name, "\n    ", String(e.message ?? e).slice(0, 1500), "\n     state", JSON.stringify(await state().catch(String))); picture("failed"); }
  await driver.switchTo().defaultContent().catch(() => {});
};

// ---------------------------------------------------------------- where things stand on the screen
/** The page's view: how far the keyboard has pushed the page up, and how big a CSS pixel is. */
const view = () => js("const v = visualViewport; return { x: v.offsetLeft, y: v.offsetTop, w: v.width, h: v.height, ratio: devicePixelRatio, top: mozInnerScreenY, left: mozInnerScreenX }");
const tapPage = async (x, y, v) => { v ??= await view(); if (y < v.y || y > v.y + v.h) throw new Error(`(${x}, ${y}) is not in view: ${JSON.stringify(v)}`); tapAt((v.left + x - v.x) * v.ratio, (v.top + y - v.y) * v.ratio); await wait(350); };
const rectOf = (css) => js("const r = document.querySelector(arguments[0]).getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, left: r.left, top: r.top, right: r.right, bottom: r.bottom }", css);
const tap = async (css) => { const r = await rectOf(css); await tapPage(r.x, r.y); };
/** The pill can't be asked where it is (a closed shadow root): it stands above the far end of the message box. */
const tapPill = async () => { const r = await rectOf(BOX); await tapPage(LANG === "ar" ? r.left + 40 : r.right - 40, r.top - 14 - 18); };
/** Work inside the panel. fn gets press(css), which taps that button on the phone's screen. */
async function inPanel(fn) {
  const size = await js("return window.length");
  assert.equal(size, 0, "the page can't see the panel's frame");
  for (let i = 0; ; i++) {
    await wait(200);
    try {
      let there = false;
      for (const n of [0, 1]) { await driver.switchTo().defaultContent(); if (await driver.switchTo().frame(n).then(() => true, () => false) && await js("return !!document.getElementById('title')?.textContent")) { there = true; break; } }
      if (!there) throw new Error("the panel stayed empty");
      if (!(await js("return document.body.classList.contains('armed')"))) throw new Error("the panel's buttons stayed locked");
      break;
    } catch (e) { if (i > 25) throw e; }
  }
  await driver.switchTo().defaultContent(); await wait(500);   // the keyboard may still be on its way out
  const v = await view();
  for (const n of [0, 1]) { await driver.switchTo().defaultContent(); if (await driver.switchTo().frame(n).then(() => true, () => false) && await js("return !!document.getElementById('title')?.textContent")) break; }
  const press = async (css, again = true) => {
    const at = await js("const r = [...document.querySelectorAll(arguments[0])][0].getBoundingClientRect(); return { x: mozInnerScreenX + r.left + r.width / 2, y: mozInnerScreenY + r.top + r.height / 2, w: r.width, h: r.height }", css);
    tapAt((at.x - v.x) * v.ratio, (at.y - v.y) * v.ratio);
    await wait(700);
    // The panel asks for a second press when it was still moving at the first. A slow emulator gets there.
    if (again && await js("return document.getElementById('again')?.hidden === false").catch(() => false)) { console.log("     asked to press once more"); await wait(500); return press(css, false); }
    return at;
  };
  const place = await js("return { left: mozInnerScreenX, top: mozInnerScreenY, w: innerWidth, h: innerHeight, wide: document.documentElement.scrollWidth, title: document.getElementById('title').textContent, text: document.getElementById('main').innerText }");
  Object.assign(place, { left: place.left - v.x, top: place.top - v.y - v.top }); place.right = place.left + place.w; place.bottom = place.top + place.h;
  try { return await fn({ press, place, view: v }); } finally { await driver.switchTo().defaultContent().catch(() => {}); }
}
/** Out of the browser's settings, back to the page. */
const home = async () => { for (let i = 0; i < 6 && !find(/^More options$/); i++) { shell("input", "keyevent", "BACK"); await wait(900); } };
const BOX = "#foot textarea, #foot [contenteditable=true]";
const open = async (host, q = "?kb") => { await driver.get(`https://${host}:8443/${q}`); await driver.wait(() => js("return !!window.__editor && document.querySelectorAll('datamuzzle-overlay').length === 1"), 8000, "the page and the guard are up"); await wait(600); };
const typing = async () => keyboardUp() && await js("return visualViewport.height < 600");
const focus = async () => {
  for (let i = 0; i < 3 && !(await typing()); i++) { await tap(BOX); await driver.wait(typing, 4000).catch(() => {}); }
  assert.ok(await typing(), "the keyboard comes up"); await wait(1000);
};
/** The warning's red edge, on the part of the screen that the keyboard leaves free. */
const warned = async () => { const v = await view(); picture("warning"); assert.ok(look([179, 38, 30], 300, v.top * v.ratio, (v.top + v.h) * v.ratio).length, "a warning is on the screen"); };
const clip = (text) => driver.executeAsyncScript("const done = arguments[arguments.length - 1]; navigator.clipboard.writeText(arguments[0]).then(() => done(null), (e) => done(String(e)))", text);
const allWindows = () => screen("--windows").filter((n) => n.text || n.name).map((n) => `${n.app} ${JSON.stringify(n.text || n.name)} ${n.box}`).join("\n");
const list = () => screen().filter((n) => n.text || n.name).map((n) => `${JSON.stringify(n.text || n.name)} ${n.box}`).join("\n");
const TEXT = "My password is tulip", SAFE = "My password is [SECRET_1]";
/** Tap the sentence and leave its last word open. A slow emulator loses or mixes letters now and then, on pages without the extension just as well: then start afresh. */
async function words(again = 2) {
  typeOn(TEXT.toLowerCase()); await wait(800);
  const got = (await js("return document.querySelector(arguments[0]).value ?? document.querySelector(arguments[0]).innerText", BOX)).replace(/[\s\u200b\ufeff]+/g, " ").trim();
  if (got === TEXT) return;
  console.log("     the emulator wrote", JSON.stringify(got));
  if (!again) throw new Error("the emulator can't write");
  await driver.navigate().refresh(); await driver.wait(() => js("return !!window.__editor && document.querySelectorAll('datamuzzle-overlay').length === 1"), 8000); await wait(600);
  await focus(); return words(again - 1);
}
/** A long press in the box, then Paste in Android's own menu. */
async function pasteByMenu(text) {
  await clip(text);
  const r = await rectOf(BOX), v = await view(), x = (v.left + r.x - v.x) * v.ratio, y = (v.top + r.y - v.y) * v.ratio;
  shell("input", "swipe", x, y, x, y, "900"); await wait(900);
  const paste = screen("--windows").find((n) => /^(?:Paste|Coller|لصق)$/.test(n.text || n.name));
  assert.ok(paste, "Android offers Paste"); tapAt(paste.x, paste.y); await wait(900);
}

const PARTS = {
  // The way a person does it: the hidden menu, the file, "Add". This copy has no signature of Mozilla's, so the test switches that check off.
  async install() {
    await check("install from a file, by hand", async () => {
      adb("push", addon, "/sdcard/Download/datamuzzle.xpi");
      await tapOn(/^More options$/);
      for (let i = 0; i === 0 || (i < 4 && find(/^Close menu$/)); i++) { await scrollTo(/^Settings$/); await wait(500); await tapOn(/^Settings$/); await wait(1200); }   // a tap on a menu that is still rolling only stops it
      await scrollTo(/^About Firefox$/); await tapOn(/^About Firefox$/);
      const logo = screen().find((n) => /wordmark/.test(n.id));
      for (let i = 0; i < 5; i++) tapAt(logo.x, logo.y);
      await wait(500); picture("about");
      shell("input", "keyevent", "BACK"); await wait(800);
      await scrollTo(/^Install extension from file$/); picture("settings");
      await tapOn(/^Install extension from file$/); await wait(1500);
      await tapOn(/^datamuzzle\.xpi$/); await wait(1500);
      await tapOn(/^Add$/); await wait(1500);
      picture("added");
      await tapOn(/^OK$/); await wait(1000);
      await home();
    });
    await welcome();
    await check("installed that way, it guards the page", async () => {
      await open("chatgpt.com"); await focus();
      await words();
      await tap("#send");
      await eventually(async () => (await sent()).map(plain), [SAFE]);
    });
    await check("from the browser's menu", async () => {
      shell("input", "keyevent", "ESCAPE"); await wait(500);
      await tapOn(/^More options$/); await wait(500); picture("menu");
      if (!find(/^Manage extensions$/)) { await tapOn(/^Extensions/); await wait(1200); }
      const row = screen().filter((n) => n.text === "DataMuzzle").at(-1);
      tapAt(row.x, row.y); await wait(3000); picture("menu-panel"); console.log(list());
      assert.ok(find(/^Hidden from ChatGPT$/) && !find(/not running on this page/), "the panel is there, for this page");
    });
  },
  async arabic() {
    await quick();
    await check("Arabic, right to left", async () => {
      await open("chatgpt.com", "?kb&dir=rtl"); await focus();
      await pasteByMenu("اتصل بالسيد خالد بن عمر على الرقم 98123456 غدا");
      picture("pasted");
      await eventually(async () => plain(await box()).trim(), "اتصل بالسيد [NAME_1] على الرقم [PHONE_1] غدا");
      await tapPill();
      await inPanel(async ({ press, place, view: v }) => {
        picture("panel"); console.log("     ", JSON.stringify(place), JSON.stringify(v));
        assert.ok(place.left >= 0 && place.top >= 0 && place.right <= v.w + 1 && place.bottom <= v.h + 1, "all of it is on the screen");
        assert.ok(place.wide <= place.w, "nothing sticks out sideways");
        assert.ok(place.text.includes("خالد بن عمر"), "the values are listed");
      });
      await tap("#send");
      await eventually(async () => (await sent()).map((x) => plain(x).trim()), ["اتصل بالسيد [NAME_1] على الرقم [PHONE_1] غدا"]);
      await wait(1500); picture("answer");
    });
    await check("a warning, in Arabic", async () => {
      await open("copilot.microsoft.com", "?mode=stubborn&dir=rtl"); await focus();
      await driver.actions().sendKeys("هاتف السيد خالد بن عمر 98123456 الآن").perform(); await wait(900);
      shell("input", "keyevent", "ENTER"); await wait(2500);
      await warned(); assert.deepEqual(await sent(), []);
    });
  },
  async write() {
    await quick();
    for (const host of HOSTS) {
      await check(`${host}: the last word still open on the keyboard, tap Send`, async () => {
        await open(host); await focus();
        await words();
        if (host === HOSTS[0]) picture("typed");
        console.log("     box", JSON.stringify(await box()));
        await tap("#send");
        await eventually(async () => (await sent()).map(plain), ["My password is [SECRET_1]"]);
        await wait(1500);
        assert.equal((await box()).trim(), "", "nothing is left or comes back in the box");
        assert.ok(!(await js("return document.body.innerText")).includes("tulip"), "the word is nowhere on the page");
      });
      await check(`${host}: the keyboard's Enter`, async () => {
        await open(host); await focus();
        await words();
        tapAt(...KEY["\n"]); await wait(2500);
        console.log("     sent", JSON.stringify(await sent()), "box", JSON.stringify(await box()));
        assert.ok(!(await sent()).join().includes("tulip"), "sent in clear");
        const all = [...await sent(), await box()].map((x) => plain(x).trim()).filter(Boolean);
        assert.deepEqual(all, ["My password is [SECRET_1]"], "sent or kept, once, hidden");
      });
      await check(`${host}: hidden, then writing goes on`, async () => {
        await open(host); await focus();
        await words();
        await tapPill();
        await inPanel(({ press }) => press(".row button.main"));
        await eventually(async () => plain(await box()).trim(), "My password is [SECRET_1]");
        await wait(1000); if (!(await typing())) await focus();
        typeOn(" and fine "); await wait(800);   // the last space closes the word: an open one isn't in every editor's own text yet
        await eventually(async () => plain(await box()).trim(), "My password is [SECRET_1] and fine");
      });
      await check(`${host}: paste from Android's own menu`, async () => {
        await open(host); await focus();
        await pasteByMenu("هاتف السيد خالد بن عمر 98123456 الآن");
        await eventually(async () => plain(await box()).trim(), "هاتف السيد [NAME_1] [PHONE_1] الآن");
        assert.ok(!(await js("return window.__seen.join()")).includes("98123456"), "the page saw the value");
      });
      await check(`${host}: paste from the keyboard's own clipboard`, async () => {
        await open(host); await clip("Call Mr Karim Haddad on +974 5512 3456 today"); await focus();
        const key = (re) => screen("--windows").find((n) => /inputmethod/.test(n.app) && re.test(n.text || n.name));
        const go = async (re) => { const k = key(re); if (k) { tapAt(k.x, k.y); await wait(1200); } };
        if (!key(/Karim/)) await go(/^clipboard$/i);
        await go(/^turn on clipboard$/i);   // Gboard asks once
        const chip = key(/Karim/);
        if (!chip) console.log(allWindows());
        assert.ok(chip, "the keyboard offers it"); tapAt(chip.x, chip.y); await wait(900);
        await eventually(async () => plain(await box()).trim(), "Call Mr [NAME_1] on [PHONE_1] today");
        assert.ok(!(await js("return window.__seen.join()")).includes("Haddad"), "the page saw the value");
      });
    }
  },
  async panel() {
    await quick();
    for (const [name, q] of [["the page makes room for the keyboard", "?kb"], ["the keyboard lies over the page", ""], ["right to left", "?kb&dir=rtl"]]) await check(`panel: ${name}`, async () => {
      await open("chatgpt.com", q); await focus();
      await words();
      picture("pill");
      await tapPill();
      await inPanel(async ({ press, place, view: v }) => {
        picture("panel");
        console.log("     ", JSON.stringify(place), JSON.stringify(v));
        assert.ok(place.left >= 0 && place.top >= 0 && place.right <= v.w + 1 && place.bottom <= v.h + 1, "all of it is on the screen");
        assert.ok(place.wide <= place.w, "nothing sticks out sideways");
        await press(".row button.main");
      });
      await eventually(async () => plain(await box()).trim(), SAFE);
    });
    await check("a warning is on the screen while the keyboard lies over the page", async () => {
      await open("copilot.microsoft.com", "?mode=stubborn"); await focus();
      await words();
      shell("input", "keyevent", "ENTER"); await wait(2500);
      await warned(); assert.deepEqual(await sent(), []);
    });
    await check("Hide selection, beside Android's own menu", async () => {
      await open("copilot.microsoft.com"); await focus(); await pasteByMenu("Falconer starts in May");
      const r = await rectOf(BOX), v = await view(), x = (v.left + r.left + 45) * v.ratio, y = (v.top + r.top + 24 - v.y) * v.ratio;
      shell("input", "swipe", x, y, x, y, "900"); await wait(1200); picture("selected");   // in a box that is no textarea, a long press selected nothing on the emulator, without the extension either
      assert.equal(await js("return String(getSelection()).trim()"), "Falconer");
      const box_ = (v.top + r.top - v.y) * v.ratio, button = look([11, 16, 32], 60, box_ - 110 * v.ratio, box_ - 4).sort((a, b) => b.wide - a.wide)[0];
      assert.ok(button, "the button can be seen"); tapAt(button.x, button.y); await wait(900);
      await eventually(async () => (await box()).trim().replace(/^\[[A-Z]+_\w+\]/, "[…]"), "[…] starts in May");
    });
    await check("the answer with the real values", async () => {
      await open("chatgpt.com"); await focus();
      await words();
      await tap("#send"); await wait(2500);
      shell("input", "keyevent", "ESCAPE"); await wait(1500);
      picture("answer");
      const r = await rectOf(".answer");
      await tapPage(r.right - 60, Math.max(64, r.top - 32) + 18);
      await inPanel(async ({ press, place }) => { picture("real"); assert.ok(place.text.includes("tulip"), place.text); console.log("     ", JSON.stringify(place)); await press(".row button"); });
      picture("copied");
    });
    await check("on its side", async () => {
      shell("settings", "put", "system", "accelerometer_rotation", "0"); shell("settings", "put", "system", "user_rotation", "1"); await wait(2500);
      await open("chatgpt.com"); await tap(BOX); await wait(1500);
      shell("input", "text", TEXT.replaceAll(" ", "%s")); await wait(900);
      picture("side"); console.log("     ", JSON.stringify(await state()));
      shell("input", "keyevent", "ESCAPE"); await wait(1000);
      await tapPill();
      await inPanel(async ({ press, place, view: v }) => { picture("side-panel"); console.log("     ", JSON.stringify(place), JSON.stringify(v)); assert.ok(place.top >= 0 && place.bottom <= v.h + 1, "all of it is on the screen"); await press(".row button.main"); });
      await eventually(async () => plain(await box()).trim(), SAFE);
      shell("settings", "put", "system", "user_rotation", "0"); await wait(1500);
    });
  },
  async files() {
    await quick();
    for (const p of ["CAMERA", "RECORD_AUDIO", "READ_MEDIA_AUDIO", "READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO", "READ_MEDIA_VISUAL_USER_SELECTED"]) shell("pm", "grant", APP, `android.permission.${p}`, "||", "true");   // Android asks once for each
    const got = () => js("return window.__files.map((f) => ({ name: f.name, text: f.text, bytes: !!f.bytes }))");
    const csv = join(dir, "clients.csv");
    writeFileSync(csv, "name,phone,password\nKarim Haddad,+974 5512 3456,tournesol\n");
    for (const f of [csv, ...["paie-fr.xlsx", "contrat-fr.docx", "bulletin-fr.pdf", "ajour-ar.pdf"].map((n) => join(root, "extension-tools/fixtures/files", n))]) adb("push", f, "/sdcard/Download/");
    shell("content", "call", "--uri", "content://media", "--method", "scan_volume", "--arg", "external_primary"); await wait(3000);   // or Android's file window doesn't know them yet
    for (const [name, copy] of [["clients.csv", "clients.csv"], ["paie-fr.xlsx", "paie-fr.xlsx"], ["contrat-fr.docx", "contrat-fr.docx"], ["bulletin-fr.pdf", "bulletin-fr.txt"], ["ajour-ar.pdf", "ajour-ar.txt"]]) await check(`file: ${name}`, async () => {
      await home(); await open("chatgpt.com"); await tap("#attach"); await wait(2000);
      if (find(/^Camcorder$/)) { await tapOn(/^(?:Files|Media)$/); await wait(2000); }   // Android asks: the camera, or a file
      for (let i = 0; i < 3 && !find(new RegExp(`^${name}$`)); i++) { await tapOn(/^Show roots$/); await wait(1200); await tapOn(/^Downloads$/); await wait(2000); }
      if (!find(new RegExp(`^${name}$`))) { picture("picker"); console.log(list()); }
      await tapOn(new RegExp(`^${name}$`)); await wait(2500);
      assert.deepEqual(await got(), [], "the site has nothing yet");
      await inPanel(async ({ press, place, view: v }) => {
        picture(`file-${name}`);
        console.log("     ", place.title, JSON.stringify([place.left, place.top, place.right, place.bottom, v.w, v.h].map(Math.round)));
        assert.match(place.title, /holds \d+ private values$/);
        await press(".row button.main");
      });
      await eventually(async () => (await got()).map((f) => f.name), [copy]);
      const [f] = await got();
      if (f.text) for (const s of ["Haddad", "tournesol", "نجلاء", "08452196"]) assert.ok(!f.text.includes(s), `${s} is in the copy`);
    });
  },
};
async function welcome() {   // the first page opens in a tab of its own, in front: look at it, then put it away
  await check("the first page", async () => {
    await driver.wait(async () => (await driver.getAllWindowHandles()).length > 1, 15000, "it opens");
    await driver.wait(async () => {   // the tab may be replaced once while it opens
      try { await driver.switchTo().window((await driver.getAllWindowHandles()).find((h) => h !== work)); return (await driver.findElements(By.css("#ai .tag"))).length > 3; } catch { return false; }
    }, 15000, "its box works");
    await wait(1500); picture("welcome");
    assert.ok(await js("return document.documentElement.scrollWidth <= innerWidth"), "nothing sticks out sideways");
    await driver.close();
  });
  await driver.switchTo().window(work);
  await wait(800);
}
async function quick() { console.log("add-on:", await driver.installAddon(addon, true)); await welcome(); }

const work = await driver.getWindowHandle();
try {
  const caps = await driver.getCapabilities();
  await driver.manage().setTimeouts({ script: 15000, pageLoad: 30000 });
  console.log("Firefox", caps.get("browserVersion"), "Android", shell("getprop", "ro.build.version.release"), shell("wm", "size"), shell("wm", "density"));
  await PARTS[PART]();
} catch (e) { failed++; console.log("STOPPED", e); try { picture("stopped"); } catch { /* no phone */ } }
finally { await driver.quit().catch(() => {}); gecko.kill(); server.close(); }
if (failed) { console.log(`${failed} failed`); process.exit(1); }
process.exit(0);
