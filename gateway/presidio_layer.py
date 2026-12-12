"""Optional extra name/place detector: Microsoft Presidio (spaCy NER), union-ed with our rules. Off by default.

Why: on our benchmarks Presidio's default analyzer finds more person/place names in Latin script than our rules do
(docs/13). We keep our rules for identifiers (phones, IDs, IBAN, cards) and add Presidio for PERSON/LOCATION only.
It runs locally; nothing leaves the machine. Install: `pip install -r requirements-presidio.txt` and
`python -m spacy download en_core_web_sm`. Env: PRESIDIO_LANG (default en), PRESIDIO_MODEL (default en_core_web_sm).
Fail closed: if it is enabled but cannot run, detect() marks the text UNVERIFIED (routed local).
"""
import os
import threading

_LOCK = threading.Lock()
_ENGINE = None
_MAP = {"PERSON": "PER", "LOCATION": "LOC"}


def _engine():
    global _ENGINE
    with _LOCK:
        if _ENGINE is None:
            from presidio_analyzer import AnalyzerEngine  # lazy: not a core dependency
            from presidio_analyzer.nlp_engine import NlpEngineProvider
            lang = os.getenv("PRESIDIO_LANG", "en")
            model = os.getenv("PRESIDIO_MODEL", "en_core_web_sm")
            nlp = NlpEngineProvider(nlp_configuration={
                "nlp_engine_name": "spacy", "models": [{"lang_code": lang, "model_name": model}]}).create_engine()
            _ENGINE = (AnalyzerEngine(nlp_engine=nlp, supported_languages=[lang]), lang)
        return _ENGINE


def presidio_spans(text: str) -> list[tuple[str, int, int]]:
    """(type, start, end) for PERSON/LOCATION in `text`. Raises if Presidio/model is unavailable."""
    engine, lang = _engine()
    res = engine.analyze(text=text, language=lang, entities=list(_MAP), score_threshold=0.0)
    return [(_MAP[r.entity_type], r.start, r.end) for r in res]
