"""v0.9 shape rules: Arabic given name + nisba surname with no cue, and a bare capitalised Latin name with a role."""
from gateway.pii import detect


def _spans(text):
    return [(e.type, text[e.start:e.end]) for e in detect(text)]


def test_arabic_nisba_name_without_cue_is_found():
    assert ("PER", "زكية الخضراوي") in _spans("زكية الخضراوي اتصلت مرتين اليوم")


def test_conjunction_glued_to_second_name_is_found():
    s = _spans("ريتاج الزغلامي ونادرة الشبيلي حضروا الاجتماع")
    assert any(t == "PER" and "نادرة الشبيلي" in v for t, v in s)


def test_nisba_adjectives_and_idafa_are_not_names():
    for clean in ("الملف الطبي ناقص", "البريد الإلكتروني ما وصلش", "الشرح متاع السبعة وسبعين قانون الجبائي",
                  "المحامي بعث الملاحظات على العقد", "التقرير الشهري جاهز للإدارة الجهوية"):
        assert not _spans(clean), clean


def test_bare_latin_surname_with_a_role_is_found():
    assert any(t == "PER" for t, _ in _spans("Analyse pourquoi Brevik refuse le nouveau créneau"))
    assert any(t == "PER" for t, _ in _spans("Kerboua a rappelé trois fois ce matin"))
    assert any(t == "PER" for t, _ in _spans("Envoie le devis à Ghodbane avant midi"))


def test_brands_common_nouns_and_portuguese_articles_are_not_names():
    for clean in ("Orange a coupé la ligne du centre", "Facture refuse de s'afficher dans le logiciel",
                  "Qual a diferença entre TCP e UDP?", "Explique a diferença entre os dois índices",
                  "Mardi a été la journée la plus chargée"):
        assert not _spans(clean), clean
