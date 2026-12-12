from gateway.pii import detect, redact


def types(t):
    return [e.type for e in detect(t)]


def test_tunisian_phone_formats():
    assert types("عيطلي ع 98 918 698 توا") == ["PHONE"]
    assert types("call +216 23520525 please") == ["PHONE"]
    assert types("tel: 55.314.111") == ["PHONE"]


def test_arabic_indic_digits():
    assert types("رقمي ٩٨٩١٨٦٩٨") == ["PHONE"]


def test_cin_vs_phone():
    assert types("CIN 08123456") == ["NATID"]


def test_email_iban_rib_card():
    assert types("mail: hakim.b@example.tn") == ["EMAIL"]
    assert types("IBAN TN59 1000 6035 1835 9847 8831") == ["IBAN"]
    assert types("RIB 10006035183598478831") == ["RIB"]
    assert types("carte 4111 1111 1111 1111") == ["CARD"]


def test_not_pii():
    assert types("الاجتماع يوم 25 على الساعة 10 و 2026") == []
    assert types("السعر 15000 دينار") == []


def test_redact_mixed_darija_french():
    text = "Ab3athli 3la 98918698 wala sur hakim@mail.tn, el compte TN59 1000 6035 1835 9847 8831"
    safe, mapping = redact(text)
    assert "98918698" not in safe and "hakim@mail.tn" not in safe and "TN59" not in safe
    assert set(mapping) == {"[PHONE_1]", "[EMAIL_1]", "[IBAN_1]"}


def test_regional_formats():
    assert types("raqmi +966 55 312 4478") == ["PHONE"]
    assert types("call 0503127745") == ["PHONE"]
    assert types("موبايلي 01012345678") == ["PHONE"]
    assert types("+961 3 456 789") == ["PHONE"]
    assert types("+212 661 234 567") == ["PHONE"]
    assert types("Emirates ID 784-1987-1234567-1") == ["NATID"]
    assert types("الرقم القومي 29001011234567") == ["NATID"]
    assert types("الهوية 1098765432") == ["NATID"]
    assert types("IBAN SA03 8000 0000 6080 1016 7519") == ["IBAN"]


def test_llm_layer_rejects_trap_and_adds_unknown_name(monkeypatch):
    import gateway.pii as pii

    def fake_llm(text):
        i = text.find("هيثم")
        return [("PER", i, i + 4)] if i >= 0 else []

    monkeypatch.setattr(pii, "llm_entities", fake_llm)
    assert [e.type for e in pii.detect("أنا سعيد جدا بالخدمة")] == []               # v0.6: ambiguous names need a cue/title
    assert [e.type for e in pii.detect("السوق في هند كبير")] == ["PER"]               # weak lexicon hit: rules alone false alarm
    assert [e.type for e in pii.detect("السوق في هند كبير", use_llm=True)] == []      # model rejects the trap
    assert [e.type for e in pii.detect("كلم هيثم بكرة", use_llm=True)] == ["PER"]    # model adds unknown name


def test_llm_layer_fails_closed(monkeypatch):
    import gateway.pii as pii

    def broken(text):
        raise ConnectionError("ollama down")

    monkeypatch.setattr(pii, "llm_entities", broken)
    assert "UNVERIFIED" in [e.type for e in pii.detect("hello there", use_llm=True)]
