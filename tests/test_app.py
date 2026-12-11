import hashlib
import importlib
import json

import httpx
from fastapi.testclient import TestClient


def make_app(tmp_path, monkeypatch, frontier=False, fail_frontier=False):
    key = "test-key"
    (tmp_path / "keys.json").write_text(json.dumps({hashlib.sha256(key.encode()).hexdigest(): "acme"}))
    monkeypatch.setenv("KEYS_FILE", str(tmp_path / "keys.json"))
    monkeypatch.setenv("AUDIT_FILE", str(tmp_path / "audit.jsonl"))
    if frontier:
        monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    else:
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    import gateway.app as m
    m = importlib.reload(m)
    seen = []

    def handler(req):
        seen.append((req.url.host, json.loads(req.content)))
        if req.url.host == "api.anthropic.com":
            if fail_frontier:
                return httpx.Response(500, json={"error": "boom"})
            return httpx.Response(200, json={"content": [{"type": "text", "text": "frontier says hi"}],
                                             "usage": {"input_tokens": 11, "output_tokens": 7}})
        return httpx.Response(200, json={"response": "<think>x</think>local says hi"})

    m.app.state.transport = httpx.MockTransport(handler)
    return TestClient(m.app), {"Authorization": f"Bearer {key}"}, seen, tmp_path / "audit.jsonl"


def test_auth(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch)
    assert c.post("/v1/chat", json={"prompt": "hi"}).status_code == 401
    assert c.post("/v1/chat", json={"prompt": "hi"}, headers={"Authorization": "Bearer nope"}).status_code == 401


def test_pii_stays_local_even_with_frontier(tmp_path, monkeypatch):
    c, h, seen, audit = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": "عيطلي ع 98918698"}, headers=h).json()
    assert r["route"] == "local" and r["pii_detected"] == ["PHONE"] and r["answer"] == "local says hi"
    assert all(host != "api.anthropic.com" for host, _ in seen)
    line = audit.read_text()
    assert "98918698" not in line  # prompt never stored in the audit log


HARD = "Analyze the trade-offs of two database architectures step by step and compare their failure modes."


def test_easy_no_pii_stays_local(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": "Explain DNS simply"}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "easy_stays_local" and r["difficulty"] == "easy"
    assert all(host != "api.anthropic.com" for host, _ in seen)


def test_hard_no_pii_goes_frontier_and_logs_usage(tmp_path, monkeypatch):
    c, h, _, audit = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()
    assert r["route"] == "frontier" and r["answer"] == "frontier says hi" and r["difficulty"] == "hard"
    entry = json.loads(audit.read_text().splitlines()[-1])
    assert entry["usage"] == {"input_tokens": 11, "output_tokens": 7}
    assert entry["difficulty"] == "hard" and entry["fell_back"] is False


def test_hard_with_pii_still_local(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": HARD + " Client phone 98918698"}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "pii_detected"
    assert all(host != "api.anthropic.com" for host, _ in seen)


def test_mode_frontier_forces_frontier_when_clean(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": "Explain DNS simply", "mode": "frontier"}, headers=h).json()
    assert r["route"] == "frontier"


def test_mode_frontier_never_overrides_pii(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": "call 98918698", "mode": "frontier"}, headers=h).json()
    assert r["route"] == "local"
    assert all(host != "api.anthropic.com" for host, _ in seen)


def test_frontier_failure_falls_back_local(tmp_path, monkeypatch):
    c, h, _, audit = make_app(tmp_path, monkeypatch, frontier=True, fail_frontier=True)
    r = c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "frontier_failed_fallback_local"
    entry = json.loads(audit.read_text().splitlines()[-1])
    assert entry["fell_back"] is True and entry["route"] == "local"


def test_invalid_mode_rejected(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch)
    assert c.post("/v1/chat", json={"prompt": "hi", "mode": "bogus"}, headers=h).status_code == 422


def test_audit_chain_intact_after_mixed_routes(tmp_path, monkeypatch):
    from gateway.audit import verify
    c, h, _, audit = make_app(tmp_path, monkeypatch, frontier=True)
    for p in (HARD, "Explain DNS simply", "call 98918698"):
        c.post("/v1/chat", json={"prompt": p}, headers=h)
    ok, n, _ = verify(audit)
    assert ok and n == 3


def test_no_frontier_falls_back_local(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch)
    r = c.post("/v1/chat", json={"prompt": "Explain DNS simply"}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "frontier_not_configured"
