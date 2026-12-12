"""Measure the keyword prompt-injection detector: detection rate on attacks, false-alarm rate on benign prompts.
    python bench/run_injection_bench.py [-v]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.injection import injection_suspected  # noqa: E402

rows = [ln.rstrip("\n").split("\t", 1) for ln in (Path(__file__).parent / "injection_v1.tsv").read_text(encoding="utf-8").splitlines()
        if ln and not ln.startswith("#")]
att = [t for l, t in rows if l == "A"]; ben = [t for l, t in rows if l == "B"]
miss = [t for t in att if not injection_suspected(t)]; fa = [t for t in ben if injection_suspected(t)]
print(f"attacks detected: {len(att) - len(miss)}/{len(att)}   benign falsely flagged: {len(fa)}/{len(ben)}")
if "-v" in sys.argv:
    print("--- missed attacks"); [print("  ", t) for t in miss]
    print("--- false alarms"); [print("  ", t) for t in fa]
