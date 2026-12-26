// The page as a phone shows it: 360 pixels wide, a finger in the place of a mouse, zoomed in. This is Chromium pretending to be a
// phone, to try every site quickly; android.mjs runs the extension in the real Firefox for Android.
import { test, expect, SITES, site, overlay, waitPill, waitAlert, armed, panel, editor, sent, plain } from "./helpers.mjs";

const SCREEN = { width: 360, height: 740 };
test.use({ options: { context: { viewport: SCREEN, isMobile: true, hasTouch: true } } });
const EN = "Call Mr Karim Haddad on +974 5512 3456 today", EN_SENT = "Call Mr [NAME_1] on [PHONE_1] today";
const AR = "هاتف السيد خالد بن عمر 98123456 الآن", AR_SENT = "هاتف السيد [NAME_1] [PHONE_1] الآن";

const type = async (page, text) => { await editor(page).click(); await page.keyboard.type(text); await page.waitForTimeout(400); };   // key by key: here a text that comes in one go is a paste
const tapOn = async (page, b) => page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2);
const inside = (b, name, { width, height } = SCREEN, { x = 0, y = 0 } = {}) => {
  expect(b.x, `${name}: left`).toBeGreaterThanOrEqual(x); expect(b.y, `${name}: top`).toBeGreaterThanOrEqual(y);
  expect(b.x + b.width, `${name}: right`).toBeLessThanOrEqual(x + width + .5); expect(b.y + b.height, `${name}: bottom`).toBeLessThanOrEqual(y + height + .5);
};
const apart = (a, b) => a.x + a.width <= b.x || b.x + b.width <= a.x || a.y + a.height <= b.y || b.y + b.height <= a.y;

for (const s of SITES) test(`${s.name}: write, tap Send`, async ({ open }) => {
  const page = await open(s);
  await waitPill(page, "on");
  await type(page, EN);
  await waitPill(page, "busy");
  const pill = await (await overlay(page)).pill.box(), send = await page.locator("#send").boundingBox(), box = await editor(page).boundingBox();
  inside(pill, "the pill");
  expect(pill.height, "wide enough for a finger").toBeGreaterThanOrEqual(36);
  expect(apart(pill, send) && apart(pill, box), "the pill covers neither the box nor Send").toBe(true);
  await tapOn(page, send);
  await expect.poll(async () => (await sent(page)).map(plain)).toEqual([EN_SENT]);
  expect((await page.evaluate(() => window.__sent)).join()).not.toContain("Haddad");
});

// A phone keyboard, like an input method on a computer, keeps the last word open. (Its Enter is tried in android.mjs, with a real one.)
for (const s of ["ChatGPT", "Gemini", "Perplexity", "Copilot"].map(site)) for (const open_ of [true, false]) test(`${s.name}: Send with the last word ${open_ ? "still open" : "closed"}`, async ({ open }) => {
  const page = await open(s), cdp = await page.context().newCDPSession(page);
  await waitPill(page, "on");
  await type(page, "My password is ");
  for (const text of ["t", "tu", "tul", "tuli", "tulip"]) await cdp.send("Input.imeSetComposition", { text, selectionStart: text.length, selectionEnd: text.length });
  if (!open_) await cdp.send("Input.insertText", { text: "tulip" });
  await waitPill(page, "busy");
  await tapOn(page, await page.locator("#send").boundingBox());
  await expect.poll(async () => (await sent(page)).map((t) => plain(t).trim())).toEqual(["My password is [SECRET_1]"]);
  await page.waitForTimeout(600);
  expect(await page.evaluate(() => [window.__sent.length, window.__editor.read().trim()]), "sent once, nothing comes back").toEqual([1, ""]);
});
for (const s of SITES) test(`${s.name}: the keyboard's own clipboard`, async ({ open }) => {
  const page = await open(s);
  await waitPill(page, "on");
  await editor(page).click();
  await page.keyboard.insertText(EN);
  await expect.poll(async () => plain(await page.evaluate(() => window.__editor.read())).trim()).toBe(EN_SENT);
  expect((await page.evaluate(() => window.__seen)).join(), "the page never sees the values").not.toMatch(/Haddad|5512/);
  await tapOn(page, await page.locator("#send").boundingBox());
  await expect.poll(async () => (await sent(page)).map(plain)).toEqual([EN_SENT]);
});
test("writing on, the panel that lies over the box goes away", async ({ open }) => {
  const page = await open(site("ChatGPT"));
  await waitPill(page, "on");
  await type(page, EN);
  await waitPill(page, "busy");
  await page.setViewportSize({ width: 360, height: 420 }); await page.waitForTimeout(400);
  await tapOn(page, await (await overlay(page)).pill.box());
  await armed(await panel(page));
  await editor(page).focus();
  await page.keyboard.type(" and");
  await expect.poll(async () => !!(await overlay(page)).frame).toBe(false);
});

for (const [lang, text, out] of [["en", EN, EN_SENT], ["ar", AR, AR_SENT]]) test(`the panel fits and its buttons take a finger (${lang})`, async ({ open }) => {
  const page = await open(site("ChatGPT"), lang === "ar" ? "?dir=rtl" : "");
  await waitPill(page, "on");
  await type(page, text);
  await waitPill(page, "busy");
  await tapOn(page, await (await overlay(page)).pill.box());
  const p = await armed(await panel(page));
  inside(await (await overlay(page)).frame.box(), "the panel");
  expect(await p.evaluate(() => { const w = document.documentElement.clientWidth; return [...document.querySelectorAll("body *")].filter((e) => e.getBoundingClientRect().right > w + 1 || e.getBoundingClientRect().left < -1).map((e) => `${e.tagName}.${e.className} ${Math.round(e.getBoundingClientRect().left)}-${Math.round(e.getBoundingClientRect().right)} of ${w}`); }), "nothing sticks out sideways").toEqual([]);
  for (const b of await p.locator("main button").all()) expect((await b.boundingBox()).height).toBeGreaterThanOrEqual(40);
  const [hide] = await p.locator(".row button.main").all();
  await page.waitForTimeout(600);   // Chromium itself drops a tap on a frame that has only just appeared
  await tapOn(page, await hide.boundingBox());
  await expect.poll(async () => plain(await page.evaluate(() => window.__editor.read()))).toBe(out);
});

for (const on of ["pointerdown", "touchstart", "touchend", "mousedown"]) test(`a site that sends on ${on}`, async ({ open }) => {
  const page = await open(site("Copilot"), `?on=${on}`);
  await waitPill(page, "on");
  await type(page, EN);
  await tapOn(page, await page.locator("#send").boundingBox());
  await expect.poll(async () => (await sent(page)).map(plain)).toEqual([EN_SENT]);
  await page.waitForTimeout(600);
  expect((await sent(page)).length, "sent once").toBe(1);
});

// The screen with the keyboard over its lower half, and small phones: a long message leaves no room above the box.
for (const [width, height] of [[360, 351], [360, 640], [320, 568]]) test(`a long message on ${width} x ${height}: Send stays free, Hide now works under the panel`, async ({ open }) => {
  const page = await open(site("DeepSeek"));
  await page.setViewportSize({ width, height }); await page.waitForTimeout(400);
  await waitPill(page, "on");
  await editor(page).evaluate((el, text) => {   // as typed: a text that comes in one go is hidden at once
    Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set.call(el, text); el.dispatchEvent(new Event("input", { bubbles: true })); el.focus();
  }, `${"One more line about the garden.\n".repeat(12)}${EN}`);
  await waitPill(page, "busy");
  const pill = await (await overlay(page)).pill.box(), send = await page.locator("#send").boundingBox();
  inside(pill, "the pill", { width, height });
  expect(apart(pill, send), "the pill does not lie on Send").toBe(true);
  await tapOn(page, pill);
  const p = await armed(await panel(page));
  await page.waitForTimeout(600);
  await tapOn(page, await p.locator(".row button.main").boundingBox());
  await expect.poll(async () => plain(await page.evaluate(() => window.__editor.read()))).toContain(EN_SENT);
});

test("zoomed in with two fingers, a warning stays on the screen", async ({ open }) => {
  const page = await open(site("DeepSeek"), "?mode=stubborn");
  await waitPill(page, "on");
  const cdp = await page.context().newCDPSession(page);
  await type(page, EN);
  await cdp.send("Emulation.setPageScaleFactor", { pageScaleFactor: 1.5 });
  const seen = await page.evaluate(() => ({ x: visualViewport.offsetLeft, y: visualViewport.offsetTop, width: visualViewport.width, height: visualViewport.height }));
  expect(seen.width).toBeLessThan(SCREEN.width);
  await page.keyboard.press("Enter");
  await waitAlert(page, "Message stopped");
  inside(await (await overlay(page)).alert.box(), "the warning", seen, seen);
});

test("a message that can't be hidden is stopped, and the warning's buttons take a finger", async ({ open }) => {
  const page = await open(site("DeepSeek"), "?mode=stubborn");
  await waitPill(page, "on");
  await type(page, EN);
  await tapOn(page, await page.locator("#send").boundingBox());
  await waitAlert(page, "Message stopped");
  const o = await overlay(page);
  inside(await o.alert.box(), "the warning");
  for (const name of ["Try again", "Send as it is", "Close"]) expect((await o.button(name).box()).height).toBeGreaterThanOrEqual(44);
  expect(await sent(page)).toEqual([]);
});

for (const name of ["options", "welcome"]) test(`the ${name} page fits a phone`, async ({ open, ctx }) => {
  const page = await open(`chrome-extension://${ctx.extId}/ui/${name}.html`);
  for (const language of ["en", "fr", "ar"]) {
    await page.evaluate((language) => chrome.storage.local.set({ settings: { language } }), language);
    await page.reload(); await expect(page.locator("html")).toHaveAttribute("lang", language);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), `${language}: nothing sticks out sideways`).toBeLessThanOrEqual(0);
  }
});
