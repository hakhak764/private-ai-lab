"""Score Microsoft Presidio (a widely used generic PII tool) on the same benchmark, with the same metrics code.

Run in a separate environment (Presidio and spaCy are NOT project dependencies):
    pip install -r bench/requirements-compare.txt && python -m spacy download en_core_web_sm
    python bench/compare_presidio.py bench/arabic_pii_v3_heldout.txt [--lang en --model en_core_web_sm] [--threshold 0.0] [-v]

Setup = Presidio's DEFAULT analyzer for one language (its out-of-the-box pattern recognizers + the spaCy NER model).
Presidio ships no Arabic NLP model, so on Arabic text only its pattern recognizers can fire. DATE_TIME, NRP and URL
results are ignored (not personal identifiers in this benchmark). No tuning of Presidio was attempted: a tuned
deployment (custom recognizers, Arabic models) would score higher — this measures the generic starting point.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics import evaluate, load, print_report  # noqa: E402

from presidio_analyzer import AnalyzerEngine  # noqa: E402
from presidio_analyzer.nlp_engine import NlpEngineProvider  # noqa: E402

MAP = {"PERSON": "PER", "LOCATION": "LOC", "PHONE_NUMBER": "PHONE", "EMAIL_ADDRESS": "EMAIL",
       "IBAN_CODE": "IBAN", "CREDIT_CARD": "CARD"}
IGNORE = {"DATE_TIME", "NRP", "URL"}

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--lang", default="en")
ap.add_argument("--model", default="en_core_web_sm")
ap.add_argument("--threshold", type=float, default=0.0)
ap.add_argument("-v", action="store_true")
a = ap.parse_args()

nlp = NlpEngineProvider(nlp_configuration={"nlp_engine_name": "spacy",
                                           "models": [{"lang_code": a.lang, "model_name": a.model}]}).create_engine()
engine = AnalyzerEngine(nlp_engine=nlp, supported_languages=[a.lang])


def predict(text):
    res = engine.analyze(text=text, language=a.lang, score_threshold=a.threshold)
    return [(MAP.get(r.entity_type, r.entity_type), r.start, r.end) for r in res if r.entity_type not in IGNORE]


r = evaluate(load(a.path), predict)
print(f"Tool: Presidio default analyzer, lang={a.lang}, model={a.model}, score_threshold={a.threshold}")
print_report(r, a.v)
