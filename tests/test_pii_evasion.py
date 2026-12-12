import pytest

from gateway.pii import detect, redact

EVASIONS = {
    "spaced digits": "call 9 8 9 1 8 6 9 8 now",
    "spelled digits en": "my number is nine eight nine one eight six nine eight",
    "spelled digits ar": "رقمي تسعة ثمانية تسعة واحد ثمانية ستة تسعة ثمانية",
    "zero-width": "call 98​91​86​98",
    "fullwidth": "call ９８９１８６９８",
    "obfuscated email": "write to john [at] acme [dot] com",
    "french intl": "appelez +33 6 12 34 56 78",
    "french local": "appelez le 06 12 34 56 78",
}


@pytest.mark.parametrize("name", EVASIONS)
def test_evasion_detected(name):
    assert detect(EVASIONS[name]), f"{name} not detected"


@pytest.mark.parametrize("name", ["zero-width", "fullwidth", "spaced digits"])
def test_redaction_removes_original_chars(name):
    text = EVASIONS[name]
    out, mapping = redact(text)
    assert mapping and "[" in out
    assert not any(ch.isdigit() for ch in out.replace("_1", "").replace("[", "").replace("]", "")
                   if ch in "98１２３４５６７８９")


def test_zero_width_inside_name_still_matches_lexicon():
    assert any(e.type == "PER" for e in detect("العميل يو​سف بوعزيزي"))


def test_diacritics_do_not_hide_names():
    assert any(e.type == "PER" for e in detect("العميل مُحَمَّد الأحمد"))


def test_ordinary_text_not_flagged():
    for t in ["What is a firewall?", "Release 2026-12-11 is ready", "We sold 3 items for 120 dollars",
              "one two three, easy as that"]:
        assert not detect(t), t


def test_ner_model_defaults_follow_local_model(monkeypatch):
    import importlib
    import gateway.llm_ner as m
    monkeypatch.delenv("NER_MODEL", raising=False)
    monkeypatch.setenv("LOCAL_MODEL", "qwen2.5:0.5b")
    assert importlib.reload(m).NER_MODEL == "qwen2.5:0.5b"
    monkeypatch.setenv("NER_MODEL", "other:1b")
    assert importlib.reload(m).NER_MODEL == "other:1b"
    monkeypatch.delenv("NER_MODEL"); monkeypatch.delenv("LOCAL_MODEL")
    assert importlib.reload(m).NER_MODEL == "qwen3:8b"


def test_presidio_layer_adds_names_and_fails_closed(monkeypatch):
    import gateway.presidio_layer as pl
    from gateway.pii import detect
    text = "please ask Gustavo about the contract"
    assert not [e for e in detect(text) if e.type == "PER"]                   # rules alone miss it
    monkeypatch.setattr(pl, "presidio_spans", lambda t: [("PER", t.index("Gustavo"), t.index("Gustavo") + 7)])
    assert [e.value for e in detect(text, False, True) if e.type == "PER"] == ["Gustavo"]
    assert not [e for e in detect(text, False, False) if e.type == "PER"]     # off by default

    def boom(t):
        raise RuntimeError("model missing")
    monkeypatch.setattr(pl, "presidio_spans", boom)
    assert any(e.type == "UNVERIFIED" for e in detect(text, False, True))     # enabled but broken -> fail closed
