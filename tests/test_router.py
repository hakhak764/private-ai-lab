from gateway.router import decide, score_difficulty


def kw(**o):
    d = dict(pii_found=False, mode="auto", frontier_ok=True)
    d.update(o)
    return d


def test_pii_beats_everything():
    for mode in ("auto", "frontier", "local"):
        assert decide("analyze step by step", **kw(pii_found=True, mode=mode)).route == "local"


def test_easy_vs_hard():
    assert decide("What is a firewall?", **kw()).difficulty == "easy"
    assert decide("Debug this: ```def f(): pass``` and compare approaches", **kw()).route == "frontier"


def test_arabic_and_french_cues():
    assert score_difficulty("حلل وقارن بين الخيارين خطوة بخطوة")[0] >= 3
    assert score_difficulty("Analyse et compare ces deux stratégies étape par étape")[0] >= 3


def test_frontier_not_configured():
    d = decide("analyze and compare step by step ```code```", **kw(frontier_ok=False))
    assert d.route == "local" and d.reason == "frontier_not_configured"
