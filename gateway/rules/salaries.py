# SPDX-License-Identifier: MIT
"""Salaries and the other amounts of a payslip, in French, Arabic and English. Off by default: an AI can't compute with a hidden amount.

An amount has no shape of its own, so what stands around it decides. A line or sentence that speaks of pay is "hot", and so are the rows
near it: the rest of the payslip, the list under "Salaires de novembre :". In a hot row every number that can be an amount is hidden, in a
hot sentence what is written as an amount or stands beside a word of pay. What is said of an invoice, or of everybody ("le SMIG"), stays.
"""
import re

_START, _STOP = r"(?<![^\W\d_])", r"(?![^\W\d_])"
_AR, _END = r"(?<![ء-ي])[وف]?(?:[بلك]|لل)?(?:ال)?", r"(?![ء-ي])"
_OF = r"(?:de |d['’]|du |des |pour )?(?:l['’]|la |le )?"
_COIN = (r"\s?(?:[€$£]|(?i:dt|tnd|dhs?|mad|da|dzd|eur|euros?|usd|sar|aed|egp|qar|kwd|bhd|omr|lyd|iqd|jod|lbp|dinars?|dirhams?|riyals?|pounds?|dollars?|sr|qr|kd|bd|ld|jd|ils|mru|sdg|yer|kmf|djf)(?![^\W_])|"
         r"دينار|درهم|دج|د\.|ريال|جنيه|ليرة|[أا]ورو|يورو|شيكل|فرنك|[أا]وقية|دولار)")
# What is counted or weighed is no money.
_NOT = (r"(?! ?(?:%|٪|(?i:h|hrs?|heures?|hours?|j|jours?|days?|ans?(?! hour)|mois|months?|years?|g|kg|ml|cl|km|m2|m²|personnes|people|salari[ée]s|employees|recrutements|postes|emplois|agents|travailleurs|clients|points|spectateurs|followers|abonn[ée]s|subscribers|likes|stars|views|vues|lignes|rows|fois|times|px|ms|words|mots|questions|adresses|insertions|deletions|[kmg]b|[kmg]o|pcs|pi[èe]ces?|(?:[a-z]{2,12} )?(?:street|avenue|road|rue))(?![^\W_])|"
        r"ساعة|ساعات|يوم|[أا]يام|سنة|شهر|عامل|موظف|شخص|مليون نسمة))")
_SUM = rf"(?= [^\n\d]{{0,20}}(?:\d[\d .,]*\d|\d[kK]\d?)(?![\d.,\-–]| \d){_NOT})"   # and then an amount
_SOON = rf"(?=[^\n]{{0,60}}(?:\d{_COIN}|[$€£] ?\d))"
_MONTH = r"(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[ûu]t|septembre|octobre|novembre|d[ée]cembre)"
# Pay, whoever says it.
_PAY = re.compile(
    rf"{_START}(?i:salaire?s?|salariale?s?|jetons? de pr[ée]sence|salaries|sal[ae]ry|salarios?|n[óo]minas?|sueldos?|sal[áa]rios?|holerite|[^\W\d_]{{0,20}}(?:gehalt|lohn|geh[äa]lter|l[öo]hne)s?|(?:bruto|netto)loon|stipendi[oi]?|busta paga|retribuzion[ei]|maa[şs][ıi]?|[üu]creti?|sal\.? ?(?:de )?(?:base|brut|net|imp\w*)|total (?:gains|retenues)|bulletin (?:de |du )?(?:mois|{_MONTH})|fiche de paye?|r[ée]mun(?=\.|$)|r[ée]mun[ée]rations?(?! (?:dues? au|du) personnel)|r[ée]mun[ée]r[ée]e?s?|appointements|paye de|pay ?slips?|payrolls?|wages?|"
    r"(?<=[:;,(–-] )paies?(?= \d)|vir(?:ement)? paies?|paies?(?! (?:\d(?!\d?/|\d?[-. ]20|0[12]\d(?:0[1-9]|1[0-2])?(?!\d|[^\n]{0,8}\.(?:xls|csv|pdf|doc)))|une? |les? |la |des |ses |son |sa |mon |ma |moi |toi |cher |en (?:retard|esp[èe]ces|plusieurs)))|(?:on|je|nous) (?:paie|paye|payons) (?-i:[A-Z][a-zéè]+)|"
    r"(?:gross|net|monthly|base|basic|hourly|daily|weekly|annual|take[ -]home|(?:his|her|my|your|their|[^\W\d_]{2,20}'s)(?: net)?) ?pay(?! attention)|take[ -]home|(?:am|is|are|was|were|gets?|got|me|been)(?: (?:only|just|still|now|currently))? paid(?= [^\n]{0,20}\d)|pay me|paid me|compensation(?= ?:)|pay(?= ?:)|raise (?-i:[A-Z][a-z]+)|sign-on|employee share|employer share|gosi for|base ?\+ ?housing|"
    r"(?<!poids )(?<!prix )(?<!marge )net [^\n]{0,30}\bbrute?|gross(?!:? (?:weight|margin|profit|sales|total|amount))[^\n\d(]{1,12}\d[^\n]{1,45}\bnet(?! (?:weight|total|amount|\d\d days))|basic [^\n\d(]{0,12}\d[^\n]{1,20}\b(?:housing|hra|allowance|transport)|offer(?:ed|ing|s) (?:me|him|her|them|you|us)(?= ?[$€£]?\d)|(?:he|she|they|i|employee)(?:['’](?:s|m|re)| is| am| are) (?:on|at)(?= [$€£]\d)|ask(?:ed|s|ing) for(?= [$€£]?\d+ ?k)|pay ?che(?:ck|que)s?|pay in (?:this|previous)|(?<!poids )(?<!prix )(?<!marge )brut \d[^\n]{0,60}\bnet|(?<!poids )(?<!prix )(?<!marge )brut (?![^\n]{0,20}(?:amort|provis))[^\n]{0,30}\bnet|(?:ce sont|en|voici) (?:les )?(?:nets|bruts)|(?:le|son|mon|ton) (?:net|brut) (?:c|est|c['’]est)(?: de| [àa])?(?= ?\d)|net (?:social|fiscal)|le net est pass[ée]|revenus? imposables?|avantages? en nature|net servi|(?:brut|net) de (?:M\.|Mr|Mme|Mlle|(?:son|sa|mon|ma|notre|votre|un|une|ce|cette|chaque|l['’]) ?(?:salari|employ)[ée]\w*|(?-i:[A-Z][a-zéè]{2,}))|(?-i:[A-Z][a-zéè]+) \((?:net|brut) \d|(?:son|mon|ton|leur) brut|un net (?:de|[àa])(?= ?\d)|an? (?:gross|net) of(?= [^\n\d]{0,4}\d)|we offer(?= (?-i:[A-Z]{3}) ?\d)|(?:le|la|les|nous|vous) pay(?:ait|aient)|(?:cotisations?|assiette|retenues?|base) (?:cnss|cnas|amo|cnops|irpp|sociales?) (?:de |d['’]|pour )(?-i:[A-Z][a-zéè]+)|(?:ai|as|a|avons|ont) pay[ée] (?-i:[A-Z][a-zéè]+)(?= \d)|heures (?:normales|maj\w*)|ressources mensuelles|avenant (?:de|au contrat|du contrat)|all[ -]in|valeur mensuelle|S21\.G00\.5[0-4]\.\d+|[a-z]{0,6}(?:(?:5|kh)a?l+[ae]?s+[a-z]{0,5}|chedd?)(?=[^\n\d]{0,12} \d[\d .,]*(?:dt|dinars?|dhs?|da|derhem|dirhams?)\b)|m[ou]ratt?ab[iy]?|rateb[iy]?|(?:cha|che|sha|she)hri[yt]\w*|chhar[ei]y\w*|"
    rf"taux(?= ?:? ?\d+[.,]\d\d(?!\d| ?%))|gagn(?:e|es|ais|ait|er|ent|era){_SUM}|gagn(?:e|es|ait) [^\n]{{0,16}}: ?\d|touch(?:e|es|ait|ent|era){_SUM}|(?:suis|est|es|[ée]tait|sera) (?:[a-zé]{{4,12}} )?pay[ée]e?s?{_SUM}|total comp|ctc|(?:mon|ton|son|leur) net|(?:un|le|son|mon|ton|leur|en|de|simulation ?:) brut(?: (?:mensuel|annuel|actuel))?(?: (?:de|[àa]|est de))?(?= ?\d[\d .,]*\d\d)|bruts? mensuels?|se verse(?:nt)?|"
    r"augmentation (?:de|du|salariale)|pay rise|raise of|annual package|package annuel|package(?= ?:)|fixe (?:de|brut|annuel|mensuel)|augment(?:e|er|ons|[ée]) (?:tout le monde|tous|les salari[ée]s|l['’][ée]quipe)|13 ?(?:[èe]me|e) mois|treizi[èe]me mois|[ée]l[ée]ments variables|"
    rf"payes? (?:de )?(?:{_MONTH}|20[12]\d(?!\d))|d[ée]clarations? (?:trimestrielles? )?(?:(?:de|[àa]) la |[àa] l['’])?(?:cnss|cnas|cnops)|bordereaux? (?:de )?cnss|cnss (?:t[1-4]|[1-4]t|(?:du )?[1-4](?:er|e|[èe]me)? trim)|"
    rf"primes? {_OF}(?:a[ïi]d|rendement|transport|panier|anciennet[ée]|responsabilit[ée]|pr[ée]sence|fin d['’]ann[ée]e|nuit|scolarit[ée]|risque professionnel|no[ëe]l|vacances|assiduit[ée]|bilan|productivit[ée]|technicit[ée]|salissure|p[ée]nibilit[ée]|d[ée]placement|repr[ée]sentation|caisse|mariage|naissance)|primes? de (?:{_MONTH}|(?-i:[A-Z][a-zéè]+))|primes? (?:exceptionnelle|annuelle|mensuelle|de partage|sur objectifs?)|commissions? de (?-i:[A-Z][a-zéè]+)|(?-i:(?!(?:Amazon|Prix|Poids|Montant|Total|Marge|R[ée]sultat|Loyer|D[ée]bit|Valeur|Co[ûu]t|Tarif|Facture|Devis|Remise|Commande|Vente|Colis|Palette|Conteneur|Charge|Carton)[ ,:])[A-Z][a-zéè]+)(?:,| ?:)? (?:prime|avance|acompte|bonus|commission|base|brut|net|aura|recevra|re[çc]oit)(?= ?:? ?[$€£]?\d)|(?-i:[A-Z][a-zéè]+) pass(?:e|era) de \d[\d .,]*(?:{_COIN})? [àa] \d[^\n]{{0,16}}(?:brut|net|par mois|/ ?mois)|(?:pigiste|vacataire|int[ée]rimaire|stagiaire|apprentie?|ouvrier|ouvri[èe]re|femme de m[ée]nage|aide[ -]m[ée]nag[èe]re|nounou|nanny|babysitter|maid|housekeeper|cleaner|jardinier|gardien)s?{_SOON}|(?:salari[ée]e?|employ[ée]e?|cadre|ouvrier|technicien(?:ne)?|ing[ée]nieure?|d[ée]veloppeu\w+|comptable|vendeu\w+|secr[ée]taire|chauffeur|serveu\w+) (?:pay[ée]e? (?:[àa] )?|[àa] )\d|(?:lui|leur|me|te) (?:verse|donne|paie|paye)(?:nt|s)? \d[\d .,]*(?:{_COIN})? ?(?:par|/|pour) ?(?:mois|jour|semaine|heure)|(?:directeur|directrice|g[ée]rante?|chef|comptable|vendeu\w+|secr[ée]taire|chauffeur) (?:prend|touche|gagne)(?= [^\n\d]{{0,12}}\d)|virement de (?-i:[A-Z][a-zéè]+)(?: (?-i:[A-Z][a-zéè]+))?(?= pour {_MONTH})|augmentations(?= ?:)|(?:il|elle) pass(?:e|era|erait) (?:de|[àa]) \d|(?:vers(?:e|er|ez|[ée])|virer|payer) \d[\d .,]*(?:{_COIN})? [àa] (?-i:[A-Z][a-zéè]+)|vers(?:e|er|ez|[ée]) [àa] (?-i:[A-Z][a-zéè]+){_SUM}|(?:on|patron|employeur|bo[îi]te) (?:ne )?m['’]?a (?:mis|(?:retir|pr[ée]lev|vers|pay|donn)[ée])|(?:ma|sa|ta|la|leur|votre|notre) payes?|"
    rf"indemnit[ée]s? {_OF}(?:fin de contrat|fin de carri[èe]re|licenciement|d[ée]part|pr[ée]avis|cong[ée]s|compensatrice|panier|transport|logement|repas|journali[èe]res?|retraite|repr[ée]sentation|rupture|ch[ôo]mage|stage)|"
    r"ijss|cong[ée]s pay[ée]s|gratification|tjm|ouvriers? journaliers?|(?:taux|tarif) (?:journalier|horaire)|(?:pensions?|retraite) (?:de|nette?|brute?|alimentaire|mensuelle|is|of|payment)|per[çc](?:oi[st]|evait|evra|oivent)|earns?|earned(?= [$€£]?\d)|irpp|irg|"
    r"solde (?:de )?tout compte|net [àa] payer (?:de|[àa]|pour) (?-i:[A-Z][a-zéè]+)|severance|allocations? (?:familiales?|ch[ôo]mage|logement)|are journali[èe]re|co[ûu]t (?:total )?employeur|revenus? (?:mensuels?|nets?|annuels?)|(?:avances?|acomptes?|saisies?|oppositions?) sur (?:salaires?|paie)|honoraires vers[ée]s|(?:per[çc]u|demande|demand[ée]e?|accord[ée]e?|vers[ée]e?|prend|pris) une avance|avances? au personnel|garnishment|national insurance|paye tax|total pay|[\x22'<](?:brute?|gross|base|basic|net)[\x22'>] ?:? ?\x22?\d[^\n]{1,80}[\x22'<](?:net|brute?|gross)[\x22'>]|(?<!sultat )(?<!fice )net (?:avant|apr[èe]s) (?:imp[ôo]ts?|pas)(?![^\W_])|(?:pr[ée]l[èe]vement|imp[ôo]t pr[ée]lev[ée]) [àa] la source|pr[êe]ts? (?:au |du |aux |des )?(?:personnel|salari[ée]s|employ[ée]s)|staff loans?|retenue pr[êe]t|قروض (?:ال)?(?:موظف|عمال)|[ء-ي]{2,12} ?: ?ال(?:[أا]ساسي|صافي|خام) \d|smi[cg]|smag|(?:bar[èe]me|tranches?) (?:de l['’])?(?:irpp|irg|ir)|(?:was|were|been) offered(?= [A-Z$€£])|fixe \d[^\n+]{0,12}\+ ?variable|(?:base|brut) ?= ?\d[^\n]{1,30}\bnet(?= ?= ?\d)|(?:ajoute|accorde|verse|donne|touche|re[çc]oit|aura) une prime|EDR(?=[,;| ] ?(?:\d|[a-z]{2}\d))|"
    r"(?:he|she|they|i|we|(?-i:[A-Z][a-z]+)) (?:(?:currently|now|only|just|still) )?(?:makes?|gets?)(?= ?[$€£]?\d[\d,.]+)|monthly income|(?:his|her|their|my|your|total|annual|base) compensation|(?:my|his|her|your|contractor|consultant)[^\n]{0,20} rate|sjr(?= ?:? ?\d)|are mensuelle|day rate|hourly rate|end[ -]of[ -]service|gratuity(?= [^\n\d]{0,12}\d)|stipend|"
    r"ytd (?:pay|gross|net|tax|earnings|wages)|ote|commissions? (?:due|earned|[^\n]{0,30}(?:commercial|vendeur|vendeuse))|(?:performance|annual|signing|sign-on|year-end|quarterly|retention|holiday) bonus|bonus (?:approved|for|of)|"
    r"(?:net|base) imposable|charges? patronales?|masse salariale|heures? sup(?:p?l[ée]mentaires?|p?)?|overtime)"
    rf"{_STOP}|(?<![^\W\d_])PAIES?{_STOP}|{_AR}(?:(?:راتب|رواتب|مرتب|مرتبات|معاش|معاشات|[أا]جور|[أا]جر الساعة|شهريت|ماهيت|شهاري|صالير|سالير)(?:ه|ها|ي|ك|نا|هم|و)?|[أا]جر(?:ا|ه|ها|ك|هم|ي(?= (?:هو|الشهري|اليومي|الصافي|الخام|\d)))?|"   # مرتبة is a rank, أجري "was held"
    rf"(?<!سيارة )(?<!سيارات )(?<!سيارة ال)(?<!سيارات ال)[أا]جرة(?! (?:ال)?(?:شحن|نقل|توصيل|تاكسي|طريق|بريد|محل|بيت|شقة))|شهرية|عرضوا علي|علاوة(?! على)|علاوات|عمولة (?:ال)?(?:مبيعات|موظف|بائع)|مستحق له|مستحقات(?:ه|ها|ي| الموظف| العامل| ال[أا]جير)|"
    rf"دخل(?:ه|ها|ي)(?: (?:ال)?(?:شهري|سنوي|يومي)|(?= \d))|(?:مكاف[أا]ة|تعويض|تعويضات|مستحقات) (?:نهاية|ترك|ال[إا]جاز|الفصل|الطرد|العطل)[ء-ي]*|(?:سلفة|حافز|منحة|مكاف[أا]ة|تسبقة|خصم)[ءا]? (?:مالية |شهرية |سنوية )?(?:بقيمة|قدره|قدرها|بمبلغ|قيمتها)|(?:معينة|عاملة) منزلية|(?:سلفة|منحة|خصم)(?= [^\n\d]{{0,20}}(?:لل)?(?:موظف|عامل|[أا]جير))|(?:ساعات|الساعات)(?: العمل)? (?:ال)?[إا]ضافية|سعر (?:اليوم|الساعة)){_END}|"
    rf"{_AR}(?:[يت]?تقاضى|[أا]تقاضى|[أانبي]?ي?قبض|ك?[نيت]{{0,2}}تخلص|ك?نخلص|ك?[يت]خلص(?=[ء-ي]{{0,3}} \d)|[نيت]شد(?= \d)|[اأ]?خلص(?:ت|نا)?(?= (?:(?:ال)?(?:عمال|عامل|خدام|موظف)|[ء-ي]{{2,12}} \d))|(?:خدام|[نيت]خدم)(?=[ء-ي ]{{0,20}} بـ? ?\d)|خلص(?=(?:ني|وني|ها|ه|وه)? \d)|[اآ]خذها)[ء-ي]{{0,2}}{_END}|{_AR}(?:[يتن]?[اأ]?خ[ذدو]|[يتن]كسب|[يتن]ربح|[يتن]عط[يو][ء-ي]{{0,3}})(?= [^\n\d]{{0,24}}\d[\d .,]*(?:{_COIN}| (?:في |بال|فال|ف )?(?:ال)?شهر))")
_TOLD = re.compile(rf"(?<![^\W\d_])(?i:base|brut|net) \d[\d .,]*(?:{_COIN})? ?\+ ?(?i:prime|transport|panier|bonus)|\d(?:\s?[kK]\d?\s?€?|{_COIN})?[ (]{{1,2}}(?i:(?:en )?(?:nets?|brute?s?)|gross|(?:(?:bruts?|nets?) )?annuels?|(?:(?:de|en) )?fixe)(?! de (?!l['’]heure)|[^\W_])|\d{_COIN}? ?(?:de l['’]heure|/ ?h(?:eure|r|our)?(?![^\W_])|per hour|an hour)|agreed (?:on|to) [$€£]?\d[\d.,]*(?:{_COIN})? (?:per|an?) (?:month|year|hour|day)|\d{_COIN} (?:de (?:brut|net)|(?:de )?(?:prime|avance|acompte|bonus))(?![^\W_])|\d{_COIN} (?:par |/ ?)(?:mois|jour|semaine) (?:[àa]|aux?|pour) (?:l[ae]s? |l['’]|une? )?(?:stagiaire|salari|employ|ouvri|apprenti|gardien|nounou|femme de)|\d ?h(?:eures?)? [àa] (?:1[2-9]\d|200) ?%|(?-i:[A-Z][a-zéè]+) \([^()\d\n]{{3,30}}\) ?: ?\d[\d .,]*(?:{_COIN})? ?(?:/|par) ?mois|"   # "1 800 DT net", "12,45 € de l'heure"
                   r"(?i:demande|vise|propose|offre)[^\n\d]{0,20}\d+(?: ?[-–à] ?\d+)? ?[kK]|(?i:salari[ée]e?|employ[ée]e?|cadre)[^\n]{0,40}\d ?[€$£]? ?(?:/|par) ?(?:an|mois)(?![^\W_])|(?i:freelance|consultant|ma[çc]on)[^\n]{0,60}\d(?: ?[^\W\d_]{2,8}| ?[€$£])? ?(?:/|par|per|a) ?(?:jour|j|day)(?![^\W_])|(?<![^\W\d_])(?:M\.|Mr|Mme|Mlle|Mrs|Ms)\.? [^\n:\d]{2,40}: ?(?:prime|acompte|avance)")
_DUE = re.compile(rf"{_START}(?i:nets? (?:[àa] pay(?:er|[ée]e?)|to pay|pay[ée]|per[çc]u|vers[ée])|n\.?a\.?p){_STOP}")   # of a payslip, or of an invoice
# The wages of a whole company, one line among the rent and the taxes: the lines around it are not of pay.
_JOB = re.compile(rf"(?i)(?<![^\W\d_])(?:emploi|poste|fonction|qualification|m[ée]tier|d[ée]partement|job title|position) ?:|(?<![^\W\d_])(?:agent|charg[ée]e?|responsable|comptable|assistante?|gestionnaire|service)s? (?:de |des |de la |aux )?(?:factur|fournisseur|devis|tva)|الوظيفة|المسمى|القسم|مسؤول")
# What a company earns, not a person.
_FIRM = re.compile(r"(?i)(?<![^\W\d_])(?:chiffres? d['’]affaires|ca|r[ée]sultats?|marges?|dividendes?|b[ée]n[ée]fices?|remises?|revenue|profits?|margins?|turnover|net 30)(?![^\W\d_])")
_GAIN = re.compile(r"(?i)(?<![^\W\d_])(?:nets?|brute?s?|gross)(?![^\W\d_])")
# A list of something else begins: "Stock :"
_SUBJECT = re.compile(r"(?i)\W*(?:stocks?|inventaire|achats?|courses|ventes?|produits?|articles?|clients?|prix|commandes?|loyers?|d[ée]penses?|budget|products?|items?|sales|shopping|prices?|المخزون|المشتريات|المبيعات|الأسعار|المصاريف)[^\n\d]{0,30}:\W*")
_COSTS = re.compile(rf"{_START}(?i:salaires? et traitements?|(?:charges|frais) de personnel|masse salariale|wages and salaries|salaries and wages){_STOP}|(?:الرواتب والأجور|الأجور والرواتب)|^\W*(?:4[2-4]|6[34])\d{{1,6}}[\s;|,.-]")
_GOODS = re.compile(r"(?i)(?<![^\W\d_])(?:logiciels?|software|formation|cabinet|module|abonnement|externalisation|prestation)[^\n.:]{0,24}(?:paies?|payroll|salaires?)(?![^\W\d_])|(?:par|\d{1,3}|de|des) (?:bulletin|fiche)s? de (?:paie|salaire) (?:[àa] \d|et par)|par (?:bulletin|fiche)s? de (?:paie|salaire)|loyer[^\n.]{0,60}augmentation|primes? annuelle (?:du|de la) (?:contrat|police)|payroll processing|assurance[^\n.\d]{0,30}primes?(?: annuelle| mensuelle)?|(?:net|brut)[^\n\d]{0,20}\d[\d ]* ?(?:g|kg|ml|cl|l)(?![^\W_])")   # what is sold to do it
# Words of a payslip that mean other things elsewhere.
_PART = re.compile(
    rf"{_START}(?:(?i:sal(?=\.)|ind(?=\.)|brute?|(?<!sultat )net|nette|gross|base|basic|primes?|indemnit[ée]s?|retenues?|ret|cotisations?|avances?|acomptes?|cessions?|panier|transport|bonus|commissions?|allowances?|deductions?|advance|"
    r"housing|pay|paid|payable|earnings|withholding|pr[ée]avis|cong[ée]s|absences?|cnss|cnas|cnr|iep|csg|crds|mutuelle|imp[ôo]ts?|tax|trimestre|avantage|plafonn?[ée]?|opposition|assiette|fixe|variable|per[çc]u|r[ée]gul(?:arisations?)?|urssaf|(?:1er|[23] ?[èe](?:me)?) mois|mois [1-3])|T[1-4]|SS|IR|IS|HS|SB|HRA|PF|NI|PAYE)"
    rf"{_STOP}|{_AR}(?:صافي|خام|[أا]ساسي|منحة|منح|بدل|بدلات|خصم|خصومات|اقتطاع|تسبقة|سلفة|مكاف[أا]ة|حوافز|سكن|نقل|ضمان|تأمينات|ضريبة|غياب|ثلاثي|دفعة){_END}")
_NAME = re.compile(rf"{_START}(?i:nom|pr[ée]nom|name|salari[ée]e?s?|employ[ée]e?s?|employees?|ouvriers?|matricule|mat|staff|collaborat(?:eur|rice)s?|agents?|b[ée]n[ée]ficiaires?|workers?|emp){_STOP}|{_AR}(?:[اإ]سم|موظف|[أا]جير|عامل){_END}")
_STAFF = re.compile(rf"{_START}(?i:salari[ée]e?s?|employ[ée]e?s?|employees?|ouvriers?|staff){_STOP}|{_AR}(?:موظف|موظفين|[أا]جير|عامل){_END}")
_MONEY = re.compile(rf"{_START}(?i:montants?|amounts?|virement|vir[ée]|total due|rate(?=/| per)|pr[êe]ts?|mensualit[ée]s?|reste d[ûu]|loans?|[àa] payer|{_MONTH}){_STOP}|{_AR}مبلغ{_END}")
# The columns of a declaration of three months, or of a year.
_PERIOD = re.compile(rf"{_START}(?i:{_MONTH}|january|february|march|april|may|june|july|august|september|october|november|december|trim(?:estre)?|[tq][1-4]|mois [1-3]){_STOP}|(?i:^\W*(?:janv?|f[ée]vr?|feb|mar|avr|apr|jun|juil?|jul|aug|sept?|oct|nov|d[ée]c)\.?(?:[- ]\d\d(?:\d\d)?)?\W*$)|^\W*\d\d?/20\d\d\W*$|{_AR}(?:يناير|فبراير|مارس|[أا]بريل|مايو|يونيو|يوليو|[أا]غسطس|سبتمبر|[أا]كتوبر|نوفمبر|ديسمبر|جانفي|فيفري|[أا]فريل|ماي|جوان|جويلية|[أا]وت|غشت|شتنبر|نونبر|دجنبر|الثلاثي|الشهر [1-3]){_END}")
_CREW = re.compile(rf"{_START}(?i:matricule|pr[ée]nom|collaborat(?:eur|rice)s?|workers?|emp|n[°ºo] ?(?:cnss|cnas|ss)|cin){_STOP}")   # beside months, "Nom" alone may be a customer
_NET = re.compile(rf"{_START}(?i:net|brute?|gross|montants? vir[ée]s?|primes?|avances?|acomptes?|bonus|commissions?|gratifications?){_STOP}|{_AR}(?:صافي|خام|سلفة|تسبقة|منحة|مكاف[أا]ة|حوافز){_END}")   # beside a name
# A title or a word whose number is no amount.
_OTHER = re.compile(rf"(?i)^\W*(?:n[°ºo]?|num[ée]ro|no|rang|ordre|#|م)\W*$|(?<![^\W\d_])(?:mat(?:ricule)?|mle|n[°º]|num|code|id|cin|s[ée]cu|rib|iban|compte|account|t[ée]l|t[ée]l[ée]phone|phone|gsm|mobile|whatsapp|fax|contact|iqama|passe?port|date|jours?|days?|heures?(?! sup)|hours?|nb|nombre|enfants?|age|[âa]ge|[ée]chelon|coef|coefficient|"
                    rf"cat[ée]gorie|ann[ée]e|year(?! to date)|p[ée]riode|(?<!1er )(?<!me )(?<![23][èe] )mois(?! [1-3](?!\d))|month|taux(?! hor| jour)|bureau|service|salle|room|poste){_STOP}|{_AR}(?:رقم|هوية|هاتف|حساب|تاريخ|[أا]يام|ساعات(?! (?:ال)?[إا]ضافي)|عدد|سنة){_END}")
# The title of a list: "Avances du mois :", then "Rim 300".
_HEADING = re.compile(r"(?i)\W*(?:(?:tableau|liste|[ée]tat) (?:des |de |du ))?(?:avances?|acomptes?|primes?|bonus(?:es)?|commissions?|gratifications?|augmentations?|raises?|ouvriers?|journaliers?|[ée]quipe|العمال|السلف|التسبقات|المنح|المكاف[أا]ت|الزيادات|الحوافز|الشهريات)(?![^\W\d_])(?![^\n]{0,30}(?:client|fournisseur|assurance|auto|[ée]nerg|r[ée]nov|[ée]colo|conversion|tarif|prix|banque|bancaire|supplier|customer|insurance))[^\n\d:;,|\t]{0,30}(?:20\d\d|\d{1,2})? ?(?::[^\n]*|$)")
# What the law or the statistics say is nobody's secret: a sentence made of these words and no other. With any other word in it, an amount may be a person's.
_SCALE = re.compile(rf"{_START}(?i:bar[èe]me|tranches? (?:(?:de l['’])?(?:irpp|irg|ir)|d['’]imposition|du bar[èe]me|de revenu)|wage base|threshold|applies to the first){_STOP}")
_LAW = re.compile(rf"{_START}(?i:smi[cg]|smag|minimum wage|salaire (?:minimum|m[ée]dian|moyen)|(?:average|median|mean)(?: [a-z]+)? (?:salary|wage|pay)){_STOP}|(?:ال)?[أا]جر (?:الوطني )?ال[أا]دنى|الحد ال[أا]دنى|سقف|متوسط (?:ال)?(?:راتب|رواتب|[أا]جور|[أا]جر) في")
_PLAIN = (rf"(?<![^\W\d_])(?:{_COIN}(?: (?i:brute?s?|nets?)(?![^\W_]))?|k(?![^\W_])|(?i:(?:smi[cg]|smag)(?: (?:horaire|mensuel|annuel|brut|net))*|minimum wage|salaire (?:minimum|m[ée]dian|moyen)|(?:average|median|mean)(?: [a-z]+)? (?:salary|wage|pay)|(?:average|mean) salary for [a-z]+s|(?:en|au|aux|in) (?:la |the )?(?-i:[A-ZÀ-Ý][\w'’\-]+)|est|[ée]tait|sera|c|fix[ée]e?|pass[ée]e?|port[ée]e?|augmente|a|[ée]t[ée]|à|de|d|du|des|la|le|les|l|au|en|et|ou|soit|pour|par|dans|depuis|contre|que|saviez|vous|quel(?:le)?s?|combien|vaut|selon|insee|ins|toujours|valable|apr[èe]s|avant|nouveau|d[ée]cret|loi|il (?:faut|y a|para[iî]t)|eu|donc|v[ée]rifier|grille|coefficient|une?|etc|"
          rf"mensuel|horaire|journalier|annuel|l[ée]gal|national|garanti|interprofessionnel|actuel|tunisien|marocain|fran[çc]ais|tunisie|france|maroc|alg[ée]rie|r[ée]gime|h|heures?|semaines?|hebdomadaires?|mois|ans?|jours?|agricole|secteur|priv[ée]|public|er|{_MONTH}|is|was|rises|rose|goes|to|the|in|of|at|for|per|and|or|hour|hourly|month|monthly|week|weekly|year|yearly|now|since|from|uk|us|federal|legal|statutory|what|how|much|around|about|according|surveys?|statistics|law|new)(?![^\W_]))|"
          rf"(?<![ء-ي])(?:و?(?:(?:ال)?[أا]جر (?:الوطني )?ال[أا]دنى|الحد ال[أا]دنى|متوسط (?:ال)?(?:راتب|رواتب|[أا]جور|[أا]جر))|(?:لل|ال)[أا]ج(?:ر|ور)|في (?:ال)?[ء-ي]+|هو|هي|كان|يبلغ|[أا]صبح|من|[إا]لى|[أا]و|و|المضمون|الوطني|الصناعي|الفلاحي|ل?نظام|(?:ال|لل)?ساعات?|(?:ال|لل)?ساعة|شهريا|الشهري|ل?سنة|عام|القطاع|الخاص|حاليا|ابتداء|و?سقف|الاشتراك|والمدة|القانونية|حسب|وفق|الجهاز|المركزي|ل?ل?[إا]?ل?[إا]حصاء(?:ات)?|دينارا|الجزائر|تونس|المغرب|مصر|يناير|فبراير|مارس|[أا]بريل|مايو|ماي|يونيو|يوليو|يوليوز|[أا]غسطس|غشت|سبتمبر|شتنبر|[أا]كتوبر|نوفمبر|نونبر|ديسمبر|دجنبر)(?![ء-ي])")
_TELLS = re.compile(_PLAIN)
_RATES = re.compile(rf"{_START}(?i:bar[èe]me|tranches?|irpp|irg|ir|imposition|jusqu|aux|del[àa]|plus|moins|entre|sont|pr[ée]voit|taux|exon[ée]r[ée]e?s?|up|over|rate|band|first|on|threshold|wage base|applies)(?![^\W_])")
_SHOP = re.compile(rf"{_START}(?i:factures?|invoices?|devis|quotation|bon de commande|fournisseurs?|tva|vat|ttc|timbre fiscal){_STOP}|{_AR}(?:فاتورة|فواتير|قيمة المضافة){_END}")
_ALONE = r"(?:(?<![\w/])|(?<=(?<![ء-ي])[وبلفك])|(?<=[a-zé]{4}))(?<![\w)]-)(?<!\d[.,:\u060c\u066b\u066c])(?!0\d)"   # what stands before a number of its own; "-85,300" has a sign, "INV-85" has not
_WRITTEN = (r"\d{1,3}(?: \d{3}){1,4}[.,\u066b]\d{1,3}|\d{1,3}(?: \d{3}){1,4}(?! ?\d)|\d{1,3}(?:\.\d{3}){1,4}(?:[,\u066b]\d{1,3})?|\d{1,3}(?:[,\u060c\u066c]\d{3}){1,4}(?:[.\u066b]\d{1,3})?|\d{1,3}(?:['’]\d{3}){1,4}(?:[.,]\d{1,3})?|"
            r"\d{1,2}(?:,\d\d){1,4},\d{3}|\d{3,7}[.,\u066b]\d(?!\d)|(?!(?:0?\d|1[0-2])[.,]20\d\d(?!\d)|0[.,]\d{4})\d{1,7}[.,\u066b]\d{2,17}")
_THOUSANDS = r"\d{1,3}(?:[.,]\d{1,2})? ?(?:[kKmM]\d?(?=€|(?![^\W_]))|(?i:mille|thousand|millions?)(?![^\W_])|[أا]لف|[آاأ]لاف|مليون|ملايين)"
_RANGE = r"(?:\d[\d.,]{0,8}(?: ?[\-–] ?| à | to )[€$£]?)?"
_AMOUNT = re.compile(rf"{_ALONE}(?P<v>{_RANGE}(?:(?:{_WRITTEN}|\d{{2,9}})(?={_COIN})|(?:{_WRITTEN})(?![\w]|[.,/:]\d|-\w)|{_THOUSANDS})){_NOT}")
_BARE = re.compile(rf"{_ALONE}(?<!\d )(?P<v>\d{{3,6}} ?[\-–] ?\d{{3,6}}|\d{{3,8}}|\d\d)(?![\w]|[.,\u060c\u066b\u066c/:\-]\d| \d{{2,}}(?!\d| ?(?i:j|jours?|h|heures?|days?)(?![^\W_]))){_NOT}")
_YEAR = re.compile(r"(?:(?:19[5-9][1-9]|200[1-9]|20[1-3]\d)(?:\s?[\-–]\s?)?)+|(?:19|20)\d\d\s?[\-–]\s?(?:19|20)\d\d|\d{1,2}[./ ]\d{1,2}[./ ](?:\d\d){1,2}")   # 1900 and 2000 are pay
_NUMBERED = re.compile(r"(?i)(?:(?<![^\W\d_])(?:n[°ºo]\.?|num[ée]ro|ref|r[ée]f\.?|art(?:\.|icle)|page|(?<!tout )compte|ligne|rubrique|code(?: is)?|form|section|poste|bureau|ext(?:\.|ension)?|salle|room|matricule|mle|id|identifiant|hours?|heures?|jours?|days?|[ée]tage|ending|account|l['’]employ[ée]e?|limit|(?:var)?char\(|loi|d[ée]cret|t[ée]l\.?)|(?<![ء-ي])"
                       r"(?:رقم(?: [ء-ي]+)?|الرقم(?: [ء-ي]+)?|الساعات|عدد[^\d\n]{0,20}|حساب|المادة|الفصل|نموذج|سطر|القرار|العام|عام|سنة))\s*[:=]?\s*$")
_NUMBER = re.compile(r"""[\s"'(:=]*[\-−+]?\s?[$€£₹]?\s?(?P<v>\d(?:[\d .,'’\u060c\u066b\u066c]*\d)?)(?! ?(?i:kg|g|pcs|pi[èe]ces?|km|m2|m²|h|heures?|j|jours?)(?![^\W_]))(?: ?(?:[€$£]|[^\W\d]{1,8}\.?))?[)\s"']*""")
# a row of a table, or a line, or a sentence of it. The dot of "M." ends none, that of "1 450 DT." does.
_UNIT = re.compile(r"[^\n\t|]{0,200}[\t|][^\n]*|[^\n;]{0,60};[^\s;][^\n]*|(?:[^\n.!?؟]|(?<=(?<![^\W\d_])[^\W\d_])\.|(?<=(?<![^\W\d_])(?<!\d )(?<!\d)[^\W\d_]{2})\.|(?<=(?<![^\W\d_])[SRsr][AEae][LTlt])\.|[.!?؟](?!\s))+")
_PERSON = re.compile(r"\s*(?:(?:[-•*–·]|\d{1,3}[.)\-])\s*)?(?:(?:[A-ZÀ-Ý][\w'’\-]+|[ء-ي]+) ?){1,4}[:=\s]*")   # "Donia 2010" in a list of salaries, not "Décembre 2025"
_DATED = re.compile(rf"(?i)(?<![^\W\d_])(?:{_MONTH}|janv|f[ée]vr?|sept?|oct|nov|d[ée]c|january|february|march|april|may|june|july|august|september|october|november|december|exercice|ann[ée]e|p[ée]riode|trimestre|semestre|bulletin|paies?|salaires?|[ée]tat|livre|journal|since|depuis|en|le|in|year|total)(?![^\W\d_])|شهر|سنة|عام|يناير|فبراير|مارس|[أا]بريل|ماي|مايو|يونيو|جوان|يوليو|جويلية|[أا]غسطس|غشت|يوليوز|شتنبر|نونبر|دجنبر|[أا]وت|سبتمبر|[أا]كتوبر|نوفمبر|ديسمبر|جانفي|فيفري|[أا]فريل|رواتب|[أا]جور")
_LABEL = re.compile(rf"\W*(?i:total )?(?:(?P<n>(?i:net(?: [àa] payer)?|(?:ال)?صافي))|(?i:brute?|base(?! ht)|basic|gross|salaire|allowances?)|(?:ال)?(?:[أا]ساسي|خام))(?![^\W\d_])[^\n\d]{{0,14}}\d[\d .,]*(?:{_COIN}|[,;]?\s*$)")
_COMMAS = re.compile(r"""(?:"[^"\n]*"|[^\n,"{}=]*)(?:,(?! )(?:"[^"\n]*"|[^\n,"{}:=]*)){2,}""")


def _cells(line: str, mark: str) -> list[tuple[int, int]]:
    """Where the cells of a row are. In "12,000" the comma stands between quotes and parts nothing."""
    out, start, quoted = [], 0, False
    for i, c in enumerate(line + mark):
        if c == '"' and mark == ",":
            quoted = not quoted
        elif c == mark and not quoted:
            out.append((start, i))
            start = i + 1
    return out


def _words(line: str) -> str:
    return re.sub(r"[_\s]+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", line))   # netPay, salaire_base


def _of_pay(words: str) -> bool:
    return _PAY.search(words) is not None or _DUE.search(words) is not None or _PART.search(words) is not None


def _other(label: str) -> bool:
    """Is its number no amount? So with "Jours payés" and "Mois de paie", not with "Salaire du mois"."""
    m = _OTHER.search(label)
    if m is None:
        return False
    if re.fullmatch(r"(?i)(?:heures?|hours?|jours?|days?)\W*", label[m.start():]) is not None and re.search(r"(?i)par|per|/", label[:m.start()]) is None:   # "Overtime hours"
        return True
    if _of_pay(label[:m.start()]) or re.search(r"(?i)rate|prix|price|solde", label[:m.start()]) is not None:
        return False
    if re.match(r"(?i)mois|month|ann|year|p[ée]r", m.group()) is not None and re.search(r"(?i)total|cumul", label[:m.start()]) is not None:
        return False
    return re.match(r"(?i)t[ée]l|phone|gsm|mobile|bureau|service|poste", m.group()) is None or not _of_pay(label[m.end():])   # "Mobile allowance"


def _hourly(names: list[str], n: int) -> bool:
    """"Heures", then "Taux": what an hour is paid. "Base", then "Taux" is a rate of tax."""
    return n > 0 and re.fullmatch(r"(?i)\W*(?:taux|rate)\W*", names[n]) is not None and any(re.search(r"(?i)heures?|hres|hours?|jours?|days?", w) is not None for w in names[:n])


def _amount(cell: str, start: int, least: int, years: bool) -> list[tuple[int, int]]:
    """The number of a cell that holds nothing else, when it can be an amount."""
    whole = _NUMBER.fullmatch(cell)
    if whole is None:
        return []
    v, (a, b) = whole.group("v"), whole.span("v")
    digits = len(re.findall(r"\d", v))
    if digits < least or len(re.findall(r"\d", re.sub(r"[.,](?:\d\d|\d{4,17})$", "", v))) > 10 or re.match(r"0\d", v) is not None or (not years and _YEAR.fullmatch(v) is not None):
        return []
    return [(start + a, start + b)]


def _titles(line: str) -> tuple[str, list[tuple[int, bool]], int, int]:
    """A row of titles of a table of salaries: what stands between its cells, which columns can hold amounts (and which are named so), and how
    many cells a row of it has: one more or one less when only one of the two ends with a mark."""
    for mark in "\t;|,":
        cells = _cells(line, mark)
        if len(cells) == 2 and re.fullmatch(r"\s*\d+\s*", line[:cells[0][1]]) is not None:   # "    1<tab>Nom;Net": the number of the line in a file
            continue
        if len(cells) > 1 and not (mark == "," and re.search(r", |:\s*$|\d,\d", line) is not None):
            if any(_NUMBER.fullmatch(line[a:b]) is not None for a, b in cells) or re.search(r"\d{3}", re.sub(r"^\s*\d+\s*[|:\t]|(?<!\d)20\d\d(?!\d)", "", line)) is not None:
                return "", [], 0, 0
            names = [_words(line[a:b])[:60] for a, b in cells]
            staff = any(_STAFF.search(w) is not None for w in names)
            named = any(_NAME.search(w) is not None for w in names)
            months = len([w for w in names if _PERIOD.search(w) is not None]) > 1 and (staff or any(_CREW.search(w) is not None for w in names))
            pays = [_of_pay(w) or (staff and _MONEY.search(w) is not None) or (months and _PERIOD.search(w) is not None) or (named and re.search(r"(?i)^\W*montants? (?:vir|vers)[ée]", w) is not None) for w in names]
            pay = len([w for w in pays if w])
            if pay > 1 or (pay == 1 and named):
                return mark, [(n, pays[n]) for n, w in enumerate(names) if w.strip() != "" and (not _other(w) or _hourly(names, n))], len(cells), len(cells) + (-1 if line[-1:] == mark else 1)
            return "", [], 0, 0
    return "", [], 0, 0


def _others(line: str, marks: list[str]) -> bool:
    """Only words in three cells or more, none of them of pay."""
    if len(marks) == 0 or re.search(r"\d", line) is not None or _of_pay(_words(line)):
        return False
    return len(_cells(line, marks[0])) > 2 and all(line[a:b].strip() != "" for a, b in _cells(line, marks[0]))


def _listed(line: str, a: int, b: int) -> bool:
    """"Ali 1200, Donia 2010": a name, and what it gets."""
    before = re.sub(r"^.*[,;:،](?=[^,;:،]*[^,;:،\s])", "", line[max(0, a - 60):a])
    return _PERSON.fullmatch(before) is not None and _DATED.search(before) is None and re.match(r"\s*(?:$|[.,+،])", line[b:b + 9]) is not None


def _each(line: str, a: int, b: int) -> list[tuple[int, int]]:
    """The amounts of "1500 - 1800"."""
    to = re.search(r"\s?[\-–]\s?[€$£]?| (?:à|to) [€$£]?", line[a:b])
    return [(a, b)] if to is None else [(a, a + to.start()), (a + to.end(), b)]


def _bare(line: str) -> list[tuple[int, int]]:
    """Numbers with nothing to say that they are amounts, in a line that speaks of pay."""
    out, first = [], re.search(r"\d", line)
    for x in _BARE.finditer(line):
        a, b = x.span("v")
        if b - a == 2 and re.search(r"(?i)(?:[:=]|(?:jours?|j|h|heures?) ?[x×*]|salaire|transport|panier|primes?|bonus|avance|acompte|retenue|irpp|cnss|[$€£]|(?-i:(?<![^\W\d_])[A-Z]{3}))\s*$", line[max(0, a - 14):a]) is None:
            continue
        if first is not None and first.start() >= a and re.match(r"(?i)\s*(?:(?:4[2-4]|6[34])\d{1,6} {1,20}[^\W\d_]|\d{3,5} (?:salaire|prime|indemnit|cotis|cnss|heure|retenue|cong))", line) is not None:   # "421 Personnel" is an account, "1000 Salaire de base" a code
            continue
        named = _YEAR.fullmatch(x.group("v")) is None or ((re.search(r"[:=]\s*\"?$", line[max(0, a - 4):a]) is not None and _of_pay(line[max(0, a - 24):a]) and _DATED.search(line[max(0, a - 10):a]) is None)   # "salary": 1985
                 or re.match(r"(?i) (?:nets?|brute?s?)(?![^\W\d_])", line[b:b + 8]) is not None or _listed(line, a, b))
        number = _NUMBERED.search(line[max(0, a - 30):a])
        if number is not None and re.match(r"(?i)(?:h|j|d|poste|service|الس)", number.group()) is not None and re.search(r"(?i)(?:primes?|indemnit[ée]s?|salaires?) (?:de |d['’])?$", line[max(0, a - 48):a][:-len(number.group())]) is not None:
            number = None   # "Prime de poste : 150"
        if named and number is None:
            out += _each(line, a, b)
    return out


def _account(line: str, a: int, b: int, digits: int) -> bool:
    """Is "640100" at `a` the code of an account? In "30/11/2026;PAIE;640100;Salaires bruts;18450,500", not in "Rim;650"."""
    if digits > 5 and re.search(r"\d{2}", line[b:]) is not None:
        return True
    label = re.match(r"[^\d\n]?\s*[^\W\d_]{3}[^\d\n\t|;]{0,40}", line[b:b + 60])   # what the next cell says
    if label is None:
        return False
    return re.match(r"\W*\d", line) is not None or re.search(r"(?i)personnel|organismes?|[ée]tat|banque|charges|fournisseur|r[ée]mun[ée]rations|salaires|cnss|virement", label.group()) is not None


def _row(line: str, mark: str) -> list[tuple[int, int]]:
    """"Salaire de base | 1850.5 | 1100": the numbers after words. Before them, "421000" is the account and "1001" the number of the person."""
    out, words, least = [], False, 3
    for a, b in _cells(line, mark):
        cell = line[a:b]
        if _NUMBER.fullmatch(cell) is not None:
            account = re.fullmatch(r"\s*(?:4[2-5]|5[1-3]|6[3-5])\d{1,6}\s*", cell) is not None and _account(line, a, b, len(cell.strip()))
            if words and not account:
                out += _amount(cell, a, least, least == 2)
        elif re.search(r"[^\W\d_]", cell) is not None:
            label = _words(cell[:120])
            other = _other(label)
            words, least = not other, 2 if _of_pay(label) and not other else 3
            if _of_pay(label):
                out += [(a + x, a + y) for x, y in _bare(cell)]
    return out


def _decimals(line: str) -> list[tuple[int, int]]:
    return [(a, b) for a, b in _cells(line, ",") if re.fullmatch(r"\d{1,7}\.\d{2,17}", line[a:b]) is not None]


def _slip(line: str) -> re.Match[str] | None:
    """"Brut : 2010 DT", also with a number for each month or person: "Brut;2010;1980"."""
    for mark in "\t;|":
        cells = _cells(line, mark) if mark in line else []
        if len(cells) > 1 and line[:cells[0][1]].strip() == "":   # "| Brut | 2150 |"
            cells = cells[1:]
        if len(cells) > 1 and any(_NUMBER.fullmatch(line[a:b]) is not None for a, b in cells[1:]):
            return _LABEL.fullmatch(line[cells[0][0]:cells[0][1]].strip()[:40] + " 100")
    return _LABEL.fullmatch(line) if len(line) < 120 else None


def _public(line: str, after: bool) -> bool:
    """Does it only tell what the law or the statistics say? One figure for each time it names the law, or the steps of a scale of taxes. after: the line before named that scale."""
    figures = 0
    for x in re.finditer(r"\d(?:[\d.,]| (?=\d{3}(?!\d)))*", line):
        if len(re.findall(r"\d", x.group())) > 2 and re.fullmatch(r"(?:19|20)\d\d[.,]?", x.group()) is None and re.search(r"(?i)(?:soit|\(|coefficient) ?[$€£]?$", line[max(0, x.start() - 14):x.start()]) is None and re.match(r"(?i) ?(?:h(?:eures?)?|ساعة)(?![^\W_])", line[x.end():x.end() + 9]) is None:   # "soit 1 426,30 € net": the same, said another way
            figures += 1
    scale = (after or _SCALE.search(line) is not None) and (figures == 0 or re.search(r"(?i)\d ?%|\d à \d|jusqu", line) is not None)
    if not scale and (figures > max(1, len([x for x in _LAW.finditer(line)]), len(re.findall(r"(?i)r[ée]gime|لنظام", line))) or _LAW.search(line) is None
                      or re.search(r"(?i);(?! )|%|(?:(?<![^\W\d_])aux? |(?<!20\d)\d ?)smi[cg]|(?<!20\d)\d ?الحد", line) is not None):   # "payé au SMIC", "1,2 SMIC"
        return False
    rest = _TELLS.sub(" ", line)
    return re.search(r"[^\W\d]|[+×*\u25a1]", _RATES.sub(" ", rest) if scale else rest) is None


def _is_titles(words: str, unit: str, titles: list[tuple[int, bool]], marks: list[str], row: bool, pay: bool) -> bool:
    """Is this the row above a table of salaries? With "Net" beside "Nom", or a word of pay; between spaces too: "Nom      Net"."""
    if len(titles) == 0 and not (len(marks) == 0 and row and re.search(r"\d", unit) is None):
        return False
    parts = len([x for x in _PART.finditer(words)])
    return pay or (_NAME.search(words) is not None and (_NET.search(words) is not None or parts > 1)) or ((_CREW.search(words) is not None or _STAFF.search(words) is not None) and len([x for x in titles if x[1]]) > 1) or (_STAFF.search(words) is not None and (_MONEY.search(words) is not None or parts > 0))


def find_salaries(text: str) -> list[tuple[int, int]]:
    """(start, end) of each amount, in order."""
    units = []   # start, text, how sure that it speaks of pay (3: and the rows around it do too), is it a row, is it an invoice's, marks, titles
    bill = 0
    text = re.sub(r"\r(?=\n)", " ", re.sub(r"\r(?!\n)", "\n", text))   # how a Mac of old and Windows end a line
    lines = [(m.start(), m.group().rstrip(" ")) for m in _UNIT.finditer(text)]
    slips = [None if x is None else x.group("n") is not None for x in [_slip(unit) for _, unit in lines]]   # "Net : 1650 DT", and "Brut : 2010 DT" beside it
    for n, (at, unit) in enumerate(lines):
        words = _GOODS.sub(" ", _words(unit))
        firm = _FIRM.search(unit) is not None
        if firm:
            words = _GAIN.sub(" ", words)
        billed = _SHOP.search(unit) is not None and _JOB.search(unit) is None
        pay = _PAY.search(words) is not None or (not firm and _TOLD.search(unit) is not None) or _HEADING.fullmatch(unit) is not None or (bill == 0 and not billed and _DUE.search(words) is not None)
        if not pay and slips[n] is not None and bill == 0 and not any(re.search(r"(?i)poids|weight|(?<![^\W_])kg(?![^\W_])|tonn|r[ée]sultat|(?<![^\W_])ht(?![^\W_])", x) is not None for _, x in lines[(n - 4 if n > 3 else 0):n]):
            pay = any(x is not None and x != slips[n] for x in slips[n + 1:n + 5]) or (n > 0 and any(x is not None and x != slips[n] for x in slips[(n - 4 if n > 3 else 0):n]))
        marks = [c for c in "\t|;" if c in unit and (c != ";" or re.search(r";[^\s;]", unit) is not None)]
        row = len(marks) > 0 or len(re.findall(r"[^\W\d_]{3,}", unit[:400])) < 7   # not a sentence
        titles = _titles(unit)
        titled = _is_titles(words, unit, titles[1], marks, row, pay)
        if not titled and not pay and len(marks) > 0 and not firm and re.search(r"\d", unit) is not None:   # "Employee: Joby | Basic AED 4,500 | Net AED 7,412.50"
            pay = _is_titles(words, "", [(0, True)], marks, row, False)
        sure = 0 if not (pay or titled) else 2 if _COSTS.search(unit) is not None and re.search(r"\d[ .,]?\d\d", unit) is not None else 3
        shop = sure == 0 and (billed or _SUBJECT.fullmatch(unit) is not None)
        bill = 0 if sure == 3 else 8 if shop and billed and len(marks) == 0 else bill - 1 if bill > 0 else 0
        law = len(marks) == 0 and _public(unit, n > 0 and _SCALE.search(lines[n - 1][1]) is not None)
        units.append((at, unit, sure, row, shop, marks, titles if titled else ("", [], 0, 0), law))
    out: list[tuple[int, int]] = []
    heat, costs, mark, columns, width, other, told = 0, 0, "", [], 0, 0, False
    for n, (at, unit, sure, row, shop, marks, titles, law) in enumerate(units):
        told = law and (heat == 0 or told)   # on a payslip nothing is only the law's
        cells = _cells(unit, mark) if columns else []
        fits = len(columns) > 0 and (len(cells) == width or (len(cells) == other and (other < width or unit[-1:] == mark)))
        others = _others(unit, marks) and (len(units[n - 1][5]) == 0 or "\n\n" in text[at - 2:at]) if fits and n > 0 else False   # "Ville;Pop;Alt": another table
        if sure == 3:
            heat = 15
        elif (shop and not fits) or others:
            heat, columns, fits = 0, [], False
        elif heat > 0:
            heat -= 1
        costs = 6 if sure == 2 else costs - 1 if costs > 0 and not shop else 0
        part = _PART.search(_words(unit)) is not None or re.match(r"\W{0,9}(?:4[2-5]|6[34])\d{1,6}(?!\d)", unit) is not None
        soon = row and any(x[2] == 3 for x in units[n + 1:n + 4]) and not any(x[4] for x in units[n + 1:n + 4])   # "Total brut 3 215,44", and pay is named on the next line
        if titles[1]:
            mark, columns, width, other = titles
        if titles[1] or told:
            continue
        if not (sure > 0 or (heat > 0 and (row or heat > 12)) or (costs > 0 and part) or (soon and not shop)):   # beside the wages of a company, only its contributions
            continue
        if fits:
            found = _decimals(unit) if mark == "," else []
            for k, named in columns:
                cell, start = unit[cells[k][0]:cells[k][1]], cells[k][0]
                whole = _amount(cell, start, 2, True)
                found += whole
                if len(whole) == 0 and _NUMBER.fullmatch(cell) is None:   # "AED 1,800", "2 100 € brut"
                    for x in _AMOUNT.finditer(cell):
                        found += [(start + a, start + b) for a, b in _each(cell, x.start("v"), x.end("v"))]
                    found += [(start + a, start + b) for a, b in _bare(cell)] if named else []
        else:
            found = []
            if re.match(r"EDR[,;|\t]", unit) is not None:   # a bank's file: EDR,000123,30,4500.00,350.00
                bank = _cells(unit, unit[3])
                for a, b in bank[len(bank) - 3:]:
                    found += _amount(unit[a:b], a, 3, True)
            for x in _AMOUNT.finditer(unit):
                found += _each(unit, x.start("v"), x.end("v"))
            if marks:
                found += _row(unit, marks[0])
            elif "," in unit and _COMMAS.fullmatch(unit) is not None:
                cents = _decimals(unit)
                found += cents if len(cents) > 0 else _row(unit, ",")
            elif sure > 0 or part or row:
                found += _bare(unit)
        if heat > 0 and (len(found) > 0 or "\u25a1\u25a1\u25a1" in unit):   # squares: the extension hid something there before
            heat = 13 if heat < 13 else heat
        last = 0
        for a, b in sorted(found, key=lambda x: (x[0], -x[1])):
            if a >= last:
                out.append((at + a, at + b))
                last = b
    return out
