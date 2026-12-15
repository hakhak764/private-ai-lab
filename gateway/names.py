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
    _shape_rules(text, toks, spans)   # v0.7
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


# ---------------------------------------------------------------------------------------------------------------
# v0.7: name/place *shape* rules for names that are NOT in any list. No lexicon, no model: a few cue words plus
# the typographic shape of a name (capital letters, "word + ال-surname", place prefixes). Cheap (regex only).
# cue-backed spans are strong; pure-shape spans are weak (a local LLM must confirm them when that layer is on).
# ---------------------------------------------------------------------------------------------------------------
_BRANDS_LAT = {w.lower() for w in """Microsoft Word Excel Powerpoint Google Windows Linux Mac Macos Docker Kubernetes Python Java Javascript
Facebook Instagram Whatsapp Youtube Tiktok Linkedin Amazon Apple Android Iphone Telecom Ooredoo Orange Topnet Poste Carthage Sahara
Tunisie Tunisien Tunisienne France Paris Europe Afrique Algérie Maroc Libye Allemagne Italie Espagne Canada Internet Wifi Index
B-tree Hash Sql Linux Github Gitlab Excel Teams Zoom Outlook Gmail Paypal Visa Mastercard Ramadan Aïd Noël Covid Etat État
Banque Centrale Mondiale Nationale Républicain Républic Union Ministère Président République""".split()}
_PLACE_PFX_LAT = (r"(?:Menzel|Manzel|Ksour|Ksar|Kasr|Oued|Wed|Bir|Ain|Ras|Jebel|Djebel|Hammam|Hammem|Cité|Cite|Hay|Beni|Sidi|Bou|"
                  r"Dar|Douar|Sakiet|Kalaa|Kelaa|Souk|Zaouia|Haouch|Chott|Gammarth)")
_RESID_LAT = (r"(?i:sakn[ae]? fi|sak[ie]n fi|saken fi|nesken fi|nous habitons à|j'habite à|habite à|habite au|habite en|"
              r"r[ée]side à|domicili[ée]e? à|originaire de|natif de|native de|ville de|village de|délégation de|gouvernorat de|"
              r"[àa] c[ôo]t[ée] de|près de|pres de|vers)")
_REL_LAT_STRONG = (r"(?i:client|cliente|patient|patiente|coll[eè]gue|voisin|voisine|ami|amie|fr[eè]re|s[oœ]ur|[ée]poux|[ée]pouse|"
                   r"m[eè]re|p[eè]re|fils|fille|oncle|tante|cousin|cousine|employ[ée]e?|b[ée]n[ée]ficiaire|titulaire|"
                   r"el client|el clienta|el mouwadhaf|el mouw[a]dhaf|el 3ayel|3ammi|khalti|3amti|khali|jarti|jari|sahbi|sa7bi|"
                   r"m3a|ma3a|3la|3and|3end|mta3|mt3|m[ae]t[ae]3|ma[aâ]|de la part de|à l'attention de|a l'attention de|"
                   r"cher|ch[eè]re|dear)")
_REL_LAT_WEAK = r"(?i:bonjour|bonsoir|salut|avec|chez|merci|pour|salam|ahla|marhba)"
_RESID_AR = (r"(?:ساكن|ساكنة|ساكنين|نسكن|تسكن|يسكن|تسكن|عايش|عايشة|نعيش|مقيم|مقيمة|قاطن|قاطنة|نخدم|يخدم|تخدم|يعمل|تعمل|"
             r"نخدمو|مولود|مولودة|متاع|مقرها|مقره)\s+(?:في|ب|بـ|فـ|ف|من|مع)")
_PLACE_PFX_AR = r"(?:سيدي|بئر|بير|عين|راس|رأس|جبل|حمام|منزل|قصر|قصور|وادي|بني|أولاد|اولاد|دوار|سوق|زاوية|قلعة|الكاف|حي|نهج|شارع)"
_NOT_PLACE_AR = set("""الدار البيت المدينة القرية الخارج الجنوب الشمال الساحل الغرب الشرق الشركة الإدارة الادارة المكتب الوزارة البنك
البلاد البلاد تونس فرنسا ألمانيا أوروبا العمل الخدمة الجامعة المدرسة الكلية المعهد المستشفى هنا هناك غادي مكان""".split())
_REL_AR_EXTRA = (r"(?:خالتي|خالي|عمي|عمتي|عمّي|جدي|جدتي|ابني|ابنتي|مرتي|راجلي|زوجتي|الكليان|الكليانة|الزبون|الزبونة|الحريف|"
                 r"الحريفة|المريض|المريضة|الموظف|الموظفة|المستفيد|المستفيدة|الجار|الجارة|الصديق|الصديقة|الزميل|الزميلة)")
_CALL_AR = r"(?:كلم|كلّم|كلمو|كلمي|عيطلي ع|عيط ل|عيط لـ|اتصل ب|اتصلي ب|اسأل|سلّم|سلم|سلملي|بلغ|بلّغ|ابعث ل|ابعثلي)"


def _shape_rules(text, toks, spans):
    low = text.lower()
    cap_seq = LAT_CAP + r"(?:\s+(?:" + LAT_PARTICLES + r"\s+)?" + LAT_CAP + r"){0,2}"

    def trim(words):
        keep = []
        for w in words:
            if w in _NOT_NAME_LAT or w.lower() in _BRANDS_LAT or w.lower() in CITIES_LAT and not keep and False:
                break
            keep.append(w)
        return keep

    # L1. Latin place prefixes: Menzel Jemil, Oued Ellil, Ksour Essaf, Cité Mahrajène ...
    for m in re.finditer(r"\b" + _PLACE_PFX_LAT + r"\s+(?:El\s+|Es\s+|Ez\s+|Ed\s+|En\s+)?" + LAT_CAP + r"(?:\s+" + LAT_CAP + r")?", text):
        words = m.group(0).split()
        if words[-1].lower() in _BRANDS_LAT or words[-1] in _NOT_NAME_LAT:
            words = words[:-1]
        if len(words) >= 2 and not (words[0] in ("Sidi", "Bou", "Dar") and False):
            spans.append(("LOC", m.start(), m.start() + len(" ".join(words)), True))
    # L2. residence cue + capitalised place (strong); a single capitalised word that is not a brand/month/country
    for m in re.finditer(r"\b" + _RESID_LAT + r"\s+(?:(?:la|le|l'|el|les|à|au)\s+)?(" + LAT_CAP + r"(?:\s+" + LAT_CAP + r")?)", text):
        words = trim(m.group(1).split())
        if words:
            a = m.start(1)
            spans.append(("LOC", a, a + len(" ".join(words)), True))
    # L3. relation / client cue + capitalised name: "client Fakhri Mnasri", "m3a Fakhri", "3la Racem"
    for rx, strong in ((_REL_LAT_STRONG, True), (_REL_LAT_WEAK, False)):
        for m in re.finditer(r"\b" + rx + r"\s+(?:(?:Mr|M\.|Mme|Mlle|Monsieur|Madame|Si|Sidi)\s+)?(" + cap_seq + r")", text):
            words = trim(m.group(1).split())
            if words:
                a = m.start(1)
                spans.append(("PER", a, a + len(" ".join(words)), strong))
    # L3b. same strong cues + ALL-CAPS surname(s): "le client KARIM BENSALAH"
    for m in re.finditer(r"\b" + _REL_LAT_STRONG + r"\s+(?:(?:Mr|M\.|Mme|Mlle|Monsieur|Madame)\s+)?([A-ZÀ-Ý]{3,}(?:\s+[A-ZÀ-Ý]{3,}){0,2})\b", text):
        words = [w for w in m.group(1).split() if w.lower() not in _BRANDS_LAT and w not in _NOT_NAME_LAT and w.lower() not in TAGGER_IGNORE]
        if words:
            a = m.start(1)
            spans.append(("PER", a, a + len(m.group(1)), True))
    # L4. "ya Chiheb," / vocative: ya + Cap handled in _extra_rules; here greeting + Cap + comma
    # L5. two capitalised words in the middle of a sentence (not the first word, no brand): weak name evidence
    english = len(re.findall(r"\b(?:the|and|of|how|what|why|is|are|for|with|to|in|on|a|an|vs|between|about)\b", low)) >= 2
    for m in ([] if english else re.finditer(r"(?<=[a-zà-ÿ0-9,;:)\"'] )(" + LAT_CAP + r"\s+" + LAT_CAP + r")\b", text)):
        w = m.group(1).split()
        if any(x in _NOT_NAME_LAT or x.lower() in _BRANDS_LAT or x.lower() in CITIES_LAT for x in w):
            continue
        spans.append(("PER", m.start(1), m.end(1), False))
    # A1. Arabic place prefixes (+1 word, حي/نهج/شارع +up to 2)
    for m in re.finditer(r"(?<![ء-ي])" + _PLACE_PFX_AR + r"\s+(" + AR_WORD + r")(?:\s+(" + AR_WORD + r"))?", text):
        w1, w2 = m.group(1), m.group(2)
        if w1 in _STOP_AR or w1 in _NOT_PLACE_AR or re.fullmatch(r"\d+", w1):
            continue
        end = m.end(1)
        if w2 and m.group(0).split()[0] in ("حي", "نهج", "شارع", "منزل", "حمام", "قصر", "بئر", "عين", "وادي") \
                and w2 not in _STOP_AR and w2 not in _NOT_PLACE_AR and w2.startswith("ال") is False:
            pass  # one place word is enough; a second word is covered by AR_LOC_CUES for حي/نهج/شارع
        spans.append(("LOC", m.start(), end, True))
    # A2. residence cue + place word (strong): "ساكن في النفيضة", "نخدم في بوفيشة"
    for m in re.finditer(r"(?<![ء-ي])" + _RESID_AR + r"\s+(" + AR_WORD + r")", text):
        w = m.group(1)
        if w in _STOP_AR or w in _NOT_PLACE_AR or w in FIRST_AR:
            continue
        spans.append(("LOC", m.start(1), m.end(1), True))
    # A3. wider kin / client cues + name-shaped pair, and "call X" + a single bare name
    for m in re.finditer(r"(?<![ء-ي])" + _REL_AR_EXTRA + r"\s+(" + AR_WORD + r"\s+(?:ال" + AR_WORD[1:-1] + r"+|بن\s+" + AR_WORD + r"))", text):
        first = m.group(1).split()[0]
        if first in _STOP_AR or first in CITIES_AR or first.startswith("ال"):
            continue
        spans.append(("PER", m.start(1), m.end(1), True))
    for m in re.finditer(r"(?<![ء-ي])" + _CALL_AR + r"\s+(" + AR_WORD + r")(?:\s+(ال" + AR_WORD[1:-1] + r"+))?", text):
        w = m.group(1)
        if w in _STOP_AR or w in _NOT_PLACE_AR or w.startswith("ال") or w in CITIES_AR or len(w) < 3:
            continue
        end = m.end(2) if m.group(2) and m.group(2) not in _STOP_AR else m.end(1)
        spans.append(("PER", m.start(1), end, bool(m.group(2))))

    _v09_rules(text, spans)


# ---------------------------------------------------------------------------------------------------------------
# v0.9: the two gaps docs/16 left open, measured on the frozen bench/names_unlisted_v3.txt.
#  A4. Arabic "given name + ال…ي nisba surname" with no cue at all ("زكية الخضراوي اتصلت"): Tunisian family names are
#      very often nisba forms. Nisba ADJECTIVES (الطبي، الإلكتروني…) follow a definite noun ("الملف الطبي"), so the first
#      word must not carry ال, and a stoplist removes common adjectives and ي-final nouns (المحامي، القاضي).
#  L6. a bare capitalised Latin word with a grammatical role: after "de / à / avec / pourquoi / mta3…", or opening the
#      sentence right before a verb ("Kerboua a rappelé", "Mzoughi 7ab"). Brands, months, cities and common French
#      nouns are excluded. Both rules are WEAK (shape only): the local-model layer must confirm them when it is on.
# ---------------------------------------------------------------------------------------------------------------
_NISBA_ADJ_AR = set("""الطبي الرسمي الإلكتروني الالكتروني الشهري السنوي الأسبوعي الاسبوعي اليومي الوطني الجهوي المحلي الدولي
التونسي الفرنسي العربي الأجنبي الاجنبي الاجتماعي الصحي المالي الإداري الاداري القانوني الفني التقني الحالي الماضي الثاني الثالث
الأولي الاولي النهائي الشخصي الجامعي المدرسي البنكي الهاتفي الحكومي الإضافي الاضافي العادي الأساسي الاساسي الرئيسي الداخلي
الخارجي الجماعي الفردي الصيفي الشتوي الربيعي الخريفي الذكي الرقمي الآلي الالي الأمني الامني الطبيعي الصناعي التجاري الإقليمي
العسكري المدني الجنائي الحقوقي التربوي التعليمي الثقافي الرياضي السياحي الفلاحي الزراعي البحري الجوي البري المهني الوظيفي
المحامي القاضي الكرسي النادي الوادي الساعي الراعي الجاني المعني المبني المرئي الإجمالي الاجمالي الكلي الجزئي الفعلي الحقيقي
الافتراضي الصوتي الكتابي الشفوي المركزي الفرعي الأصلي الاصلي الإنجليزي الانجليزي الألماني الالماني الإيطالي الايطالي الليبي
الجزائري المغربي المصري الأوروبي الاوروبي الأمريكي الامريكي الصيني العالمي القومي الشعبي الحزبي الإسلامي الاسلامي الديني
التالي الآتي الاتي المقبل الموالي السابق اللاحق الأخضري الأمامي الخلفي العلوي السفلي الجنوبي الشمالي الشرقي الغربي الجبائي الضريبي الجمركي الدستوري الأساسي""".split())
_AR_NOT_FIRST = _STOP_AR | set("""قانون مجلس معهد مجلة نظام فصل قرار إجراء اجراء أمر امر منشور مرسوم يوم ملف طلب رقم عقد حساب موعد تقرير مكتب قسم مركز خدمة نظام برنامج اجتماع شهر عام سنة
نهار ليلة صباح مساء متاع متاعو متاعها بعد قبل كل بعض هذا هذه هذي هاذي ذلك تلك غير عند لدى حتى مازال ما لا لم لن قد كان كانت
""".split())
_FR_COMMON_CAP = {w.lower() for w in """Facture Commande Client Cliente Livraison Service Dossier Fichier Ticket Ligne Réunion Directeur Directrice
Responsable Agent Conseiller Équipe Equipe Rapport Note Contrat Devis Colis Compte Carte Paiement Remboursement Réclamation Appel Mail Email
Message Rendez-vous Planning Système Systeme Logiciel Application Site Serveur Base Sécurité Securite Données Donnees Ventes Achats Stock
Produit Prix Total Merci Peux-tu Pouvez-vous Rédige Redige Analyse Résume Resume Propose Traduis Envoie Vérifie Verifie Corrige Écris Ecris
Aujourd'hui Demain Hier Ce Cette Ces Notre Votre Nos Vos Leur Leurs Tout Tous Toute Toutes Chaque Aucun Aucune Si Quand Pourquoi Comment
Après Apres Avant Depuis Pendant Entre Selon Vers Sans Sous Sur Dans Avec Pour Par Mais Donc Car Or Ni Et Ou Où Est Sont Il Elle On""".split()}
_L6_AFTER = r"(?:de|d'|du|à|a|au|avec|pour|pourquoi|chez|par|contre|mta3|mt3|m3a|3la|3and|3ayet|3ayetli|kallem|kalem|w)"
_L6_VERB = (r"(?:a\s+(?:rappel[ée]|appel[ée]|re[çc]u|demand[ée]|dit|envoy[ée]|annul[ée]|refus[ée]|confirm[ée]|pay[ée]|[ée]t[ée]|pas|d[ée]j[àa]|besoin|oubli[ée]|perdu|signal[ée]|contest[ée]|[ée]crit|donn[ée]|r[ée]pondu|laiss[ée])|n'a|ne|n'est|est|était|etait|veut|voudrait|souhaite|demande|attend|refuse|conteste|appelle|rappelle|dit|"
            r"affirme|signale|réclame|reclame|exige|confirme|annule|propose|envoie|cherche|"
            r"7ab|7abb|yheb|yhebb|t7eb|9al|9alet|9olli|ja|jet|mazel|mazelt|ma|mch|mouch|ba3ath|ba3thet|y7eb|t7ebb|talab|tlab|"
            r"ycomplaini|yechki|techki|rja3|raja3|7atta)")
_LAT_WORD = r"[A-ZÀ-Ý][a-zà-ÿ'\-]{2,}"


def _v09_rules(text, spans):
    # A4. Arabic given name + nisba surname, no cue
    for m in re.finditer(r"(?<![\u0621-\u064A])(" + AR_WORD + r")\s+(ال" + AR_WORD + r")", text):
        w1, w2 = m.group(1), m.group(2)
        start = m.start(1)
        if w1.startswith("و") and len(w1) > 4:          # "ونادرة الشبيلي": conjunction glued to the name
            w1, start = w1[1:], start + 1
        stem = w2[2:]
        if (w1.startswith("ال") or w1 in _AR_NOT_FIRST or w1 in CITIES_AR or w1 in _NOT_PLACE_AR or len(w1) < 3
                or not w2.endswith("ي") or len(stem) < 4 or w2 in _NISBA_ADJ_AR or w2 in _STOP_AR):
            continue
        spans.append(("PER", start, m.end(2), False))
    # L6. bare capitalised Latin word with a grammatical role (skip English text, like L5)
    low = text.lower()
    if len(re.findall(r"\b(?:the|and|of|how|what|why|is|are|for|with|to|in|on|an|vs|between|about)\b", low)) >= 2:
        return
    cands = []
    for m in re.finditer(r"(?i:\b" + _L6_AFTER + r")\s+(" + _LAT_WORD + r"(?:\s+" + _LAT_WORD + r")?)", text):
        cands.append((m.start(1), m.group(1)))
    for m in re.finditer(r"(?:^|(?<=[.!?:]\s))(" + _LAT_WORD + r"(?:\s+" + _LAT_WORD + r")?)\s+(?=" + _L6_VERB + r"\b)", text):
        cands.append((m.start(1), m.group(1)))
    for a, span in cands:
        words = []
        for w in span.split():
            lw = w.lower()
            if lw in _BRANDS_LAT or w in _NOT_NAME_LAT or lw in _FR_COMMON_CAP or lw in CITIES_LAT or lw in TAGGER_IGNORE:
                break
            words.append(w)
        if words:
            spans.append(("PER", a, a + len(" ".join(words)), False))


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


# Public entities / common words the learned tagger must not flag on its own (brands, countries, months, days, common nouns).
TAGGER_IGNORE = ({w.lower() for w in _NOT_NAME_LAT} | _BRANDS_LAT | _NOT_PLACE_AR | _STOP_AR |
                 set("""january february march april may june july august september october november december monday tuesday wednesday
                 thursday friday saturday sunday dubai doha riyadh jeddah muscat kuwait abu dhabi lyon marseille bordeaux marrakech casablanca
                 alger algiers cairo london berlin madrid rome new york america usa uk europe asia africa arab arabie qatar emirates
                 sahara nord sud est ouest midi lac bloc tower rue avenue de du la le les des et par""".split()))
