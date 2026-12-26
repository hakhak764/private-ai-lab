// Tables: what core/document.js hides in cells. Run: node --test extension-tools/unit/*.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { readFileSync } from "node:fs";

const EXT = join(dirname(fileURLToPath(import.meta.url)), "../../extension");
for (const f of ["detector/runtime.js", "detector/detector.js", "detector/table-rules.js", "detector/tables.js", "core/placeholder.js", "core/vault.js", "core/named.js", "core/people.js", "core/reading.js", "core/plan.js", "core/titles.js", "core/document.js"]) await import(join(EXT, f));
const { Vault, document: { scan, fits } } = globalThis.DataMuzzle;

/** "a|b\nc|" -> a document of one table. "\\n" in a cell is a line end. Bare numbers are number cells, as Excel stores them. */
function table(text) {
  const cells = [], numbers = [], lines = text.split("\n").map((l) => l.split("|")), width = Math.max(...lines.map((l) => l.length));
  const rows = lines.map((l) => Array.from({ length: width }, (_, c) => {
    if (!l[c]) return -1;
    if (/^-?(?:0|[1-9]\d{0,13})(?:\.\d+)?$/.test(l[c])) numbers.push(cells.length);
    return cells.push(l[c].replaceAll("\\n", "\n")) - 1;
  }));
  return { cells, numbers, groups: [rows] };
}
async function hide(doc, vault = new Vault("KQT"), settings = {}) {
  const found = await scan(doc, vault, new Set(), settings, async () => {}), out = [...doc.cells];
  for (const [i, s] of found.cells()) out[i] = s;
  return doc.groups.map((g) => g.map((r) => r.map((i) => (i < 0 ? "" : out[i])).join("|")).join("\n")).join("\n\n");
}

test("a payroll sheet: identities go, amounts and titles stay", async () => {
  assert.equal(await hide(table(["SOCIÉTÉ EXEMPLE SARL", "État de paie - Décembre 2026", "",
    "Matricule|Nom et prénom|CIN|N° CNSS|Fonction|Salaire brut|Net à payer|RIB",
    "1001|Trabelsi Mehdi|08452196|1234567-01|Comptable|1850.5|1520.25|08006012345678901217",
    "1002|Ben Salah Nejla|7123455|2234568-02|Caissière|1100|980.4|14043123456789012345", "Total|||||2950.5|2500.65"].join("\n"))),
  ["SOCIÉTÉ EXEMPLE SARL|||||||", "État de paie - Décembre 2026|||||||", "|||||||", "Matricule|Nom et prénom|CIN|N° CNSS|Fonction|Salaire brut|Net à payer|RIB",
    "1001|[NAME_KQT1]|[ID_KQT1]|[ID_KQT2]|Comptable|1850.5|1520.25|[BANK_KQT1]", "1002|[NAME_KQT2]|[ID_KQT3]|[ID_KQT4]|Caissière|1100|980.4|[BANK_KQT2]", "Total|||||2950.5|2500.65|"].join("\n"));
});
test("the same in Arabic", async () => {
  assert.equal(await hide(table("الرقم|الاسم واللقب|رقم بطاقة التعريف|الوظيفة|الأجر الصافي|رقم الحساب البنكي\n1|محمد الطرابلسي|08452196|محاسب|1520.25|08006012345678901217")),
    "الرقم|الاسم واللقب|رقم بطاقة التعريف|الوظيفة|الأجر الصافي|رقم الحساب البنكي\n1|[NAME_KQT1]|[ID_KQT1]|محاسب|1520.25|[BANK_KQT1]");
});
test("a payslip: labels beside their values, and CNSS both as a number and as a deduction", async () => {
  assert.equal(await hide(table("BULLETIN DE PAIE\nNom|Trabelsi|Prénom|Mehdi\nCIN|08452196|N° CNSS|1234567-01\nSalaire de base|1850.5\nRetenue CNSS|169.9\nCNSS|1 850,500 DT\nNet à payer|1520.25\nBanque|BIAT|RIB|08006012345678901217\nMot de passe du bulletin|tournesol")),
    "BULLETIN DE PAIE|||\nNom|[NAME_KQT1]|Prénom|[NAME_KQT2]\nCIN|[ID_KQT1]|N° CNSS|[ID_KQT2]\nSalaire de base|1850.5||\nRetenue CNSS|169.9||\nCNSS|1 850,500 DT||\nNet à payer|1520.25||\nBanque|BIAT|RIB|[BANK_KQT1]\nMot de passe du bulletin|[SECRET_KQT1]||");
});
test("the user can hide what people earn: columns, rows, and the lines of a payslip", async () => {
  const on = (t) => hide(table(t), undefined, { categories: { salary: true } }).then((s) => s.replace(/\[(\w+)_KQT\d+\]/g, "[$1]"));
  assert.equal(await on("Matricule|Nom|Salaire brut|Net à payer\n1001|Trabelsi Mehdi|1850.5|1520\nTotal||2950.5|2500.65"), "Matricule|Nom|Salaire brut|Net à payer\n1001|[NAME]|[AMOUNT]|[AMOUNT]\nTotal||[AMOUNT]|[AMOUNT]");
  assert.equal(await on("Salarié|Trabelsi Mehdi|Ben Salah Nejla\nCIN|08452196|07123455\nSalaire|1850.5|1100"), "Salarié|[NAME]|[NAME]\nCIN|[ID]|[ID]\nSalaire|[AMOUNT]|[AMOUNT]");
  assert.equal(await on("BULLETIN DE PAIE\nSalaire de base|1850.5\nRetenue CNSS|169.9\nNet à payer|1520.25"), "BULLETIN DE PAIE|\nSalaire de base|[AMOUNT]\nRetenue CNSS|[AMOUNT]\nNet à payer|[AMOUNT]");
  assert.equal(await on("Nom|Salaire brut annuel|Net\nTrabelsi Mehdi|98452.117|22450.75"), "Nom|Salaire brut annuel|Net\n[NAME]|[AMOUNT]|[AMOUNT]");   // eight digits, and no phone number
  assert.equal(await on("Nom|Brut|Net à payer\nRim|1425.5000000000002|1174.5899999999999"), "Nom|Brut|Net à payer\n[NAME]|[AMOUNT]|[AMOUNT]");   // worked out by a formula
  assert.equal(await on("Nom|GSM|Net\nTrabelsi Mehdi|98452117|1450"), "Nom|GSM|Net\n[NAME]|[PHONE]|[AMOUNT]");
  // each number stays below its own title: the last column, an empty cell, a row without a title
  assert.equal(await on("Nom et prénom|Appointements|Retenues|Net\nTrabelsi Mehdi|2500|800|3300"), "Nom et prénom|Appointements|Retenues|Net\n[NAME]|[AMOUNT]|[AMOUNT]|[AMOUNT]");
  assert.equal(await on("Nom|Prime|Transport|Avance|Net\nTrabelsi Mehdi|45.5||60|1287"), "Nom|Prime|Transport|Avance|Net\n[NAME]|[AMOUNT]||[AMOUNT]|[AMOUNT]");
  assert.equal(await on("BULLETIN DE PAIE\nPrime de rendement|||85"), "BULLETIN DE PAIE|||\nPrime de rendement|||[AMOUNT]");
  assert.equal(await on("Date|Compte|Libellé|Débit\n31/03/2026|640000|Salaires mars|12500.5"), "Date|Compte|Libellé|Débit\n31/03/2026|640000|Salaires mars|[AMOUNT]");
  const bills = "Compte|Intitulé|Débit|Crédit|Solde\n411002|Loyer|350.5|350.5|0";
  assert.equal(await on(bills), bills);
});
test("a title of pay is no name, but a person called Basic is", async () => {
  for (const salary of [true, false]) {
    const seen = (t) => hide(table(t), undefined, { categories: { salary } }).then((s) => s.replace(/\[(\w+)_KQT\d+\]/g, "[$1]"));
    assert.equal(await seen("Nom|Prénom|CIN\nBasic|Adnan|08452196"), "Nom|Prénom|CIN\n[NAME]|[NAME]|[ID]");
    assert.equal(await seen("Cher M. Basic, votre dossier est complet."), "Cher M. [NAME], votre dossier est complet.");
  }
});
test("two amounts side by side are no phone number", async () => {
  const t = "Compte|Intitulé|Débit|Crédit|Solde\n411002|Loyer|350.5|350.5|0\n411003|Eau|90|0|90\n411004|Taxes|2025|2026|1700";
  assert.equal(await hide(table(t)), t);
});
test("two tables on one sheet, wherever the second one stands", async () => {
  const second = ["Service|Login|Mot de\\npasse", "CNSS|compta|tournesol", "Impôts|direction|marguerite"], first = ["Client|Ville|Total", "Café du Port|Nabeul|120", "Hôtel Yasmin|Hammamet|90", "Pharmacie|Sfax|75", "Librairie|Sousse|12"];
  const beside = (gap, down) => Array.from({ length: Math.max(first.length, second.length + down) }, (_, r) => `${first[r] ?? "||"}${"|".repeat(gap)}${second[r - down] ?? "||"}`).join("\n");
  for (const [name, sheet] of [["right below", [...first, ...second].join("\n")], ["below", [...first, "", "", ...second].join("\n")], ["beside", beside(2, 0)], ["beside, lower", beside(2, 2)], ["touching, lower", beside(1, 2)]]) {
    const got = await hide(table(sheet));
    for (const s of ["tournesol", "marguerite"]) assert.ok(!got.includes(s), `${name}: ${s} in\n${got}`);
    for (const s of ["120", "Hammamet", "Mot de"]) assert.ok(got.includes(s), `${name}: ${s} not in\n${got}`);
  }
});
test("people across, details down; and Arabic labels on either side", async () => {
  const got = await hide(table("Salarié|Trabelsi Mehdi|Ben Salah Nejla\nDate de naissance|15/03/1985|02/11/1990\nCIN|08452196|07123455\nMot de passe|tournesol|marguerite\nSalaire|1850.5|1100"));
  assert.equal(got.replace(/\[(\w+)_KQT\d+\]/g, "[$1]"), "Salarié|[NAME]|[NAME]\nDate de naissance|[BIRTHDATE]|[BIRTHDATE]\nCIN|[ID]|[ID]\nMot de passe|[SECRET]|[SECRET]\nSalaire|1850.5|1100");
  for (const t of ["كلمة السر|قمر\nرقم الهاتف|98452117", "قمر|كلمة السر\n98452117|رقم الهاتف"]) { const s = await hide(table(t)); assert.ok(!/قمر|98452117/.test(s), s); }
});
test("a name in one table is hidden in the next one and in the text below", async () => {
  const doc = table("Nom complet|CIN\nZdravko Ilic|08452196");
  doc.groups.push([[doc.cells.push("Rappeler zdravko, puis Zdravko Ilic (08452196).") - 1]]);
  assert.equal((await hide(doc)).split("\n\n")[1], "Rappeler zdravko, puis [NAME_KQT1] ([ID_KQT1]).");
});
test("titles and layouts of real offices", async () => {
  const kinds = (s) => s.replace(/\[(\w+)_KQT\d+\]/g, "[$1]");
  // a comma in an amount is no new column
  assert.equal(await hide(table("Rubrique|Base|Montant\nCNSS|1 980,000|181,764\nNet à payer||1 373,636")), "Rubrique|Base|Montant\nCNSS|1 980,000|181,764\nNet à payer||1 373,636");
  assert.equal(kinds(await hide(table("Nom|Date et lieu de naissance|Embauche\nZdravko Ilic|22/11/1990 à Sousse|31/12/2020\nMilan Kovac|03/01/1981 à Sfax|28/02/2021"))), "Nom|Date et lieu de naissance|Embauche\n[NAME]|[BIRTHDATE]|31/12/2020\n[NAME]|[BIRTHDATE]|28/02/2021");
  assert.equal(kinds(await hide(table("SIRET|832 456 789 00012\nCode accès impots|lilas\nN° assuré social|12345678"))), "SIRET|[TAXID]\nCode accès impots|[SECRET]\nN° assuré social|[ID]");
  assert.equal(kinds(await hide(table("Nom et prénom|Fonction|Sexe|CIN|Salaire Oct.|Salaire Nov.\nZdravko Ilic|Agent|M|08452196|1100|1100"))), "Nom et prénom|Fonction|Sexe|CIN|Salaire Oct.|Salaire Nov.\n[NAME]|Agent|M|[ID]|1100|1100");
  // the same person, written another way on another sheet
  const doc = table("Nom complet|CIN\nZdravko Ilic|08452196");
  doc.groups.push([[doc.cells.push("ILIC Zdravko") - 1]]);
  assert.match((await hide(doc)).split("\n\n")[1], /^\[NAME_KQT\d\]$/);
});
test("titles of office files, in the many ways people write them", () => {
  const { title } = globalThis.DataMuzzle.titles, kinds = {
    SECRET: "Mot de passe|MDP|M.D.P|MdP|Mots de passe|Mot de passse|MOT DE PASSE|M O T   D E   P A S S E|mot_de_passe|MotDePasse|Mot de passe Sage 100|Mot de passe 2025|Mot de passe du salarié|Mot de passe (8 caractères minimum, dont 1 chiffre)|Login / MDP|Code PIN du titulaire|Codes d'accès|Clé WiFi|Identifiants de connexion|Password|كلمة السر|كلمة العبور|القن السري|رمز الدخول",
    NATID: "CIN|C.I.N.|N°CIN|N° CIN du salarié|CIN du bénéficiaire|1. CIN|• CIN|\"CIN\"|[CIN]|CIN¹|CIN ?|CIN (8 chiffres, y compris le zéro du début)|Carte d'identité|PIÈCE D'IDENTITÉ|Numéro de la pièce d'identité (CIN, passeport ou carte de séjour)|N° CNSS|C.N.S.S|Mat. CNSS|N° Affilié|N° Sécurité Sociale|NIR|N° séc. soc.|N° de permis|Titre de séjour|بطاقة التعريف|ب.ت.و|رقم بطاقة التعريف الوطنية|رقم الانخراط|رَقم الانخراط|رقم الضمان الاجتماعي",
    ACCOUNT: "RIB|R.I.B.|RIB du salarié|N° Cpte|N° de compte|Coordonnées bancaires|IBAN (27 caractères commençant par FR76 pour la France)|CCP|رقم الحساب|رقم التعريف البنكي|ر.ت.ب", TAXID: "Matricule fiscal|M.F.|SIRET du client|N° TVA|المعرف الجبائي",
    DOB: "Date de naissance|Date de naissance du salarié|DATE DE NAISSANCE DE L'ASSURÉ|Date/lieu de naissance|D.D.N|Né(e) le|Né (e) le|Date naiss.|تاريخ الولادة|تاريخ و مكان الولادة", PHONE: "Tél|N° tél|Téléphone 1 du locataire|GSM|رقم الهاتف", LOC: "Adresse|Adr.|Adresse du salarié|Lieu de résidence|العنوان|مقر السكنى", EMAIL: "E-mail|Adresse e-mail du salarié|البريد الإلكتروني",
    PER: "Nom et prénom|Nom & prénom|NOM PRENOM|Salarié|Salarié(e)|Titulaire du compte|Nom et prénom du salarié (en lettres capitales, comme sur la CIN)|Ayants droit|Nom de jeune fille|الاسم واللقب|الإسم و اللقب|اسم الأجير|المستفيد", "NATID+PER": "Nom / CIN", "?": "Nom|الاسم|Client",
    "": "Date d'embauche|Nom du produit|Adresse IP|Compte général|Net à payer|Solde N-1|Salaire de base|Date de paiement|Lieu de naissance|Matricule|الأجر الصافي" };
  for (const [kind, list] of Object.entries(kinds)) for (const s of list.split("|")) assert.equal(title(s)?.kind.split("+").sort().join("+"), kind, s);
  for (const s of ["Omar Rib", "CIN de Mehdi Trabelsi", "RIB Mehdi Trabelsi", "Salma Avril", "MDP tournesol", "ميلاد الحداد"]) assert.ok(!title(s)?.sure, s);
  for (const s of ["Mot de passe : tournesol", "12-mai-1985", "08452196", "Karim Haddad"]) assert.equal(title(s), null, s);
});
const gone = async (sheet, ...values) => { const got = await hide(typeof sheet === "string" ? table(sheet) : sheet); for (const v of values) assert.ok(!got.includes(v), `${v} in\n${got}`); return got; };
/** Paragraphs and tables one after the other, as in a Word file. */
const parts = (...list) => { const doc = { cells: [], numbers: [], groups: [] }; for (const t of list) { const one = table(t), from = doc.cells.length; doc.cells.push(...one.cells); doc.numbers.push(...one.numbers.map((i) => i + from)); for (const r of t.includes("|") ? [one.groups[0]] : [one.groups[0].map((r) => [r[0]])]) doc.groups.push(r.map((x) => x.map((i) => (i < 0 ? -1 : i + from)))); } return doc; };
test("a label with its value in one cell is no title", async () => {
  await gone(parts("Mot de passe : tournesol\nCode accès impots : lilas\nRéponse secrète : Médor\nSalma Gharbi, née à Sfax"), "tournesol", "lilas", "Médor", "Gharbi");
  await gone("CIN de Mehdi Trabelsi|vu\nRIB Mehdi Trabelsi|vu", "Trabelsi");
});
test("names and passwords that look like titles", async () => {
  await gone("Nom complet|Fonction|Salaire\nOmar Rib|Agent|1100\nميلاد الحداد|Agent|1200\nSalma Avril|Agent|1300", "Omar", "ميلاد", "Avril");
  await gone("Service|Login|Mot de passe\nBanque|dir|Compte CCP\nSage|rh|tournesol", "CCP", "tournesol");
});
test("titles: over sub-titles, over an empty row, on three lines, among other words, twice", async () => {
  const merged = { cells: ["Client", "Codes d'accès", "CNSS", "Impôts", "Café du Port", "lilas", "tulipe"], numbers: [], groups: [[[0, 1, -1], [-1, 2, 3], [4, 5, 6]]], views: { 0: [[0, 1, 1], [-1, 2, 3], [4, 5, 6]] } };
  assert.match(await gone(merged, "lilas", "tulipe"), /CNSS\|Impôts/);
  await gone("Client|Mot de passe|Mot de passe\n|CNSS|RIB en ligne\nCafé du Port|tournesol|girafe", "tournesol", "girafe");
  await gone("Service|Login|Mot de passe\n||\nCNSS|compta|tournesol\nBIAT|dir|girafe\n||\nSage|rh|lilas", "tournesol", "girafe", "lilas");
  await gone("|N° Sécurité|\nNom et prénom||Net à payer\n|sociale|\nZribi Nabiha|2 74 06 38 544|1785.7\n|021 17|\nHammami Zoubeir|1 85 03 75 123|2243.98\n|456 91|", "2 74", "021 17", "1 85", "456 91");
  const got = await gone("N° ordre|Nature identifiant|Identifiant du bénéficiaire|Nom et prénom du bénéficiaire|Emploi occupé|Revenu imposable|Net servi\n1|CIN|08452196|CHAABANE Slim|Agent|17409|15232.875\n2|CIN|07123455|KEFI Rim|Agent|13440|11760", "CHAABANE", "Slim", "KEFI", "08452196");
  assert.match(got, /17409\|15232\.875/);
});
test("a heading above a table, a table cut in two, the tab of a sheet", async () => {
  await gone("Mots de passe|\nCNSS|tournesol\nImpôts|girafe", "tournesol", "girafe");
  await gone(parts("Mots de passe", "CNSS|compta|tournesol\nSage|rh|girafe"), "tournesol", "girafe");
  await gone(parts("Service|Login|Mot de passe\nCNSS|compta|lilas", "suite", "BIAT|dir|girafe\nSTB|paie|tulipe"), "lilas", "girafe", "tulipe");
  await gone(parts("DUBOIS", "Salarié|Net\nDUBOIS Claire|1659.7"), "DUBOIS", "Claire");
});
test("labels and values in one cell, one letter to a box, people side by side, and what was hidden once", async () => {
  await gone("Nom : ZORVAN - Prénom : Milka|vu\nNom : ILIC Dragan CIN : 08452196 Né le : 12/05/1985|vu\nMot de passe provisoire à changer dès la première connexion au portail : tournesol|vu\nMDP girafe|vu\nMot de passe - lilas|vu", "ZORVAN", "Milka", "ILIC", "08452196", "1985", "tournesol", "girafe", "lilas");
  await gone("N° CNSS\\n1234567-01|Mot de passe\\ntournesol|Net\\n1200", "1234567", "tournesol");
  await gone("Nom|Z|O|R|V|A|N||\nCIN|0|8|4|5|2|1|9|6", "|Z|O|", "|0|8|");
  await gone("Rubriques|ZORVAN Milka|KRASNIC Petar\nMatricule|101|102\nCIN|08452196|07123455\nNet|1200|900", "ZORVAN", "KRASNIC", "08452196");
  await gone("Portail|Identifiant|Code\nCNSS|compta|tournesol", "tournesol");
  await gone("Date de naissance du salarié|CIN du salarié|Mot de passe Office 365\n12/05/1985|8452196|girafe", "1985", "8452196", "girafe");
  await gone("Salarié|Net\n1012 - ZORVAN Milka|1200\nKRASNIC Petar (CIN 7123455)|900", "ZORVAN", "KRASNIC", "7123455");
  const got = await gone(parts("Salarié|CIN|Mot de passe\nZORVAN Milka|08452196|tournesol", "Fiche Zorvan", "Ne pas oublier tournesol pour la CNSS", "Virement 8 452 196"), "orvan", "tournesol", "8 452 196");
  assert.match(got, /Fiche \[NAME/);
  assert.equal(await hide(table("Compte|N° de compte|Libellé|Débit\n411|4110020|Ventes|120")), "Compte|N° de compte|Libellé|Débit\n411|4110020|Ventes|120");
});
test("titles nobody knows, or with a number in them, beside one that is clear", async () => {
  await gone("Matricule|Nom et prénom|Heures sup 125%|Heures sup 150%|Net\n101|ZORVAN Milka|4|2|1200\n102|KRASNIC Petar|0|1|900", "ZORVAN", "KRASNIC");
  await gone("Nom et prénom|01/11/2026|02/11/2026|03/11/2026\nZORVAN Milka|P|P|A\nKRASNIC Petar|A|P|P", "ZORVAN", "KRASNIC");
  await gone("Salarié|2024|2025|2026\nZORVAN Milka|1200|1250|1300", "ZORVAN");
  await gone("Nom et prénom|Adresse|Email|Cadeaux 2026\nZORVAN Milka|12 rue des Lilas|a@example.com|oui\nKRASNIC Petar|Jasmins 3|b@example.com|non", "ZORVAN", "KRASNIC", "Jasmins");
  for (const other of ["Chantier", "Casier", "Habilitation", "Zblorg", "Remplaçant de"]) await gone(`Nom et prénom|${other}\nZORVAN Milka|Hammamet Nord\nKRASNIC Petar|Port Sud`, "ZORVAN", "KRASNIC");
  await gone("Nom et prénom|N° CIN (ex : 01234567)|Net\nZORVAN Milka|8452196|1200", "ZORVAN", "8452196");
  const kept = await hide(table("Compte|Intitulé du compte|Débit 2026|Crédit 2026\n411100|Clients divers|1200|900\n421000|Personnel, rémunérations dues|0|4500"));
  for (const s of ["411100", "Clients divers", "421000", "4500"]) assert.ok(kept.includes(s), kept);
});
test("a line for a department or a sum in the middle of a table does not end it", async () => {
  for (const line of ["Service|Comptabilité||", "Département|Direction||", "Mois|Novembre||", "Total service|Comptabilité||900", "Catégorie|Cadre||"]) {
    await gone(`Matricule|CIN|Nom et prénom|Net\n${line}\n101|8452196|ZORVAN Milka|1200\n${line}\n102|7123455|KRASNIC Petar|900`, "ZORVAN", "KRASNIC", "8452196", "7123455");
  }
  await gone("Site|Mot de passe|Login\nService|Comptabilité|\nCNSS|tournesol|compta\nBanque|girafe|dir", "tournesol", "girafe");
});
test("the site before the password, codes beside a login, and values that are words of titles", async () => {
  await gone("Client|CNSS login|CNSS mdp|Impôts login|Impôts mdp\nCafé|kr|tournesol|k2|girafe", "tournesol", "girafe");
  await gone("Client|CNSS (login / mdp)|Login TEJ|Code TEJ\nCafé|lilas|kr|girafe", "lilas", "girafe");
  await gone("Portail TEJ : mot de passe|muguet\nSage (mot de passe)|lilas\nClef d'accès|girafe", "muguet", "lilas", "girafe");
  await gone(parts("Login : compta  Code : tournesol", "Login TEJ : kras", "Code TEJ : girafe"), "tournesol", "girafe");
  await gone("Nom|Page\nPrénom|Marie\nNom de jeune fille|Parent\nCIN|8452196", "Page", "Marie", "Parent", "8452196");
  await gone("Site|CNSS\nLogin|compta\nMot de passe|contact", "contact");
  await gone("Représentée par|ZORVAN Milka\nValidé par|KRASNIC Petar\nNuméro d'inscription au répertoire|2850599351234\nCarte CIN|8452196\nDate de naissance|3011981", "ZORVAN", "KRASNIC", "2850599351234", "8452196", "3011981");
  await gone(parts("La société est représentée par ZORVAN Milka, gérante."), "ZORVAN");
  await gone("Bénéficiaire|N° compte bénéficiaire|Libellé|Montant\nZORVAN Milka|14043123456789012|Salaire|1200", "ZORVAN", "14043123456789012");
});
test("payroll by department: lines of titles, sums, dashes and empty rows do not end what stands above them", async () => {
  const people = (...lines) => `Matricule|Nom et prénom|CIN|Net\n${lines[0]}101|ZORVAN Milka|8452196|1200.5\n${lines[1]}102|KRASNIC Petar|7123455|900\n103|ILIC Dragan|6332211|850`, all = ["ZORVAN", "KRASNIC", "ILIC", "8452196", "7123455", "6332211"];
  for (const line of ["Service|Direction||", "Service :|Direction||", "Mois|Décembre||", "Banque|Agence||", "Service|Paie|Mois|Novembre", "القسم|الإدارة||", "Service production|||"]) {
    for (const [a, b] of [[line, line], [`|||\n${line}`, `|||\n${line}`], [`|||\n${line}`, `Total|||2100\n|||\n${line}`]]) await gone(people(`${a}\n`, `${b}\n`), ...all);
  }
  await gone("Site|Service|Login|MDP\nCNSS|Paie|compta|tournesol\nBanque|Direction|direction|-\nTEJ|compta|dir|girafe", "tournesol", "girafe");
  await gone("Banque|Agence|Devise|RIB\nSTB|Sfax|TND|'10006035183598478801\nBanque|Siège|TND|néant\nBIAT|Tunis|TND|'14043123456789012345".replaceAll("'", ""), "10006035183598478801", "14043123456789012345");
  await gone("Nom et prénom|Signature\n|\nZORVAN Milka|\nKRASNIC Petar|\n|\nILIC Dragan|\nDUPRAZ Jovana|", "ZORVAN", "KRASNIC", "ILIC", "DUPRAZ");
  const kept = await hide(table(people("Service|Direction||\n", "Service|Production||\n")));
  for (const word of ["Service|Direction", "Service|Production", "1200.5"]) assert.ok(kept.includes(word), kept);
});
/** "~" marks what has to go. */
const marked = (text) => gone(text.replaceAll("~", ""), ...text.split(/[|\n]/).filter((v) => v.startsWith("~")).map((v) => v.slice(1)));
test("below a list of names: who drew it up, a password, a second table with a title nobody knows", async () => {
  await marked("Nom et prénom|Fonction|CIN\n~ZORVAN Milka|Agent|~8277961\n||\nÉtabli par|~DROVNIK Tirvo|");
  await marked("Nom et prénom|Fonction\n~ZORVAN Milka|Gérant\n~KRASNIC Dovan|Associé\n|\nMot de passe Sage :|~tournesol");
  for (const word of ["Plateforme", "Zblorg"]) await marked(`Nom et prénom|CIN|Tél\n~ZORVAN Milka|~8452196|~98452117\n||\n${word}|Login|Mot de passe\nCNSS|cab01|~tournesol\nTEJ|cab02|~girafe`);
  await marked("Nom et prénom|C.I.N.\n~ZORVAN Milka|~79957023\n|\n~KRASNIC Dovan|");
  await marked("M. de passe|~tournesol\nMF client|~7654321B\nManager|~KRASNIC Dovan");
});
test("between the titles and the first person: a carried amount, figures, the name of a service", async () => {
  for (const row of ["Report|12500", "2026|2027", "-|-", "1|2", "néant|néant", "Service|Usine", "|(DT)\nService|Direction"]) await marked(`Nom et prénom|Net à payer\n${row}\n~ZORVAN Milka|1200\n~KRASNIC Dovan|1300`);
  for (const row of ["Service|Commercial", "Service|Clients", "Site|Siège"]) await marked(`Mat|Nom et prénom|CIN|Brut\n${row}||\n12|~ZORVAN Milka|~8452196|1200\n13|~KRASNIC Dovan|~8452197|1300`);
  await marked("Bénéficiaire|Tél|\nAgence|Banque|\n~ZORVAN Milka|~52330333|\nNOM ET PRENOM|Banque|rib");
  await marked("Service|Banque|Sage|Gmail\nNom et prénom|Mot de passe|CIN|\n~ZORVAN Milka|~girafe|~8452196|");
  await marked("Utilisateur|Code confidentiel|Observations\n-|~tournesol|");
});
test("one column alone, and the manager's name above the table", async () => {
  await marked("Nom et prénom\n~ZORVAN Milka\n~KRASNIC Dovan\n~ILIC Vesna");
  await marked("Date de naissance\n~12/05/1985\n~13/05/1986\n~14/05/1987");
  for (const above of ["ETAT DES SALAIRES\n", "Liste nominative du personnel\n", ""]) for (const gap of ["\n", "\n\n"]) await marked(`${above}Gérant|~ZORVAN Brenko|Période|Décembre 2026${gap}Nom|CIN|Brut|Poste\n~KRASNIC Tirvo|~08765432|2000|Chauffeur\n~ILIC Vesna|~08765433|2100|Agent`);
});
test("a payslip with \"Employeur\" and \"Salarié\" above its lines keeps the names of the lines", async () => {
  const got = await hide(table("Employeur|||Salarié\nSTE CONFECTION DU CAP|||ZOUAGHI Wided\nEmploi|Couturière|CIN|09412783\nCatégorie|4|Échelon|3\n|||\nRubrique|Base|Taux|Gain\nSalaire de base|208|6.25|1300\nPrime de présence|26|0.5|13\nCNSS|1313|9,18%|120.533\nNet à payer|||1098.857"));
  for (const s of ["ZOUAGHI", "09412783"]) assert.ok(!got.includes(s), got);
  const pdf = { cells: ["Date de naissance", "12/04/1987", "Gain", "Net", "1300", "1100", "CNSS", "1313", "9,18%", "120.533"], numbers: [], groups: [[[0, 1, -1, -1], [2, 3, -1, -1], [4, 5, -1, -1], [6, 7, 8, 9]]], kind: "pdf" };   // a PDF doesn't say what is a number
  assert.equal(await hide(pdf), "Date de naissance|[BIRTHDATE_KQT1]||\nGain|Net||\n1300|1100||\nCNSS|1313|9,18%|120.533");
  for (const s of ["Emploi|Couturière", "Rubrique|Base|Taux|Gain", "Salaire de base|208|6.25|1300", "CNSS|1313|9,18%|120.533", "Net à payer|||1098.857"]) assert.ok(got.includes(s), `${s} not in\n${got}`);
});
test("a second password in a column without a title, the key of a network, short titles", async () => {
  await marked("Client|Mot de passe|\nAmal|~tournesol|\nLac|~olivier|\nModerne|~garage|~marguerite");
  await marked("Wifi bureau|\nRéseau|Livebox-A1\nClé|~cormoran2026");
  await marked("السيد(ة) :|~الزواغي وداد\nالقسم :|الإدارة");
  await marked("Resp. dossier|~ZOUAGHI Wided\nChef d'équipe|~Mzoughi\nNaiss.|~12/04/1987");
  await marked("N° Nom|Prénom\n~1 ZOUAGHI|~Wided\n~2 KCHAOU|~Anouar");
});
test("a manual with a chapter about access stays readable", async () => {
  const lines = ["Manuel interne", "Accès", "tournesol", "Le bureau ouvre tôt", "Congés", "Quinze jours par an", "Mots de passe", "CNSS : olivier", "Parking au sous-sol"];
  const got = await hide({ cells: lines, numbers: [], groups: [lines.map((_, i) => [i])], kind: "word" });
  for (const s of ["tournesol", "olivier"]) assert.ok(!got.includes(s), got);
  for (const s of ["Le bureau ouvre tôt", "Congés", "Quinze jours par an", "Parking au sous-sol"]) assert.ok(got.includes(s), got);
});
test("a PDF letter: a value that the end of a line cut from its label, and a name below \"Client :\"", async () => {
  const pdf = async (lines) => hide({ cells: lines, numbers: [], groups: [lines.map((_, i) => [i])], kind: "pdf" });
  const letter = await pdf(["Nous soussignés certifions que notre collaborateur, né", "le 13/02/1973 à Nabeul et titulaire du passeport n°", "A677221, travaille dans notre société depuis dix ans et", "que son RIB auprès de la banque est le 08 006 01234567", "89012 17 comme indiqué.", "Cordialement,"]);
  for (const s of ["13/02/1973", "A677221", "08 006", "89012"]) assert.ok(!letter.includes(s), `${s} in\n${letter}`);
  for (const s of ["notre collaborateur, né\nle [", "travaille dans notre société depuis dix ans et\n", "Cordialement,"]) assert.ok(letter.includes(s), `${s} not in\n${letter}`);
  assert.ok(!(await pdf(["Client :", "Ouertanou Sonda", "Facture du mois"])).includes("Ouertanou"));
  await marked("Exemple Conseil SARL|Client :\nMF : 6977542|~Ouertanou Sonda");
  const { cells } = await scan(table("Cotisation|Taux|Base\nSécurité sociale plafonnée|13,7277|3 864,000"), new Vault("KQT"), new Set(), {}, async () => {});
  assert.deepEqual(cells(), []);
});
test("the end of a value, titles in two languages, and labels below each other", async () => {
  const text = async (kind, ...lines) => hide({ cells: lines, numbers: [], groups: [lines.map((_, i) => [i])], kind });
  assert.match(await text("word", "CIN : 09123456, délivrée à Sfax et valable dix ans"), /^CIN : \[\w+\], délivrée à Sfax et valable dix ans$/);
  assert.match(await text("word", "SIRET : 398 614 115 00012, et dont l'effectif compte douze salariés pour 3 513,414 euros"), /^SIRET : \[\w+\], et dont .* 3 513,414 euros$/);
  assert.ok(!/22 345|98 765/.test(await text("word", "Tél : 22 345 678 et aussi 98 765 432 le matin")));   // a second number: hidden to the end
  await marked("المنتفع Bénéficiaire|المبلغ Montant\n~كريم الترشوني|1 197,282");
  const form = await text("word", "Fiche de renseignements", "Mot de passe", "Tournesol!6957aB", "Nom et prénom", "Belkhodri Sonda");
  assert.ok(!/Tournesol|Belkhodri/.test(form) && form.includes("Nom et prénom"), form);
  const mail = await text("pdf", "Merci d'envoyer toute question par mail à zegloui.anis@cabinet-", "exemple.fr avant la fin du mois.");
  assert.ok(!/zegloui|cabinet|exemple/.test(mail) && mail.includes("avant la fin du mois."), mail);
  const narrow = await text("pdf", "Merci de garder la", "copie du passeport", "n° F143883 jusqu'à", "la fin du mois et", "de la rendre.");
  assert.ok(!narrow.includes("F143883"), narrow);
});
test("a label and its number in a sentence", async () => {
  for (const [line, value] of [["immatriculée au registre national des entreprises sous le n° 1234567B, représentée", "1234567B"], ["affiliée à la CNSS sous le n° 162383-94, dont", "162383-94"], ["société au RCS Lyon 398 614 115 au capital", "398 614 115"],
    ["sa carte d'identité nationale n° 09 123 456 délivrée", "09 123 456"], ["dont la date de naissance est le 01/06/1976 et", "01/06/1976"], ["avec sa date de naissance le 01/06/1976", "01/06/1976"]]) {
    const got = await hide({ cells: [line], numbers: [], groups: [[[0]]], kind: "word" });
    assert.match(got.replace(line.split(value)[0], "…").replace(line.split(value)[1] || "¤", "…"), /^…\[\w+\]…?$/, got);
  }
  for (const line of ["La CNSS est de 9,18% soit 12500 dinars", "facture n° 2026-0142 du 20/12/2026", "loi n° 2016-1234 du 12/03/2016", "le compte 641100 est le 2026000", "la CNSS est à payer le 28/01/2027", "La cotisation CNSS est 52 560,125 dinars", "La cotisation CNSS du trimestre est de 80 352,662 dinars"]) assert.equal(await hide({ cells: [line], numbers: [], groups: [[[0]]], kind: "word" }), line);
});
test("a letter in capitals, and the name in an Arabic certificate", async () => {
  const letter = await hide({ cells: ["ATTESTATION DE TRAVAIL", "LE PAIEMENT EST À FAIRE SUR L'IBAN FR76 7339 1967", "1953 1055 4431 223 AVANT LA FIN DU MOIS."], numbers: [], groups: [[[0], [1], [2]]], kind: "pdf" });
  assert.ok(!letter.includes("7339") && !letter.includes("4431") && letter.includes("DU MOIS."), letter);
  for (const line of ["نشهد أن السيد ألفة البدراوي المولود في 07/01/1961 يعمل لدينا", "نشهد أن السيد والسيدة سندة الضيفلاني صاحبة بطاقة التعريف عدد 13329000 يعملان لدينا"]) {
    const got = await hide({ cells: [line], numbers: [], groups: [[[0]]], kind: "word" });
    assert.ok(!/البدراوي|الضيفلاني|1961|13329000/.test(got) && got.startsWith("نشهد أن السيد"), got);
  }
});
test("a title that its column cuts off, and a long text of figures in no time", async () => {
  await marked("Nom et préno|Date de naissanc|Mot de pas|Date de fin\n~Zorvan Milka|~22/05/1963|~tournesol|31/12/2026\n~Feltane Ahmed|~25/03/1998|~olivier|31/12/2027");
  const start = performance.now();
  await scan({ cells: ["111.111 ".repeat(30_000)], numbers: [], groups: [[[0]]], kind: "word" }, new Vault("KQT"), new Set(), {}, async () => {});
  assert.ok(performance.now() - start < 5000);
});
test("forms with two labels in a row", async () => {
  await gone("Mot de passe :|tournesol|Service :|Paie", "tournesol");
  await gone("Nom et prénom :|ZORVAN Milka|Mode de paiement :|Virement", "ZORVAN");
  await gone("الاسم واللقب :|زورفان ميلكا|القسم :|الإدارة", "زورفان");
  await gone("Gérant|ZORVAN Milka|Banque|Poste\nFonction|Comptable|Mode de paiement|Virement", "ZORVAN");
  await gone("Fonction|Comptable\nGérant|ZORVAN Milka", "ZORVAN");
  for (const row of ["Identifiant|compta|Code|tournesol", "Login CNSS|compta|Code CNSS|tournesol", "ID CNSS|compta|Code CNSS|tournesol", "المستخدم|compta|الرمز|tournesol"]) await gone(row, "tournesol");
  await gone("Rédigé par|ZORVAN Milka\nContrôlé par|KRASNIC Petar\nComptable|ILIC Dragan\nVersé à|DUPRAZ Jovana", "ZORVAN", "KRASNIC", "ILIC", "DUPRAZ");
});
test("the figures and names of an account book stay", async () => {
  const stays = async (doc, ...words) => { const got = await hide(typeof doc === "string" ? table(doc) : doc); for (const w of words) assert.ok(got.includes(w), `${w} not in\n${got}`); };
  await stays("Charge|Montant\nTéléphone|145,300\nTVA|118750\nCNSS|212500\nMP|75000", "145,300", "118750", "212500", "75000");
  await stays("N° de compte|Désignation|Montant\n411100|Clients ordinaires|1250.5\n401100|Fournisseurs|850", "411100", "Clients ordinaires", "401100");
  await stays("Compte|Nom|Débit|Crédit|Solde\n411100|Clients ordinaires|1250.5|900|350.5", "Clients ordinaires", "411100");
  await stays("Type de pièce|N° pièce|Libellé|Débit\nFacture|1026001|Vente|1200", "1026001");
  await stays("ID|Code famille|Désignation\n1|vis|Vis à bois", "|vis|");
  await stays(parts("Clés de répartition", "Service Paie|surface\nService Ventes|effectif"), "surface", "effectif");
  await stays({ ...parts("Nom|RIB|Net\nZORVAN Milka|10006035183598478801|1200", "Loyer bureau|Hammamet|1200"), kind: "sheet" }, "Loyer bureau", "Hammamet");
  await stays(parts("Bénéficiaire|Montant\nTUNISIE Telecom|100", "Banque de Tunisie", "Travaux en Tunisie"), "Banque de Tunisie", "Travaux en Tunisie");
});
test("a file made to be slow is stopped in time", async () => {
  const start = performance.now(), row = Array.from({ length: 3000 }, (_, i) => i);
  await scan({ cells: ["Nom", "RIB", "x", "111 ".repeat(75_000)], numbers: [], groups: [[[0, 1], [2, 3]]] }, new Vault("KQT"), new Set(), {}, async () => {});
  await scan({ cells: row.map((i) => (i % 2 ? "Nom" : "x")), numbers: [], groups: [[row, [...row].reverse()]] }, new Vault("KQT"), new Set(), {}, async () => {});
  await scan({ cells: Array.from({ length: 6000 }, (_, i) => `Code (${i})`), numbers: [], groups: [[Array.from({ length: 6000 }, (_, i) => i)]] }, new Vault("KQT"), new Set(), {}, async () => {});
  assert.ok(performance.now() - start < 10_000, `${performance.now() - start} ms`);
});
test("phones with commas, a value on a second line, a cell under two titles, and the name of a field in a form", async () => {
  await gone("Client|Tél\nCafé du Port|98,452,117\nHôtel|98452.117", "98,452,117", "98452.117");
  await gone("Nom et prénom|IBAN|Courriel\nZribi Nabiha|FR76 1027 8021 6000|n.zribi@exem\n|0204 5678 943|ple.fr", "0204", "ple.fr");
  const wide = { cells: ["Salarié", "N° SS", "Contrat", "Zribi Nab", "2 90 05 69 CDI"], numbers: [], groups: [[[0, 1, 2], [3, 4, -1]]], views: { 0: [[0, 1, 2], [3, 4, 4]] } };
  await gone(wide, "Zribi", "90 05");
  await gone({ cells: ["lilas"], numbers: [], groups: [[[0]]], labels: [["txtMotDePasse", 0]] }, "lilas");
});
test("titles that say nothing private stay, and so does what stands under them", async () => {
  const t = "Poste|Nationalité|BIC|Date d'embauche|Solde N-1\nAgent|tunisienne|CMCIFR2A|01/09/2019|1250";
  assert.equal(await hide(table(t)), t);
});
test("fits: what can stand under a title such as CIN", () => {
  for (const [type, value, number, want] of [["NATID", "08452196", false, true], ["NATID", "8452196", true, true], ["NATID", "169.9", true, false], ["NATID", "1700", true, false], ["NATID", "en cours", false, false], ["NATID", "BK445566", false, true],
    ["NATID", "1 850,500 DT", false, false], ["CARD", "123", false, true], ["PHONE", "98 452 117", false, true], ["PHONE", "71.234.567", false, true], ["PER", "12", false, false], ["PER", "Total", false, false], ["SECRET", "abc", false, true], ["TAXID", "1234567A/A/M/000", false, true],
    ["DOB", "1300", false, false], ["DOB", "120.533", false, false], ["DOB", "1 210,332", false, false], ["DOB", "1987", false, true], ["DOB", "12.05.87", false, true], ["DOB", "12 mai 1987", false, true], ["DOB", "13", false, true]])
    assert.equal(fits(type, value, number), want, `${type} ${value}`);
});

// Random sheets with one to three tables. Everything under or beside a title such as "Mot de passe" or "CIN" has to go.
test("300 random sheets: nothing under a title is left, and nearly all amounts stay", async () => {
  let seed = 7;
  const rnd = () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const pick = (a) => a[Math.floor(rnd() * a.length)], int = (a, b) => a + Math.floor(rnd() * (b - a + 1)), many = (n) => Array.from({ length: n }, () => int(0, 9)).join("");
  const HIDE = {
    secret: [["Mot de passe", "MDP", "Password", "كلمة السر"], () => pick(["tournesol", "marguerite", "coquelicot", "girafe", "papillon"]) + pick(["", "é"])], cin: [["CIN", "N° CIN", "رقم بطاقة التعريف"], () => `0${int(1, 9)}${many(6)}`],
    number: [["CIN"], () => String(int(1000000, 14999999))], rib: [["RIB", "رقم الحساب البنكي"], () => many(20)], phone: [["Tél", "رقم الهاتف", "GSM"], () => pick(["2", "5", "9"]) + many(7)], born: [["Date de naissance", "تاريخ الولادة"], () => `${int(10, 28)}/${int(10, 12)}/${int(1955, 2004)}`],
    name: [["Nom et prénom", "الاسم واللقب"], () => `${pick(["Trabelsi", "Zouari", "Dupont", "Haddad"])} ${pick(["Mehdi", "Nejla", "Camille", "Olfa"])}`] };
  const SHOW = { place: [["Ville", "المدينة"], () => pick(["Nabeul", "Sfax", "Tunis"])], amount: [["Montant", "Débit", "Net à payer"], () => String(int(100, 900000) / pick([1, 10, 1000]))], job: [["Fonction"], () => pick(["Comptable", "Agent"])], note: [["Remarque"], () => pick(["", "ok", "à revoir"])] };
  let amounts = 0, lost = 0;
  for (let n = 0; n < 300; n++) {
    const secrets = [], plain = [], grid = [];
    const put = (r0, c0) => {
      const kinds = [...new Set([...Array(int(1, 3))].map(() => pick(Object.keys(HIDE)))), ...new Set([...Array(int(1, 3))].map(() => pick(Object.keys(SHOW))))].sort(() => rnd() - 0.5);
      const rows = [kinds.map((k) => pick((HIDE[k] ?? SHOW[k])[0])), ...Array.from({ length: int(1, 7) }, () => kinds.map((k) => { const v = rnd() < 0.06 ? "" : (HIDE[k] ?? SHOW[k])[1](); if (v && HIDE[k]) secrets.push(v); if (k === "amount") plain.push(v); return v; }))];
      rows.forEach((row, r) => row.forEach((v, c) => { (grid[r0 + r] ??= [])[c0 + c] = v; }));
      return [rows.length, kinds.length];
    };
    if (rnd() < 0.4) grid[0] = ["SOCIÉTÉ EXEMPLE SARL"];
    const [h, w] = put(grid.length * 2, 0), way = pick(["one", "below", "gap", "side", "lower"]);
    if (way === "below" || way === "gap") put(grid.length + (way === "gap" ? int(1, 3) : 0), 0);
    if (way === "side" || way === "lower") put(way === "side" ? 0 : int(1, h), w + 1);
    const got = await hide(table(Array.from(grid, (r) => Array.from(r ?? [], (v) => v ?? "").join("|")).join("\n"))), cells = got.split(/[|\n]/);
    for (const s of secrets) assert.ok(!cells.some((c) => c.includes(s)), `sheet ${n}, ${way}: ${s} in\n${got}`);
    for (const a of plain) if (a) { amounts++; if (!cells.includes(a)) lost++; }
  }
  assert.ok(lost < amounts * 0.08, `${lost} of ${amounts} amounts were hidden`);
});
test("a page of ours that reads text loads every part of the reading", () => {
  const needed = JSON.parse(readFileSync(join(EXT, "manifest.json"), "utf8")).content_scripts[0].js, upTo = needed.slice(0, needed.indexOf("core/plan.js") + 1);
  const page = readFileSync(join(EXT, "ui/welcome.html"), "utf8");
  for (const f of upTo) assert.ok(page.includes(`src="../${f}"`), `welcome.html doesn't load ${f}`);
});
