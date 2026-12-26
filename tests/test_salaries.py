"""Amounts of payslips, contracts and lists of salaries (gateway/rules/salaries.py). Every person and amount is invented."""
import time

import pytest

from gateway.pii import detect, redact, salaries


def left(text):
    out = text
    for e in reversed(salaries(text)):
        out = out[:e.start] + "█" + out[e.end:]
    return out


@pytest.mark.parametrize("text,shown", [
    # one sentence
    ("Son salaire net est de 1 450,750 DT par mois.", "Son salaire net est de █ DT par mois."),
    ("Salaire brut mensuel : 2 850,00 €", "Salaire brut mensuel : █ €"),
    ("Gross pay: 4,200.00 USD, net pay: 3,150.00 USD", "Gross pay: █ USD, net pay: █ USD"),
    ("Elle touche 1730 net, lui 1900", "Elle touche █ net, lui █"),
    ("راتبه الأساسي 4500 ريال وبدل السكن 1125 ريال", "راتبه الأساسي █ ريال وبدل السكن █ ريال"),
    ("الراتب الصافي: ١٢٠٠٫٥٠٠ د.ت", "الراتب الصافي: █ د.ت"),
    ("يتقاضى العامل أجرا قدره 850 دينار", "يتقاضى العامل أجرا قدره █ دينار"),
    ("They pay me 3450 a month", "They pay me █ a month"),
    ("Le contrat prévoit 1 800 DT net, prime de l'Aïd 200 DT.", "Le contrat prévoit █ DT net, prime de l'Aïd █ DT."),
    ("Fourchette de salaire 2025-2026 : 1500-1800 DT", "Fourchette de salaire 2025-2026 : █-█ DT"),
    ("Package annuel 54k€, salaire: 1450dt", "Package annuel █€, salaire: █dt"),
    ("راتبي 3 آلاف درهم", "راتبي █ درهم"),
    ('{"name":"Ines","salary":1450,"bonus":200}', '{"name":"Ines","salary":█,"bonus":█}'),
    ("Son salaire est de 1450 DT, loin du SMIG à 528 DT.", "Son salaire est de █ DT, loin du SMIG à █ DT."),
    ("Net à payer\n1650\nLe 28/02/2026", "Net à payer\n█\nLe 28/02/2026"),
    # what a reviewer who had not seen the rules wrote
    ("Bonjour, voici la paie de novembre.\nSonia Mekki 1 450,750\nAnis Trabelsi : 980,25 €", "Bonjour, voici la paie de novembre.\nSonia Mekki █\nAnis Trabelsi : █ €"),
    ("Salaires nov :\nHajer 850\nSkander 1100 + 100 prime", "Salaires nov :\nHajer █\nSkander █ + █ prime"),
    ("Salaire de base 173,33 5,480 949,848", "Salaire de base █ █ █"),
    ("Son salaire est de 1450 ; sa prime de 200", "Son salaire est de █ ; sa prime de █"),
    ("UPDATE employes SET salaire = 1450 WHERE matricule = 204;", "UPDATE employes SET salaire = █ WHERE matricule = 204;"),
    ('{"baseSalary": 4200.5, "net_pay": 3150.40, "year": 2026}', '{"baseSalary": █, "net_pay": █, "year": 2026}'),
    ("<salaireBase>1540.750</salaireBase><netAPayer>1298.330</netAPayer>", "<salaireBase>█</salaireBase><netAPayer>█</netAPayer>"),
    ("Salaire net : -85,300 DT", "Salaire net : -█ DT"),
    ("Rémunération : 38-42k€ selon profil", "Rémunération : █-█€ selon profil"),
    ("ils m'ont mis à 2k5 net", "ils m'ont mis à █ net"),
    ("12,45 € de l'heure + prime panier 6,20 €/jour", "█ € de l'heure + prime panier █ €/jour"),
    ("Votre pension de retraite s'élève à 1 312,77 € par mois", "Votre pension de retraite s'élève à █ € par mois"),
    ("Mme Karoui : prime 80 DT, absence 1 jour", "Mme Karoui : prime █ DT, absence 1 jour"),
    ("WPS SALARY FILE\nEDR,00012345678901,033,30,4500.00,350.00", "WPS SALARY FILE\nEDR,00012345678901,033,30,█,█"),
    ("Please raise Joanna's pay from £2,150 to £2,400", "Please raise Joanna's pay from £█ to £█"),
    ("Net pay for October 2026: 3,150.40", "Net pay for October 2026: █"),
    ("Salary: ₹12,00,000 per annum", "Salary: ₹█ per annum"),
    ("كنتخلص 4200 درهم فالشهر", "كنتخلص █ درهم فالشهر"),
    ("مكافأة نهاية الخدمة: 42,350.00 ريال", "مكافأة نهاية الخدمة: █ ريال"),
    ("الراتب: ١،٢٥٠ دينار، الرقم الوظيفي: 2041", "الراتب: █ دينار، الرقم الوظيفي: 2041"),
    ("Nom;Salaire 2025;Salaire 2026\nDupont;38000;41000", "Nom;Salaire 2025;Salaire 2026\nDupont;█;█"),
    ("Nom\tSal. base\tRet. CNSS\tNet\nGharbi Moh.\t1450\t133\t1137", "Nom\tSal. base\tRet. CNSS\tNet\nGharbi Moh.\t█\t█\t█"),
    # the second one
    ("Bulletin de paie\nBase\t1450\nAvance\t\nPrime\t150\nCNSS\t133\nNet\t1500", "Bulletin de paie\nBase\t█\nAvance\t\nPrime\t█\nCNSS\t█\nNet\t█"),
    ("Remboursement abonnement transport 50 % 42,05\nSalaire de base 1 900,00\nNet à payer 1 702,44 €", "Remboursement abonnement transport 50 % █\nSalaire de base █\nNet à payer █ €"),
    ("Karim, chargé des factures, gagne 1 450 DT", "Karim, chargé des factures, gagne █ DT"),
    ("Il gagne 1 450 DT. La facture STEG est à 312 DT.", "Il gagne █ DT. La facture STEG est à 312 DT."),
    ("Le salaire de Karim (1 450 DT) dépasse le SMIG de 528 DT ; celui de Mona 1 700 DT", "Le salaire de Karim (█ DT) dépasse le SMIG de █ DT ; celui de Mona █ DT"),
    ("employeeId;grossSalary;netSalary\n17;2150;1704", "employeeId;grossSalary;netSalary\n17;█;█"),
    ("Salaires :\n- Ali : 1450\n2. كريم 1320\nRim 1190 26 jours", "Salaires :\n- Ali : █\n2. كريم █\nRim █ 26 jours"),
    ("Samir : 1200, Olfa : 1350 ce sont les nets", "Samir : █, Olfa : █ ce sont les nets"),
    ("م;الاسم;الأساسي;السكن;النقل;الإجمالي\n1;سالم الحربي;4500;1125;400;6025", "م;الاسم;الأساسي;السكن;النقل;الإجمالي\n1;سالم الحربي;█;█;█;█"),
    ("DAS CNAS\nNom | Prénom | T1 | T2 | Total annuel\nBOUALEM | Riad | 135000,00 | 142500 | 277500", "DAS CNAS\nNom | Prénom | T1 | T2 | Total annuel\nBOUALEM | Riad | █ | █ | █"),
    ("Il est payé 1450 DT, elle est payée 1 320 DT", "Il est payé █ DT, elle est payée █ DT"),
    ("EDR,00012345678901,033,AE12 0330 0000,30,7500.00,850.00", "EDR,00012345678901,033,AE12 0330 0000,30,█,█"),
    ("<Brut>2654.30</Brut><NetAPayer>2071.88</NetAPayer>", "<Brut>█</Brut><NetAPayer>█</NetAPayer>"),
    ("الراتب بين 10000 و12000", "الراتب بين █ و█"),
    ("Net payé en euros1 384,95", "Net payé en euros█"),
    # the third one
    ("Nom;Service;Brut;Net\nTrabelsi;Service fournisseurs;2100;1700\nAyari;Production;1900;1500", "Nom;Service;Brut;Net\nTrabelsi;Service fournisseurs;█;█\nAyari;Production;█;█"),
    ("Salaires : Ali 1985, Mourad 2015", "Salaires : Ali █, Mourad █"),
    ("Salaires :\n[NAME_KQT1] 1450\n**Ali** : 1450\n1450 Ali", "Salaires :\n[NAME_KQT1] █\n**Ali** : █\n█ Ali"),
    ("Le barème change en 2026. Hanen gagne 1450 DT, le barème ne la touche pas.", "Le barème change en 2026. Hanen gagne █ DT, le barème ne la touche pas."),
    ("Elle est payée au SMIG plus 200 DT de prime", "Elle est payée au SMIG plus █ DT de prime"),
    ("Il gagne 1450,5 et elle, 1200\nSami 1500", "Il gagne █ et elle, █\nSami █"),
    ("Nom\tSalaire brut annuel\tNet\nTrabelsi Mehdi\t98452.117\t22450.750", "Nom\tSalaire brut annuel\tNet\nTrabelsi Mehdi\t█\t█"),
    ("Elle touche 14,20 € net de l'heure", "Elle touche █ € net de l'heure"),
    ("Basic 3000\nHRA 1500\nNet 4500", "Basic █\nHRA █\nNet █"),
    ("Net : 1650 DT\nBrut : 2010 DT", "Net : █ DT\nBrut : █ DT"),
    ("Employé;Montant viré\nAli;1450\nSana;1320", "Employé;Montant viré\nAli;█\nSana;█"),
    ("سلفة للموظف بقيمة 300 دينار", "سلفة للموظف بقيمة █ دينار"),
    ("Compensation: 95,000 USD", "Compensation: █ USD"),
    ("Salario bruto 2.150,00 €; Bruttogehalt: 3.900 € monatlich", "Salario bruto █ €; Bruttogehalt: █ € monatlich"),
    ('{"baseSalary": 4200.5, "net_pay": 3150.40, "year": 2026}', '{"baseSalary": █, "net_pay": █, "year": 2026}'),
    ("Rubrique 1000 Salaire de base 1850", "Rubrique 1000 Salaire de base █"),
    ("Salaires nov :\nAli 1200\n\nStock :\nvis 1200\nclous 850", "Salaires nov :\nAli █\n\nStock :\nvis 1200\nclous 850"),
    # the fourth one
    ("Nom\tNet à payer\nRim\t1174.5899999999999", "Nom\tNet à payer\nRim\t█"),   # what a sheet works out
    ('{"net_salary": 1702.3333333333333}', '{"net_salary": █}'),
    ("Brut 1550,000 - 150,040 = net 1399,960", "Brut █ - █ = net █"),
    ("Employee: Joby Varghese | Basic AED 4,500 | HRA AED 2,000 | Net AED 7,412.50", "Employee: Joby Varghese | Basic AED █ | HRA AED █ | Net AED █"),
    ("30/11/2026;PAIE;640100;Salaires bruts;18450,500", "30/11/2026;PAIE;640100;Salaires bruts;█"),
    ("641100   Salaires bruts 18450,500", "641100   Salaires bruts █"),
    ("Nom;GSM;Salaire\nRim;98452117;1450", "Nom;GSM;Salaire\nRim;98452117;█"),
    ("Nom;Avance\nRim;300", "Nom;Avance\nRim;█"),
    ("Avances du mois :\nRim 300\nFathi 150", "Avances du mois :\nRim █\nFathi █"),
    ("Rim prime 200 DT, Fathi avance 150 DT", "Rim prime █ DT, Fathi avance █ DT"),
    ("Pour un salarié avec un brut de 2 200 DT, quelle CNSS ?", "Pour un salarié avec un brut de █ DT, quelle CNSS ?"),
    ("Sal. base : 1200", "Sal. base : █"),
    ("TOTAL GAINS 2 350,00\nNET 1 838,00", "TOTAL GAINS █\nNET █"),
    ("Augmentations 2027 :\nHatem passe de 1 300 à 1 450 DT", "Augmentations 2027 :\nHatem passe de █ à █ DT"),
    ("Raise: Amal from 3,000 to 3,400", "Raise: Amal from █ to █"),
    ("Rim (comptable) : 1 450 DT/mois", "Rim (comptable) : █ DT/mois"),
    ("I currently make $85k", "I currently make $█"),
    ("I was only paid 1,950 this month", "I was only paid █ this month"),
    ("الصالير ديالي 6000 درهم", "الصالير ديالي █ درهم"),
    ("خلصني 45 دينار في النهار", "خلصني █ دينار في النهار"),
    # the fifth one
    ("Gross: 12,500 AED; Net: 9,874 AED", "Gross: █ AED; Net: █ AED"),
    ("Basic 4,500 AED, Housing 1,500 AED, Total 6,000 AED", "Basic █ AED, Housing █ AED, Total █ AED"),
    ("Nom\tSalaire\nRita\t120,000,000.00\nJad\t0.00", "Nom\tSalaire\nRita\t█\nJad\t█"),   # Lebanese pounds
    ("They offered me 62k, he's on £52k now", "They offered me █, he's on £█ now"),
    ("my paycheck of 684.15", "my paycheck of █"),
    ("mon patron ma mis 1 398€ sur la fiche", "mon patron ma mis █€ sur la fiche"),
    ("Le directeur prend 4 200", "Le directeur prend █"),
    ("n5allas 950 dinar, kayt5alsouni 4500 dh", "n5allas █ dinar, kayt5alsouni █ dh"),
    ("خدام بـ 45000 دينار شهريا", "خدام بـ █ دينار شهريا"),
    ("بتاخد 3500 في الشهر", "بتاخد █ في الشهر"),
    ("Pay in this employment: 31,240.00", "Pay in this employment: █"),
    ("On augmente tout le monde : Lucie 1 940 → 1 998,20", "On augmente tout le monde : Lucie █ → █"),
    # the sixth one
    ("Nom\tSalaire du mois\nNadia Khelifi\t1450", "Nom\tSalaire du mois\nNadia Khelifi\t█"),
    ("Nom | Brut du mois | Net du mois\nNadia Khelifi | 1 450,500 | 1 287,345", "Nom | Brut du mois | Net du mois\nNadia Khelifi | █ | █"),
    ("Employee\tSalary per month\tSalary per year\nJoby\t3000\t36000", "Employee\tSalary per month\tSalary per year\nJoby\t█\t█"),
    ("N° assuré\tNom\t1er mois\t2ème mois\t3ème mois\n1\tRim\t1230\t1230\t1310", "N° assuré\tNom\t1er mois\t2ème mois\t3ème mois\n1\tRim\t█\t█\t█"),
    ("Nom\tJours payés\tNet\nRim\t26\t1287", "Nom\tJours payés\tNet\nRim\t26\t█"),
    ("Paie\nNet du mois\t1287\nPrime de service\t150\nPrime de poste : 150", "Paie\nNet du mois\t█\nPrime de service\t█\nPrime de poste : █"),
    ("Name : Basic ; Allowances ; Net ;\nJoseph ; 2500 ; 800 ; 3300 ;", "Name : Basic ; Allowances ; Net ;\nJoseph ; █ ; █ ; █ ;"),   # a title fewer than columns
    ("Nom;Brut;Net;\nRim;1450;1287;\nAli;1300;1150", "Nom;Brut;Net;\nRim;█;█;\nAli;█;█"),
    ("31/03/2026\t640000\tSalaires mars\t12500.5\n31/03/2026\t453000\tCNSS\t2383.7", "31/03/2026\t640000\tSalaires mars\t█\n31/03/2026\t453000\tCNSS\t█"),
    ("Revenu imposable : 21 480,300\nMontant net servi : 19 575,450", "Revenu imposable : █\nMontant net servi : █"),
    ("Le net de Mme Khelifi est de 1 287,345", "Le net de Mme Khelifi est de █"),
    ("Son brut passe de 2 450 € à 2 620 €", "Son brut passe de █ € à █ €"),
    ("Rania aura 1 450 DT, Brian Walsh commission $4,310", "Rania aura █ DT, Brian Walsh commission $█"),
    ("نشدّ 950 دينار في الشهر", "نشدّ █ دينار في الشهر"),
    ("nched 1100 dinar", "nched █ dinar"),
    ("Ouvriers du chantier semaine 23 :\nTaoufik 6 jours x 45 = 270", "Ouvriers du chantier semaine 23 :\nTaoufik 6 jours x █ = █"),
    ("300 dinars par mois à la stagiaire Eya", "█ dinars par mois à la stagiaire Eya"),
    # the seventh one
    ("Employee\tBasic\tNet\nBilal\tAED 1,800\tAED 2,400", "Employee\tBasic\tNet\nBilal\tAED █\tAED █"),   # more than a number in the cell
    ("Nom\tNet\nRim\t1450 د.ت\nAli\tKD 650\nSami\t38 K€\nMona\t2 100 € brut\nLina\t**1 160,300**", "Nom\tNet\nRim\t█ د.ت\nAli\tKD █\nSami\t█€\nMona\t█ € brut\nLina\t**█**"),
    ("Salaires novembre\nRim\t650\nNader\t1450\nOlfa\t520", "Salaires novembre\nRim\t█\nNader\t█\nOlfa\t█"),   # no codes of accounts
    ("Basic Salary\t4500\tLoan\t250", "Basic Salary\t█\tLoan\t█"),
    ("Salaires\nSalaires mars\t640000\t12500", "Salaires\nSalaires mars\t640000\t█"),
    ("Salaire net : 1450\nAcompte : 300", "Salaire net : █\nAcompte : █"),   # "compte" is no word in it
    ("Net salary paid: 1450\nUniform: 300", "Net salary paid: █\nUniform: █"),
    ("راتب أساسي : 4800\nبدل طعام : 300", "راتب أساسي : █\nبدل طعام : █"),
    ("Solde de tout compte : 4020", "Solde de tout compte : █"),
    ("Nom\tMois 1\tMois 2\tMois 3\tTotal trimestre\nRim\t1230\t1230\t1310\t3770", "Nom\tMois 1\tMois 2\tMois 3\tTotal trimestre\nRim\t█\t█\t█\t█"),
    ("Nom;Sal. Poste;Mobile allowance;Total mois;Taux hor.\nRim;1230;50;1280;7", "Nom;Sal. Poste;Mobile allowance;Total mois;Taux hor.\nRim;█;█;█;7"),
    ("Employee;Overtime hours;Rate/hour;Total due\nKate;12;28.50;2280.00", "Employee;Overtime hours;Rate/hour;Total due\nKate;12;█;█"),
    ("Ouvrier;Nb jours;Prix/jour;Avance;Reste à payer\nHassen;22;35,000;200,000;570,000", "Ouvrier;Nb jours;Prix/jour;Avance;Reste à payer\nHassen;22;█;█;█"),
    ("Salaires novembre\nSonia\t850\tM", "Salaires novembre\nSonia\t█\tM"),   # one cell, not "850 M"
    ("Il a un net de 1 000 DT, brut 1800, CNSS 165,24, imposable 1634,76, net 1398,2", "Il a un net de █ DT, brut █, CNSS █, imposable █, net █"),
    ("J'ai payé Mongi 575 dt", "J'ai payé Mongi █ dt"),
    # the eighth one
    ("Je suis payé 1 500 DT par mois, on lui verse 950 DT par mois", "Je suis payé █ DT par mois, on lui verse █ DT par mois"),
    ("Pourquoi le net de son salarié est passé de 1 120,450 à 1 087,300 DT ?", "Pourquoi le net de son salarié est passé de █ à █ DT ?"),
    ("I am paid 1,900 euros a month", "I am paid █ euros a month"),
    ("14 € net de l'heure", "█ € net de l'heure"),
    ("Montant net social : 1 811,68", "Montant net social : █"),
    ("prime de Noël 200 €, prime d'assiduité 60,000 DT", "prime de Noël █ €, prime d'assiduité █ DT"),
    ("Indemnité de stage : 300 DT", "Indemnité de stage : █ DT"),
    ("نخدم بـ 850 دينار في الشهر", "نخدم بـ █ دينار في الشهر"),
    ("دخلي 7000 ريال شهريا", "دخلي █ ريال شهريا"),
    ("The employee is at $64k and asked for $75k", "The employee is at $█ and asked for $█"),
    ("zid Mehdi 100 dt prime", "zid Mehdi █ dt prime"),
    # the ninth one
    ("Nets à payer 11/2026\n- Slim Karoui : 1 249,355", "Nets à payer 11/2026\n- Slim Karoui : █"),
    ("Nom;Nets à payer\nRim;1287", "Nom;Nets à payer\nRim;█"),
    ("Salaire moyen des 12 derniers mois : 2 640,00 €", "Salaire moyen des 12 derniers mois : █ €"),   # one person's, when they leave
    ("Nom\tHeures\tTaux\tBrut\nLeroy Damien\t151,67\t14,20\t2 153,71", "Nom\tHeures\tTaux\tBrut\nLeroy Damien\t151,67\t█\t█"),
    ("00001| Nom;Salaire brut;Net\n00002| Trigui;1300;1145", "00001| Nom;Salaire brut;Net\n00002| Trigui;█;█"),   # as coding agents print a file
    ("     1\tNom;Salaire brut;Net\n     2\tTrigui;1300;1145", "     1\tNom;Salaire brut;Net\n     2\tTrigui;█;█"),
    ("Gross 3,700, deductions 150, net 3,550", "Gross █, deductions █, net █"),
    ("EDR\tAE12\t2026-11-01\t30\t9500\t750\t0", "EDR\tAE12\t2026-11-01\t30\t█\t█\t0"),
    ("Cotisation CNSS de Slim Karoui : 1 600,000 x 9,68 %", "Cotisation CNSS de Slim Karoui : █ x 9,68 %"),
    ("Salarié|Janvier|Février\nAli|1210|1268", "Salarié|Janvier|Février\nAli|█|█"),
    ("Tableau des augmentations : Hicham 4 800 → 5 040", "Tableau des augmentations : Hicham █ → █"),
    ("Le virement de Karim Chebbi pour novembre, c'est 1 875,000", "Le virement de Karim Chebbi pour novembre, c'est █"),
    # the tenth one, about safety: beside a person's pay the wage of the law goes too
    ("BULLETIN DE PAIE\nPlafond S.S. 3 925,00 Net imposable 2 610,44 Net payé 2 480,12", "BULLETIN DE PAIE\nPlafond S.S. █ Net imposable █ Net payé █"),
    ("Plafond SS\t3 925,00\tSalaire brut\t3 200,00\tNet\t2 610,44", "Plafond SS\t█\tSalaire brut\t█\tNet\t█"),
    ("Le SMIG est de 528,320 DT et Karim touche 1 450,750 DT", "Le SMIG est de █ DT et Karim touche █ DT"),
    ("The average salary in Qatar is $3,100 but Omar earns $4,250", "The average salary in Qatar is $█ but Omar earns $█"),
    ("متوسط الرواتب في قطر 3000 ريال لكن راتب سالم 7500 ريال", "متوسط الرواتب في قطر █ ريال لكن راتب سالم █ ريال"),
    # and the eleventh: in doubt the amount is a person's
    ("Son salaire moyen est de 2 410 €", "Son salaire moyen est de █ €"),
    ("Le salaire moyen de référence est de 2 410,50 €", "Le salaire moyen de référence est de █ €"),
    ("متوسط راتب سالم 7500 درهم", "متوسط راتب سالم █ درهم"),
    ("Elle est payée 1,2 fois le SMIC : 2 187,64 €", "Elle est payée 1,2 fois le SMIC : █ €"),
    ("Salaire : plus que le SMIC, 1 910 €", "Salaire : plus que le SMIC, █ €"),
    ("Her pay is above the minimum wage: $2,400", "Her pay is above the minimum wage: $█"),
    ("راتبي أكثر من الحد الأدنى للأجور: 2350 دينار", "راتبي أكثر من الحد الأدنى للأجور: █ دينار"),
    ("The minimum wage is $15 an hour while Omar earns $2,400 a month", "The minimum wage is $█ an hour while Omar earns $█ a month"),
    ("SMIC 2026 et salaire de Yanis 2 467,89 €", "SMIC 2026 et salaire de Yanis █ €"),
    ("BULLETIN DE PAIE\nVieillesse plafond\t2 815,40\t6,90\t194,26", "BULLETIN DE PAIE\nVieillesse plafond\t█\t█\t█"),
    ("BULLETIN DE PAIE\nPlafond S.S. 3 925,00 2 815,40 2 201,77", "BULLETIN DE PAIE\nPlafond S.S. █ █ █"),
    ("Salaires : SMIG 528,320 DT et 1 450 DT pour Karim", "Salaires : SMIG █ DT et █ DT pour Karim"),
    ("BULLETIN DE PAIE\nTranche IRPP 26 % | Retenue | 214,330", "BULLETIN DE PAIE\nTranche IRPP 26 % | Retenue | █"),
    ("Payslip\nNI threshold 1,048.00 | Earnings 2,960.00", "Payslip\nNI threshold █ | Earnings █"),
    ("SMIG=528,320;BASE=1450,000;NET=1187,310", "SMIG=█;BASE=█;NET=█"),
    # the twelfth: a contract at the SMIG, a share of it, two numbers side by side
    ("Nom;Contrat;Brut;Net\nHatem Ayari;SMIC;1 950,00;1 552,30", "Nom;Contrat;Brut;Net\nHatem Ayari;SMIC;█;█"),
    ("BULLETIN DE PAIE\nIRPP (barème) : 142,310", "BULLETIN DE PAIE\nIRPP (barème) : █"),
    ("Calcule l'IRPP au barème pour 23 400 DT de salaire annuel", "Calcule l'IRPP au barème pour █ DT de salaire annuel"),
    ("43 % du SMIC = 783,90 €", "43 % du SMIC = █ €"),
    ("Julien Petit (SMIC) : 1 850,00 €", "Julien Petit (SMIC) : █ €"),
    ("SMIC : 1 480,20 € net pour Julien", "SMIC : █ € net pour Julien"),
    ("Votre salaire minimum garanti est de 2 400 € brut.", "Votre salaire minimum garanti est de █ € brut."),
    ("Barème IRPP 26 % ; net 1 450,750", "Barème IRPP 26 % ; net █"),
    ("Salaires : Rim Zouari,1450.75,1187.31", "Salaires : Rim Zouari,█,█"),
    ("Salaires de novembre : Amine 1200, Olfa 1350, Hatem 1480", "Salaires de novembre : Amine █, Olfa █, Hatem █"),
    # the thirteenth: what the law says opens a list, or stands beside a person with no word of pay
    ("Salaire minimum légal : 528,320 DT\nSami Zaier : 780,000 DT\nRim Dridi : 910,500 DT", "Salaire minimum légal : 528,320 DT\nSami Zaier : █ DT\nRim Dridi : █ DT"),
    ("Le SMIG est de 528,320 DT.\nNos ouvriers : Fethi 560,000, Olfa 720,000", "Le SMIG est de 528,320 DT.\nNos ouvriers : Fethi █, Olfa █"),
    ("Salaire minimum légal non respecté pour Sami : 480 DT", "Salaire minimum légal non respecté pour Sami : █ DT"),
    ("الحد الأدنى للأجور 7000 جنيه، احمد 9000", "الحد الأدنى للأجور █ جنيه، احمد █"),
    ("Emp;Minimum wage;Gross;Net\nRavi;1,000;1,300;1,250", "Emp;Minimum wage;Gross;Net\nRavi;█;█;█"),
    ("Collaborateur;Brut;Net\nRavi Nair;1300.50;1200.50", "Collaborateur;Brut;Net\nRavi Nair;█;█"),
    ("Deux fois le SMIC, 3 603,60 €", "Deux fois le SMIC, █ €"),
    # the fourteenth: the heading of a payroll, the declaration of three months, rows and columns the other way round
    ("Paie 2026\nSami Trablou : 850,000", "Paie 2026\nSami Trablou : █"),
    ("État de paie 2026-11\nNom;Montant\nSami Trablou;850,000", "État de paie 2026-11\nNom;Montant\nSami Trablou;█"),
    ("Matricule;Nom;Octobre;Novembre;Total\n12;Sami Trablou;850,000;860,000;1 710,000", "Matricule;Nom;Octobre;Novembre;Total\n12;Sami Trablou;█;█;█"),
    ("الموظف\tجانفي\tفيفري\nسامي\t850\t860", "الموظف\tجانفي\tفيفري\nسامي\t█\t█"),
    ("Déclaration CNSS T4 2026\nTRABLOU SAMI : 2 610,000", "Déclaration CNSS T4 2026\nTRABLOU SAMI : █"),
    (";Octobre;Novembre\nBrut;850,000;850,000\nCNSS;82,280;82,280\nNet;742,300;742,300", ";Octobre;Novembre\nBrut;█;█\nCNSS;█;█\nNet;█;█"),
    ("Nom;Prénom;Montant viré\nTrablou;Sami;742,300", "Nom;Prénom;Montant viré\nTrablou;Sami;█"),
    ("SMIC horaire : 12,02 €\nTaux horaire : 14,20 €", "SMIC horaire : 12,02 €\nTaux horaire : █ €"),
    ("Barème IRPP 2026 : revenu annuel 18 640 DT, quel taux ?", "Barème IRPP 2026 : revenu annuel █ DT, quel taux ?"),
    ("SMIC 1 823,03 €, en CDI 1 950 € brut", "SMIC █ €, en CDI █ € brut"),
    ("Le SMIG est de 528 DT.\nEn Octobre : 640 DT net", "Le SMIG est de 528 DT.\nEn Octobre : █ DT net"),
    # the fifteenth
    ("| Rubrique | Montant |\n|---|---|\n| Brut | 2150,000 |\n| Retenues | 530,284 |\n| Net | 1619,716 |", "| Rubrique | Montant |\n|---|---|\n| Brut | █ |\n| Retenues | █ |\n| Net | █ |"),
    ("Basic : 4500\nHousing : 800\nTransport : 300\nNet : 5600", "Basic : █\nHousing : █\nTransport : █\nNet : █"),
    ("Merci de faire la fiche de Omar, brut 1 350", "Merci de faire la fiche de Omar, brut █"),
    ("Rim : base 1 700, prime 80, transport 60", "Rim : base █, prime █, transport █"),
    ("كريم: الأساسي 8200، البدلات 1100، الصافي 8480", "كريم: الأساسي █، البدلات █، الصافي █"),
    ("Net avant impôt : 2 223,00 €", "Net avant impôt : █ €"),
    ('[{"nom":"Saidi","brut":1400,"net":1120}]', '[{"nom":"Saidi","brut":█,"net":█}]'),
    ("Salarié;Oct;Nov;Déc\nSaidi;1400;1410;1420", "Salarié;Oct;Nov;Déc\nSaidi;█;█;█"),
    ("Matricule;Nom;01/2026;02/2026\n12;Saidi;1400;1410", "Matricule;Nom;01/2026;02/2026\n12;Saidi;█;█"),
    ("Prêts au personnel\nNom ; Montant prêt ; Mensualité\nSaidi ; 3 000,000 ; 250,000", "Prêts au personnel\nNom ; Montant prêt ; Mensualité\nSaidi ; █ ; █"),
    ("Employé;Prêt;Mensualité;Reste dû\nSaidi;3000;250;1750", "Employé;Prêt;Mensualité;Reste dû\nSaidi;█;█;█"),
    ("Je suis au SMIC à 1 480 € net", "Je suis au SMIC à █ € net"),
    ("He is on minimum wage at £1,983.80 a month", "He is on minimum wage at £█ a month"),
    ("Salaires de novembre :\nRim Zouari,1450.75,1187.31\nSami Jlassi,1450,1187", "Salaires de novembre :\nRim Zouari,█,█\nSami Jlassi,█"),
    ("Salaires de novembre :\n1042,1850.50,1497.32", "Salaires de novembre :\n1042,█,█"),
    ("Salaires novembre\r\n1001,Rim Zouari,1450.75,1187.31\r\n", "Salaires novembre\r\n1001,Rim Zouari,█,█\r\n"),   # a file of Windows, without titles
    ("Salaires novembre\n1001,\"Zouari, Rim\",1450.75,1187.31", "Salaires novembre\n1001,\"Zouari, Rim\",█,█"),
    ("Il est payé au-dessus du SMIC : 2 050 € brut", "Il est payé au-dessus du SMIC : █ € brut"),
    ("Barème IRPP | 26 % | Net à payer | 1 450", "Barème IRPP | 26 % | Net à payer | █"),
    ("Le SMIG : 528,320 DT pour 48 h et 448,238 DT pour 40 h, mon salaire est de 900 DT", "Le SMIG : █ DT pour 48 h et █ DT pour 40 h, mon salaire est de █ DT"),
    ("Nom;Net\rRim;1200\rAli;1300", "Nom;Net\rRim;█\rAli;█"),   # an old file of a Mac
    ("P60: total pay for the year £31,240.00, tax deducted £3,732.40", "P60: total pay for the year £█, tax deducted £█"),
    ("الشهريات: سامي 1100، نجلاء 1250", "الشهريات: سامي █، نجلاء █"),
    ("Basic 4,500\nAllowances 800\nDeductions 300\nNet 5,000", "Basic █\nAllowances █\nDeductions █\nNet █"),
    # a payslip: the word stands on the first line only
    ("BULLETIN DE PAIE\nBase\t1200,000\nPrime de rendement\t150,000\nRetenue CNSS\t123,930\nNet à payer\t1 105,420",
     "BULLETIN DE PAIE\nBase\t█\nPrime de rendement\t█\nRetenue CNSS\t█\nNet à payer\t█"),
    # tables: the title of the column says it
    ("Matricule;Nom;Net\n1042;Salah Ferjani;1450\n1043;Ines Mabrouk;980", "Matricule;Nom;Net\n1042;Salah Ferjani;█\n1043;Ines Mabrouk;█"),
    ('الموظف,رقم الحساب,صافي الدفعة\nهيا المطوع,55528444977,"12,000"\nطلال الرشيدي,4329798476,420',
     'الموظف,رقم الحساب,صافي الدفعة\nهيا المطوع,55528444977,"█"\nطلال الرشيدي,4329798476,█'),
])
def test_amounts_of_pay_are_found(text, shown):
    assert left(text) == shown


@pytest.mark.parametrize("text", [
    "Le SMIG régime 48 heures est de 528,320 DT.",                                       # everybody's
    "الحد الأدنى للأجر هو 17,10 درهم للساعة",
    "Le salaire est versé le 28 de chaque mois, article 1024 du code.",
    "Taux de cotisation salariale : 9,18 % en 2026",
    "La paie de mars 2026 est prête, 12 salariés, 35 heures.",
    "Facture n° 2026-118 : 1 450,000 DT, TVA 19 %",                                       # an amount, no pay
    "Prix du téléphone : 1200 DT",
    "Poids net 250 g, poids brut 300 g",
    "Il paie 45 DT de parking",
    "Net income rose to 4,200 million in 2024",
    "سعر الكيلو 3500 دينار",
    "سيارة الأجرة تكلف 3500 دينار",
    "صعد الألبوم إلى المرتبة 200 في القائمة",
    "وفي العام 1908 أجري سباق 3000 متر",
    "Prix : 1 200 € net de TVA",
    "Marge brute 45 000 €, résultat net 12 500 €",
    "net 30 days, invoice 1200",
    "Facture n° 884\nTotal HT 1 200,000 DT\nNet à payer 1 428,000 DT",
    "La fiche de paie est prête.\n\nFacture fournisseur n° 884 : 1 240,000 DT",
    "Logiciel de paie : à partir de 9 € par bulletin, 35 € par mois",
    "Le barème IRPP prévoit 0 % jusqu'à 5 000 DT, 15 % de 5 000 à 10 000 DT.",
    "Le salaire médian était de 2 183 € net par mois en 2023.",
    "احتج 300 عامل للمطالبة بزيادة الأجور بنسبة 7%",
    "421 Personnel, rémunérations dues",
    "Le net à payer de la facture 552 est de 1 870,000 DT.",
    "Notre cabinet facture 12 € par bulletin de paie, minimum 20 bulletins.",
    "Mon voisin paie 650 DT de loyer",
    "Le PSG gagne 3-1 devant 48 000 spectateurs",
    "أجرة الشحن 120 دينار",
    "Tranche IRPP : de 5 000 à 10 000 DT",
    "Net du poisson 850 g, brut 1 000 g, prix 14,90 €",
    "CA net : 120 000 €, résultat brut 45 000 €",
    "Salaire moyen en France : 2 735 €",
    "INVOICE #4431 Subtotal $1,240.00 Tax $99.20 Gross $1,339.20 Net 30 days",
    "We gained 1200 followers and earned 350 stars on GitHub",
    "Assurance auto : prime annuelle 642 €, franchise 300 €",
    "Avances clients : 12 500 DT",
    "Le salaire moyen en Tunisie est de 1 430 DT",
    "The minimum wage rises to £12.71 in April.",
    "Le salaire minimum en Allemagne : 13,90 € de l'heure en 2026.",
    "Le SMIC est à 1 823,03 € brut par mois.",
    "SMAG journalier : 20,320 dinars.",
    "Nom;janvier;février\nHôtel Azur;1200;1300",
    "Nom du client;Janvier;Février\nHôtel Azur;1200;1300",
    "Poids (kg);A;B\nBrut;1250;1400\nNet;1180;1320",
    "Résultat net avant impôt : 48 000,000",
    "Produit;Octobre;Novembre\nHuile;850,000;910,000",
    "Je paie 2 000 DT de loyer.",
    "Le SMIC est de 1 801,80 € brut soit 1 426,30 € net.",
    "SMIC horaire brut : 12,02 € ; SMIC mensuel : 1 823,03 €.",
    "Saviez-vous que le SMIG est de 528,320 DT ?",
    "Le salaire moyen en Tunisie était de 924 DT en 2022 selon l'INS.",
    "The statutory minimum wage in Qatar is QAR 1,000 per month.",
    "ابتداء من يوليوز 2025 الحد الأدنى للأجر هو 17,10 درهم للساعة، وسقف الاشتراك في الصندوق 6000 درهم",
    "Barème IRPP : jusqu'à 11 497 € : 0 %",
    "الحد الأدنى للأجور في السعودية 4000 ريال",
    "Loyer : 1 800 DT par mois, augmentation de 5 %",
    "Actif;Brut;Amortissements;Net N\nMatériel;45000;12000;33000",
    "Ouvrier;Pièces;Rebuts;Rendement\nHassen;1 240;12;99,0",
    "Prix net : 129,90 €. Prix brut : 155,88 €. Livraison offerte dès 50 €.",
    "La prime annuelle du contrat multirisque n° 445812 est de 1 890 €, échéance au 1er janvier.",
    "Honoraires : établissement de 12 bulletins de paie à 15 € l'unité = 180 € HT",
    "Quel est le barème IRPP tunisien 2026 ? de 0 à 5 000 : 0 %, de 5 000 à 10 000 : 15 %",
    "Examen de paie : 40 questions, 2 heures",
    "Employé\tLun\tMar\tTotal\nRémi\t7\t7\t35",
    "Prime énergie : 4 000 €, devis 11 800 €",
    "colonne Net en largeur 120 px",
    "def net(gross, rate=0.0918): return round(gross * (1 - rate), 3)  # test: net(1000) == 908.2",
    "CREATE TABLE salary (name VARCHAR(255), amount INT)",
    "Salary report exported: 214 rows, 12 columns, 384 KB",
    "Paie de décembre 2025",
])
def test_other_numbers_stay(text):
    assert left(text) == text


def test_the_wages_of_a_company_are_one_line_of_its_accounts():
    text = "Achats 640 000,000\nSalaires et traitements 312 450,000\nDotations aux amortissements 41 000,000\nRésultat net 98 350,000"
    assert left(text) == text.replace("312 450,000", "█")


def test_rows_without_an_amount_do_not_end_a_table():
    rows = "".join(f"\n{i};Nom{i};{'' if i % 3 else 1000 + i}" for i in range(1, 13))
    assert left("Matricule;Nom;Net" + rows).count("█") == 4


def test_a_new_subject_ends_it():
    text = "Salaire de base : 1 200,000\n\nBonjour,\nVoici le devis.\nMerci de le lire.\nCarrelage : 640,000"
    assert left(text) == text.replace("1 200,000", "█")


def test_off_unless_asked(monkeypatch):
    text = "Salaire net de Mme Ines Mabrouk (tél. 98 452 117) : 1 450,750 DT"
    monkeypatch.delenv("HIDE_SALARIES", raising=False)
    assert "AMOUNT" not in {e.type for e in detect(text)}
    monkeypatch.setenv("HIDE_SALARIES", "1")
    found = detect(text)
    assert [e.value for e in found if e.type == "AMOUNT"] == ["1 450,750"]
    assert {"PER", "PHONE"} <= {e.type for e in found}


@pytest.mark.parametrize("value,hidden", [("1", True), ("true", True), ("YES", True), (" on ", True), ("oui", True), ("0", False), ("false", False), ("non", False), ("", False)])
def test_the_switch_reads_true_as_well_as_1(monkeypatch, value, hidden):
    monkeypatch.setenv("HIDE_SALARIES", value)
    assert any(e.type == "AMOUNT" for e in detect("Salaire net : 1 450,750 DT")) == hidden


def test_the_switch_uncovers_nothing(monkeypatch):
    """Where a number rule and an amount want the same figures, all of them are hidden."""
    for text in ("Paie de Mme Rekik, 22 avenue Habib Bourguiba 1001 Tunis : 1 450 DT", "salaire: %6D%6F%75%6E%61%40mail.tn 1450.500", "%6D%6F%75%6E%61%40mail.tn.c2FsYWlyZSBuZXQgMTQ1MCw1MDAgRFQ= salaire 1450.500"):
        monkeypatch.setenv("HIDE_SALARIES", "0")
        before = {i for e in detect(text) for i in range(e.start, e.end)}
        monkeypatch.setenv("HIDE_SALARIES", "1")
        assert before < {i for e in detect(text) for i in range(e.start, e.end)}
    text = "Nom\tBase\tCNSS\tNet\nFerjani Salah\t1045.250\t150.000\t1286.608\nMabrouk Ines\t98452117\t120,5\t2 100"
    hidden = {}
    for value in ("0", "1"):
        monkeypatch.setenv("HIDE_SALARIES", value)
        spans = [(e.start, e.end) for e in detect(text)]
        assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:]))
        hidden[value] = {i for s, e in spans for i in range(s, e) if text[i].isalnum()}
    assert hidden["0"] < hidden["1"]


def test_a_pasted_payroll_table_is_hidden_cell_by_cell(monkeypatch):
    """The titles of the columns name the CIN and the staff number, and the amounts take only what is left."""
    text = "Matricule\tNom\tCIN\tMot de passe\tSalaire net\n101\tInes Mabrouk\t08452196\tsoleil\t1450,750\n102\tKarim Haddad\t07451236\tpalmier\t2100,000"
    for value, amounts in (("0", []), ("1", ["1450,750", "2100,000"])):
        monkeypatch.setenv("HIDE_SALARIES", value)
        found = detect(text)
        assert [e.value for e in found if e.type == "AMOUNT"] == amounts
        assert [(e.type, e.value) for e in found if e.type != "AMOUNT"] == [
            ("STAFFID", "101"), ("PER", "Ines Mabrouk"), ("NATID", "08452196"), ("SECRET", "soleil"),
            ("STAFFID", "102"), ("PER", "Karim Haddad"), ("NATID", "07451236"), ("SECRET", "palmier")]


def test_an_address_that_begins_in_the_amount_goes_too(monkeypatch):
    """"½" is one character of the text and three of what the rules read: the amount takes it, and the rest of the address still goes."""
    monkeypatch.setenv("HIDE_SALARIES", "1")
    text = "Salaire 1450½@mail.tn"
    masked, mapping = redact(text)
    assert "mail" not in masked
    for tag, value in mapping.items():
        masked = masked.replace(tag, value)
    assert masked == text


def test_long_texts_take_no_time():
    for text in ("salaire 1 200,000 " * 6000, "net " * 25000, "paie\n" + "1 " * 50000, "salaire;" * 12000, 'net,"' * 20000, "Net\t" * 20000 + "\n" + "1200\t" * 20000,
                 "Salaire\t" + "_" * 100000, "salaire 1" + " 123" * 25000, "salaire compte" + " " * 50000 + " 1200 a" * 7000, '{"salary":1200,' * 7000,
                 "salaire\t1" + " " * 100000 + "x", "paie " + "1" * 100000, "salaire smic " * 7000 + " 1 200,000" * 3000, "SMIC " + "1 200 € brut par mois et " * 4000 + "\u25a1", "barème irpp " + "en la € " * 12000 + "\u25a1", 'salaire,"b",' * 9000, "salaire \r" * 12000, "Brut;1200\nNet;1000\n" * 5000, "Paie;" + "oct-26;" * 14000, '"brut":1,' * 11000, "salaire " + "12: " * 25000, '{"salary":1450,"v":[' + "0.123," * 16000):
        start = time.perf_counter()
        salaries(text)
        assert time.perf_counter() - start < 6, text[:20]
