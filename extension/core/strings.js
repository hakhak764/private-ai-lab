// SPDX-License-Identifier: MIT
// Every word the user reads, in English, French and Arabic. {site}, {n} and {file} are filled in by t().
"use strict";
(() => {
const DM = globalThis.DataMuzzle ??= {};

const STRINGS = {
  // the pill next to the message box
  "pill.on": ["Protected", "Protégé", "محميّ"],
  "pill.toHide": ["{n} to hide", "À masquer : {n}", "سيُخفى: {n}"],
  "pill.hidden": ["{n} hidden", "Masqués : {n}", "أُخفي: {n}"],
  "pill.off": ["Off", "Désactivé", "متوقّف"],
  "pill.none": ["No message box here", "Pas de zone de message ici", "لا يوجد مربّع كتابة هنا"],
  "pill.blind": ["Not protected", "Non protégé", "غير محميّ"],
  "pill.selection": ["Hide selection", "Masquer la sélection", "إخفاء المحدّد"],
  "pill.read": ["Read with real values", "Lire avec les vraies valeurs", "القراءة بالقيم الحقيقية"],
  "pill.open": ["DataMuzzle: see what is hidden", "DataMuzzle : voir ce qui est masqué", "DataMuzzle: عرض ما أُخفي"],

  // alerts drawn on the page: they never contain a real value
  "alert.blind.title": ["You are not protected here", "Vous n'êtes pas protégé ici", "أنت غير محميّ هنا"],
  "alert.blind.body": [
    "DataMuzzle can't read the box you are typing in. Nothing you type there is hidden from {site}.",
    "DataMuzzle ne peut pas lire la zone où vous écrivez. Rien de ce que vous y tapez n'est masqué pour {site}.",
    "لا يستطيع DataMuzzle قراءة المربّع الذي تكتب فيه. لا شيء ممّا تكتبه هناك مخفيّ عن {site}."],
  "alert.stopped.title": ["Message stopped", "Message arrêté", "أُوقفت الرسالة"],
  "alert.stopped.body": [
    "DataMuzzle could not hide everything, so it did not let the message go. Nothing was sent.",
    "DataMuzzle n'a pas pu tout masquer et a retenu le message. Rien n'a été envoyé.",
    "لم يتمكّن DataMuzzle من إخفاء كلّ شيء، فأوقف الرسالة. لم يُرسَل أيّ شيء."],
  "alert.leak.title": ["A hidden value shows on the page", "Une valeur masquée apparaît sur la page", "ظهرت قيمة مخفيّة على الصفحة"],
  "alert.leak.body": [
    "DataMuzzle hid it, but {site} shows it in the conversation. Treat it as sent, and please report it.",
    "DataMuzzle l'avait masquée, mais {site} l'affiche dans la conversation. Considérez-la comme envoyée et signalez-le nous.",
    "أخفاها DataMuzzle، لكنّ {site} يعرضها في المحادثة. اعتبرها قد أُرسلت، ونرجو الإبلاغ عن ذلك."],
  "alert.missed.title": ["This message went out unmasked", "Ce message est parti sans masquage", "أُرسلت هذه الرسالة من دون إخفاء"],
  "alert.missed.body": [
    "{site} sent it in a way DataMuzzle did not catch. Treat its private values as seen, and please report it.",
    "{site} l'a envoyé d'une façon que DataMuzzle n'a pas interceptée. Considérez ses valeurs privées comme vues et signalez-le nous.",
    "أرسلها {site} بطريقة لم يلتقطها DataMuzzle. اعتبر قيمها الخاصّة قد كُشفت، ونرجو الإبلاغ عن ذلك."],
  "alert.retry": ["Try again", "Réessayer", "إعادة المحاولة"],
  "alert.sendAnyway": ["Send as it is", "Envoyer tel quel", "إرسال كما هي"],
  "alert.close": ["Close", "Fermer", "إغلاق"],
  "alert.ready.title": ["Hidden. Press Enter again to send.", "Masqué. Appuyez encore sur Entrée pour envoyer.", "أُخفي. اضغط Enter مرّة أخرى للإرسال."],
  "alert.review.title": ["Hidden. Check it, then send.", "Masqué. Vérifiez, puis envoyez.", "أُخفي. راجِع الرسالة ثم أرسلها."],
  "alert.reload.title": ["DataMuzzle was updated", "DataMuzzle a été mis à jour", "جرى تحديث DataMuzzle"],
  "alert.reload.body": ["Reload this page to finish. Your messages are still being masked.", "Rechargez la page pour terminer. Vos messages restent masqués.", "أعد تحميل الصفحة لإكمال التحديث. ما زالت رسائلك تُخفى."],
  "alert.long.title": ["Long text: look it over", "Texte long : relisez-le", "نصّ طويل: راجِعه"],
  "alert.long.body": [
    "Private values in it are hidden as usual, but one you hid earlier is not recognised here unless its name stands beside it.",
    "Les valeurs privées y sont masquées comme d'habitude, mais une valeur masquée plus tôt n'y est pas reconnue sans son nom à côté.",
    "أُخفيت القيم الخاصة فيه كالعادة، لكن قيمة أخفيتها سابقا لا تُعرف هنا إلا إذا كان اسمها بجانبها."],
  "alert.unread.title": ["{file} was not checked", "{file} n'a pas été vérifié", "لم يُفحص {file}"],
  "alert.unread.body": [
    "DataMuzzle can't look into this kind of file. It goes to {site} as it is.",
    "DataMuzzle ne peut pas examiner ce type de fichier. Il part vers {site} tel quel.",
    "لا يستطيع DataMuzzle فحص هذا النوع من الملفّات. سيصل إلى {site} كما هو."],
  "alert.folder.title": ["Folders can't be checked", "Les dossiers ne peuvent pas être vérifiés", "لا يمكن فحص المجلّدات"],
  "alert.folder.body": ["Nothing was uploaded. Choose the files inside it instead.", "Rien n'a été envoyé. Choisissez plutôt les fichiers qu'il contient.", "لم يُرفع شيء. اختر الملفّات التي بداخله بدلًا منه."],
  "alert.reading.title": ["Checking the file…", "Vérification du fichier…", "جارٍ فحص الملفّ…"],

  // the panel
  "panel.title": ["Hidden from {site}", "Masqué pour {site}", "مخفيّ عن {site}"],
  "panel.lead": ["{site} gets the tag. Only you see the real value.", "{site} reçoit l'étiquette. Vous seul voyez la vraie valeur.", "يستلم {site} الرمز فقط، والقيمة الحقيقية تراها أنت وحدك."],
  "panel.empty": ["Nothing to hide in this message.", "Rien à masquer dans ce message.", "لا شيء يحتاج إلى إخفاء في هذه الرسالة."],
  "panel.pending": ["These are hidden when you send.", "Ils seront masqués à l'envoi.", "ستُخفى هذه القيم عند الإرسال."],
  "panel.show": ["Let {site} see it", "Laisser {site} le voir", "السماح لـ {site} برؤيتها"],
  "panel.hide": ["Hide", "Masquer", "إخفاء"],
  "panel.hideNow": ["Hide now", "Masquer maintenant", "إخفاء الآن"],
  "panel.visible": ["Visible by your choice", "Visible par votre choix", "ظاهرة باختيارك"],
  "panel.preview": ["What {site} gets", "Ce que {site} reçoit", "ما يستلمه {site}"],
  "panel.reply": ["Last answer, with your real values", "Dernière réponse, avec vos vraies valeurs", "آخر إجابة، بقيمك الحقيقية"],
  "panel.kept": ["Tags inside links stay hidden: opening the link would give the real value to that site.", "Les étiquettes dans les liens restent masquées : ouvrir le lien donnerait la vraie valeur à ce site.", "تبقى الرموز داخل الروابط مخفية، لأن فتح الرابط يسلّم القيمة الحقيقية إلى ذلك الموقع."],
  "panel.copy": ["Copy", "Copier", "نسخ"],
  "panel.copied": ["Copied", "Copié", "نُسخ"],
  "panel.private": ["Only you can see this window. The page can't read it.", "Vous seul voyez cette fenêtre. La page ne peut pas la lire.", "هذه النافذة تراها أنت وحدك، ولا تستطيع الصفحة قراءتها."],
  "panel.missed": ["Rules miss some names. Select anything left in the box and press Hide selection.", "Les règles manquent certains noms. Sélectionnez ce qui reste dans la zone, puis Masquer la sélection.", "قد تفوت القواعدَ بعضُ الأسماء. حدّد ما بقي في المربّع ثم اضغط «إخفاء المحدّد»."],
  "panel.protect": ["Protect me on {site}", "Me protéger sur {site}", "احمِني على {site}"],
  "panel.offLead": ["DataMuzzle is off on {site}. Nothing is hidden.", "DataMuzzle est désactivé sur {site}. Rien n'est masqué.", "DataMuzzle متوقّف على {site}. لا يُخفى أيّ شيء."],
  "panel.again": ["That window was not fully visible. Click once more.", "Cette fenêtre n'était pas entièrement visible. Cliquez encore.", "لم تكن النافذة ظاهرة بالكامل. انقر مرّة أخرى."],
  "panel.settings": ["Settings", "Réglages", "الإعدادات"],
  "panel.close": ["Close", "Fermer", "إغلاق"],
  "panel.elsewhere": ["DataMuzzle is not running on this page. It works on these sites:", "DataMuzzle n'est pas actif sur cette page. Il fonctionne sur ces sites :", "لا يعمل DataMuzzle في هذه الصفحة. يعمل على هذه المواقع:"],
  "panel.reload": ["Already on one of them? Reload the page.", "Vous êtes déjà sur l'un d'eux ? Rechargez la page.", "أنت على أحدها بالفعل؟ أعد تحميل الصفحة."],

  // files
  "file.title": ["{file} holds {n} private values", "{file} contient {n} valeurs privées", "يحتوي {file} على {n} من القيم الخاصّة"],
  "file.masked": ["Upload a masked copy", "Envoyer une copie masquée", "رفع نسخة مُخفاة"],
  "file.asIs": ["Upload as it is", "Envoyer tel quel", "رفع كما هو"],
  "file.cancel": ["Don't upload", "Ne pas envoyer", "عدم الرفع"],
  "file.none": ["No private value found in {file}", "Aucune valeur privée trouvée dans {file}", "لم يُعثر على قيم خاصّة في {file}"],
  "file.clean": ["Upload the checked text only", "Envoyer seulement le texte vérifié", "رفع النصّ المفحوص فقط"],
  "file.more": ["And {n} more, hidden too.", "Et {n} autres, masquées aussi.", "و{n} قيمة أخرى تُخفى أيضًا."],
  "file.copy.sheet": ["The copy is a new Excel file with the cells you can see. Your own file is not changed.", "La copie est un nouveau fichier Excel avec les cellules visibles. Votre fichier n'est pas modifié.", "النسخة ملفّ Excel جديد فيه الخلايا الظاهرة فقط. ملفّك الأصلي لا يتغيّر."],
  "file.copy.word": ["The copy is a new Word file with the text and the tables. Your own file is not changed.", "La copie est un nouveau fichier Word avec le texte et les tableaux. Votre fichier n'est pas modifié.", "النسخة ملفّ Word جديد فيه النصّ والجداول. ملفّك الأصلي لا يتغيّر."],
  "file.copy.pdf": ["The copy is a text file with the words of the PDF. Your own file is not changed.", "La copie est un fichier texte avec les mots du PDF. Votre fichier n'est pas modifié.", "النسخة ملفّ نصّي فيه كلمات ملفّ PDF. ملفّك الأصلي لا يتغيّر."],
  "file.left": ["Left out of the copy. As it is, the file gives them to {site}", "Absent de la copie. Tel quel, le fichier les donne à {site}", "غير موجود في النسخة، ويصل إلى {site} إن رُفع الملفّ كما هو"],
  "file.whole": ["As it is, the file can also hold things that are not listed here, such as earlier versions.", "Tel quel, le fichier peut aussi contenir des choses qui ne figurent pas ici, comme d'anciennes versions.", "قد يحمل الملفّ كما هو أشياء لا تُذكر هنا، مثل نسخ سابقة منه."],
  "file.refused": ["{file} could not be checked", "{file} n'a pas pu être vérifié", "تعذّر فحص {file}"],
  "file.unsure": ["Nothing has been sent. If you upload it unchecked, {site} sees everything in it.", "Rien n'a été envoyé. Si vous l'envoyez sans vérification, {site} voit tout son contenu.", "لم يُرسَل شيء. إن رفعته من دون فحص، يرى {site} كلّ ما فيه."],
  "file.unchecked": ["Upload unchecked", "Envoyer sans vérification", "رفع من دون فحص"],

  // why a file could not be checked
  "why.format": ["DataMuzzle can't read this kind of file. Save it as .xlsx, .docx or PDF, then try again.", "DataMuzzle ne lit pas ce type de fichier. Enregistrez-le en .xlsx, .docx ou PDF, puis réessayez.", "لا يقرأ DataMuzzle هذا النوع من الملفّات. احفظه بصيغة ‎.xlsx أو ‎.docx أو PDF ثم أعد المحاولة."],
  "why.password": ["It is locked with a password. Save a copy without the password, then try again.", "Il est protégé par un mot de passe. Enregistrez une copie sans mot de passe, puis réessayez.", "الملفّ محميّ بكلمة مرور. احفظ نسخة من دونها ثم أعد المحاولة."],
  "why.damaged": ["It is damaged, or written in a way DataMuzzle can't read.", "Il est endommagé, ou écrit d'une façon que DataMuzzle ne sait pas lire.", "الملفّ تالف، أو مكتوب بطريقة لا يستطيع DataMuzzle قراءتها."],
  "why.large": ["It is too large to check. Split it, then try again.", "Il est trop volumineux pour être vérifié. Divisez-le, puis réessayez.", "الملفّ أكبر من أن يُفحص. قسّمه ثم أعد المحاولة."],
  "why.slow": ["Reading it took too long, so DataMuzzle stopped.", "Sa lecture a pris trop de temps, DataMuzzle s'est arrêté.", "استغرقت قراءته وقتًا طويلًا فتوقّف DataMuzzle."],
  "why.scan": ["Its pages are pictures, as in a scan. DataMuzzle can't read text in pictures.", "Ses pages sont des images, comme dans un scan. DataMuzzle ne lit pas le texte des images.", "صفحاته صور، كما في المسح الضوئي. لا يقرأ DataMuzzle النصّ داخل الصور."],
  "why.garbled": ["You can read this PDF, but its letters are stored in a way DataMuzzle can't make out.", "Vous pouvez lire ce PDF, mais ses lettres sont enregistrées d'une façon que DataMuzzle ne déchiffre pas.", "تستطيع أنت قراءة هذا الملفّ، لكنّ حروفه محفوظة بطريقة لا يفهمها DataMuzzle."],
  "why.empty": ["DataMuzzle found no text in it.", "DataMuzzle n'y a trouvé aucun texte.", "لم يجد DataMuzzle أيّ نصّ فيه."],
  "why.copy": ["The masked copy could not be made.", "La copie masquée n'a pas pu être créée.", "تعذّر إنشاء النسخة المُخفاة."],

  // what the copy of an Excel, Word or PDF file leaves out
  "left.hiddenSheets": ["Hidden sheets", "Feuilles masquées", "أوراق مخفيّة"], "left.hiddenCells": ["Hidden rows, columns or cells", "Lignes, colonnes ou cellules masquées", "صفوف أو أعمدة أو خلايا مخفيّة"],
  "left.hiddenText": ["Hidden text", "Texte masqué", "نصّ مخفيّ"], "left.deleted": ["Deleted text or earlier versions the file still keeps", "Texte supprimé ou anciennes versions que le fichier garde encore", "نصّ محذوف أو نسخ سابقة ما زالت في الملفّ"],
  "left.comments": ["Comments and notes", "Commentaires et notes", "تعليقات وملاحظات"], "left.headers": ["Headers and footers", "En-têtes et pieds de page", "رأس الصفحة وتذييلها"],
  "left.pictures": ["Pictures, drawings or charts", "Images, dessins ou graphiques", "صور أو رسوم أو مخطّطات"], "left.files": ["Files inside the file", "Fichiers joints au fichier", "ملفّات داخل الملفّ"],
  "left.macros": ["Macros", "Macros", "وحدات ماكرو"], "left.pivot": ["Data kept behind pivot tables", "Données gardées derrière les tableaux croisés", "بيانات محفوظة خلف الجداول المحورية"],
  "left.formulas": ["Formulas; their results stay", "Formules ; leurs résultats restent", "الصيغ الحسابية، وتبقى نتائجها"], "left.author": ["Author, title and other properties", "Auteur, titre et autres propriétés", "الكاتب والعنوان وخصائص أخرى"],
  "left.place": ["Folder it was saved in", "Dossier où il a été enregistré", "المجلّد الذي حُفظ فيه"], "left.links": ["Addresses behind links", "Adresses derrière les liens", "عناوين خلف الروابط"],
  "left.outside": ["Data from other files or databases", "Données d'autres fichiers ou bases", "بيانات من ملفّات أو قواعد أخرى"], "left.other": ["Other data, such as lists, rules or bookmarks", "Autres données : listes, règles, signets…", "بيانات أخرى، مثل القوائم والقواعد والإشارات"],
  "left.letters": ["Letters DataMuzzle can't make out, on page", "Lettres que DataMuzzle ne déchiffre pas, page", "حروف لا يفهمها DataMuzzle، في الصفحة"],
  "left.pages": ["Pages with no text that can be read", "Pages sans texte lisible", "صفحات بلا نصّ مقروء"],

  // categories
  "cat.name": ["Name", "Nom", "اسم"], "cat.phone": ["Phone", "Téléphone", "هاتف"], "cat.email": ["Email", "E-mail", "بريد إلكتروني"],
  "cat.id": ["ID number", "Pièce d'identité", "رقم هوية"], "cat.bank": ["Bank or card", "Banque ou carte", "بنك أو بطاقة"],
  "cat.secret": ["Password or key", "Mot de passe ou clé", "كلمة سرّ أو مفتاح"], "cat.birth": ["Date of birth", "Date de naissance", "تاريخ ميلاد"],
  "cat.address": ["Address", "Adresse", "عنوان"], "cat.place": ["City or country", "Ville ou pays", "مدينة أو بلد"],
  "cat.salary": ["Salary amount", "Montant de paie", "مبلغ الراتب"],
  "cat.number": ["Long number", "Long numéro", "رقم طويل"], "cat.word": ["Your word", "Votre mot", "كلمتك الخاصّة"],

  // settings
  "opt.title": ["DataMuzzle settings", "Réglages de DataMuzzle", "إعدادات DataMuzzle"],
  "opt.what": ["What to hide", "Ce qu'il faut masquer", "ما الذي يُخفى"],
  "opt.place": ["Off by default: \"restaurants in Tunis\" stays a useful question.", "Désactivé par défaut : « restaurants à Tunis » reste une question utile.", "متوقّف افتراضيًا كي يبقى سؤال مثل «مطاعم في تونس» مفيدًا."],
  "opt.salary": ["Off by default: the AI can't check or add up amounts it doesn't see.", "Désactivé par défaut : l'IA ne peut ni vérifier ni additionner des montants qu'elle ne voit pas.", "متوقّف افتراضيًا: لا يستطيع الذكاء الاصطناعي أن يراجع أو يجمع مبالغ لا يراها."],
  "opt.words": ["Always hide these words", "Toujours masquer ces mots", "إخفاء هذه الكلمات دائمًا"],
  "opt.wordsHelp": ["One per line: a client, a project, a street. Saved in this browser only, on this device, not encrypted.", "Un par ligne : un client, un projet, une rue. Enregistrés dans ce navigateur, sur cet appareil, sans chiffrement.", "كلمة في كلّ سطر: عميل أو مشروع أو شارع. تُحفظ في هذا المتصفّح على هذا الجهاز فقط، من دون تشفير."],
  "opt.send": ["When you press Send", "Quand vous envoyez", "عندما تضغط إرسال"],
  "opt.auto": ["Hide and send in one step", "Masquer et envoyer en une fois", "إخفاء وإرسال في خطوة واحدة"],
  "opt.review": ["Hide, then wait for me to check", "Masquer, puis attendre ma vérification", "إخفاء ثم انتظار مراجعتي"],
  "opt.language": ["Language", "Langue", "اللغة"],
  "opt.auto.lang": ["Same as the browser", "Celle du navigateur", "لغة المتصفّح"],
  "opt.forget": ["Forget all real values now", "Oublier toutes les vraies valeurs", "نسيان كلّ القيم الحقيقية الآن"],
  "opt.forgetHelp": ["They are kept in memory only and vanish when you close the browser. After this, old answers keep their tags.", "Elles restent en mémoire et disparaissent à la fermeture du navigateur. Ensuite, les anciennes réponses gardent leurs étiquettes.", "تبقى في الذاكرة فقط وتختفي عند إغلاق المتصفّح. بعد ذلك تحتفظ الإجابات القديمة برموزها."],
  "opt.forgotten": ["Forgotten", "Oublié", "نُسيت"],
  "opt.saved": ["Saved", "Enregistré", "حُفظ"],
  "opt.sites": ["Where it works", "Où il fonctionne", "أين يعمل"],

  // first page after installing
  "hi.title": ["Your data stays with you", "Vos données restent chez vous", "بياناتك تبقى عندك"],
  "hi.lead": ["Write as usual. When you send, the fox swaps private details for tags. The AI answers with the tags, and you read the real values.", "Écrivez comme d'habitude. À l'envoi, le renard remplace les détails privés par des étiquettes. L'IA répond avec les étiquettes, et vous lisez les vraies valeurs.", "اكتب كالمعتاد. عند الإرسال يستبدل الثعلب التفاصيل الخاصّة برموز. يجيب الذكاء الاصطناعي بالرموز، وأنت تقرأ القيم الحقيقية."],
  "hi.you": ["You write", "Vous écrivez", "أنت تكتب"],
  "hi.ai": ["The AI gets", "L'IA reçoit", "الذكاء الاصطناعي يستلم"],
  "hi.try": ["Try it here. This box works without internet.", "Essayez ici. Cette zone fonctionne sans internet.", "جرّب هنا. يعمل هذا المربّع بلا إنترنت."],
  "hi.limits": ["Know its limits", "Connaître ses limites", "اعرف حدوده"],
  "hi.limit1": ["It misses some names, mostly rare ones. Numbers, emails, bank details and keys are caught far more reliably.", "Il manque certains noms, surtout les plus rares. Les numéros, e-mails, comptes et clés sont bien mieux détectés.", "تفوته بعض الأسماء، خصوصًا النادرة. أمّا الأرقام والبريد والحسابات والمفاتيح فيلتقطها بدقّة أعلى بكثير."],
  "hi.limit2": ["While you type, the site can already see its own box. Hiding happens when you paste or send.", "Pendant que vous tapez, le site voit déjà sa propre zone. Le masquage a lieu au collage et à l'envoi.", "أثناء الكتابة يستطيع الموقع رؤية مربّعه. يحدث الإخفاء عند اللصق أو الإرسال."],
  "hi.limit3": ["Excel, Word and PDF files are checked. Pictures, scans and voice are not.", "Les fichiers Excel, Word et PDF sont vérifiés. Les images, les scans et la voix ne le sont pas.", "تُفحص ملفّات Excel وWord وPDF. أمّا الصور والمسح الضوئي والصوت فلا تُفحص."],
  "hi.local": ["No account, no server, no tracking. It never connects to the internet.", "Ni compte, ni serveur, ni suivi. Il ne se connecte jamais à internet.", "بلا حساب ولا خادم ولا تتبّع. لا يتّصل بالإنترنت أبدًا."],
};

const LANGS = ["en", "fr", "ar"];
let lang = "en";
function setLanguage(choice) {
  const ui = choice && choice !== "auto" ? choice : (globalThis.chrome?.i18n?.getUILanguage?.() ?? navigator.language ?? "en");
  lang = LANGS.includes(ui.slice(0, 2)) ? ui.slice(0, 2) : "en";
  return lang;
}
function t(key, vars = {}) {
  const s = STRINGS[key]?.[LANGS.indexOf(lang)] ?? STRINGS[key]?.[0] ?? key;
  return s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m));
}

DM.strings = { STRINGS, LANGS, setLanguage, t, get lang() { return lang; }, get dir() { return lang === "ar" ? "rtl" : "ltr"; } };
})();
