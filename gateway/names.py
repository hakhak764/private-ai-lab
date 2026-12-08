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

AR_LOC_CUES = r"(?:حي|شارع|نهج|مدينة|مستشفى|مصحة|عمارة|برج|طريق|ساحة|منطقة|مجمع|فيلا|ڤيلا)"
LAT_LOC_CUES = r"(?:rue|avenue|av\.|boulevard|bd|street|st\.|road|villa|apt\.?|apartment|building|tower|" \
               r"résidence|residence|cité|cite|bloc|zone|quartier|corniche)"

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
    return spans
