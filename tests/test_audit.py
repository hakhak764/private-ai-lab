import json
from gateway.audit import AuditLog, verify


def test_chain_ok_and_tamper_detected(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p)
    for i in range(3):
        log.append(client="c", route="local", n=i)
    assert verify(p)[0]

    lines = p.read_text().splitlines()
    e = json.loads(lines[1]); e["route"] = "frontier"
    p.write_text("\n".join([lines[0], json.dumps(e), lines[2]]) + "\n")
    ok, n, msg = verify(p)
    assert not ok and n == 2

    p.write_text("\n".join([lines[0], lines[2]]) + "\n")  # delete a line
    ok, n, msg = verify(p)
    assert not ok and "chain broken" in msg


def test_reopen_continues_chain(tmp_path):
    p = tmp_path / "a.jsonl"
    AuditLog(p).append(x=1)
    AuditLog(p).append(x=2)
    assert verify(p) == (True, 2, "OK — 2 entries, chain intact")


# ---- v0.2: keyed chain, anchors, multi-process safety -----------------------------------------
import multiprocessing as mp
import os

from gateway.audit import GENESIS, _digest, anchor, fingerprint, load_key

KEY = bytes.fromhex("11" * 32)


def test_forged_rehashed_chain_rejected_with_key(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p, KEY)
    for i in range(4):
        log.append(client="acme", n=i)
    prev, out = GENESIS, []
    for line in p.read_text().splitlines():  # attacker without the key recomputes with plain SHA-256
        e = json.loads(line); e.pop("hash")
        if e["n"] == 2:
            e["client"] = "mallory"
        e["prev"] = prev
        e["hash"] = _digest({k: v for k, v in e.items() if k != "hash"}, None)
        prev = e["hash"]; out.append(json.dumps(e))
    p.write_text("\n".join(out) + "\n")
    assert verify(p)[0]                      # legacy mode is fooled (documented weakness)...
    assert not verify(p, KEY)[0]             # ...the keyed chain is not


def test_tail_truncation_caught_only_by_anchor(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p, KEY)
    for i in range(5):
        log.append(n=i)
    saved = anchor(p)
    lines = p.read_text().splitlines()
    p.write_text("\n".join(lines[:3]) + "\n")
    assert verify(p, KEY)[0]                              # chain alone cannot see it
    ok, _, msg = verify(p, KEY, saved)
    assert not ok and "truncated" in msg


def test_anchor_accepts_legitimate_growth(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p, KEY)
    log.append(n=1); log.append(n=2)
    saved = anchor(p)
    log.append(n=3)
    assert verify(p, KEY, saved)[0]


def test_wrong_key_rejected(tmp_path):
    p = tmp_path / "a.jsonl"
    AuditLog(p, KEY).append(n=1)
    assert not verify(p, bytes.fromhex("22" * 32))[0]


def test_sequence_numbers(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p, KEY)
    for i in range(3):
        log.append(n=i)
    assert [json.loads(x)["seq"] for x in p.read_text().splitlines()] == [1, 2, 3]


def _worker(path, k):
    log = AuditLog(path, KEY)
    for i in range(25):
        log.append(w=k, i=i)


def test_concurrent_processes_keep_chain_intact(tmp_path):
    p = tmp_path / "a.jsonl"
    procs = [mp.Process(target=_worker, args=(str(p), k)) for k in range(4)]
    [x.start() for x in procs]; [x.join() for x in procs]
    assert verify(p, KEY) == (True, 100, "OK — 100 entries, chain intact")


def test_fingerprint_is_keyed():
    assert fingerprint("call 98918698", KEY) != fingerprint("call 98918698", None)
    assert fingerprint("a", KEY) != fingerprint("a", bytes.fromhex("22" * 32))


def test_load_key_creates_private_file_once(tmp_path, monkeypatch):
    monkeypatch.delenv("AUDIT_HMAC_KEY", raising=False)
    p = tmp_path / "audit.jsonl"
    k1, k2 = load_key(p), load_key(p)
    assert k1 == k2 and len(k1) == 32
    assert oct(os.stat(tmp_path / "audit.key").st_mode)[-3:] == "600"
