"""Measure the PII detector on the synthetic Arabic-first benchmark.

Two metrics that matter to a client:
  * entity recall per type  — what share of names/phones/IDs... are caught (redaction quality)
  * LEAK RATE               — share of sentences containing PII where the detector found nothing,
                              i.e. the sentence would be sent to an external AI unprotected
"""
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.pii import detect  # noqa: E402

TYPE_MAP = {"CIN": "NATID", "RIB": "IBAN"}  # detector names -> benchmark names
USE_LLM = "--llm" in sys.argv
TAG = re.compile(r"\[([A-Z]+):([^\]]+)\]")


def parse(line):
    text, gold, pos, last = [], [], 0, 0
    for m in TAG.finditer(line):
        chunk = line[last:m.start()]
        text.append(chunk); pos += len(chunk)
        etype, val = m.group(1), m.group(2)
        gold.append((etype, pos, pos + len(val)))
        text.append(val); pos += len(val)
        last = m.end()
    text.append(line[last:])
    return "".join(text), gold


def main(path):
    lines = [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines()
             if l.strip() and not l.startswith("#")]
    t0 = time.time()
    tp, fn = Counter(), Counter()
    fp = 0
    pii_sent = leaked = clean_sent = false_alarm = 0
    misses, fps = [], []
    for line in lines:
        text, gold = parse(line)
        pred = [(TYPE_MAP.get(e.type, e.type), e.start, e.end) for e in detect(text, USE_LLM) if e.type != "UNVERIFIED"]
        hit_pred = set()
        for gt, gs, ge in gold:
            j = next((i for i, (pt, ps, pe) in enumerate(pred) if ps < ge and gs < pe), None)
            if j is None:
                fn[gt] += 1
                misses.append(f"{gt:5} missed: {text[gs:ge]}")
            else:
                tp[gt] += 1; hit_pred.add(j)
        fp += len(pred) - len(hit_pred)
        fps.extend(f"{pt:5} extra : {text[ps:pe]}" for i, (pt, ps, pe) in enumerate(pred) if i not in hit_pred)
        if gold:
            pii_sent += 1
            leaked += not pred
        else:
            clean_sent += 1
            false_alarm += bool(pred)

    mode = "rules + local LLM" if USE_LLM else "rules only"
    print(f"Mode: {mode}   time: {time.time() - t0:.0f}s")
    print(f"Sentences: {len(lines)}  (with PII: {pii_sent}, clean: {clean_sent})\n")
    print(f"{'type':6} {'caught':>7} {'total':>6} {'recall':>7}")
    for t in sorted(set(tp) | set(fn)):
        tot = tp[t] + fn[t]
        print(f"{t:6} {tp[t]:7} {tot:6} {tp[t] / tot:7.0%}")
    all_tp, all_tot = sum(tp.values()), sum(tp.values()) + sum(fn.values())
    print(f"{'ALL':6} {all_tp:7} {all_tot:6} {all_tp / all_tot:7.0%}")
    print(f"\nFalse positives (spans flagged that are not PII): {fp}")
    print(f"LEAK RATE: {leaked}/{pii_sent} PII sentences had NOTHING detected = {leaked / pii_sent:.0%}")
    print(f"False alarms on clean sentences: {false_alarm}/{clean_sent}")
    if "-v" in sys.argv:
        print("\n--- missed ---\n" + "\n".join(misses))
        print("\n--- extra spans (false positives) ---\n" + "\n".join(fps))


if __name__ == "__main__":
    main(next((a for a in sys.argv[1:] if not a.startswith("-")), "bench/arabic_pii_v1.txt"))
