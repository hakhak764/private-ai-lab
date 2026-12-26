// What a phone's keyboard can do to the guard. Run: npm run keyboard
import { test } from "node:test";
import assert from "node:assert/strict";
import { page } from "./page.mjs";

const SAFE = ["My password is [SECRET_1]"];
const LONG = "Mr Karim Haddad +974 5512 3456 a@bb.org c@dd.org e@ff.org g@hh.org today", LONG_SAFE = ["Mr [NAME_1] [PHONE_1] [EMAIL_1] [EMAIL_2] [EMAIL_3] [EMAIL_4] today"];
const tulip = async (o) => { const p = await page(o); p.type("My password is "); for (const t of ["t", "tul", "tulip"]) p.word(t); return p; };

for (const [name, o] of [["Enter is a key", {}], ["the site sends at the end of the word", { sendsOn: "compositionend" }], ["the same, and the end reads as made by a script", { sendsOn: "compositionend", trustedEnd: false }], ["the site sends on input", { sendsOn: "input" }]]) {
  test(`Enter on an open word: ${name}`, async () => {
    const p = await tulip(o);
    p.word("tulip\n"); p.close();
    assert.deepEqual(await p.done(), SAFE);
  });
  test(`Enter corrects the word, and only then is it private: ${name}`, async () => {
    const p = await page(o);
    p.type("Mme "); p.word("d"); p.word("durand"); p.word("Durand\n"); p.close();
    assert.deepEqual(await p.done(), ["Mme [NAME_1]"]);
  });
  test(`the break is written and the word stays open: ${name}`, async () => {
    const p = await tulip(o);
    p.word("tulip\n");
    assert.deepEqual(await p.done(1500), SAFE);
  });
}
test("Send with the word open; the word is closed, then Enter as a key", async () => {
  let p = await tulip(); p.tapSend(); assert.deepEqual(await p.done(), SAFE);
  p = await tulip(); p.close(); p.enter(); assert.deepEqual(await p.done(), SAFE);
});
test("the next word starts before the last Enter was dealt with: the message goes, hidden", async () => {
  const p = await tulip();
  p.word("tulip\n"); p.close(); p.word("a");
  assert.deepEqual(await p.done(1500), SAFE);
});
for (const start of ["enter", "tapSend"]) for (const after of [0, 1, 5]) test(`a break in the middle of a hide (${start}, ${after} ms): the site's own copy is hidden too`, async () => {
  const p = await page();
  p.type(LONG); p[start]();
  await new Promise((r) => setTimeout(r, after));
  p.reopen(); p.word("today\n");
  assert.deepEqual(await p.done(1500), LONG_SAFE);
});
test("the keyboard's own clipboard: the site never sees the values, not even for a moment", async () => {
  const p = await page();
  p.clipboard("Call Mr Karim Haddad on +974 5512 3456 today");
  assert.doesNotMatch(p.site.saw.join(), /Haddad|5512/);
  assert.match(p.box.value, /^Call Mr \[NAME_\w+\] on \[PHONE_\w+\] today$/);
  await p.done(0);
});
test("a fault while that text is checked: it is held back", async () => {
  const p = await page();
  p.w.eval("DataMuzzle.plan.plan = () => { throw new Error('fault'); }");
  p.clipboard("Call Mr Karim Haddad on +974 5512 3456 today");
  assert.deepEqual([p.box.value, p.site.saw], ["", []]);
  await p.done(0);
});
test("a new line that no Enter key announced: hidden first, then the new line, and nothing is sent", async () => {
  const p = await page();
  p.type("My password is tulip"); p.newLine();
  assert.deepEqual(await p.done(), []);
  assert.match(p.box.value, /^My password is \[SECRET_\w+\]\n$/);
});
