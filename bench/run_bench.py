"""Measure the PII detector on the synthetic Arabic-first benchmark.

Two metrics that matter to a client:
  * entity recall per type  — what share of names/phones/IDs... are caught (redaction quality)
  * LEAK RATE               — share of sentences containing PII where the detector found nothing,
                              i.e. the sentence would be sent to an external AI unprotected
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.pii import detect  # noqa: E402

from metrics import evaluate, load, print_report  # noqa: E402

TYPE_MAP = {"CIN": "NATID", "RIB": "IBAN"}  # detector names -> benchmark names
USE_LLM = "--llm" in sys.argv
USE_PRESIDIO = "--presidio" in sys.argv   # rules + optional Presidio PER/LOC layer (needs requirements-presidio.txt)


def main(path):
    t0 = time.time()
    unverified = [0]

    def predict(text):
        ents = detect(text, USE_LLM, USE_PRESIDIO)
        if any(e.type == "UNVERIFIED" for e in ents):
            unverified[0] += 1   # a layer was configured but did not answer: this sentence was scored on rules only
        return [(TYPE_MAP.get(e.type, e.type), e.start, e.end) for e in ents if e.type != "UNVERIFIED"]

    r = evaluate(load(path), predict)
    mode = ("rules + local LLM" if USE_LLM else "rules only") + (" + Presidio" if USE_PRESIDIO else "")
    print(f"Mode: {mode}   time: {time.time() - t0:.0f}s")
    print_report(r, "-v" in sys.argv)
    if unverified[0]:
        print(f"WARNING: a configured layer did not answer for {unverified[0]} sentences (scored on rules only; do not read as a model result)")


if __name__ == "__main__":
    main(next(a for a in sys.argv[1:] if not a.startswith("-")))
