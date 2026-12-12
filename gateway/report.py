"""Proof report: turns the audit log into a human-readable document whose claims are re-checkable.

Every claim is derived from the hash-chained log (metadata only — prompts are never stored) and the
privacy invariants below are machine-checked, not asserted:

  I1  no request that contained PII was sent to the external model (successful or failed attempt)
  I2  every external call has an egress record (keyed fingerprint + size of what left); purely local ones have none;
      a failed external attempt that fell back to the private model still counts as egress (the bytes were sent)
  I3  the log is an unbroken chain with contiguous sequence numbers (and matches the off-box anchor, if given)
  I4  only known metadata fields are present (no prompt text, no raw identifiers hiding in the log)

Usage: python -m gateway.report audit.jsonl [--key-file F | --key-hex H] [--anchor N:HASH] [-o report.md]
"""
import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

from .audit import verify

ALLOWED_FIELDS = {
    "seq", "ts", "prev", "hash", "client", "route", "reason", "model", "pii_types", "difficulty",
    "difficulty_score", "difficulty_cues", "fell_back", "usage", "egress", "prompt_hmac", "prompt_chars",
    "latency_ms", "status", "event", "source_ip", "injection", "output_flags", "output_redacted",
}


def _utc(ts: float) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(ts))


def analyse(path: str | Path, key: bytes | None, anchor: str | None = None) -> dict:
    ok, n, msg = verify(path, key, anchor)
    entries = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    chats = [e for e in entries if "route" in e]
    events = [e for e in entries if "event" in e]
    pii_reqs = [e for e in chats if e.get("pii_types")]
    frontier = [e for e in chats if e["route"] == "frontier"]
    attempted = [e for e in chats if e.get("egress")]            # includes failed attempts that fell back locally
    local = [e for e in chats if e["route"] == "local" and not e.get("fell_back")]
    unknown = sorted({k for e in entries for k in e} - ALLOWED_FIELDS)
    i1 = [e["seq"] for e in attempted if e.get("pii_types")]
    i2 = ([e["seq"] for e in frontier if not e.get("egress")] + [e["seq"] for e in local if e.get("egress")]
          + [e["seq"] for e in chats if e.get("fell_back") and not e.get("egress")])
    inv = {
        "I1": (not i1, "PII-bearing requests sent externally: " + (str(len(i1)) if i1 else "0")),
        "I2": (not i2, "records with a missing/unexpected egress entry: " + (str(len(i2)) if i2 else "0")),
        "I3": (ok, msg),
        "I4": (not unknown, "unexpected fields: " + (", ".join(unknown) if unknown else "none")),
    }
    return {
        "entries": n, "ok": all(v[0] for v in inv.values()), "inv": inv, "anchored": bool(anchor),
        "first": entries[0]["ts"] if entries else None, "last": entries[-1]["ts"] if entries else None,
        "chats": len(chats), "routes": Counter(e["route"] for e in chats),
        "reasons": Counter(e["reason"] for e in chats),
        "pii_types": Counter(t for e in pii_reqs for t in e["pii_types"]),
        "output_flags": Counter(t for e in chats for t in e.get("output_flags", [])),
        "injection": sum(1 for e in chats if e.get("injection")),
        "output_redacted": sum(1 for e in chats if e.get("output_redacted")),
        "pii_requests": len(pii_reqs), "pii_local": sum(1 for e in pii_reqs if e["route"] == "local"),
        "frontier": len(frontier), "attempted": len(attempted),
        "fallbacks": sum(1 for e in chats if e.get("fell_back")),
        "egress_chars": sum((e.get("egress") or {}).get("chars", 0) for e in attempted),
        "tok_in": sum((e.get("usage") or {}).get("input_tokens") or 0 for e in frontier),
        "tok_out": sum((e.get("usage") or {}).get("output_tokens") or 0 for e in frontier),
        "events": Counter(f'{e["event"]}' for e in events),
        "clients": sorted({e["client"] for e in chats if "client" in e}),
    }


def render(a: dict, title: str = "Private AI Gateway — Proof Report", source: str = "audit.jsonl") -> str:
    L = [f"# {title}", ""]
    if a["first"]:
        L.append(f"Period: {_utc(a['first'])} → {_utc(a['last'])}  ·  log entries: {a['entries']}  ·  "
                 f"requests: {a['chats']}  ·  clients: {', '.join(a['clients']) or '-'}")
    L += ["", f"## Verdict: {'ALL INVARIANTS HOLD' if a['ok'] else '⚠ AN INVARIANT FAILED — see below'}", "",
          "| # | Privacy / integrity invariant | Result | Evidence |", "|---|---|---|---|"]
    names = {"I1": "No PII-bearing request left the private model", "I2": "Every external call is accounted for (what left, how much)",
             "I3": "Log is an unbroken, keyed hash chain" + (" and matches the off-box anchor" if a["anchored"] else " (no off-box anchor supplied)"),
             "I4": "Log contains metadata only (no prompt text)"}
    for k, (passed, ev) in a["inv"].items():
        L.append(f"| {k} | {names[k]} | {'✅ holds' if passed else '❌ FAILED'} | {ev} |")
    pct = (100 * a["pii_local"] / a["pii_requests"]) if a["pii_requests"] else 100.0
    L += ["", "## Traffic", "", "| Route | Requests |", "|---|---|"]
    L += [f"| {r} | {c} |" for r, c in sorted(a["routes"].items())]
    L += ["", "| Why (routing reason) | Requests |", "|---|---|"]
    L += [f"| {r} | {c} |" for r, c in a["reasons"].most_common()]
    L += ["", "## Sensitive data", "",
          f"- Requests containing detected personal data: **{a['pii_requests']}** — kept on the private model: **{a['pii_local']} ({pct:.0f}%)**",
          "- Types detected: " + (", ".join(f"{t} ×{c}" for t, c in a["pii_types"].most_common()) or "none"),
          f"- Prompt-injection suspected (kept off the external model by default): **{a['injection']}**",
          "- Flags found in model answers (rules only; flagged, and redacted only for secrets/terms from the external model): "
          + (", ".join(f"{t} ×{c}" for t, c in a["output_flags"].most_common()) or "none")
          + f"; answers redacted: {a['output_redacted']}"]
    L += ["", "## What went to the external model", "",
          f"- External calls attempted: **{a['attempted']}** — answered by the external model: {a['frontier']}; failed and answered by the private model instead: {a['fallbacks']}",
          f"- Text volume sent (after redaction, failed attempts included): {a['egress_chars']} characters; tokens in/out: {a['tok_in']} / {a['tok_out']}",
          "- Each external call has a keyed fingerprint of exactly what was sent, so a disputed payload can be checked against the log."]
    if a["events"]:
        L += ["", "## Security events", ""] + [f"- {e}: {c}" for e, c in a["events"].most_common()]
    L += ["", "## How to re-verify this yourself", "", "```",
          f"python -m gateway.verify_audit {source} --key-file <hmac-key-file> --anchor <N:HASH-stored-off-the-server>", "```",
          "", "## What this report does NOT prove", "",
          "- It proves what the gateway recorded and that the record was not altered afterwards. It does not prove the detector found *every* identifier: detection quality is measured separately on a benchmark (see `docs/09`, `docs/11`) and is never 100% in general.",
          "- The log is written by the gateway itself. A fully compromised host could stop logging; the off-box anchor and key custody limit what an attacker can rewrite, not what they can prevent.",
          "- It is evidence for an audit, not a legal compliance certificate."]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--key-file")
    ap.add_argument("--key-hex", default=os.getenv("AUDIT_HMAC_KEY"))
    ap.add_argument("--anchor")
    ap.add_argument("--title", default="Private AI Gateway — Proof Report")
    ap.add_argument("-o", "--output")
    a = ap.parse_args(argv)
    key = bytes.fromhex(Path(a.key_file).read_text().strip()) if a.key_file else (bytes.fromhex(a.key_hex) if a.key_hex else None)
    res = analyse(a.path, key, a.anchor)
    md = render(res, a.title, a.path)
    Path(a.output).write_text(md, encoding="utf-8") if a.output else print(md)
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
