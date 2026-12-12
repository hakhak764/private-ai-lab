import subprocess
import sys
from pathlib import Path

from gateway.audit import AuditLog, anchor
from gateway.report import analyse, render

KEY = bytes.fromhex("33" * 32)
ROOT = Path(__file__).resolve().parents[1]


def make_log(tmp_path, entries):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p, KEY)
    for e in entries:
        log.append(**e)
    return p


LOCAL_PII = dict(client="c", route="local", reason="pii_detected", pii_types=["PHONE"], egress=None, usage={})
FRONT = dict(client="c", route="frontier", reason="hard_no_pii", pii_types=[], fell_back=False,
             egress={"hmac": "ab" * 32, "chars": 50}, usage={"input_tokens": 5, "output_tokens": 3})


def test_clean_log_passes_all_invariants(tmp_path):
    p = make_log(tmp_path, [LOCAL_PII, FRONT])
    a = analyse(p, KEY, anchor(p))
    assert a["ok"] and a["pii_local"] == 1 and a["frontier"] == 1 and a["egress_chars"] == 50
    assert "ALL INVARIANTS HOLD" in render(a)


def test_pii_sent_externally_is_flagged(tmp_path):
    bad = dict(FRONT, pii_types=["PHONE"])
    a = analyse(make_log(tmp_path, [bad]), KEY)
    assert not a["ok"] and not a["inv"]["I1"][0]
    assert "FAILED" in render(a)


def test_failed_external_attempt_with_pii_is_flagged_too(tmp_path):
    bad = dict(LOCAL_PII, fell_back=True, egress={"hmac": "cd" * 32, "chars": 9})
    assert not analyse(make_log(tmp_path, [bad]), KEY)["inv"]["I1"][0]


def test_local_entry_claiming_egress_or_frontier_without_egress_is_flagged(tmp_path):
    assert not analyse(make_log(tmp_path, [dict(LOCAL_PII, pii_types=[], egress={"hmac": "x", "chars": 1})]), KEY)["inv"]["I2"][0]
    assert not analyse(make_log(tmp_path, [dict(FRONT, egress=None)]), KEY)["inv"]["I2"][0]


def test_legit_fallback_after_failed_attempt_passes(tmp_path):
    fb = dict(client="c", route="local", reason="frontier_failed_fallback_local", pii_types=[], fell_back=True,
              egress={"hmac": "ef" * 32, "chars": 20}, usage={})
    a = analyse(make_log(tmp_path, [fb]), KEY)
    assert a["ok"] and a["attempted"] == 1 and a["frontier"] == 0


def test_unexpected_field_such_as_prompt_text_is_flagged(tmp_path):
    a = analyse(make_log(tmp_path, [dict(LOCAL_PII, prompt="call 98918698")]), KEY)
    assert not a["inv"]["I4"][0]


def test_tampered_log_fails_integrity_invariant(tmp_path):
    p = make_log(tmp_path, [LOCAL_PII, FRONT])
    p.write_text(p.read_text().replace('"local"', '"frontier"', 1))
    assert not analyse(p, KEY)["inv"]["I3"][0]


def test_demo_runs_clean_end_to_end(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "demo" / "run_demo.py"), "--out", str(tmp_path)],
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert "ALL CHECKS PASSED" in r.stdout and "found: 0" in r.stdout
    assert (tmp_path / "proof_report.md").read_text().count("✅ holds") == 4
