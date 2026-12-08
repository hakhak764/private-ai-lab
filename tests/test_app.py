import hashlib
import importlib
import json

import httpx
from fastapi.testclient import TestClient


def make_app(tmp_path, monkeypatch, frontier=False):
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
            return httpx.Response(200, json={"content": [{"type": "text", "text": "frontier says hi"}]})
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


def test_no_pii_goes_frontier(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": "Explain DNS simply"}, headers=h).json()
    assert r["route"] == "frontier" and r["answer"] == "frontier says hi"


def test_no_frontier_falls_back_local(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch)
    r = c.post("/v1/chat", json={"prompt": "Explain DNS simply"}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "frontier_not_configured"
