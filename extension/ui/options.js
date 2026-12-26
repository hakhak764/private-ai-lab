// SPDX-License-Identifier: MIT
"use strict";
(async () => {
const DM = globalThis.DataMuzzle;
const { t } = DM.strings;
const $ = (id) => document.getElementById(id);
const make = (tag, props = {}, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
const s = await DM.settings.load();

function draw() {
  DM.strings.setLanguage(s.language);
  document.documentElement.lang = DM.strings.lang;
  document.documentElement.dir = DM.strings.dir;
  for (const n of document.querySelectorAll("[data-t]")) n.textContent = t(n.dataset.t);
  const line = (label, checked, fn, note = "") => {
    const box = make("input", { type: "checkbox", className: "switch", checked });
    box.addEventListener("change", () => { fn(box.checked); save(); });
    return make("label", { className: "line" }, make("span", { textContent: label }, ...(note ? [make("small", { textContent: note })] : [])), box);
  };
  $("categories").replaceChildren(...DM.placeholder.CATEGORIES.filter((c) => c !== "word").map((c) =>
    line(t(`cat.${c}`), s.categories[c] ?? DM.plan.DEFAULTS[c], (on) => { s.categories[c] = on; }, c === "place" || c === "salary" ? t(`opt.${c}`) : "")));
  $("sites").replaceChildren(...DM.sites.SITES.map((x) => line(x.name, s.off[x.hosts[0]] !== true, (on) => { if (on) delete s.off[x.hosts[0]]; else s.off[x.hosts[0]] = true; })));
}
DM.settings.onChange((now) => {   // changed elsewhere, by the panel's switch: don't write an old copy back
  if (JSON.stringify(now) !== JSON.stringify(DM.settings.clean(s))) { Object.assign(s, now); draw(); }
});
let timer = 0;
async function save() {
  await DM.settings.save(s);
  $("saved").textContent = t("opt.saved");
  clearTimeout(timer);
  timer = setTimeout(() => { $("saved").textContent = ""; }, 1500);
}

$("fox").append(DM.fox(40));
document.documentElement.classList.toggle("dark", matchMedia("(prefers-color-scheme: dark)").matches);
draw();
$("terms").value = s.terms.join("\n");
$("language").value = s.language;
document.querySelector(`input[name=send][value=${s.send}]`).checked = true;
$("terms").addEventListener("change", () => { s.terms = $("terms").value.split("\n").map((w) => w.trim()).filter(Boolean); save(); });
$("language").addEventListener("change", () => { s.language = $("language").value; draw(); save(); });
for (const r of document.querySelectorAll("input[name=send]")) r.addEventListener("change", () => { s.send = r.value; save(); });
$("forget").addEventListener("click", async () => { await chrome.runtime.sendMessage({ type: "forget" }); $("saved").textContent = t("opt.forgotten"); });
})();
