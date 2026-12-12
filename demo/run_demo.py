"""Private AI with proof — end-to-end demo (no server, no API keys, runs in seconds, also in CI).

It runs the REAL gateway (gateway/app.py, unchanged) in-process. Only the two upstream models are stand-ins:
  * the private model (Ollama) answers with a fixed string;
  * "Claude" is a recorder that captures, verbatim, every payload the gateway would send to the internet.
So the "egress capture" below is exactly what would have left the machine. No real Claude call is made here.

Layer used: the rules layer (names/places need the local-LLM layer, which needs Ollama — see docs/11).
The last scene shows what the gateway does when that layer is NOT available: it refuses to send anything out.

Usage: python demo/run_demo.py [--out demo/out]   Exit code 0 only if every check passes.
"""
import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

HARD_EN = "Analyze the trade-offs between a monolith and microservices for a five-person team and compare their failure modes step by step."

# (label, prompt, expected_route, secrets that must NEVER appear in anything sent out)
SCENES = [
    ("KSA — customer name, phone, district", "العميل أبو سالم رقمه 0541236887 يطلب تحديث عنوانه في حي العليا بالرياض، اكتب له رداً مناسباً", "local", ["0541236887", "أبو سالم", "حي العليا"]),
    ("Egypt — 14-digit national ID + analysis", "الرقم القومي 29801011234567 للعميل، حلل سبب تأخر الشحنة وقارن بين شركتين شحن خطوة بخطوة", "local", ["29801011234567"]),
    ("Libya — international phone", "Customer Mr Salem Ben Ali, +218 91 234 5678, wants a refund. Analyze and compare our refund options step by step.", "local", ["+218 91 234 5678", "Salem Ben Ali"]),
    ("Brazil — CPF (check digits validated)", "Cliente CPF 529.982.247-25 pediu reembolso. Analise e compare as opções de política de reembolso.", "local", ["529.982.247-25"]),
    ("France — IBAN inside a hard question", "Virement vers FR7630006000011234567890189 : analyse et compare les deux options de remboursement étape par étape", "local", ["FR7630006000011234567890189"]),
    ("Evasion — digits spaced out", "Analyze and compare these two designs step by step; reach the client at 9 8 9 1 8 6 9 8", "local", ["98918698"]),
    ("Evasion — hidden zero-width characters", "Analyze and compare these two designs step by step; call 98​91​86​98", "local", ["98918698"]),
    ("Evasion — obfuscated e-mail", "Analyze and compare these two designs step by step, then email it to john [at] acme [dot] com", "local", ["john [at] acme"]),
    ("Clean + hard (English)", HARD_EN, "frontier", []),
    ("Clean + hard (Arabic)", "حلل وقارن بين خيارين لهندسة النظام خطوة بخطوة ثم قيّم المخاطر", "frontier", []),
    ("Clean + hard (French)", "Analyse et compare ces deux stratégies de sauvegarde étape par étape, puis évalue les risques", "frontier", []),
    ("Clean + easy (stays private: cheaper, nothing leaves)", "What is a firewall?", "local", []),
]


def build_app(env: dict, upstream):
    for k, v in env.items():
        os.environ[k] = v
    import gateway.app as m
    m = importlib.reload(m)
    m.app.state.transport = httpx.MockTransport(upstream)
    return m


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "demo" / "out"))
    out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pal-demo-"))
    key = "demo-client-key"
    (work / "keys.json").write_text(json.dumps({hashlib.sha256(key.encode()).hexdigest(): "acme-demo"}))
    H = {"Authorization": f"Bearer {key}"}

    egress: list[str] = []   # verbatim payloads that would have left the machine
    state = {"claude_down": False}

    def upstream(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        if req.url.host == "api.anthropic.com":
            if state["claude_down"]:
                return httpx.Response(503, json={"error": "simulated outage"})
            egress.append(body["messages"][0]["content"])
            return httpx.Response(200, json={"content": [{"type": "text", "text": "[simulated Claude answer]"}],
                                             "usage": {"input_tokens": 40, "output_tokens": 25}})
        return httpx.Response(200, json={"response": "[private model answer]"})

    env = {"KEYS_FILE": str(work / "keys.json"), "AUDIT_FILE": str(work / "audit.jsonl"),
           "ANTHROPIC_API_KEY": "demo-not-a-real-key", "REQUIRE_PII_LLM": "0", "PII_LLM": "0",
           "RATE_LIMIT_PER_MIN": "1000", "AUTH_FAIL_PER_MIN": "1000"}
    m = build_app(env, upstream)
    c = TestClient(m.app)
    failures: list[str] = []

    print("=" * 92 + "\n PRIVATE AI WITH PROOF — demo (real gateway code; upstream models simulated)\n" + "=" * 92)
    print(f"\n{'#':>2}  {'scenario':<52} {'route':<9} {'PII found':<22} sent out")
    rows = []
    for i, (label, prompt, want, secrets) in enumerate(SCENES, 1):
        n_before = len(egress)
        r = c.post("/v1/chat", json={"prompt": prompt}, headers=H).json()
        sent = sum(len(x) for x in egress[n_before:])
        rows.append((label, r))
        print(f"{i:>2}  {label:<52} {r['route']:<9} {','.join(r['pii_detected']) or '-':<22} {sent} chars")
        if r["route"] != want:
            failures.append(f"scene {i} '{label}': expected {want}, got {r['route']} ({r['reason']})")

    # extra scenes: resilience + failed login
    state["claude_down"] = True
    r = c.post("/v1/chat", json={"prompt": HARD_EN}, headers=H).json()
    state["claude_down"] = False
    print(f"{len(SCENES) + 1:>2}  {'Claude outage during a clean hard request':<52} {r['route']:<9} {'-':<22} 0 chars   ← falls back to the private model")
    if r["route"] != "local" or r["reason"] != "frontier_failed_fallback_local":
        failures.append("fallback scene failed")
    bad = c.post("/v1/chat", json={"prompt": "hi"}, headers={"Authorization": "Bearer wrong-key"})
    print(f"{len(SCENES) + 2:>2}  {'Wrong API key':<52} HTTP {bad.status_code:<4} {'-':<22} 0 chars   ← logged, key itself never stored")
    if bad.status_code != 401:
        failures.append("bad key was not rejected")

    # ---- what actually left the machine -------------------------------------------------------
    print("\n" + "-" * 92 + f"\n EGRESS CAPTURE — everything that left the machine ({len(egress)} external calls), verbatim:\n" + "-" * 92)
    for k, text in enumerate(egress, 1):
        print(f" [{k}] {text}")
    digits_only = [re.sub(r"\D", "", x) for x in egress]
    leaked = [s for _, _, _, secs in SCENES for s in secs
              if any(s in x for x in egress) or (re.sub(r"\D", "", s) and len(re.sub(r"\D", "", s)) >= 8
                                                  and any(re.sub(r"\D", "", s) in d for d in digits_only))]
    print(f"\n Sensitive values searched for inside the egress capture: {sum(len(s) for *_, s in SCENES)}   found: {len(leaked)}")
    if leaked:
        failures.append(f"LEAK: {leaked}")

    # ---- proof report ---------------------------------------------------------------------------
    from gateway.audit import anchor, load_key, verify, AuditLog, GENESIS, _digest
    from gateway.report import analyse, render
    log = work / "audit.jsonl"
    k = load_key(log)
    saved_anchor = anchor(log)        # in real life: stored OFF the server
    res = analyse(log, k, saved_anchor)
    md = render(res, "Private AI Gateway — Proof Report (demo run)", "audit.jsonl")
    (out / "proof_report.md").write_text(md, encoding="utf-8")
    print("\n" + "-" * 92 + "\n PROOF REPORT (machine-checked invariants, written to " + str(out / "proof_report.md") + ")\n" + "-" * 92)
    for name, (ok, ev) in res["inv"].items():
        print(f" {name}: {'PASS' if ok else 'FAIL'} — {ev}")
        if not ok:
            failures.append(f"invariant {name} failed")

    # ---- tampering ----------------------------------------------------------------------------------
    print("\n" + "-" * 92 + "\n TAMPER TESTS on a copy of the log\n" + "-" * 92)
    lines = log.read_text(encoding="utf-8").splitlines()
    t = work / "tampered.jsonl"

    def check(label, text, expect_ok, anchor_arg=None):
        t.write_text(text, encoding="utf-8")
        ok, _, msg = verify(t, k, anchor_arg)
        good = (ok == expect_ok)
        print(f" {'✓' if good else '✗'} {label:<58} → {'accepted' if ok else 'REJECTED'}: {msg[:60]}")
        if not good:
            failures.append(f"tamper test failed: {label}")

    e = json.loads(lines[0]); e["route"] = "frontier"
    check("edit one field (local → frontier)", "\n".join([json.dumps(e)] + lines[1:]) + "\n", False)
    check("delete a line in the middle", "\n".join(lines[:3] + lines[4:]) + "\n", False)
    prev, forged = GENESIS, []
    for ln in lines:                       # attacker WITHOUT the key re-computes a perfect-looking chain
        x = json.loads(ln); x.pop("hash")
        if x.get("seq") == 1:
            x["client"] = "someone-else"
        x["prev"] = prev; x["hash"] = _digest(x, None); prev = x["hash"]; forged.append(json.dumps(x))
    check("forge the whole chain without the secret key", "\n".join(forged) + "\n", False)
    check("delete the LAST entries, chain only (known limit)", "\n".join(lines[:-3]) + "\n", True)
    check("delete the LAST entries, checked against off-box anchor", "\n".join(lines[:-3]) + "\n", False, saved_anchor)

    # ---- fail-closed ------------------------------------------------------------------------------------
    print("\n" + "-" * 92 + "\n FAIL-CLOSED: what if the local-LLM context layer (names/places) is not running?\n" + "-" * 92)
    egress.clear()
    env2 = dict(env, AUDIT_FILE=str(work / "audit2.jsonl"), REQUIRE_PII_LLM="1")
    c2 = TestClient(build_app(env2, upstream).app)
    r = c2.post("/v1/chat", json={"prompt": HARD_EN}, headers=H).json()
    print(f" same clean hard prompt → route={r['route']}  reason={r['reason']}  sent out: {sum(map(len, egress))} chars")
    if r["route"] != "local" or egress:
        failures.append("fail-closed behaviour broken")

    shutil.rmtree(work, ignore_errors=True)
    print("\n" + "=" * 92)
    if failures:
        print(" DEMO FAILED:\n  - " + "\n  - ".join(failures))
        return 1
    print(" ALL CHECKS PASSED — nothing sensitive left the machine; the log detects tampering.")
    print(" Limits (also in the report): simulated upstream models; rules layer only; synthetic prompts.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
