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
