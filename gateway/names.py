"""Rule-based detection of person names (PER) and places/addresses (LOC) — Arabic script,
Arabizi/Franco and Latin script. Generic regional lexicons + context cues; no ML.
"""
import re

# ---- lexicons (generic, region-wide; not exhaustive) --------------------------------------
FIRST_AR = set("""
محمد أحمد محمود مصطفى علي عمر عثمان خالد خليل إبراهيم ابراهيم إسماعيل يوسف يونس عبدالله عبدالرحمن عبدالعزيز
عبدالكريم عبدالرحيم عبدالمجيد عبدالحميد عبدالقادر حسن حسين حسام حمزة حامد حمد حمدي سعد سعيد سعود سلطان سلمان
سليمان سامي سمير شريف طارق طلال ماجد مازن مراد منصور منير مهدي ناصر نبيل نزار هشام هاني وليد وائل ياسر ياسين
يزن زياد زيد رامي رائد رشيد رياض فيصل فهد فارس فراس فتحي فؤاد قاسم كريم كمال لؤي مالك معاذ مروان مشعل نايف
نواف بدر بندر تركي تامر ثامر جمال جابر جاسم راشد صالح صلاح ضياء عادل عماد عصام عمار عزيز غسان أنس انس أيمن
ايمن بلال إياد اياد أسامة اسامة أنور جورج إلياس الياس شادي سيد عمرو كيرلس مينا بيشوي
فاطمة عائشة مريم خديجة زينب نورة نوره نور سارة ساره هند هدى منى ريم رنا رانيا لينا لمى ليلى ليلي سلمى سعاد
سهام سناء سنية سمية أسماء اسماء آمنة امنة أمل امل إيمان ايمان ياسمين ياسمينة دعاء رحمة رقية شيماء شيماء غادة
مها ميساء نادية نجلاء هبة هالة حصة حنان وفاء ولاء بسمة بشرى جميلة جنى دانة روان سوسن عبير علياء فرح لبنى
""".split())

FIRST_LAT = set("""
mohamed mohammed muhammad mohammad ahmed ahmad mahmoud mostafa mustafa ali omar othman khaled khalid khalil
ibrahim ismail youssef yousef yusuf younes abdallah abdullah abdelaziz abdulaziz abdelkarim hassan hasan
hussein hossam hamza hamed hamad samir sami sherif cherif tarek tariq talal majed mazen mourad mansour mounir
mehdi nasser nabil nizar hicham hisham hani walid wael yasser yassine yassin zied ziad zaid rami raed rashid
rachid riad faisal fahad fares firas fethi fouad karim kamal malek marwan bader turki tamer jamal saleh salah
adel imed issam ammar aziz ghassan anas aymen ayman bilel bilal iyed anis anouar georges elias chadi sayed
amr amine amin hakim mehrez skander wassim
fatma fatima aisha aicha mariem maryam meriem khadija zeineb zainab noura nour sara sarah hind houda mona
rim reem rana rania lina lama leila layla salma souad siham sana sonia somaya asma amina amel iman imen
yasmine yasmina doaa rahma chaima shaima ghada maha nadia hiba hala hessa hanane wafa bassma bochra jamila
dana rawan sawsan abir farah lobna ines olfa ons salwa
""".split())


# ---- Tunisia-first additions (v0.6). Generic first names / family names / places from general knowledge. ----
TN_FIRST_AR = set("""
وسيم هاجر بشير مروان منجي لطفي معز رامي ماهر وحيد سفيان حاتم شكري ثريا سيرين صابرين فارس لسعد الهادي هادي حبيب
الحبيب منصف المنصف منذر المنذر نادر ناجي نجيب نوفل رضا رضوان رمزي رفيق رشدي صابر صادق صبحي طاهر الطاهر الطيب
عبدالحميد عبدالسلام عبدالباسط عبدالوهاب عبدالستار عبدالجليل عادل أنيس انيس أيمن أسامة أسامه حمدي حسام جلال جليل
جوهر خير الدين زهير سامية سهام سمية سلوى سناء حسناء نهى نهال نسرين نجاة نجوى نوال نورهان نوهة ألفة الفة أنس
مريم مبروكة منية مونية منال مها جيهان جهان إيمان ايمان إكرام اكرام حنان هناء هيفاء هالة هدية دلال دليلة ضحى
شيرين شهرزاد بشرى بسمة عواطف أميرة اميرة أماني اماني آمال امال عفاف عبير وداد وصال وفاء ريم رجاء رحاب ربى رباب
لمياء لطيفة ليلى لبنى كوثر خديجة غفران غادة آمنة إلهام الهام فتحية فاطمة فاتن فائزة زهرة سعيدة صبرة
وسام رياض الرياض سامر سمير شاكر شمس الدين صلاح الدين سيف الدين عز الدين نبيل نزار هشام هيثم وجدي ياسين
""".split())
TN_FIRST_LAT = set("""
wissem wissam hajer bechir bachir brahim mongi monji lotfi lotfy moez maher wahid sofiene sofien sofian slim
hedi habib mounir moncef mondher nader naceur najib naoufel nawfel ramzi rafik ridha redha riadh rochdi sabri sadok sahbi
seifeddine slah tahar taieb taoufik wajdi zouhair adnen anouar chedly dhia jawher jalel jelel khaireddine mejdi majdi
marouen marouane oussama oussema ramy sirine syrine sabrine sabrina sarra samia sihem souhir saida sabra rihab rabeb
raja rahma nesrine najet najoua nawel neila nourhene nouha mabrouka monia mouna jihene jihen ikram hajer hanen hanene
hela hedia faten faiza dorra dalila dhouha cyrine chahrazed besma basma awatef amira amani alia afef wided wissal
yosra zohra lamia latifa kaouther kawther ghofrane emna ehsen houssem hassen hatem haythem kais kaies kamel lassaad
lazhar chokri choukri souheil soufiene hamdi hamdy fedi walid zakaria lilia lobna marwa mayssa maissa mehrez mohsen
nabila noura nedra nejiba rabaa rim rym sondes sondos takoua thouraya yasmina yosr imed iheb ismail kheireddine
wafa sirine hichem hichem sadok moslem
""".split())
# nouns that are also first names: standalone they are NOT flagged (too many harmless uses); with a title / cue /
# family name next to them they are.
AMBIG_AR = {"سعيد", "كريم", "نور", "نوره", "أمل", "امل", "فرح", "جميلة", "رحمة", "بشرى", "هدى", "وفاء", "جنى", "حسن",
            "ربى", "منى", "سعد", "سعاد", "صالح", "رشيد", "عادل", "كمال", "جمال", "نبيل", "هادي", "الهادي", "طاهر", "الطاهر",
            "الطيب", "صادق", "ناجي", "نجيب", "حبيب", "الحبيب", "ربيع", "سمير", "شاكر", "صابر", "رضا"}
SURNAMES_LAT = set("""
trabelsi jebali mejri gharbi bouazizi chaouch ferchichi haddad hammami khelifi mansouri sassi zouari belhadj bouslama
chebbi ayari karray dridi kallel jlassi ouertani ayadi jaziri gasmi mhiri slimani khemiri mabrouk saidi ferjani oueslati
mrabet nefzi bouzid bejaoui brahmi gharsallah kchaou ghannouchi bourguiba laabidi ghozzi mekki cherni hamrouni
""".split())
SURNAMES_AR = set("""
الطرابلسي الجبالي الغنوشي بورقيبة المرزوقي الشابي العياري الزواري الغربي الحداد الهمامي الخليفي المنصوري الساسي بلحاج
بوسلامة الشرفي الفرشيشي الزيتوني المهيري التليلي الماجري الجلاصي الورتاني الدريدي الكعبي الورغي النفزي القروي
الهادفي الرياحي العبيدي المسعودي المرابط بوعزيزي العكرمي الغضبان الغزواني الحجلاوي السالمي الجبالي
""".split())
TN_PLACES_AR = [
    "تونس العاصمة", "ولاية تونس", "بن عروس", "حمام الأنف", "حمام الانف", "حمام سوسة", "حمام الشط", "حمام الغزاز", "باب سعدون", "باب بحر", "باب سويقة",
    "سيدي بوسعيد", "سيدي بوزيد", "سيدي بوعلي", "حلق الوادي", "المرسى", "قرطاج", "باردو", "رادس", "أريانة", "اريانة", "منوبة", "المنزه",
    "المنار", "النصر", "المروج", "التضامن", "الخضراء", "الكرم", "العوينة", "الوردية", "الزهور", "الشرقية", "الحمامات", "نابل", "قليبية",
    "سوسة", "المنستير", "المهدية", "مساكن", "قصر هلال", "المكنين", "صفاقس", "قابس", "قفصة", "توزر", "قبلي", "مدنين", "تطاوين",
    "جرجيس", "جربة", "حومة السوق", "القيروان", "القصرين", "سليانة", "الكاف", "جندوبة", "باجة", "بنزرت", "زغوان", "طبرقة",
    "عين دراهم", "منزل بورقيبة", "منزل تميم", "الهوارية", "قرمبالية", "بوسالم", "ماطر", "الفحص", "تستور", "دقة", "سبيطلة", "فريانة",
]
TN_PLACES_LAT = [
    "tunis", "ariana", "ben arous", "manouba", "la marsa", "marsa", "carthage", "sidi bou said", "sidi bou saïd", "le bardo", "bardo",
    "la goulette", "goulette", "mégrine", "megrine", "radès", "rades", "hammam lif", "hammam sousse", "hammam chott", "el menzah",
    "menzah", "el manar", "manar", "ennasr", "el mourouj", "mourouj", "ettadhamen", "ettahrir", "lafayette", "mutuelleville",
    "montplaisir", "berges du lac", "les berges du lac", "lac 1", "lac 2", "la soukra", "soukra", "raoued", "le kram", "kram",
    "gammarth", "el aouina", "aouina", "bab saadoun", "bab bhar", "bab souika", "sousse", "monastir", "mahdia", "msaken",
    "ksar hellal", "moknine", "sfax", "gabes", "gabès", "gafsa", "tozeur", "kebili", "kébili", "medenine", "médenine", "tataouine",
    "zarzis", "djerba", "houmt souk", "kairouan", "kasserine", "sidi bouzid", "siliana", "le kef", "jendouba", "beja", "béja",
    "bizerte", "nabeul", "hammamet", "kelibia", "korba", "zaghouan", "tabarka", "ain draham", "mateur", "menzel bourguiba",
    "menzel temime", "akouda", "port el kantaoui", "kantaoui", "la manouba", "el ouardia", "ezzahra", "borj cedria", "mornag",
]

AR_TITLES = r"(?:أم|ام|أبو|ابو|أبي|الدكتور|دكتور|د\.|الأستاذ|الاستاذ|أستاذ|استاذ|أستاذة|استاذة|المهندس|مهندس|م\.|" \
            r"السيد|السيدة|المدام|مدام|الشيخ|شيخ|الحاج|حاج|عم|عمي|خالتي|خالي|سي|خيّا|خيا|الكليان|الحريف|العميل|العميلة|المريض|المريضة)"
LAT_TITLES = r"(?:Mr|Mrs|Ms|Mme|Mlle|M|Dr|Eng|Maître|Maitre|Me|Sheikh|Sh|Prof|Madame|Monsieur)\.?"
LAT_PARTICLES = r"(?:Al|El|Ben|Bin|Ibn|Abu|Abou|Bou|Ould|Ait)"

CITIES_AR = set("""
الرياض جدة مكة المدينة الدمام الخبر الظهران الطائف تبوك أبها دبي أبوظبي الشارقة عجمان العين الدوحة الكويت المنامة
مسقط القاهرة الجيزة الإسكندرية الاسكندرية المنصورة طنطا أسيوط الأقصر بيروت طرابلس صيدا عمّان عمان الزرقاء إربد دمشق
حلب بغداد البصرة تونس صفاقس سوسة نابل القيروان بنزرت قابس المنستير المهدية جربة الدار البيضاء الرباط فاس مراكش طنجة
أكادير الجزائر وهران قسنطينة
""".split())
CITIES_LAT = set("""
riyadh jeddah mecca makkah medina dammam khobar dhahran dubai sharjah ajman doha kuwait manama muscat cairo giza
alexandria mansoura beirut amman damascus aleppo baghdad tunis sfax sousse nabeul kairouan bizerte monastir mahdia
djerba hammamet casablanca rabat fes fez marrakech tangier agadir algiers oran
""".split())

FIRST_AR |= TN_FIRST_AR
FIRST_LAT |= TN_FIRST_LAT
CITIES_AR |= {w for w in TN_PLACES_AR if " " not in w}

AR_LOC_CUES = r"(?:حي|شارع|نهج|مدينة|مستشفى|مصحة|عيادة|عمارة|برج|طريق|ساحة|منطقة|مجمع|فيلا|ڤيلا|ولاية|معتمدية|ضاحية|مدرسة|جامعة|معهد|كلية|وكالة|فرع)"
LAT_LOC_CUES = r"(?:rue|avenue|av\.|boulevard|bd|street|st\.|road|villa|apt\.?|apartment|building|tower|" \
               r"résidence|residence|cité|cite|bloc|zone|quartier|corniche|lotissement|immeuble|hôpital|hopital|clinique|route|gouvernorat|délégation|impasse|nahj)"

AR_WORD = "[\u0621-\u065F\u0670-\u06D3\u0640]+"  # letters + diacritics (shadda, harakat) + tatweel
LAT_CAP = r"[A-Z][a-zà-ÿ'\-]+"
_STOP_AR = set("في على من إلى الى عن مع و او أو اللي الي باش بش يبي يبغى عايز بدي بغا قال قالت يقول ساكن ساكنة "
               "رقم رقمه رقمي ورقمي بخصوص لو سمحت الجديد القديم".split())

_AR_PREFIX = re.compile(r"^(?:و|ل|لـ|ب|بـ|ف)(?=" + AR_WORD + ")")


def _ar_tokens(text):
    for m in re.finditer(AR_WORD, text):
        yield m.start(), m.end(), m.group()


def _strip_prefix(w):
    if w in FIRST_AR or w in CITIES_AR:
        return w, 0
    for p in ("ال", ):
        pass
    for p in ("و", "ل", "ب", "ف"):
        if w.startswith(p) and w[len(p):] in FIRST_AR | CITIES_AR:
            return w[len(p):], len(p)
    return w, 0


def find_names_locations(text: str):
    """Return list of (type, start, end, strong). strong=False means lexicon-only evidence (no title / cue word)."""
    spans = []
    toks = list(_ar_tokens(text))

    # --- Arabic person names: title + 1-2 words, or lexicon first name + family words
    for i, (s, e, w) in enumerate(toks):
        base, off = _strip_prefix(w)
        is_title = re.fullmatch(AR_TITLES, w) is not None
        if is_title or base in FIRST_AR:
            start = s + off if not is_title else s
            end, j, extra = e, i + 1, 0
            limit = 2 if is_title else 2
            while j < len(toks) and extra < limit:
                ns, ne, nw = toks[j]
                gap = text[end:ns]
                if not re.fullmatch(r"\s+", gap) or nw in _STOP_AR or nw in CITIES_AR:
                    break
                if is_title or nw.startswith("ال") or nw in FIRST_AR or nw in ("بن", "بنت", "ابن", "بنعلي"):
                    end, j, extra = ne, j + 1, extra + 1
                    if nw in ("بن", "بنت", "ابن"):
                        extra -= 1
                    continue
                break
            if is_title and end == e:
                continue  # a title alone is not a name
            spans.append(("PER", start, end, is_title or end > e))

    # --- Latin person names
    for m in re.finditer(r"\b" + LAT_TITLES + r"\s+(" + LAT_CAP + r"(?:\s+(?:" + LAT_PARTICLES + r"\s+)?" + LAT_CAP + r"){0,2})", text):
        spans.append(("PER", m.start(), m.end(), True))
    for m in re.finditer(r"\b([A-Za-z][a-zà-ÿ]+)\b", text):
        if m.group(1).lower() in FIRST_LAT:
            end = m.end()
            tail = re.match(r"(?:\s+(?:" + LAT_PARTICLES + r"\s+)?" + LAT_CAP + r"){0,2}", text[end:])
            end += tail.end() if tail else 0
            spans.append(("PER", m.start(), end, end > m.end()))

    # --- Arabic locations: cue word + up to 3 words (+ optional ", city")
    for m in re.finditer(AR_LOC_CUES + r"(?:\s+(?:" + AR_WORD + r"|\d+)){1,3}(?:\s*،\s*" + AR_WORD + r")?", text):
        spans.append(("LOC", m.start(), m.end(), True))
    for s, e, w in toks:
        base, off = _strip_prefix(w)
        if base in CITIES_AR:
            spans.append(("LOC", s + off, e, False))

    # --- Latin locations: number? + cue + words, and city names
    for m in re.finditer(r"(?:\b\d+\s*,?\s*)?\b" + LAT_LOC_CUES + r"\b[\w\s'\-]{0,40}?(?=[,.;]|\s+(?:before|pour|pls|for|w|et|and|tomorrow|demain)\b|$)", text, re.I):
        spans.append(("LOC", m.start(), m.end(), True))
    for m in re.finditer(r"\b([A-Za-z]+)\b", text):
        if m.group(1).lower() in CITIES_LAT:
            spans.append(("LOC", m.start(), m.end(), False))

    # --- v0.6 (Tunisia-first): explicit name cues, kinship cues, surnames, place lexicons ---------------------
    _extra_rules(text, toks, spans)
    # standalone ambiguous first names (common words too) are not evidence on their own
    spans = [x for x in spans if not (x[0] == "PER" and _ambiguous_only(text[x[1]:x[2]]))]
    return spans


# ---------------------------------------------------------------------------------------------------------
_EXPL_AR = r"(?:اسمي|إسمي|اسمه|اسمها|الاسم|باسم)"
_KIN_AR = (r"(?:الأخ|الاخ|الأخت|الاخت|أخي|اخي|أختي|اختي|بنتي|ولدي|زوجي|زوجتي|خويا|صاحبي|صديقي|جاري|زميلي|زميلتي|"
           r"كلم|كلّم|كلمو|اتصل ب|اتصلي ب|عيطلي ع|عيط ل|عيطلي)")
_CUE_LAT_I = (r"(?i:je m'appelle|je suis|mon nom est|my name is|i am|c'est|appel(?:le|ez|er)|contact(?:ez|e|er)?|joindre|"
              r"pr[ée]venir|dites à|envoy(?:ez|er) à|livrer à|ya|khouya|khoya|khouy|3am|3ayet(?:li)?(?: l)?|kallem|kellem|"
              r"9olli|9ollou|ba3ath(?:li)?|nkallem|nkellem|nheb nkallem|merci d'appeler|prière de contacter)")
_CUE_LAT_S = r"(?:Si|Sidi|Hajj|Hajja|Moulay|Bent|Bint|Bin|M\.|Mme|Mlle|Dr|Me)"
_NOT_NAME_LAT = {"Tunisie", "Tunisien", "Tunisienne", "Tunis", "Monsieur", "Madame", "Merci", "Bonjour", "Salut", "Lundi",
                 "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche", "Janvier", "Février", "Mars", "Avril", "Mai",
                 "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre", "Noël", "Python", "Java", "Excel",
                 "Word", "Google", "Windows", "Linux", "Docker", "Paris", "France", "Allemagne", "Ramadan", "Aïd", "Ok", "Oui",
                 "Non", "Je", "Il", "Elle", "Nous", "Vous", "Le", "La", "Les", "Un", "Une", "Mon", "Ma", "Mes", "Quel", "Quelle"}
_PLACE_RX = None


def _place_rx():
    global _PLACE_RX
    if _PLACE_RX is None:
        lat = sorted(TN_PLACES_LAT, key=len, reverse=True)
        ar = sorted([w for w in TN_PLACES_AR if " " in w], key=len, reverse=True)
        never = re.compile(r"(?!)")   # empty lexicon (e.g. in ablation tests) must not produce an empty-alternation match
        _PLACE_RX = (
            re.compile(r"(?<![\w'])(?:" + "|".join(re.escape(x) for x in lat) + r")(?:\s+\d{1,2})?(?![\w])", re.I) if lat else never,
            re.compile(r"(?<![ء-ي])[وبلف]?(?:" + "|".join(re.escape(x) for x in ar) + r")(?![ء-ي])") if ar else never,
        )
    return _PLACE_RX


def _extra_rules(text, toks, spans):
    # 1. Arabic explicit name cue: "اسمي X Y"
    for m in re.finditer(r"(?<![ء-ي])" + _EXPL_AR + r"\s+(" + AR_WORD + r"(?:\s+" + AR_WORD + r"){0,2})", text):
        name, start = m.group(1), m.start(1)
        words = name.split()
        keep = []
        for w in words:
            if w in _STOP_AR or w in CITIES_AR:
                break
            keep.append(w)
        if keep:
            spans.append(("PER", start, start + len(" ".join(keep)), True))
    # 2. kinship / "call X" cue followed by a name-shaped pair: word + (ال-word | بن word)
    for m in re.finditer(r"(?<![ء-ي])" + _KIN_AR + r"\s+(" + AR_WORD + r"\s+(?:ال" + AR_WORD[1:-1] +
                         r"+|بن\s+" + AR_WORD + r"|بنت\s+" + AR_WORD + r"))", text):
        first = m.group(1).split()[0]
        if first in _STOP_AR or first in CITIES_AR:
            continue
        spans.append(("PER", m.start(1), m.end(1), True))
    # 3. Latin explicit cue + capitalised name (1-3 words)
    name = LAT_CAP + r"(?:\s+(?:" + LAT_PARTICLES + r"\s+)?" + LAT_CAP + r"){0,2}"
    for rx in (re.compile(r"\b" + _CUE_LAT_I + r"\s+(" + name + r")"), re.compile(r"\b" + _CUE_LAT_S + r"\s+(" + name + r")")):
        for m in rx.finditer(text):
            words = m.group(1).split()
            if words[0] in _NOT_NAME_LAT or words[0].lower() in CITIES_LAT:
                continue
            keep = []
            for w in words:
                if w in _NOT_NAME_LAT:
                    break
                keep.append(w)
            if keep:
                spans.append(("PER", m.start(1), m.start(1) + len(" ".join(keep)), True))
    # 4. Ben / Bent / Bou / Ould + Capitalised (family-name pattern), unless it is a place such as "Ben Arous"
    for m in re.finditer(r"\b(?:Ben|Bent|Ould|Ait)\s+" + LAT_CAP, text):
        if m.group(0).lower() in TN_PLACES_LAT:
            continue
        spans.append(("PER", m.start(), m.end(), True))
    # 5. surname lexicons (weak: a surname alone is not enough on its own to be sure, but it is sensitive)
    for m in re.finditer(r"\b([A-Za-z][a-zà-ÿ]+)\b", text):
        if m.group(1).lower() in SURNAMES_LAT:
            spans.append(("PER", m.start(), m.end(), False))
    for s_, e_, w in toks:
        base, off = _strip_prefix(w)
        if base in SURNAMES_AR:
            spans.append(("PER", s_ + off, e_, False))
    # 6. multi-word / numbered place names (Latin and Arabic)
    rx_lat, rx_ar = _place_rx()
    for m in rx_lat.finditer(text):
        spans.append(("LOC", m.start(), m.end(), False))
    for m in rx_ar.finditer(text):
        a = m.start() + (1 if text[m.start()] in "وبلف" and text[m.start():m.end()] not in TN_PLACES_AR and
                         text[m.start() + 1:m.end()] in TN_PLACES_AR else 0)
        spans.append(("LOC", a, m.end(), False))


def _ambiguous_only(span: str) -> bool:
    """True for a PER span that starts with a common-word first name ('سعيد', 'نور') and is not backed by a title/cue
    (those spans start with the title word) nor by a known family name right after it ('نور القمر' = moonlight)."""
    toks = span.split()
    base, _ = _strip_prefix(toks[0]) if toks else ("", 0)
    if base not in AMBIG_AR:
        return False
    if len(toks) > 1 and (toks[1] in SURNAMES_AR or toks[1] in ("بن", "بنت", "ابن")):
        return False
    return True
