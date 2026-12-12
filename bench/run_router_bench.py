"""Measure the difficulty router against hand-labelled prompts (bench/router_labelled.tsv).

Reports accuracy and both error types: hard prompts kept local (quality loss) and easy prompts sent to
the frontier (cost, and more data leaving the machine than needed)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gateway.router import decide  # noqa: E402

rows = []
for line in (Path(__file__).parent / "router_labelled.tsv").read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#"):
        label, prompt = line.split("\t", 1)
        rows.append((label, prompt.replace("\\n", "\n")))

wrong, tp = [], {"easy": 0, "hard": 0}
for label, prompt in rows:
    d = decide(prompt, pii_found=False, mode="auto", frontier_ok=True)
    if d.difficulty == label:
        tp[label] += 1
    else:
        wrong.append((label, d.difficulty, d.score, d.cues, prompt[:70]))
n = {k: sum(1 for l, _ in rows if l == k) for k in tp}
print(f"prompts: {len(rows)}   accuracy: {sum(tp.values())}/{len(rows)} = {sum(tp.values()) / len(rows):.0%}")
print(f"easy kept local : {tp['easy']}/{n['easy']}")
print(f"hard sent to Claude: {tp['hard']}/{n['hard']}")
for label, got, score, cues, p in wrong:
    print(f"  WRONG labelled={label} got={got} score={score} cues={cues}  {p!r}")
