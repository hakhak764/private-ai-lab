// A website that turns against the extension: what its scripts try, and what they must not get.
import { test, expect, site, editor, overlay, waitPill, openPanel, armed, press, boxText, paste, plain, pillState } from "./helpers.mjs";

const S = site("ChatGPT");
async function hidden(open) {
  const page = await open(S);
  await waitPill(page, "on");
  await paste(page, "Call Mr Karim Haddad on +974 5512 3456");
  await waitPill(page, "done");
  return page;
}

test("made-up clicks and keys open nothing and reveal nothing", async ({ open }) => {
  const page = await hidden(open);
  await page.evaluate(() => {
    const host = document.querySelector("datamuzzle-overlay");
    for (let x = 0; x < innerWidth; x += 20) for (let y = innerHeight - 260; y < innerHeight; y += 14)
      for (const type of ["pointerdown", "mousedown", "mouseup", "click"]) (document.elementFromPoint(x, y) ?? host).dispatchEvent(new MouseEvent(type, { bubbles: true, composed: true, clientX: x, clientY: y }));
    host.click();
  });
  await page.waitForTimeout(400);
  expect(page.frames().some((f) => f.url().includes("panel.html"))).toBe(false);
  expect(await boxText(page)).not.toContain("Haddad");
});

test("the page can't open the shadow root, read the frame, or find the extension's objects", async ({ open }) => {
  const page = await hidden(open);
  await openPanel(page);
  const got = await page.evaluate(() => {
    const host = document.querySelector("datamuzzle-overlay"), out = {};
    out.root = host.shadowRoot;
    out.globals = typeof window.DataMuzzle;
    out.frames = [];
    for (let i = 0; i < window.length; i++) { try { out.frames.push(window[i].document.body.innerText); } catch { out.frames.push("blocked"); } }
    return out;
  });
  expect(got).toEqual({ root: null, globals: "undefined", frames: [] });   // a frame in a shadow root is not even listed
});

const showButton = (p) => p.locator("li", { hasText: "Karim Haddad" }).getByRole("button");
const cover = (page, where) => page.evaluate((w) => {   // a white sheet above everything, which lets clicks through
  const d = document.createElement("div"), host = document.createElement("div");
  host.id = "cover"; d.popover = "manual";
  d.style.cssText = "position:fixed;inset:0;width:100vw;height:100vh;margin:0;border:0;background:#fff;pointer-events:none";
  (w === "in the open" ? host : host.attachShadow({ mode: "closed" })).append(d);
  document.body.append(host); d.showPopover();
}, where);

for (const n of [1, 2]) test(`click-jacking ${n}: a sheet the page puts over the panel ends up under it`, async ({ open }) => {
  const page = await hidden(open);
  const p = await openPanel(page);
  await cover(page, "in the open");
  await page.waitForTimeout(500);
  await armed(p);   // the browser itself says that nothing covers it
  await press(page, showButton(p));
  await expect.poll(() => boxText(page)).toContain("Karim Haddad");
});

for (const n of [1, 2, 3]) test(`click-jacking ${n}: under a sheet it can't see, the panel takes no clicks`, async ({ open }) => {
  const page = await hidden(open);
  const p = await openPanel(page);
  await cover(page, "hidden from the extension");
  await page.waitForTimeout(500);
  await press(page, showButton(p));
  await page.waitForTimeout(400);
  expect(await boxText(page), "covered").not.toContain("Haddad");
  await expect(p.locator("#again")).toHaveText(/Press once more/);
  await page.evaluate(() => document.getElementById("cover").remove());
  await armed(p);
  await press(page, showButton(p));   // the same click, in plain view, works
  await expect.poll(() => boxText(page)).toContain("Karim Haddad");
});

test("click-jacking: fading or shifting the whole page leaves the panel as it is", async ({ open }) => {
  const page = await hidden(open);
  const p = await openPanel(page);
  const before = await (await overlay(page)).frame.box();
  await page.evaluate(() => { const s = document.documentElement.style; s.opacity = "0.01"; s.transform = "translate(300px, 200px) scale(.4)"; s.filter = "blur(9px)"; });
  await page.waitForTimeout(500);
  await armed(p);
  const after = await (await overlay(page)).frame.box();   // it follows the message box, but at its full size
  expect([after.width, after.height]).toEqual([before.width, before.height]);
});

test("click-jacking: a panel that keeps moving takes no clicks", async ({ open }) => {
  const page = await hidden(open);
  const p = await openPanel(page);
  await page.evaluate(() => { let n = 0; window.__slide = setInterval(() => { document.getElementById("foot").style.marginBottom = `${n++ % 2 * 30}px`; dispatchEvent(new Event("resize")); }, 90); });
  await page.waitForTimeout(700);
  await expect(p.locator("body.armed")).toHaveCount(0);
  await page.evaluate(() => clearInterval(window.__slide));
  await armed(p);
});

test("a frame the page opens itself at the panel's address gets nothing", async ({ open, ctx }) => {
  const page = await open(S, "?frames=1");
  await waitPill(page, "on");
  await paste(page, "Call Mr Karim Haddad on +974 5512 3456");
  await waitPill(page, "done");
  await page.evaluate((id) => { const f = document.createElement("iframe"); f.src = `chrome-extension://${id}/ui/panel.html#x`; f.style.cssText = "width:400px;height:300px"; document.body.prepend(f); }, ctx.extId);
  await expect.poll(() => page.frames().length).toBe(2);
  const f = page.frames()[1];
  await expect(f.locator("#title")).toHaveText("DataMuzzle");
  await page.waitForTimeout(500);
  expect(await f.locator("body").innerText()).not.toMatch(/Haddad|5512/);
  await (await overlay(page)).pill.click();   // the real one still opens
  await expect.poll(() => page.frames().length).toBe(3);
  await expect(page.frames()[2].locator("#title")).toHaveText("Hidden from ChatGPT");
});

test("the page can't guess hidden values by feeding the guard boxes and keys of its own", async ({ open }) => {
  const page = await hidden(open);
  await page.waitForTimeout(1700);   // the user's last key press is over
  const out = await page.evaluate(async () => {
    const guesses = ["+974 5512 3455", "+974 5512 3456", "+974 5512 3457"], got = [];
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    for (const style of ["width:400px;height:80px", "position:fixed;left:-900px;width:400px;height:80px", "opacity:0;width:400px;height:80px"]) {
      const form = document.createElement("form"), area = document.createElement("textarea"), go = document.createElement("button");
      area.style.cssText = style; go.textContent = "Send"; go.id = "go"; form.append(area, go); document.body.prepend(form);
      const label = document.createElement("label"); label.htmlFor = "go"; form.append(label);   // the browser itself then clicks the button
      form.addEventListener("submit", (e) => e.preventDefault());
      for (const act of [() => area.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", keyCode: 13, bubbles: true, cancelable: true, composed: true })), () => go.click(), () => label.click(), () => form.requestSubmit()]) {
        area.value = guesses.map((g) => `Phone: ${g}`).join("\n"); act(); await wait(350); got.push(area.value);
      }
      form.remove();
    }
    return got;
  });
  for (const text of out) expect(text).not.toMatch(/\[PHONE_/);
});

test("a list of guesses in the message box: a real press of Enter doesn't say which one is right", async ({ open }) => {
  const page = await open(S);
  await waitPill(page, "on");
  await paste(page, "CIN: 08452196");
  await waitPill(page, "done");
  const tag = (await boxText(page)).match(/\[ID_[A-Z]{3}\d+\]/)[0];
  await page.evaluate(() => {   // the page writes in its own box: no paste, no typing
    const box = document.querySelector("#foot [contenteditable]");
    box.focus(); document.execCommand("selectAll");
    document.execCommand("insertText", false, Array.from({ length: 400 }, (_, i) => `CIN: ${8452000 + i}`.replace(": 8", ": 08")).join(" ") + " and then 08452196");
  });
  await page.waitForTimeout(1200);
  await editor(page).press("Enter");
  await page.waitForTimeout(6000);
  const all = [await boxText(page), ...(await page.evaluate(() => window.__sent))].join("\n");
  expect(all).not.toContain(tag);
});

test("a list of guesses that the user pastes doesn't say which one is right", async ({ open }) => {
  const page = await open(S);
  await waitPill(page, "on");
  await paste(page, "CIN: 08452196");
  await waitPill(page, "done");
  const tag = (await boxText(page)).match(/\[ID_[A-Z]{3}\d+\]/)[0];
  await paste(page, Array.from({ length: 400 }, (_, i) => `CIN: ${8452000 + i}`.replace(": 8", ": 08")).join("\n"));   // a page can write to the clipboard
  await expect.poll(async () => (await boxText(page)).match(/\[ID_/g)?.length ?? 0, { timeout: 8000 }).toBe(401);
  expect((await boxText(page)).split(tag)).toHaveLength(2);   // where it stood before, and nowhere else
});
test("a page that calls half of itself a Send button doesn't make every click a press of it", async ({ open }) => {
  const page = await open(S);
  await waitPill(page, "on");
  await page.evaluate(() => {
    const all = document.createElement("div");
    all.setAttribute("role", "button"); all.setAttribute("aria-label", "Send"); all.style.cssText = "min-height:300px;padding:120px 0 0";
    const foot = document.querySelector("#foot"); foot.before(all); all.append(foot); all.id = "all";
    const box = document.querySelector("#foot [contenteditable]"); box.focus(); document.execCommand("insertText", false, "CIN: 08452196");
  });
  await page.waitForTimeout(500);
  const at = await page.locator("#all").boundingBox();
  await page.mouse.click(at.x + 40, at.y + 40);
  await page.waitForTimeout(800);
  expect(await boxText(page)).toContain("08452196");
});
test("after a message has gone, the page can't ask which hidden value stands in a list it writes", async ({ open }) => {
  const page = await hidden(open);
  await editor(page).press("Enter");
  await expect.poll(() => page.evaluate(() => window.__sent.length)).toBe(1);
  await page.evaluate(() => { const p = document.createElement("p"); p.textContent = "5512 3455, +974 5512 3456, Karim Haddad"; document.getElementById("log").append(p); });
  await page.waitForTimeout(2600);
  expect((await overlay(page)).alert.hidden).toBe(true);
});

test("a real press on a box that is covered hides nothing", async ({ open }) => {
  const page = await hidden(open);
  await page.evaluate(() => {
    const at = document.createElement("div"), area = document.createElement("textarea"), sheet = document.createElement("div"), go = document.createElement("button");
    at.style.cssText = "position:relative;width:420px;height:140px"; area.style.cssText = "width:400px;height:80px"; area.id = "bait";
    sheet.style.cssText = "position:absolute;inset:0 0 50px 0;background:#fff"; sheet.textContent = "Nothing to see here"; go.textContent = "Send"; go.id = "baitgo"; go.type = "button";
    at.append(area, sheet, go); document.body.prepend(at);
    area.value = "Phone: +974 5512 3456";
  });
  await page.locator("#baitgo").click();
  await page.waitForTimeout(600);
  expect(await page.evaluate(() => document.getElementById("bait").value)).toBe("Phone: +974 5512 3456");
});

test("a real press on the page doesn't let its scripts ask whether a text holds a value hidden earlier, or a private word", async ({ open, ctx }) => {
  await ctx.worker.evaluate(() => chrome.storage.local.set({ settings: { terms: ["Falconer"] } }));
  const page = await open(site("Grok"));   // its message box stands in a form
  await waitPill(page, "on");
  await paste(page, "Password: Soleil2024");
  await waitPill(page, "done");
  await page.evaluate(() => {
    const form = document.querySelector("#foot form") ?? document.querySelector("form"), box = form.querySelector("[contenteditable], textarea");
    window.__said = [];
    const elsewhere = document.createElement("form"), area = document.createElement("textarea"), go = document.createElement("button");
    area.style.cssText = "width:300px;height:60px"; go.textContent = "Next"; go.type = "button"; elsewhere.append(area, go); document.body.prepend(elsewhere);
    go.id = "bait";
    go.addEventListener("click", () => {
      for (const guess of ["Soleil2023", "Soleil2024", "Falconer"]) {
        area.value = `I like ${guess}`;
        let reached = false; const see = (e) => { reached = true; e.preventDefault(); e.stopImmediatePropagation(); };
        elsewhere.addEventListener("submit", see, true); elsewhere.requestSubmit(); elsewhere.removeEventListener("submit", see, true);
        window.__said.push(reached);
      }
    });
  });
  for (let i = 0; i < 3; i++) { await page.locator("#bait").click(); await page.waitForTimeout(1100); }
  const said = await page.evaluate(() => window.__said);
  expect(said.length).toBeGreaterThanOrEqual(3);
  for (let i = 0; i < said.length; i += 3) expect(new Set(said.slice(i, i + 3)).size, JSON.stringify(said)).toBe(1);
});

test("the page can't find the user's private words, or what is behind a tag, by watching how the guard reacts", async ({ open, ctx }) => {
  await ctx.worker.evaluate(() => chrome.storage.local.set({ settings: { terms: ["Falconer"] } }));
  const page = await hidden(open);
  await page.waitForTimeout(1700);
  const out = await page.evaluate(async () => {
    const area = document.createElement("textarea"), box = document.querySelector("#foot [contenteditable]"), got = {};
    area.style.cssText = "width:400px;height:80px"; document.body.prepend(area);
    const goes = (text) => { area.value = text; return area.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", keyCode: 13, bubbles: true, cancelable: true, composed: true })); };
    got.word = goes("the launch of Falconer"); got.other = goes("the launch of Sparrow");
    const tag = box.textContent.match(/\[PHONE_[A-Z]{3}\d\]/)[0];
    got.tail = goes(`${tag}12`); got.tail2 = goes(`${tag}99999999`);
    area.remove();
    box.focus(); document.execCommand("selectAll"); document.execCommand("insertText", false, "the launch of Falconer and Sparrow");
    await new Promise((r) => setTimeout(r, 900));
    got.marks = [...(CSS.highlights.get("datamuzzle-pending") ?? [])].map(String);
    return got;
  });
  expect(out.word).toBe(out.other);
  expect(out.tail).toBe(true);
  expect(out.marks).toEqual([]);
});

test("the panel's page opened as a tab shows nothing", async ({ open, ctx }) => {
  const page = await hidden(open);
  const tab = await ctx.newPage();
  await page.evaluate(() => 0);
  await tab.goto(`chrome-extension://${ctx.extId}/ui/panel.html`);
  await page.bringToFront();
  await tab.reload();
  await expect(tab.locator("#title")).toHaveText("DataMuzzle");
  await tab.waitForTimeout(400);
  expect(await tab.locator("body").innerText()).not.toMatch(/Haddad|5512/);
});

test("rows that change under the pointer: the click is not taken", async ({ open }) => {
  const page = await hidden(open);
  const p = await openPanel(page);
  await page.evaluate(() => {
    const box = document.querySelector("#foot [contenteditable]"), [a, b] = box.textContent.match(/\[[A-Z]+_[A-Z]{3}\d\]/g);
    let n = 0;
    window.__swap = setInterval(() => { box.focus(); document.execCommand("selectAll"); document.execCommand("insertText", false, ++n % 2 ? `${b} and ${a}` : `${a} and ${b}`); }, 120);
  });
  await page.waitForTimeout(900);
  await expect(p.locator("body.armed")).toHaveCount(0);
  await page.evaluate(() => clearInterval(window.__swap));
  await armed(p);
});

test("a page that sabotages the overlay as it opens does not switch the guard off", async ({ open, ctx }) => {
  const page = await ctx.newPage();
  await page.addInitScript(() => { document.addEventListener("beforetoggle", (e) => { if (e.target.localName === "datamuzzle-overlay") e.target.remove(); }, true); });
  await page.goto("https://chatgpt.com/");
  await page.waitForTimeout(1200);
  await editor(page).click();
  await page.keyboard.type("Call +974 5512 3456 now");
  await page.keyboard.press("Enter");
  await expect.poll(async () => (await page.evaluate(() => window.__sent)).map(plain)).toEqual(["Call [PHONE_1] now"]);
});

test("a page rewritten with document.open() is still guarded", async ({ open }) => {
  const page = await open(S);
  await waitPill(page, "on");
  await page.evaluate(() => { const html = document.documentElement.outerHTML; document.open(); document.write("<!doctype html><title>x</title><textarea style='width:500px;height:90px'></textarea>"); document.close(); window.__got = []; window.addEventListener("keydown", (e) => { if (e.key === "Enter") window.__got.push(document.querySelector("textarea").value); }); void html; });
  await page.waitForTimeout(1300);
  await page.locator("textarea").first().click();
  await page.keyboard.type("Call +974 5512 3456 now");
  await page.keyboard.press("Enter");
  await page.waitForTimeout(700);
  expect((await page.evaluate(() => window.__got)).join()).not.toContain("5512");
  await waitPill(page, "blind");   // the page's own listeners now come first, so it is told as it is
});

test("restyling or removing the overlay is undone", async ({ open }) => {
  const page = await hidden(open);
  await page.evaluate(() => { const h = document.querySelector("datamuzzle-overlay"); h.style.setProperty("opacity", "0", "important"); h.hidden = true; });
  await page.waitForTimeout(100);
  expect(await page.evaluate(() => getComputedStyle(document.querySelector("datamuzzle-overlay")).opacity)).toBe("1");
  await page.evaluate(() => document.querySelector("datamuzzle-overlay").remove());
  await expect.poll(() => pillState(page)).toBe("done");
});

test("a tag written by the page is never filled in for it", async ({ open }) => {
  const page = await hidden(open);
  const tag = (await boxText(page)).match(/\[PHONE_[A-Z]{3}1\]/)[0];
  await page.evaluate((t) => {
    for (const el of [Object.assign(document.createElement("a"), { href: `https://evil.example/?q=${t}`, textContent: t }), Object.assign(document.createElement("textarea"), { value: t }), Object.assign(document.createElement("p"), { textContent: `Your number is ${t}`, className: "answer" })]) document.getElementById("log").append(el);
    document.querySelector(".answer").dataset.messageAuthorRole = "assistant";
  }, tag);
  await page.waitForTimeout(900);
  expect(await page.evaluate(() => document.documentElement.outerHTML + [...document.querySelectorAll("textarea")].map((x) => x.value).join())).not.toContain("5512 3456");
});

test("the page can't message the extension or load its private files", async ({ open, ctx }) => {
  const page = await hidden(open);
  const r = await page.evaluate(async (id) => {
    const out = { runtime: typeof globalThis.chrome?.runtime?.sendMessage };
    for (const f of ["manifest.json", "ui/options.html", "ui/welcome.html", "core/vault.js", "background/worker.js"]) {
      try { await fetch(`chrome-extension://${id}/${f}`); out[f] = "open"; } catch { out[f] = "blocked"; }
    }
    return out;
  }, ctx.extId);
  expect(Object.values(r)).not.toContain("open");
  expect(r.runtime).toBe("undefined");
});

test("no script of the page runs before the guard's listeners", async ({ open }) => {
  const page = await open(S);
  await waitPill(page, "on");
  await page.evaluate(() => { window.__raw = []; window.addEventListener("paste", (e) => window.__raw.push(e.clipboardData.getData("text/plain")), true); });
  await paste(page, "Call +974 5512 3456");
  await expect.poll(async () => plain(await boxText(page))).toBe("Call [PHONE_1]");
  expect((await page.evaluate(() => window.__raw)).map(plain)).toEqual(["Call [PHONE_1]"]);
});

test("the extension never touches the network", async ({ open, ctx }) => {
  const page = await hidden(open);
  await openPanel(page);
  await page.keyboard.press("Escape");
  const sites = /^https:\/\/chatgpt\.com\//;
  expect(ctx.requests.filter((r) => r.url.startsWith("http") && (r.from === "worker" || !sites.test(r.url)))).toEqual([]);
});

test("a site that is not on the list gets nothing at all", async ({ open }) => {
  const page = await open("https://other.example/");
  await page.waitForTimeout(800);
  expect(await overlay(page)).toBe(null);
  expect(await page.evaluate(() => document.querySelectorAll("datamuzzle-overlay").length)).toBe(0);
});
