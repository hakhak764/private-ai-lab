// SPDX-License-Identifier: MIT
// Placeholders: what replaces a hidden value in the text the site receives, e.g. [PHONE_KQT1].
//   PHONE  tells the model what kind of thing it is, so the answer still makes sense
//   KQT    a random code for this page load, so a chat from last week can never be filled with today's values
//   1      a counter: the same value keeps the same placeholder for the whole conversation
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};

// detector type -> [name inside the placeholder, category shown to the user and used in the settings]
const KIND = {
  PER: ["NAME", "name"], LOC: ["ADDRESS", "address"], PHONE: ["PHONE", "phone"], EMAIL: ["EMAIL", "email"],
  IBAN: ["IBAN", "bank"], RIB: ["BANK", "bank"], ACCOUNT: ["BANK", "bank"], CARD: ["CARD", "bank"],
  NATID: ["ID", "id"], PASSPORT: ["PASSPORT", "id"], TAXID: ["TAXID", "id"], CPF: ["ID", "id"], CNPJ: ["TAXID", "id"], PLATE: ["PLATE", "id"],
  SOCIALID: ["ID", "id"], STAFFID: ["ID", "id"], COMPANYID: ["TAXID", "id"],   // named.js calls the same numbers NATID and TAXID: one value, one tag
  DOB: ["BIRTHDATE", "birth"], NUMSEQ: ["NUMBER", "number"], SPOKEN_NUMBER: ["NUMBER", "number"], AMOUNT: ["AMOUNT", "salary"],
  SECRET: ["SECRET", "secret"], ENCODED: ["SECRET", "secret"], TERM: ["PRIVATE", "word"],
};
const CATEGORIES = ["name", "phone", "email", "id", "bank", "secret", "birth", "address", "place", "salary", "number", "word"];
const NAMES = [...new Set(Object.values(KIND).map((k) => k[0]))];

const LETTERS = "BCDFGHJKLMNPQRSTVWXZ";   // no vowels: a code never spells a word
function newCode() {
  let code = "";
  while (code.length < 3) code += LETTERS[crypto.getRandomValues(new Uint8Array(1))[0] >> 3] ?? "";   // 0 to 31, drawn again above 19: every letter equally likely
  return code;
}

// Models sometimes rewrite a placeholder: lose the brackets, escape the underscore, change the case. Accept that much, no more.
const LOOSE = new RegExp(`\\[?\\b(${NAMES.join("|")})\\\\?_([${LETTERS}]{3})(\\d{1,7})\\b\\]?`, "gi");
const EXACT = new RegExp(`\\[(${NAMES.join("|")})_([${LETTERS}]{3})(\\d{1,7})\\]`, "g");
const tagOf = (m) => `[${m[1].toUpperCase()}_${m[2].toUpperCase()}${m[3]}]`;

/** Every placeholder-shaped piece of `text`: [{start, end, tag}], tag in its exact form. Loose for answers, exact for the box. */
function findTags(text, exact = false) {
  const out = [];
  if (!text.includes("_")) return out;
  for (const m of text.matchAll(exact ? EXACT : LOOSE)) out.push({ start: m.index, end: m.index + m[0].length, tag: tagOf(m) });
  return out;
}

DM.placeholder = { KIND, CATEGORIES, newCode, findTags };
})();
