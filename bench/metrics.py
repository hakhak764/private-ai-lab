"""Shared benchmark metrics (no gateway imports): the same code scores our detector and any baseline.

Gold format: one sentence per line, entities tagged inline as [TYPE:text]. Lines starting with # are ignored.
A gold entity counts as caught if ANY predicted span overlaps it (type is not required to match);
extra predicted spans count as false positives. LEAK RATE = share of sentences containing PII where
NOTHING was detected (that sentence would travel unprotected).
"""
import re
from collections import Counter
from pathlib import Path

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


def load(path):
    return [l.strip() for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]


def evaluate(lines, predict):
    """predict(text) -> list of (type, start, end). Returns a result dict."""
    tp, fn = Counter(), Counter()
    fp = pii_sent = leaked = clean_sent = false_alarm = 0
    misses, fps = [], []
    for line in lines:
        text, gold = parse(line)
        pred = list(predict(text))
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
    return {"n": len(lines), "pii_sent": pii_sent, "clean_sent": clean_sent, "tp": tp, "fn": fn, "fp": fp,
            "leaked": leaked, "false_alarm": false_alarm, "misses": misses, "fps": fps}


def recall(r, types=None):
    ts = types or (set(r["tp"]) | set(r["fn"]))
    tp = sum(r["tp"][t] for t in ts); tot = tp + sum(r["fn"][t] for t in ts)
    return tp, tot, (tp / tot if tot else float("nan"))


def print_report(r, verbose=False):
    print(f"Sentences: {r['n']}  (with PII: {r['pii_sent']}, clean: {r['clean_sent']})\n")
    print(f"{'type':6} {'caught':>7} {'total':>6} {'recall':>7}")
    for t in sorted(set(r["tp"]) | set(r["fn"])):
        tot = r["tp"][t] + r["fn"][t]
        print(f"{t:6} {r['tp'][t]:7} {tot:6} {r['tp'][t] / tot:7.0%}")
    all_tp, all_tot, rec = recall(r)
    print(f"{'ALL':6} {all_tp:7} {all_tot:6} {rec:7.0%}")
    print(f"\nFalse positives (spans flagged that are not PII): {r['fp']}")
    print(f"LEAK RATE: {r['leaked']}/{r['pii_sent']} PII sentences had NOTHING detected = {r['leaked'] / r['pii_sent']:.0%}")
    print(f"False alarms on clean sentences: {r['false_alarm']}/{r['clean_sent']}")
    if verbose:
        print("\n--- missed ---\n" + "\n".join(r["misses"]))
        print("\n--- extra spans (false positives) ---\n" + "\n".join(r["fps"]))
