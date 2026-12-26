// SPDX-License-Identifier: MIT
// What is private in a spreadsheet, a Word file or a PDF. The reader (reader/) takes the file apart into cells; this file says what
// to hide in them. Pure functions: no page, no browser API.
//
// doc = { cells: ["Nom", "Trabelsi", ...], numbers: [index, ...], groups: [[[index, index, -1], ...], ...], views: {}, heads: {}, labels: [] }
// A group is a table (rows of cells, -1 where one is empty) or a run of paragraphs (rows of one cell). numbers: cells that hold a
// number and not text; amounts: those shown as an amount, 12 500 000 or 25 DT. views[n]: group n as the detector should see it: a title
// over two columns stands in both, hidden titles are there. heads[n]: the first rows of the table that group n may go on from, after a
// page or a line across it. labels: [name, index], what a form calls the field that this cell was typed into.
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};
const digits = (v) => (v.match(/\p{Nd}/gu) ?? []).length;
const AMOUNTS = /(?<![\p{Nd}.,])(?:\p{Nd}{1,3}(?:[ \u00a0\u202f']?\p{Nd}{3})*[.,\u066b]\p{Nd}{1,3}|\p{Nd}{1,2}[.,]\p{Nd}{4})(?![\p{Nd}.,])/gu;   // 1850.5, 1 520,250, a rate of 13,7277
const ARABIC = /\p{Script=Arabic}/u;
const NUMBERED = new Set(["NATID", "ACCOUNT", "CARD", "PASSPORT", "TAXID", "PHONE", "DOB", "SOCIALID", "STAFFID", "COMPANYID", "RIB"]);

// ---------------------------------------------------------------- titles
const { title, norm, tail, WHO, WHO_AR } = DM.titles;   // title(cell): { kind, sure } or null, see core/titles.js
const memo = (fn) => { const seen = new Map(); return (s) => { let v = seen.get(s); if (v === undefined) { if (seen.size > 20000) seen.clear(); seen.set(s, v = fn(s)); } return v; }; };
const isTitle = (s) => title(s)?.sure === true;
const isWho = new RegExp(`^(?:(?:${WHO})s?|${WHO_AR})(?!\\p{L})`, "u"), WHOM = { test: (s) => isWho.test(norm(s)) };
const BESIDE = /^\s*(?:identifiants?|login|utilisateur|user(?:name)?|service|site|portail|url|dates?|n[°o]|observations?|remarques?|المستخدم|ملاحظات)(?!\p{L})/iu;   // what stands beside a password below "Accès"
const JOB = /^\s*(?:poste|emploi|fonction|qualification|grade|cat[ée]gorie|position|job|type|qualit[ée]|statut|الوظيفة|الصفة|الرتبة)(?!\p{L})/iu;   // below it, "Agent" and "Gérant" are no labels
/** Titles that need their neighbours: "Code" beside "Identifiant" is a password, "Compte" beside "Débit" is no bank account, "Nom" beside "Prix" is a product. */
const CODE = /^(?:codes?|cles?|acces|(?:ال)?رمز)$/u, LOGIN = /^(?:identifiants?|login|utilisateur|user|username|portail|site|url|compte utilisateur|المستخدم|اسم المستخدم)(?!\p{L})/u, NAMED = /^(?:noms?|names?|الاسم|اسم|اللقب)$/u;
const LEDGER = /^(?:debit|credit|soldes?|intitule|designation|mouvements?|classe|journal|libelle|n ecriture|nom (?:du |de )?compte|المدين|الداين|الرصيد)(?!\p{L})/u, GOODS = /^(?:prix|quantite|qte|article|produit|stock|fichier|version|modele|marque|designation|السعر|الكميه|المنتج)(?!\p{L})/u;
const CODE_OF = /^codes? (?!(?:postal|postale|clients?|fournisseurs?|articles?|produits?|services?|banques?|agences?|guichet|barres?|analytique|journal|comptes?|tva|naf|ape|pays|villes?|societe|dossier|salaries?|employes?|emploi|risque|devise|section|taxe|rubrique|operation|nature|type|motif|activite|exploitation|famille|depot|unite|magasin|couleur|taille|rayon|lot|projet|equipe|region)(?!\p{L}))\p{L}+(?: \p{L}+)?$/u;   // "Code CNSS" beside "Login CNSS"
const USER = /^(?:login|identifiants?|utilisateur|user(?:name)?|اسم المستخدم|المستخدم)(?!\p{L})/u, BOOKS = /^(?:debit|credit|journal|n ecriture|المدين|الداين)(?!\p{L})/u, PAID = /^(?:noms?(?! (?:du |de )?compte)|salaries?|employes?|banques?|(?:nom (?:du |des )?)?(?:benefic\p{L}*|titulaire)|الاسم|البنك)(?!\p{L})/u;
/** others: the titles around it. row: for a label, the cells of its own row. */
const RATE = /^\s*\d{1,2}(?:[.,]\d+)?\s?%\s*$/;
function inContext(t, text, others, row = others) {
  const name = t || text.length < 40 ? norm(text) : "", beside = (rx) => others.some((o) => rx.test(norm(o)));
  const last = name.split(" ").at(-1), logged = (o) => { const n = norm(o); return USER.test(n) || (/^id /.test(n) && n.endsWith(` ${last}`)); };   // "ID CNSS" beside "Code CNSS"
  if (CODE_OF.test(name) && t?.kind !== "SECRET" && row.some(logged)) return { kind: "SECRET", sure: true, head: true };
  if (/^n(?:umero)? (?:de )?(?:la )?piece$/.test(name) && beside(/^(?:nature|type) (?:de )?(?:la )?piece/u) && !beside(LEDGER)) return { kind: "NATID", sure: true, head: true };
  if (!t) return t;
  if (name === "mp" && t.kind === "SECRET" && !row.some((o) => LOGIN.test(norm(o)))) return { ...t, kind: "" };   // "matières premières"
  if (/^cles?$/.test(name) && !t.kind && others.some((o) => /^(?:wi ?fi|reseau|ssid|(?:live|free|sfr )?box)(?!\p{L})/u.test(norm(o)))) return { ...t, kind: "SECRET" };
  if (!t.kind && CODE.test(name) && row.some((o) => LOGIN.test(norm(o)))) return { ...t, kind: "SECRET" };
  if (t.kind === "ACCOUNT" && /compte|cpte/.test(name) && !/banc|ccp|courant|postal|paiement/.test(name) && !/benefic|titulaire|fournisseur|client|salarie/.test(name) && beside(LEDGER) && (beside(BOOKS) || !beside(PAID))) return { ...t, kind: "" };
  if (t.kind === "NATID" && /^(?:cnss|css|cnrps|cnam|cavis|caf|urssaf|securite sociale)(?!\p{L})/u.test(name) && row.some((o) => RATE.test(o))) return { ...t, kind: "" };   // "CNSS ; 1313 ; 9,18% ; 120.533" on a payslip
  if (t.kind === "?" && NAMED.test(name) && !beside(GOODS) && !beside(BOOKS)) return { ...t, kind: "PER" };
  return t;
}

// ---------------------------------------------------------------- what can stand under a title
/** What stands in a cell that has nothing to say. */
const FILLER = /^\s*(?:[-–—./\\*…]+|n\s?\/?\s?[ac]|n[ée]ant|aucune?|ok|vu|en cours|[àa] (?:venir|compl[ée]ter|d[ée]finir|faire)|non (?:renseign[ée]e?|communiqu[ée]e?|applicable)|\?+|\(\s?(?:dt|tnd|€|eur|euros?|j|jours?|h|heures?|km|%|en \S{2,8})\s?\)|لا يوجد|غير متوفر)\s*$/iu;
/** A line above a table that says what is in all of it: "Mots de passe". */
const isHeading = (s) => s.length < 60 && !/\p{Nd}{3}|:\s*\S/u.test(s.replace(/(?:19|20)\d\d\s*$/, "")) && /^\s*(?:(?:\S{1,8}|tableau|r[ée]capitulatif)\s+){0,3}(?:mots de passe|mdps?|codes?(?:\s+(?:19|20)\d\d)?\s*$|codes? (?:secrets|confidentiels|d['’ ]acc[èe]s)|cl[ée]s(?:\s*$|\s+(?:d['’ ]?\s?acc|wi|api|de (?:s[ée]curit|licence|connexion)))|acc[èe]s|identifiants|logins?|passwords|credentials|كلمات (?:ال)?(?:سر|مرور|عبور))(?!\p{L})/iu.test(s);
const DAY = /^\s*(?:0?[1-9]|[12]\d|3[01])[/.\-](?:0?[1-9]|1[0-2])[/.\-](?:(?:19|20)\d\d|\d\d)(?:\s+\d{1,2}(?::\d\d){0,2})?\s*$/;
const SUM = /^(?:sous-?\s?)?tota(?:l|ux)(?![\p{L}\p{Nd}])|^reports?(?!\p{L})|^(?:ال)?مجموع|^[\s\-–_./…]*$|^n(?:\/a|[ée]ant)$/iu;
/**
 * The title of a column, or the label beside a cell, says what the cell is: "CNSS". On a payslip "CNSS" also stands beside an
 * amount and above other labels. An amount and a word without digits are no identity number, and accounts are of no use without them.
 */
function fits(type, value, number = false) {
  value = value.trim().slice(0, 400);   // a longer one is judged by its beginning
  if (SUM.test(value) || FILLER.test(value)) return false;
  if (/^\p{L}(?: \p{L}){2,}$/u.test(value)) value = value.replace(/ /g, "");                                      // Z O R V A N, in the boxes of a form
  if (type === "SECRET") return !/^\p{Nd}{1,3}(?:[ \u00a0\u202f]\p{Nd}{3})*[.,]\p{Nd}{2,3}$/u.test(value) && !/^(?:oui|non|yes|no|ok|vrai|faux|x|نعم|لا)$/i.test(value);
  if (type === "PER") return /\p{L}{2}/u.test(value) && (value.match(/\p{L}/gu).length > digits(value)) && value.split(/\s+/).length < 12;
  if (type === "LOC") return !number && /\p{L}/u.test(value) && (/\p{Nd}/u.test(value) || value.split(/\s+/).length > 1);
  if (type === "EMAIL") return /@|^\S{5,}$/.test(value);
  if (type === "DOB") return number ? /^(?:\p{Nd}{4,5}|(?:0?[1-9]|[12]\d|3[01])(?:0[1-9]|1[0-2])(?:19|20)\d\d)$/u.test(value) : digits(value) > 1 && (DAY.test(value) || !/^-?(?:\p{Nd}{1,3}(?:[ .,\u00a0\u202f]\p{Nd}{3})+|\p{Nd}{3,}[.,]\p{Nd}{1,3}|(?!19|20)\p{Nd}{3,5})$/u.test(value));   // no amount; 31121: a day as Excel counts them, in a cell without a format; 3011981: a date typed without signs
  if (!NUMBERED.has(type)) return true;
  if (DAY.test(value)) return false;
  if (type === "CARD") return digits(value) >= 3;                       // the three digits on the back
  if (type === "PHONE" && number !== "amount" && (number ? digits(value) === 8 : digits(value) >= 8)) return true;   // 98452,117
  if (number) return new RegExp(`^\\p{Nd}{${number === "amount" ? 8 : type === "PHONE" ? 6 : type === "ACCOUNT" ? 8 : 7},}$`, "u").test(value);                        // 8452196: a CIN whose first zero Excel has dropped
  return digits(value.replace(AMOUNTS, "")) >= (type === "ACCOUNT" ? 7 : 4) || /^[A-Z]{2}[- ]?\d{3}[- ]?[A-Z]{2}$/.test(value);   // GH-482-KL, a car
}
/** "NATID+PER": which of the kinds a title names can this value be? */
const pick = (kinds, value, number) => kinds.split("+").find((k) => fits(k, value, number)) ?? null;
const numbered = (kinds) => kinds.split("+").some((k) => NUMBERED.has(k));
/** The second line of a value that did not fit on one: "456 91" below "1 85 03 75 123". */
function goesOn(type, value) {
  if (type === "LOC") return value.trim().split(/\s+/).length < 9;
  if (type === "EMAIL" || type === "SECRET") return /^\S+$/.test(value.trim());
  return NUMBERED.has(type) && type !== "DOB" && digits(value) > 1 && !/\p{L}{4}|[.,]\p{Nd}{1,3}\s*$/u.test(value);
}

// ---------------------------------------------------------------- titles and the cells they speak of
/** A title with a number in it, "Heures sup 125%", "Brut 641100", or a day or a year over a column: it says nothing for or against a row of titles. */
const NEUTRAL = (s) => /^\s*(?:(?:19|20)\d\d|\d{1,3}\s?%)\s*$/.test(s) || DAY.test(s) || (s.length < 40 && digits(s) < 9 && /^\s*(?:\d{1,2}\s?(?:er|e|[èe]me)\s+)?\p{L}{2}[\p{L}\s.'’°-]*\s\d[\d\s.,%/]*$/u.test(s));
const SECTION = /^(?:sous )?(?:total )?(?:total|report|service|departement|direction|categorie|mois|banque|site|agence|equipe|periode|secteur|section|unite|depot|magasin|region|etablissement|division|pole|chantier|semaine|jour|date|annee|exercice|(?:ال)?(?:قسم|مصلحه|اداره|شهر|بنك|فرع|مجموع))s?(?!\p{L})/u;
const PLACE = /^(?:service|departement|direction|categorie|banque|site|agence|equipe|secteur|section|unite|depot|magasin|region|etablissement|division|pole|chantier|portail|(?:ال)?(?:قسم|مصلحه|اداره|بنك|فرع|موقع))s?(?!\p{L})/u;   // titles below which "Banque" is a value
const PEOPLE = /^\s*(?:\p{Lu}[\p{L}\p{M}'’-]+|\p{Lo}[\p{L}\p{M}]+)(?:\s+(?:\p{Lu}[\p{L}\p{M}'’-]*|\p{Lo}[\p{L}\p{M}]+)){1,3}\s*$/u;   // two to four words, each with a capital
const COLON = /[:：]\s*$/u;
const widest = (rows) => rows.reduce((n, r) => Math.max(n, r.length), 0);
/**
 * Reads a table from the top: Map of cell -> type. A row of titles speaks for the columns below it, until the next one; an empty row
 * or a line across the table does not end it. A title inside another row is a label: it speaks for the cells after it and, more
 * carefully, for those below it. In doubt a cell is hidden: a label too many is better than a password too few.
 * isName(cell): did the detector see a name there? heading: does a line above the table say that it holds passwords?
 * Returns { found, titles, lonely }: titles are the rows that hold them, lonely the labels with nothing beside them.
 */
function titled(cells, rows, isNumber, isName, heading = false, tick = () => {}) {
  const out = new Map(), titles = [], lonely = new Set(), across = [], width = widest(rows), under = Array(width).fill(null);   // under[column]: { kind, strong, wide, used, row }
  const boxed = new Set(rows.flatMap((row) => { const one = row.filter((i) => i >= 0 && /^\s*[\p{L}\p{Nd}]\s*$/u.test(cells[i])); return one.length > 4 ? one : []; }));   // one letter to a box: "N" is no title there
  const T = (i) => (i >= 0 && !boxed.has(i) ? title(cells[i]) : null);
  const full = rows.map((row) => { const met = new Set(); return row.flatMap((i, c) => (i >= 0 && !met.has(i) && met.add(i) ? [c] : [])); });   // the columns that hold something; a merged cell counts once
  const wordy = (r) => !!full[r]?.length && full[r].every((c) => !/\p{Nd}/u.test(cells[rows[r][c]]) && cells[rows[r][c]].length <= 30 && !FILLER.test(cells[rows[r][c]]));
  const personal = rows.some((row) => row.some((i) => T(i)?.kind.length > 1));

  /** The titles of a row by column. One that is written over two or three lines is read whole: "N° Sécurité", "sociale". */
  function titlesIn(r) {
    const part = (k) => (wordy(k) && full[k].length < Math.max(2, full[r].length) ? rows[k] : []);
    const below = full[r + 1]?.filter((c) => isPrivate(T(rows[r + 1][c]))).length > 1 ? [] : part(r + 1), above = part(r - 1).some((i, c) => i >= 0 && rows[r][c] >= 0) ? [] : part(r - 1);
    let two = false;
    const list = Array.from({ length: width }, (_, c) => {
      const i = rows[r][c] ?? -1, own = T(i), lines = [above[c], i, below[c]].filter((x) => x >= 0);
      const all = lines.length > 1 && !(own?.kind.length > 1) ? title(lines.map((x) => cells[x]).join(" ")) : null;
      if (all?.sure && all.kind && !all.late) { if (below[c] >= 0) two = true; return all; }
      return own ?? (i < 0 ? T(above[c] ?? -1) : null);
    });
    const words = full[r].slice(0, 64).map((c) => cells[rows[r][c]]);
    return [list.map((t, c) => (rows[r][c] >= 0 ? inContext(t, cells[rows[r][c]], words) : t)), two];
  }
  /**
   * Does a title speak for the cells below it, where its row as a whole is no clear row of titles? "Nom et prénom" beside words that
   * nobody knows does; on a form there are other labels below it. One that does speaks for both, the cell beside it too.
   */
  function speaks(r, c, kind) {
    let n = 0, labels = 0, yes = false, atOnce = false, passed = false, titled = false;   // atOnce: the very first cell below is one; titled: it is a title
    for (let k = r + 1; k < rows.length && n < 8; k++) {
      const i = rows[k][c] ?? -1;
      if (i < 0) { if (n && !full[k].length) break; continue; }
      if (T(i) && !isPrivate(T(i)) && ((width > 1 && full[k].length === 1) || SECTION.test(norm(cells[rows[k][full[k][0]]])))) { passed = true; continue; }   // "Direction" alone in its row, "Service ; Paie"
      n++;
      const own = T(i);
      if (own && (own.sure || own.head) && !SUM.test(cells[i])) { labels++; if (n === 1) titled = true; }
      else if (pick(kind, cells[i], isNumber(i))) { yes = true; if (n === 1) atOnce = kind === "PER" ? PEOPLE.test(cells[i]) : kind === "SECRET" ? /^\s*(?=\S*[\p{Ll}\p{Nd}])[^\s\p{Lu}]\S{3,}\s*$/u.test(cells[i]) : numbered(kind); }   // not only the first: "Report", "1 ; 2 ; 3" can stand below the titles
    }
    return { n, labels, atOnce, titled, any: n > 0 || passed, yes: yes && (atOnce || labels * 3 <= n) };
  }
  /** "Employeur ; Salarié" on a payslip: the name comes first, and then the labels of the form. */
  const plainLabel = (i) => { const t = T(i); return !!t?.sure && !isPrivate(t) && !SUM.test(cells[i].trim()) && !SECTION.test(norm(cells[i])); };
  const mostlyLabels = (r, c) => { let n = 0, labels = 0; for (let k = r + 1; k < rows.length && k < r + 25; k++) { const i = rows[k][c] ?? -1; if (i < 0) continue; if (full[k].length > 1 && plainLabel(i)) labels++; if (labels) n++; } return labels * 2 >= n && (labels > 1 ? labels * 2 > n : labels > 0 && n < 3); };   // counted from the first one on
  const near = (r, c) => [-2, -1, 1, 2].map((k) => rows[r + k]?.[c] ?? -1).filter((x) => x >= 0).map((x) => cells[x]);
  const isPrivate = (t) => t?.kind.length > 1 || t?.kind === "?";
  const canBeValue = (t, s) => !isPrivate(t) || WHOM.test(s) || /^\s*\p{Ll}\S*\s*$/u.test(s);   // "Page", "Parent", "contact": also names and passwords
  /** All in small letters, and two of them private: "identifiant ; mdp" are titles, not values. */
  const small = (r, list) => full[r].every((c) => /^\s*\p{Ll}/u.test(cells[rows[r][c]])) && full[r].filter((c) => isPrivate(list[c])).length > 1;
  /** Does the next row that holds something hold titles? Then what stands here is the name of a table, not of a person. */
  const titlesNext = (r) => { let k = r + 1; while (k < rows.length && !full[k].length) k++; return !!full[k]?.some((c) => T(rows[k][c])); };
  const kindOfCell = (i) => (i < 0 || FILLER.test(cells[i]) ? "" : isNumber(i) ? "n" : digits(cells[i]) * 2 > cells[i].trim().length ? "d" : "t");
  const asOne = (t) => (t.kind === "?" ? "PER" : t.kind);
  /** Is there something beside this private label that can be its value? */
  const hasValue = (r, c, list) => { const next = full[r][full[r].indexOf(c) + 1], i = rows[r][next] ?? -1; return isPrivate(list[c]) && i >= 0 && !list[next] && !!pick(asOne(list[c]), cells[i], isNumber(i)); };
  /** Do the rows below this one go on with the table above it, with what is private in the same columns? */
  let lower = 0;   // how many cells that row holds
  function goesOnBelow(r) {
    const held = under.flatMap((u, c) => (u?.strong && u.kind.length > 1 ? [c] : []));
    let k = r + 1;
    while (k < rows.length && k < r + 5 && (!full[k].length || full[k].length < 2 || full[k].every((c) => T(rows[k][c])))) k++;
    lower = full[k]?.length ?? 0;
    if (!held.length || !lower) return false;
    const suits = (row, c) => (row?.[c] ?? -1) >= 0 && !!pick(under[c].kind, cells[row[c]], isNumber(row[c]));
    if (!held.some((c) => !under[c].spread && suits(rows[k], c)) || held.some((c) => suits(data, c) && rows[k][c] >= 0 && !suits(rows[k], c) && !FILLER.test(cells[rows[k][c]]) && !T(rows[k][c]))) return false;
    if (!data) return full[k].length >= full[r].length;
    let same = 0, all = 0;
    for (let c = 0; c < width; c++) { const x = kindOfCell(data[c] ?? -1), y = kindOfCell(rows[k][c] ?? -1); if (x && y) { all++; if (x === y || (x !== "t" && y !== "t")) same++; } }
    return all ? same * 4 >= all * 3 : full[k].length >= full[r].length;
  }
  /**
   * "section", "data" or null. A row of words that titles are made of, but no row of titles: "Service ; Comptabilité" or "Sous-total" in the middle of a table, or
   * "Banque ; Direction ; direction ; -", a row of values. The titles above it go on.
   */
  function isSection(r, list) {
    const at = full[r], held = under.filter((u) => u?.strong && !u.spread).length, word = norm(cells[rows[r][at[0]]]), first = SECTION.test(word) && !(under[at[0]]?.section && /^(?:banque|direction|agence|magasin|depot|unite)s?$/.test(word));
    const vague = (c) => list[c].kind === "?" || /^siege/.test(norm(cells[rows[r][c]]));   // "Service ; Commercial", "Site ; Siège"
    if (!held || (top === r - 1 && !/^(?:service|departement|section|mois|periode|categorie|equipe|division|pole)/.test(word) && at.some((c) => under[c]?.wide)) || !(first || at.some((c) => list[c])) || small(r, list) || at.some((c) => isPrivate(list[c]) && !(canBeValue(list[c], cells[rows[r][c]]) && !speaks(r, c, asOne(list[c])).atOnce) && !(vague(c) && first && goesOnBelow(r) && at.length < lower) && (hasValue(r, c, list) || speaks(r, c, asOne(list[c])).yes))) return null;
    if (goesOnBelow(r)) {
      const seen = new Set(at.map((c) => norm(cells[rows[r][c]])));
      if (first && (at.length < lower || at.every((c) => list[c]) || SUM.test(cells[rows[r][at[0]]].trim()))) return "section";
      return !gap || at.length < Math.max(held, 3) || seen.size < at.length || at.some((c) => FILLER.test(cells[rows[r][c]])) || at.some((c) => under[c]?.strong && isPrivate(under[c]) && /^\s*\p{Ll}/u.test(cells[rows[r][c]])) ? "data" : null;
    }
    return gap || at.length >= held ? null : first ? "section" : (full[r + 1]?.length ?? 0) > at.length ? "data" : null;
  }
  const row0 = (c) => norm(cells[rows[top][c]] ?? "");
  function isTop(r, list, at) {
    if (at.length > 1 && top >= 0 && at.every((c) => row0(c) === norm(cells[rows[r][c]]))) return true;                  // the same titles again, for the next department
    const row = rows[r], jobs = JOB.test(cells[row[at[0]]] ?? "") && !at.some((c, n) => n && list[c] && !WHOM.test(cells[row[c]]));   // "Fonction ; Agent ; Chauffeur": people across
    const own = at.filter((c, n) => list[c] && !(jobs && n) && !(under[c]?.job && WHOM.test(cells[row[c]]) && !(at.length > 1 && !under[at[0]]?.section && at.every((k) => list[k])))), mine = new Set(own), rest = at.filter((c) => !mine.has(c));
    const met = new Set(), twice = own.filter((c) => { const again = met.has(cells[row[c]]); met.add(cells[row[c]]); return again && list[c].kind.length < 2 && row[c] !== row[c - 1]; }), sure = own.length - twice.length;   // "Site ; Banque ; Sage ; Banque"
    if (top === r - 1 && at.filter((c) => under[c]?.wide).length > 1 && at.every((c) => under[c]?.wide || list[c] || row[c] === rows[r - 1][c]) && full[r - 1].some((c) => !under[c]?.wide && (row[c] === rows[r - 1][c] || (!(row[c] >= 0) && rows[r + 1]?.[c] >= 0))) && wordy(r)) return true;   // "CNSS", "Impôts" below "Mots de passe"
    const colons = at.filter((c) => COLON.test(cells[row[c]]) && list[c]).length;
    if (colons && colons < at.length) return false;                                    // "Mot de passe : ; tournesol ; Service : ; Paie": a title of a column has no colon, unless all have one
    if (at.some((c) => { const s = hasValue(r, c, list) && speaks(r, c, asOne(list[c])); return s && (!s.yes || s.n < 2 || (s.titled && PEOPLE.test(cells[row[at[at.indexOf(c) + 1]]]))); })) return false;   // "Gérant ; ZORVAN Milka ; Banque ; Poste"
    const said = rest.filter((c) => NEUTRAL(cells[row[c]])), size = at.length - said.length;   // "Heures sup 125%", "2026": neither for nor against
    if (at.length % 2 === 0 && at.every((c, n) => (n % 2 ? canBeValue(list[c], cells[row[c]]) : isPrivate(list[c]))) && !at.some((c, n) => n % 2 && !speaks(r, at[0], "PER").labels && isPrivate(list[c]) && speaks(r, c, asOne(list[c])).yes)) {   // "Nom ; Page", "Prénom ; Parent": a form whose values are words of titles
      const below = at.filter((c, n) => !(n % 2)).map((c) => speaks(r, c, asOne(list[c])));
      if ((below.some((b) => b.any) || T(rows[r - 1]?.[at[0]] ?? -1)) && !below.some((b) => b.yes)) return false;
    }
    if (!gap && at.some((c) => under[c]?.strong && under[c].kind === "SECRET" && /^\s*\p{Ll}/u.test(cells[row[c]]) && list[c]?.kind !== "SECRET") && !small(r, list)) return false;   // "Banque ; Direction ; contact" below "Site ; Service ; Mot de passe"
    const like = rest.filter((c) => { const i = rows[r + 1]?.[c] ?? -1; return i >= 0 && (isNumber(i) || digits(cells[i]) > 2); });   // words above a number: "Revenu imposable"
    if (!sure || (sure + (sure > 1 ? like.length : 0)) * 2 < size || rest.some((c) => !said.includes(c) && (digits(cells[row[c]]) > 2 || isNumber(row[c])))) return false;
    const likeTitle = (v) => !digits(v) && !PEOPLE.test(v) && !/^\s*\p{Lu}{3,}\s*$/u.test(v) && !/^\s*\p{Ll}/u.test(v) && !FILLER.test(v);
    const clear = rest.every((c) => likeTitle(cells[row[c]]) || (said.includes(c) && !(isPrivate(under[c]) && pick(under[c].kind, cells[row[c]], isNumber(row[c]))))) && own.some((c) => list[c].kind.length > 1 && list[c].kind !== under[c]?.kind && !hasValue(r, c, list) && speaks(r, c, list[c].kind).yes);   // the values below say so: "Plateforme ; Login ; Mot de passe" below names
    if (!clear && sure < at.length * 0.75 && own.some((c) => under[c]?.strong && /SECRET|PER/.test(under[c].kind))) return false;
    if (!clear && rest.some((c) => { const u = under[c]; return u?.strong && u.kind.length > 1 && pick(u.kind, cells[row[c]]); })) return false;   // "CNSS ; RIB ; tournesol" below "Service ; Compte ; Mot de passe"
    const labelled = (n) => full[n]?.length && T(rows[n][own[0]]) && !SECTION.test(norm(cells[rows[n][own[0]]])), beside = (c) => { const next = at[at.indexOf(c) + 1]; return next !== undefined && !list[next]; };
    if (twice.length && sure < at.length * 0.75 && !own.some((c) => c > own[0] && list[c].kind === "SECRET" && list[c].sure) && (labelled(r - 1) || labelled(r + 1))) return false;
    if (own.every(beside) || (own.filter(beside).length * 2 >= own.length && (labelled(r - 1) || labelled(r + 1)))) return false;   // "Nom ; Trabelsi ; Prénom ; Mehdi": labels beside their values
    return sure > 1 || own.some((c) => row.lastIndexOf(row[c]) > c);
  }
  /** The columns whose titles stand in this row: all of them, or those of a table that begins here beside another one. */
  function topsOf(r, list) {
    const beside = (own) => { const has = new Set(own); return own.length && full[r].some((c, n) => { const next = full[r][n + 1]; return !has.has(c) && list[c] && next !== undefined && !has.has(next) && !list[next]; }); };   // beside a table with its titles on the left
    const split = (above) => {
      const parts = [];
      for (const c of full[r]) { if (parts.length && parts.at(-1).at(-1) === c - 1 && above(c) === above(c - 1)) parts.at(-1).push(c); else parts.push([c]); }
      return parts.length > 1 ? parts.filter((p, n) => p.length > 1 && !(n && parts[n - 1].at(-1) === p[0] - 1 && hasValue(r, p[0] - 1, list)) && isTop(r, list, p) && !(p.every((c) => under[c]?.strong && !isPrivate(list[c])) && full[r].some((c) => !p.includes(c) && under[c]?.strong && isPrivate(under[c]) && pick(under[c].kind, cells[rows[r][c]], isNumber(rows[r][c])))) && (p.every((c) => list[c]) || !p.some((c) => above(c) && under[c]?.strong))).flat() : [];
    };
    const filled = (c) => (rows[r - 1]?.[c] ?? -1) >= 0, own = split(filled);
    if (beside(own)) return own;
    if (isTop(r, list, full[r])) return Array.from({ length: width }, (_, c) => c);
    return own.length ? own : split((c) => filled(c) || !!(under[c]?.strong && !under[c].spread));   // the row above has gaps: go by the columns of the table so far
  }
  /** "Nom": of a person, when the other titles are about people or the detector sees names below it. */
  function person(r, c) {
    let n = 0, names = 0;
    for (let k = r + 1; k < rows.length && n < 40; k++) { const i = rows[k][c]; if (i >= 0) { n++; if (isName(i)) names++; } }
    return names * 3 >= n && names > 0;
  }

  let gap = false, top = -9, data = null, before = null;   // data: the last row of values below the titles
    // before: the values hidden in the row above, by column
  for (let r = 0; r < rows.length; r++) {
    const row = rows[r];
    if (!full[r].length) { gap = true; before = null; under.forEach((u, c) => { if (u && !u.strong) under[c] = null; }); continue; }
    tick();
    const [list, two] = titlesIn(r), section = isSection(r, list);
    const tops = section ? [] : topsOf(r, list), above = new Set(tops), at = full[r].filter((c) => !above.has(c));
    if (tops.length) {
      const told = tops.some((c) => list[c]?.kind === "SECRET");
      if (told) heading = false;
      titles.push(row); if (two) titles.push(rows[r + 1]);
      const second = top === r - 1, people = tops.some((c) => list[c]?.kind.length > 1);
      for (const c of tops) {
        const i = row[c] ?? -1, t = list[c], up = under[c], wide = i >= 0 && (row.indexOf(i) !== row.lastIndexOf(i) || [row[c - 1], row[c + 1]].some((x) => x >= 0 && cells[x] === cells[i]));
        if (i < 0 && !t) { if (!second && c && row[c - 1] >= 0 && under[c - 1]?.kind.length > 1 && rows.slice(r + 1, under[c - 1].kind === "SECRET" ? r + 60 : r + 3).some((x) => x[c] >= 0)) { under[c - 1].wide = true; under[c] = { ...under[c - 1], spread: true }; } continue; }   // a title written over two columns without joining them
        if (second && up?.wide && (up.kind === "SECRET" ? !(t && (told || BESIDE.test(cells[i]))) : numbered(up.kind) && !t?.kind)) continue;   // "Mots de passe" over "CNSS", "Impôts"; "Date de naissance" over "Jour", "Mois", "Année"
        under[c] = heading && !t && i >= 0 ? { kind: "SECRET", strong: true } : t ? { kind: t.kind === "?" ? (people || person(r, c) ? "PER" : "") : t.kind, strong: true, wide, job: JOB.test(cells[i] ?? ""), section: PLACE.test(norm(cells[i] ?? "")), form: t.kind === "PER" && i >= 0 && mostlyLabels(r, c) } : second && up ? up : { kind: "", strong: true };
      }
      if (!at.length || tops.length === width) {
        if (two) r++;
        top = r; gap = false; before = null; data = null;
        continue;
      }
    }
    if (section === "section") gap = false;
    if (full[r].length > 1) for (const c of at) if (under[c]?.form && plainLabel(row[c])) { under[c] = null; for (let k = c + 1; under[k]?.spread; k++) under[k] = null; }
    const strong = at.filter((c) => under[c]?.strong).length;
    const listed = at.length === 1 && under[at[0]]?.strong && !title(cells[row[at[0]]]) && (under[at[0]].kind !== "PER" || PEOPLE.test(cells[row[at[0]]])) && (!data || (at[0] > 0 && under[at[0]].kind === "PER") || (full[r + 1]?.length === 1 && full[r + 1][0] === at[0]) || (under[at[0]].kind === "PER" && !titlesNext(r)));   // names alone in their rows: a list to sign
    const aside = gap && !listed && strong < Math.min(2, under.filter((u) => u?.strong).length);   // one cell after an empty row: a heading, or the end
    if (!aside) gap = false;
    if (at.length === 1 && full[r].length === 1 && (isHeading(cells[row[at[0]]]) || gap)) heading = isHeading(cells[row[at[0]]]);
    const kinds = new Map(), wrapped = before && at[0] > before.first;
    let label = null, count = 0, boxes = 0, open = -1;   // open: a label such as "MDP tournesol", as long as nothing beside it looks like a password
    at.forEach((c, n) => {
      const i = row[c], value = cells[i], next = at[n + 1], follows = next !== undefined && !T(row[next]);
      const t = ((under[c]?.strong && (under[c].job || n)) || (n && JOB.test(cells[row[at[0]]]))) && WHOM.test(value) && !(follows && !isPrivate(under[next]) && PEOPLE.test(cells[row[next]])) && !(under[c]?.strong && !under[c].job && speaks(r, c, "PER").atOnce) ? null : inContext(T(i), value, near(r, c), [...near(r, c), ...at.slice(0, 12).filter((k) => k !== c).map((k) => cells[row[k]])]);
      const says = (v) => (v?.strong && v.kind.length > 1 && (!aside || numbered(v.kind) || (v.kind === "SECRET" && c && /^\S+$/.test(value))) ? v.kind : null);
      let u = under[c];
      for (let k = c + 1; row[k] === i && !(says(u) && pick(says(u), value, isNumber(i))); k++) if (says(under[k])) u = under[k];   // a cell over two columns
      const kind = says(u);
      if (section === "section" && (list[c] || (n < 2 && at.length < 3 && SECTION.test(norm(cells[row[at[0]]])) && /^\s*\S+(?:\s\S+)?\s*$/.test(value) && !digits(value) && u?.kind !== "SECRET"))) return;   // "Service ; Production"
      if (t && canBeValue(t, value) && label && !count && (next === undefined || isPrivate(T(row[next]))) && pick(label.kind, value, isNumber(i))) { count++; kinds.set(c, pick(label.kind, value, isNumber(i))); out.set(i, kinds.get(c)); return; }   // "Prénom ; Page": the word beside a label is its value
      if (t && (!kind || ((t.sure || t.head) && t.kind.length > 1 && ((follows && pick(t.kind, cells[row[next]], isNumber(row[next]))) || (at.length === 1 && speaks(r, c, t.kind).yes))))) {
        if (!t.kind && label && !count && follows && (label.kind === "SECRET" || numbered(label.kind))) return;   // "Mot de passe ; nouveau ; tournesol"
        if (open >= 0) lonely.add(open);
        open = t.kind === "SECRET" && !t.sure ? i : -1;
        const own = t.kind === "?" ? (personal || (follows && isName(row[next])) || (next === undefined && COLON.test(value) && PEOPLE.test(cells[rows[r + 1]?.[c]] ?? "")) ? "PER" : "") : t.kind;
        label = own ? { kind: own, many: [r - 1, r + 1].some((k) => rows[k] && T(rows[k][c])) } : null; count = 0; boxes = 0;
        if (label) { let k = n + 1; while (k < at.length && /^[\p{L}\p{Nd}]{1,2}$/u.test(cells[row[at[k]]].trim())) k++; if (k - n > 4) boxes = k - n - 1; }   // one letter or figure to a box
        if (own && (t.sure || t.head) && speaks(r, c, own).yes) under[c] = { kind: own, strong: true, row: r };
        else if (!u?.strong) under[c] = own ? { kind: own, strong: false, used: follows, row: r } : null;
        return;
      }
      let got = null;
      const beside = label && pick(label.kind, value, isNumber(i));
      if (kind && pick(kind, value, isNumber(i))) got = pick(kind, value, isNumber(i));
      else if (boxes > 0) { boxes--; got = label.kind.split("+")[0]; }
      else if (beside && (!count || label.many || (beside === "SECRET" ? /[\p{Nd}!@#$%&*?]/u.test(value) : NUMBERED.has(beside)))) { got = beside; if (NUMBERED.has(got)) across.push([r, c]); }
      else if (u && !u.strong && below(u, value, i, r)) got = pick(u.kind, value, isNumber(i));
      else if (before?.kinds.has(c) && (wrapped || (kind && !isNumber(i) && /^[\p{Nd}\s.\-/]+$/u.test(value))) && goesOn(before.kinds.get(c), value)) got = before.kinds.get(c);
      else if (heading && n && /^\S{4,}$/.test(value.trim()) && !isNumber(i) && !DAY.test(value)) got = "SECRET";
      count++;
      if (got) { kinds.set(c, got); out.set(i, got); if (/^\S{4,}$/.test(value.trim())) open = -1; }
    });
    if (open >= 0) lonely.add(open);
    if (!aside && section !== "section" && !(at.length && SUM.test(cells[row[at[0]]].trim()))) data = row;
    before = { first: wrapped ? before.first : at[0], kinds: wrapped ? new Map([...before.kinds, ...kinds]) : kinds };
  }
  // People side by side, with "CIN" and "RIB" on the left: their names stand above.
  if (new Set(across.map(([, c]) => c)).size > 1) for (const [r, c] of across) for (let k = r - 1; k >= Math.max(0, r - 6); k--) {
    const i = rows[k][c];
    if (i >= 0 && !out.has(i) && /^\s*\p{L}[\p{L}\p{M}'’.-]+(?: [\p{L}\p{M}'’.-]+){1,4}\s*$/u.test(cells[i]) && !T(i)) out.set(i, "PER");
  }
  /** Below a label that stands alone, or beside its value: "Mot de passe" on a form. */
  function below(u, value, i, r) {
    const type = pick(u.kind, value, isNumber(i));
    if (!type) return false;
    if (type === "SECRET") return u.used ? /^\S+$/.test(value.trim()) : value.trim().split(/\s+/).length < 5;
    if (type === "PER" || type === "LOC" || type === "EMAIL") return !u.used && r === u.row + 1;
    return !/\p{L}{4}/u.test(value.replace(/^[^\p{Nd}]{0,3}/u, "")) || DATE.test(value);   // a sentence with a number in it is not the number
  }
  return { found: out, titles, lonely };
}
const DATE = /^(?=.{6,40}$)\s*(?:\p{Nd}{1,2}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{2,4}|\p{Nd}{4}[/.\-]\p{Nd}{1,2}[/.\-]\p{Nd}{1,2})(?!\p{Nd})/u;

/** All cells as one text, for the detector: { text, at: where each cell starts }. Cells are kept apart so that two amounts never read as one phone number. */
function flatten(doc) {
  let text = "";
  const at = new Int32Array(doc.cells.length).fill(-1), numbers = new Set(doc.numbers);
  for (const rows of doc.groups) {
    for (const row of rows) {
      const rate = row.some((i) => i >= 0 && RATE.test(doc.cells[i]));
      let last = -1;
      for (const i of row) if (i >= 0) {
        const kind = last >= 0 && !title(doc.cells[i]) ? title(doc.cells[last])?.kind : null;
        if (last >= 0) text += kind && !(rate && kind === "NATID") && pick(kind, doc.cells[i], numbers.has(i)) ? (COLON.test(doc.cells[last]) ? " " : " : ") : " ; ";   // "Nom | Trabelsi" on a form reads "Nom : Trabelsi"; "CNSS | 169.9" doesn't
        at[i] = text.length; text += doc.cells[i]; last = i;
      }
      text += row.length > 1 || /\p{Nd}\s*$/u.test(doc.cells[last] ?? "") ? " ;\n" : "\n";   // two amounts below each other are no phone number either
    }
    text += "\n";
  }
  return { text, at };
}

/** What people earn, read cell by cell: a tab for each column, also for the empty ones, so that the titles stay above their numbers. */
function earned(doc, at) {
  let text = "";
  const from = [], cell = [];   // where each cell starts in this text, and which one it is
  for (const rows of doc.groups) {
    for (const row of rows) {
      const full = row.filter((i) => i >= 0), alone = full.length === 1 && /\p{L}/u.test(doc.cells[full[0]]);   // a sentence is no row
      (alone ? full : row).forEach((i, c) => {
        if (c) text += "\t";
        if (i >= 0) { from.push(text.length); cell.push(i); text += doc.cells[i].replace(/[\t\r\n]/g, " "); }
      });
      text += "\n";
    }
    text += "\n";
  }
  let n = 0;
  return DM.reading.earned(text).sort((a, b) => a.start - b.start).map((e) => {
    while (from[n + 1] <= e.start) n++;
    const start = at[cell[n]] + e.start - from[n];
    return { ...e, start, end: start + e.end - e.start };
  });
}

/** A PDF knows lines, not paragraphs. The runs of lines that were one text before it was cut to the width of the page, 60 at most. */
function* paragraphs(doc) {
  for (const rows of doc.groups) if (rows.length > 1 && rows.every((r) => r.length === 1)) {
    const list = rows.map(([i]) => i).filter((i) => i >= 0), full = Math.max(12, 0.6 * list.reduce((n, i) => Math.max(n, doc.cells[i].length), 0));
    let run = [];
    for (const i of list) {
      const cell = doc.cells[i], ends = (cell.length < full && !/(?:^|\s)(?:\p{Ll}{1,3}|n°)$/u.test(cell)) || (list.length < 4 && cell.length < 40 && /\p{Lu}{3}/u.test(cell) && !/\p{Ll}/u.test(cell));   // no text ends with "est" or "le"; ATELIER COUPE is a title
      run.push(i);
      if (ends || run.length > 60) { if (run.length > 1) yield run; run = ends ? [] : [i]; }
    }
    if (run.length > 1) yield run;
  }
}
/** What the detector sees when the end of one line and the start of the next are read together: "né / le 13/02/1973". */
function overLines(doc, at, lines, settings, tick) {
  const starts = [], out = [];
  let text = "";
  for (const i of lines) { starts.push(text.length); const cell = doc.cells[i]; text += /\S[-@_]$/u.test(cell) ? cell : `${cell} `; }
  const place = (n) => { let k = starts.length - 1; while (starts[k] > n) k--; return at[lines[k]] + Math.min(n - starts[k], doc.cells[lines[k]].length); };
  const said = [...spoken(text, tick)].map(([type, start, value]) => ({ type, start, end: start + value.length, value, sure: true, titled: true }));
  for (const e of [...DM.reading.findings(text, settings.terms), ...said]) out.push({ ...e, start: place(e.start), end: place(e.end - 1) + 1 });
  return out;
}

const inOrder = (at) => [...at.keys()].filter((i) => at[i] >= 0).sort((a, b) => at[a] - at[b]);

const MARK = /[:=：→…\n\t]|\.{3}|_{3}| [-–—] /, SIGN = /[:=：→\t]|\.{3,}|…+|_{3,}|(?<=\s)[-–—](?=\s)/gu;
/** Labels and their values in one cell: "Nom : Zorvan - Prénom : Milka", "Mot de passe" with the value on the next line. Yields [type, start, value]. */
const BY = /(?<!\p{L})(?:[Rr]epr[ée]sent[ée]e?s?|[ÉEée]tablie?|[Vv][ée]rifi[ée]e?|[Vv]alid[ée]e?|[Ss]ign[ée]e?|[Pp]r[ée]par[ée]e?|[Aa]pprouv[ée]e?|[Ss]uivie?|[Rr]e[çc]ue?)\s+par\s+(?:(?:M\.|Mr|Mme|Mlle|Monsieur|Madame|Mademoiselle)\s+)?(\p{Lu}[\p{L}'’-]+(?:\s\p{Lu}[\p{L}'’-]+){1,3})/gdu;   // "représentée par ZORVAN Milka"
const LOGGED = /(?<!\p{L})(?:login|identifiant|utilisateur|user(?:name)?|المستخدم)(?!\p{L})/iu;
/** A label and its number in a sentence: "affiliée à la CNSS sous le n° 162383-94", "sa date de naissance est le 01/06/1976". Yields [type, start, value]. */
const FIGURES = /(?<![\p{L}\p{Nd}.,\/@-])(?:\p{Nd}{1,2}[\/.-]\p{Nd}{1,2}[\/.-](?:19|20)\p{Nd}{2}|\p{Nd}{2,}(?:[ .-]\p{Nd}{2,}){0,6}(?: ?[A-Z])?)(?![\p{L}\p{Nd}\/@]|(?:[ .]\p{Nd}{3}){0,6}[.,]\p{Nd})/gu;   // and no amount: "la cotisation CNSS est 52 560,125"
const JOINS = new Set(["n°", "n", "no", "nº", "numéro", "numero", "est", "le", "sous", "au", "porte", "portant", "suivant", ":"]);
/** "أن السيد ألفة البدراوي المولود في 07/01/1961": the detector gives the name up where a date of birth follows it. */
const BORN = /(?<!\p{L})[وفبل]?(?:ال|ل)?(?:سيده?|سيدة|آنسة|انسة|مدعوة?|أجيرة?|عاملة?|موظفة?)[ \u00a0]+((?:\p{Script=Arabic}+[ \u00a0]+){1,5}?)(?=(?:ال)?(?:مولودة?|حاملة?)(?!\p{L})|صاحبة?[ \u00a0]+(?:ال)?بطاقة)/gdu;
function* spoken(text, tick) {
  for (const m of text.matchAll(BORN)) { const name = m[1].trim(); if (name.split(/\s+/).length > 1) yield ["PER", m.indices[1][0], name]; }
  for (const m of text.matchAll(FIGURES)) {
    if (digits(m[0]) < 5) continue;
    tick();
    const words = text.slice(Math.max(0, m.index - 90), m.index).trim().split(/\s+/), all = words.length;
    while (words.length && JOINS.has(words.at(-1).toLowerCase())) words.pop();
    if (/^\p{Lu}/u.test(words.at(-1) ?? "") && /^RCS$/i.test(words.at(-2) ?? "")) words.pop();           // RCS Lyon 398 614 115
    else if (words.length === all && !/^RCS$/i.test(words.at(-1))) continue;
    for (let k = Math.max(0, words.length - 6); k < words.length; k++) {
      const t = title(words.slice(k).join(" ")), type = t?.head && t.sure && numbered(t.kind) && pick(t.kind, m[0]);
      if (type) { if ((type === "DOB") === DAY.test(m[0])) yield [type, m.index, m[0]]; break; }
    }
  }
}
/** before: the cell or paragraph above, where "Login" may stand when this one says "Code". */
function* inside(cell, before = "") {
  if (title(cell)?.sure) return;
  for (const m of cell.matchAll(BY)) yield ["PER", m.indices[1][0], m[1]];
  let from = 0, above = null;   // above: what the line before says about this one
  for (const line of cell.split("\n")) {
    const own = title(line), kind = own?.kind === "?" && /^(?:noms?|الاسم|اللقب)$/u.test(norm(line)) ? "PER" : own?.kind, value = line.trim();
    if (above && value && !own?.sure) { const type = pick(above, value); if (type) yield [type, from + line.indexOf(value), value]; }
    above = own?.head && kind.length > 1 ? kind : value ? null : above;
    // the signs with a title before them; what stands between two of them is the value of the first
    const marks = [];
    let last = 0;
    for (const m of line.matchAll(SIGN)) {
      const left = line.slice(last, m.index), words = [...left.matchAll(/\S+/g)];
      for (const w of words.slice(-14)) {
        let t = title(left.slice(w.index));
        const hard = /[:=：→\t]/.test(m[0]), name = norm(left.slice(w.index));
        if ((CODE.test(name) || CODE_OF.test(name)) && t?.kind !== "SECRET" && (LOGGED.test(cell.slice(0, from + last + w.index)) || LOGGED.test(before))) t = { kind: "SECRET", head: true };
        if (!t?.head || (!hard && !/SECRET/.test(t.kind) && !numbered(t.kind))) continue;
        marks.push({ kind: t.kind === "?" ? (/^(?:noms?|الاسم|اللقب)$/u.test(norm(left.slice(w.index))) ? "PER" : "") : t.kind, label: last + w.index, value: m.index + m[0].length });
        break;
      }
      last = m.index + m[0].length;
    }
    for (const [n, { kind, value: at }] of marks.entries()) {
      if (kind.length < 2) continue;
      const lead = line.slice(at).search(/\S/), to = marks[n + 1]?.label ?? line.length;
      if (lead < 0 || at + lead >= to || line.startsWith("//", at)) continue;
      let text = line.slice(at + lead, to).replace(/[\s,;|/–—-]+$/u, "");
      const type = pick(kind, text);
      if (!type) continue;
      if (type === "PER") { text = text.split(/\s*(?:[,;(\t]|\s[-–—]\s)/u)[0]; if (text.split(/\s+/).length > 5) continue; }
      else if (type === "SECRET" && text.split(/\s+/).length > 5) text = text.split(/\s+/)[0];
      else {
        // "CIN : 09123456, délivrée à Sfax et valable dix ans": the sentence goes on after the number
        const goes = numbered(type) && /(?<=\p{Nd}(?: ?\p{Lu}(?:\/\p{L}){0,2}(?:\/\p{Nd}{3})?)?)[\s,;.()]+\p{Ll}[\p{L}'’]+\s/u.exec(text);
        if (goes && digits(text.slice(0, goes.index)) > 5 && !/\p{Nd}(?:[ .-]?\p{Nd}){5}/u.test(text.slice(goes.index))) text = text.slice(0, goes.index);
        text = text.slice(0, 120);
      }
      if (text) yield [type, from + at + lead, text];
    }
    from += line.length + 1;
  }
}

/** The name of a field in a PDF form: "nom_salarie", "txtMotDePasse". */
const fieldName = (s) => s.replace(/(?<=\p{Ll})(?=\p{Lu})|[_.\-[\]]+/gu, " ").replace(/^(?:txt|text|champ|field|topmostSubform|Page\p{Nd}*)\s+/giu, "").replace(/\s*\p{Nd}+$/u, "").trim();
/** What stands under the title of a column or beside a label: titled. found: what the detector saw. */
function* inGroups(doc, at, found, tick) {
  const numbers = new Set(doc.numbers), amounts = new Set(doc.amounts), order = inOrder(at), names = new Set();
  let n = 0;
  for (const e of found.filter((x) => x.type === "PER").sort((a, b) => a.start - b.start)) { while (n + 1 < order.length && at[order[n + 1]] <= e.start) n++; if (order.length) names.add(order[n]); }
  const whole = (type, i) => ({ type, start: at[i], end: at[i] + doc.cells[i].length, value: doc.cells[i], sure: true, titled: true });
  for (const [label, i] of doc.labels ?? []) { const kind = title(fieldName(label))?.kind, type = at[i] >= 0 && kind?.length > 1 && pick(kind, doc.cells[i]); if (type) yield whole(type, i); }
  const lonely = new Set();
  for (const [i, cell] of doc.cells.entries()) if (at[i] >= 0 && cell.length > 12 && /\p{L}[^\p{L}]*\s\p{Nd}|مولود|حامل|صاحب/u.test(cell)) for (const [type, start, value] of spoken(cell, tick)) yield { type, start: at[i] + start, end: at[i] + start + value.length, value, sure: true, titled: true };
  for (const [i, cell] of doc.cells.entries()) if (at[i] >= 0 && cell.length < 4000 && (MARK.test(cell) || /\spar\s/.test(cell))) for (const [type, start, value] of inside(cell, i && doc.cells[i - 1].length < 200 ? doc.cells[i - 1] : "")) yield { type, start: at[i] + start, end: at[i] + start + value.length, value, sure: true, titled: true };
  let last = null, heading = false;   // last: the table before this one, and its titles
  for (const [g, given] of doc.groups.entries()) {
    const group = [...(doc.heads?.[g] ?? []), ...(doc.views?.[g] ?? given)];
    if (group.some((r) => r.length > 1)) {
      const isNumber = (i) => (amounts.has(i) ? "amount" : numbers.has(i)), isName = (i) => names.has(i), width = widest(group);
      let rows = group, read = titled(doc.cells, rows, isNumber, isName, heading, tick);
      if (read.titles.length) last = { width, titles: read.titles, g };
      else if (last?.width === width && doc.kind !== "sheet" && (g - last.g === 1 || (g - last.g === 2 && doc.groups[g - 1].length < 3)) && (last.g = g)) read = titled(doc.cells, rows = [...last.titles, ...group], isNumber, isName, heading, tick);   // Word: a table that was cut in two, with its titles on the first part
      for (const i of read.lonely) lonely.add(i);
      read = read.found; heading = false;
      // In a PDF or a sheet that was not turned round, the label of an Arabic value may stand on its other side.
      if (ARABIC.test(group.flat().map((i) => (i < 0 ? "" : doc.cells[i])).join(" ").slice(0, 5000))) for (const [i, type] of titled(doc.cells, rows.map((r) => [...r].reverse()), isNumber, isName, false, tick).found) if (!read.has(i)) read.set(i, type);
      for (const [i, type] of read) if (at[i] >= 0) yield whole(type, i);
    } else {   // paragraphs: a list below its title, or a table typed with commas
      const list = given.map(([i]) => i).filter((i) => i >= 0);
      if (!list.length) continue;
      heading = isHeading(doc.cells[list.at(-1)]);
      for (const i of list) lonely.add(i);
      // a list of one column below its title; between paragraphs only what looks like one
      const isNumber = (i) => (amounts.has(i) ? "amount" : numbers.has(i));
      for (const [i, type] of titled(doc.cells, group, isNumber, (i) => names.has(i), false, tick).found) if (at[i] >= 0 && (doc.kind === "sheet" || (doc.cells[i].length < 60 && (type === "PER" ? PEOPLE.test(doc.cells[i]) : type !== "SECRET" || (/^(?:[^:=]{1,40}[:=])?\s*\S+\s*$/.test(doc.cells[i]) && !title(doc.cells[i])?.sure))))) yield whole(type, i);
      const start = at[list[0]], text = list.map((i) => doc.cells[i]).join("\n");
      const starts = []; let p = 0;
      for (const i of list) { starts.push(p); p += doc.cells[i].length + 1; }
      for (const e of DM.reading.inTables(text, found.filter((x) => x.type === "PER" && x.start >= start && x.start < at[list.at(-1)] + doc.cells[list.at(-1)].length).map((x) => { let k = starts.length - 1; while (k > 0 && at[list[k]] > x.start) k--; return { ...x, start: starts[k] + x.start - at[list[k]], end: starts[k] + x.start - at[list[k]] + 1 }; }))) {
        for (let k = 0; k < list.length; k++) {
          const cell = doc.cells[list[k]], a = Math.max(0, e.start - starts[k]), b = Math.min(cell.length, e.end - starts[k]);
          if (a < b && fits(e.type, cell.slice(a, b)) && !(e.type === "SECRET" && isTitle(cell) && /\S\s+\S/.test(cell))) yield { ...e, titled: true, start: at[list[k]] + a, end: at[list[k]] + b, value: cell.slice(a, b) };
        }
      }
    }
  }
  for (const i of lonely) if (at[i] >= 0 && doc.cells[i].length < 80 && title(doc.cells[i])?.kind === "SECRET" && !isTitle(doc.cells[i])) {   // "MDP tournesol", with nothing beside it
    const cell = doc.cells[i], word = tail(cell), start = cell.lastIndexOf(word);
    if (word && word.length < cell.trim().length && word.split(/\s+/).length < 3) yield { type: "SECRET", start: at[i] + start, end: at[i] + start + word.length, value: word, sure: true, titled: true };
  }
}

/**
 * What was hidden once is hidden everywhere: "TRABELSI Mehdi" on one sheet and "Mehdi Trabelsi" on the next, also in the middle of a
 * line; the family name alone, "Fiche Trabelsi"; a number written with other spaces; a password in a sentence.
 */
const COMMON = /^(?:tunisie|france|algerie|maroc|libye|paris|tunis|sfax|sousse|nabeul|lyon|marseille|societe|entreprise|construction|batiment|travaux|transports?|commerce|industrie|production|services?|telecom|energie|gaz|electricite|assurances?|groupe|agence|hotel|restaurant|cafe|pharmacie|clinique|ecole|garage|generale?|moderne|international|informatique|conseil|immobilier|location|loyer|fournitures|materiel|entretien|formation|publicite|تونس|شركه|شركة|خدمات)$/u;   // in the name of a firm, and in many other lines
function* again(doc, at, found) {
  const plain = memo((w) => w.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase()), key = (words) => words.map(plain).sort().join(" "), NAME = /\p{L}[\p{L}\p{M}'’]*/gu;
  const names = new Set(), sizes = new Set(), alone = new Set(), family = new Set(), numbers = new Map(), secrets = new Set();
  const nude = (s) => s.replace(/[^\p{L}\p{Nd}]+/gu, "").replace(/^0+/, "").toLowerCase();
  for (const e of found) {
    if (NUMBERED.has(e.type) && digits(e.value) > 6 && digits(e.value) < 40) numbers.set(nude(e.value), e.type);
    else if (e.type === "SECRET" && e.titled && e.value.length > 5 && /^\S+$/.test(e.value) && !title(e.value)) secrets.add(e.value);
    if (e.type !== "PER") continue;
    const words = e.value.replace(/^\s*(?:(?:m|mr|mme|mlle|dr|me)\.?\s+|السيدة?\s+)/iu, "").match(NAME) ?? [];
    if (words.length > 1 && words.length < 5 && words.every((w) => w.length > 1)) {
      names.add(key(words)); sizes.add(words.length);
      for (const w of words) if (w.length > 3 && !COMMON.test(plain(w))) alone.add(plain(w));
      const high = words.filter((w) => w.length > 3 && w === w.toUpperCase() && w !== w.toLowerCase());
      if (high.length < words.length) for (const w of high) if (!COMMON.test(plain(w)) && !title(w)) family.add(plain(w));
    } else if (words.length === 1 && e.titled && words[0].length > 3 && !title(words[0]) && !COMMON.test(plain(words[0]))) { alone.add(plain(words[0])); family.add(plain(words[0])); }
  }
  for (const [i, cell] of doc.cells.entries()) if (at[i] >= 0) {
    const say = (type, start, end) => ({ type, start: at[i] + start, end: at[i] + end, value: cell.slice(start, end), sure: true });
    if (secrets.size) for (const m of cell.matchAll(/[^\s,;:«»"()]{6,}/gu)) { const w = m[0].replace(/[.!?]+$/, ""); if (secrets.has(w)) yield say("SECRET", m.index, m.index + w.length); }
    if (numbers.size && digits(cell) > 6) for (const m of cell.matchAll(/(?:\p{Lu}{2})?\p{Nd}[\p{Nd} .\u00a0\u202f/-]*\p{Nd}/gu)) { const type = numbers.get(nude(m[0])); if (type) yield say(type, m.index, m.index + m[0].length); }
    if (!alone.size) continue;
    const words = [...cell.matchAll(NAME)];
    if (words.length === 1 && words[0][0] === cell.trim() && alone.has(plain(words[0][0])) && !title(cell)) yield say("PER", 0, cell.length);
    for (const w of words) if (family.has(plain(w[0])) && /^\p{Lu}|^\p{Lo}/u.test(w[0]) && !title(w[0])) yield say("PER", w.index, w.index + w[0].length);
    for (const n of sizes) for (let a = 0; a + n <= words.length; a++) {
      const part = words.slice(a, a + n), start = part[0].index, end = part[n - 1].index + part[n - 1][0].length;
      if (end - start < 80 && names.has(key(part.map((w) => w[0]))) && !/[^\p{L}\p{M}'’\s\-,.]/u.test(cell.slice(start, end))) yield say("PER", start, end);
    }
  }
}

const LIMIT = 30_000;
const DECIMAL = /^\s*-?(?:\p{Nd}{1,3}(?:[ \u00a0\u202f,]?\p{Nd}{3})*[.,]\p{Nd}{1,3}|\p{Nd}{3,}[.,]\p{Nd}+)\s*$/u;
const NO_NAME = /^\s*(?:cordialement|bien à vous|iban|rib|bic|banques?|l['’]int[ée]ress[ée]e?|du mois|signature)\s*[,.:]?\s*$/iu;
const PAY = /^\s*(?:(basic|gains)|basic (?:salary|pay)|appointements|allowances?)\s*[,.:]?\s*$/iu;   // a title of pay, and it fills its cell
/** What the detector takes for something else because it doesn't know that it reads a cell. */
function mistaken(e, cell, number, amount, pay) {
  if (e.type === "PER" && NO_NAME.test(e.value)) return true;
  const word = pay && e.type === "PER" ? PAY.exec(cell) : null;
  if (word && !(word[1] && e.titled)) return true;   // "Basic" below "Nom" is a person
  if (e.titled) return false;
  if (amount && NUMBERED.has(e.type)) return true;
  if (number && /^(?:SOCIALID|COMPANYID|TAXID)$/.test(e.type) && digits(e.value) < 7) return true;   // "CNSS | 212500" among the charges: the same limit as in fits()
  number = (number && cell.includes(".")) || DECIMAL.test(cell);
  if (e.type === "SECRET" && isTitle(cell) && /\S\s+\S/.test(cell)) return true;       // "N° assuré social" below "Mot de passe" on a form; one word alone might be the password
  if (e.type === "PER") return isTitle(cell);                                     // "الاسم واللقب" at the top of a column is the title for names
  if (e.type === "PHONE") return DAY.test(e.value) || number;     // 31/12/2026
  return number && (NUMBERED.has(e.type) || e.type === "SECRET");   // 1520.2496321 is a result, not a card
}

/**
 * { items, cells() }: items as in plan.scanLong; cells() gives the tags out and returns the cells that change, as [index, text].
 */
async function scan(doc, vault, allowed, settings, pause, meter = null) {
  const { text, at } = flatten(doc), until = performance.now() + LIMIT;
  const tick = () => { if (performance.now() > until) throw Object.assign(new Error("slow"), { reason: "slow" }); };
  const breathe = async () => { await pause(); tick(); };
  const broken = [];
  if (doc.kind === "pdf") for (const lines of paragraphs(doc)) { broken.push(...overLines(doc, at, lines, settings, tick)); await breathe(); }
  const pay = settings.categories?.salary ?? DM.plan.DEFAULTS.salary;
  const tables = (_, seen) => { const list = [...broken, ...inGroups(doc, at, seen, tick)]; for (const e of again(doc, at, [...seen, ...list])) list.push(e); if (pay) list.push(...earned(doc, at)); return list; };
  const found = await DM.plan.scanLong(text, vault, allowed, settings, breathe, undefined, undefined, meter, tables);
  const order = inOrder(at), numbers = new Set(doc.numbers), amounts = new Set(doc.amounts);
  let n = 0, c = 0;
  for (const e of found.items) {
    while (c + 1 < order.length && at[order[c + 1]] <= e.start) c++;
    const cell = doc.cells[order[c]], goes = NUMBERED.has(e.type) && digits(e.value) < 8 && /^[.,]\p{Nd}{2,3}(?!\p{Nd})/u.test(cell.slice(e.end - at[order[c]]));   // "CNSS est de 80 352",662
    const wrong = goes || mistaken(e, cell, numbers.has(order[c]), amounts.has(order[c]), pay);
    if (wrong && e.paid) e.type = "AMOUNT";   // no phone number, but what someone earns
    if (!wrong || e.paid) found.items[n++] = e;
  }
  found.items.length = n;
  const cells = () => {
    const edits = found.edits(), out = [];
    let e = 0;
    for (const i of order) {
      const start = at[i], end = start + doc.cells[i].length, mine = [];
      while (e < edits.length && edits[e].end <= start) e++;
      for (let k = e; k < edits.length && edits[k].start < end; k++) mine.push({ start: Math.max(edits[k].start, start) - start, end: Math.min(edits[k].end, end) - start, to: edits[k].to });
      if (mine.length) out.push([i, DM.plan.apply(doc.cells[i], mine)]);
    }
    return out;
  };
  return { items: found.items, compared: found.compared, cells };
}

DM.document = { scan, flatten, title, fits };
})();
