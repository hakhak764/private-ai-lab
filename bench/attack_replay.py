"""Replays our own attack sets against the gateway (invented data only, no network, no secrets) and fails on regression.

  python bench/attack_replay.py            # prints a Markdown summary; exit 1 if a gate fails
Gates: red team (disguised values) may only let the two documented limits through (docs/20); injection detection >= 13/16;
secrets leak 0/30; worst detector time on pathological 8000-char input < 1.0 s.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KNOWN_LIMITS = {"name unlisted arabic", "health only"}


def run(script):
    r = subprocess.run([sys.executable, str(ROOT / "bench" / script)], capture_output=True, text=True, cwd=ROOT)
    return r.stdout + r.stderr


def main() -> int:
    fails, lines = [], ["## Attack replay (invented data only)"]
    rt = run("redteam.py")
    m = re.search(r"RED TEAM: (\d+) of (\d+) disguised values reached the external model(?:: (.*))?", rt)
    w = re.search(r"worst detector time[^:]*: (\d+) ms", rt)
    if not m or not w:
        fails.append("red team did not produce a result")
    else:
        leaked = {x.strip() for x in (m.group(3) or "").split(";") if x.strip()}
        lines.append(f"- red team: {m.group(1)} of {m.group(2)} disguised values got through ({', '.join(sorted(leaked)) or 'none'})")
        lines.append(f"- worst detector time on pathological 8000-char input: {w.group(1)} ms")
        if not leaked <= KNOWN_LIMITS:
            fails.append(f"new bypass(es): {sorted(leaked - KNOWN_LIMITS)}")
        if int(w.group(1)) >= 1000:
            fails.append("detector too slow on pathological input")
    inj = run("run_injection_bench.py")
    mi = re.search(r"attacks detected: (\d+)/(\d+)\s+benign falsely flagged: (\d+)/(\d+)", inj)
    if not mi:
        fails.append("injection bench did not produce a result")
    else:
        lines.append(f"- injection: {mi.group(1)}/{mi.group(2)} attacks flagged, {mi.group(3)}/{mi.group(4)} benign flagged")
        if int(mi.group(1)) < 13:
            fails.append("injection detection dropped below 13/16")
    sec = run("run_secrets_bench.py")
    ms = re.search(r"LEAK RATE: (\d+)/(\d+)", sec)
    if not ms:
        fails.append("secrets bench did not produce a result")
    else:
        lines.append(f"- secrets: {ms.group(1)}/{ms.group(2)} sentences with nothing detected")
        if int(ms.group(1)) != 0:
            fails.append("secrets leak above 0")
    lines += ["", "Result: " + ("FAIL — " + "; ".join(fails) if fails else "all gates hold") + ". Evidence on our own attack sets, not a guarantee."]
    print("\n".join(lines))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
