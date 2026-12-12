from gateway.pii import detect


def types(text):
    return [(e.type, e.value) for e in detect(text)]


def test_tunisian_identifiers():
    assert ("TAXID", "7654321/B/P/000") in types("Mon matricule fiscal est 7654321/B/P/000")
    assert ("TAXID", "1234567/A/M/000") in types("المعرف الجبائي 1234567/A/M/000 متاع الشركة")
    assert ("IBAN", "TN59 1000 6035 1835 9847 8831") in types("RIB TN59 1000 6035 1835 9847 8831")


def test_name_cues_find_names_not_in_any_lexicon():
    assert ("PER", "Zorglub Quenelle") in types("je m'appelle Zorglub Quenelle")      # explicit French cue
    assert ("PER", "زرقان المحمودي") in types("اسمي زرقان المحمودي")                    # explicit Arabic cue
    assert ("PER", "Si Hafedh") in types("Appelez Si Hafedh avant midi")
    assert [t for t, _ in types("si Paris est belle")] == []                             # lowercase 'si' = "if", not a title


def test_places_multiword_numbered_and_not_family_names():
    assert ("LOC", "Lac 2") in types("livrer à Lac 2 demain")
    assert ("LOC", "سيدي بوزيد") in types("أنا من سيدي بوزيد")
    kinds = [t for t, _ in types("la cliente habite à Ben Arous")]
    assert kinds == ["LOC"]                                                              # 'Ben Arous' is a place, not a person
    assert ("PER", "Ben Salah") in types("le dossier Ben Salah est prêt")


def test_ambiguous_common_word_names_need_a_cue():
    assert types("أنا سعيد جدا بالخدمة") == []
    assert types("نور القمر جميل") == []
    assert [t for t, _ in types("الأستاذ سعيد الغربي طلب تقرير")] == ["PER"]            # title + name -> detected


def test_clean_technical_text_unaffected():
    for text in ("Explain the difference between TCP and UDP", "Écris un poème court sur la mer", "SELECT name FROM users"):
        assert types(text) == []
