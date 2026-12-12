import hashlib
import importlib
import json

import httpx
from fastapi.testclient import TestClient


def make_app(tmp_path, monkeypatch, frontier=False, fail_frontier=False, strict=False, env=None):
    key = "test-key"
    (tmp_path / "keys.json").write_text(json.dumps({hashlib.sha256(key.encode()).hexdigest(): "acme"}))
    monkeypatch.setenv("KEYS_FILE", str(tmp_path / "keys.json"))
    monkeypatch.setenv("AUDIT_FILE", str(tmp_path / "audit.jsonl"))
    # most tests exercise routing; "strict" keeps the production default (fail-closed without the LLM layer)
    monkeypatch.setenv("REQUIRE_PII_LLM", "1" if strict else "0")
    for k, v in (env or {}).items():
        monkeypatch.setenv(k, v)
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
    from gateway.audit import load_key
    ok, n, _ = verify(audit, load_key(audit))
    assert ok and n == 3


def test_no_frontier_falls_back_local(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch)
    r = c.post("/v1/chat", json={"prompt": "Explain DNS simply"}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "frontier_not_configured"


# ---- v0.3: fail-closed, limits, auth logging ---------------------------------------------------
def last_entry(audit):
    return json.loads(audit.read_text().splitlines()[-1])


def test_fail_closed_without_llm_layer(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True, strict=True)
    r = c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "pii_layer_not_verified"
    assert all(host != "api.anthropic.com" for host, _ in seen)


def test_frontier_allowed_when_llm_layer_active(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, frontier=True, strict=True, env={"PII_LLM": "1"})
    monkeypatch.setattr("gateway.pii.llm_entities", lambda text: [])
    assert c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()["route"] == "frontier"


def test_llm_layer_down_fails_closed_to_local(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True, strict=True, env={"PII_LLM": "1"})
    def boom(text):
        raise RuntimeError("ollama down")
    monkeypatch.setattr("gateway.pii.llm_entities", boom)
    r = c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()
    assert r["route"] == "local" and "UNVERIFIED" in r["pii_detected"]
    assert all(host != "api.anthropic.com" for host, _ in seen)


def test_evasive_phone_never_reaches_frontier(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True)
    r = c.post("/v1/chat", json={"prompt": HARD + " reach me on 9 8 9 1 8 6 9 8"}, headers=h).json()
    assert r["route"] == "local"
    assert all(host != "api.anthropic.com" for host, _ in seen)


def test_prompt_size_limit(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, env={"MAX_PROMPT_CHARS": "100"})
    assert c.post("/v1/chat", json={"prompt": "x" * 101}, headers=h).status_code == 422
    assert c.post("/v1/chat", json={"prompt": ""}, headers=h).status_code == 422
    assert c.post("/v1/chat", json={"prompt": "x" * 100}, headers=h).status_code == 200


def test_rate_limit_per_client(tmp_path, monkeypatch):
    c, h, _, audit = make_app(tmp_path, monkeypatch, env={"RATE_LIMIT_PER_MIN": "2"})
    codes = [c.post("/v1/chat", json={"prompt": "hi"}, headers=h).status_code for _ in range(4)]
    assert codes == [200, 200, 429, 429]
    assert last_entry(audit)["event"] == "rate_limited"


def test_failed_auth_is_logged_and_throttled(tmp_path, monkeypatch):
    c, h, _, audit = make_app(tmp_path, monkeypatch, env={"AUTH_FAIL_PER_MIN": "3"})
    bad = {"Authorization": "Bearer nope", "X-Forwarded-For": "203.0.113.9"}
    codes = [c.post("/v1/chat", json={"prompt": "hi"}, headers=bad).status_code for _ in range(5)]
    assert codes[:3] == [401, 401, 401] and codes[3:] == [429, 429]
    e = json.loads(audit.read_text().splitlines()[0])
    assert e["event"] == "auth_failed" and e["source_ip"] == "203.0.113.9" and e["reason"] == "invalid_key"
    assert "nope" not in audit.read_text()                       # the wrong key itself is never logged
    assert c.post("/v1/chat", json={"prompt": "hi"}, headers=h).status_code == 200  # other sources unaffected


def test_frontier_daily_token_quota(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, frontier=True, env={"FRONTIER_DAILY_TOKENS": "10"})
    first = c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()      # uses 18 tokens
    second = c.post("/v1/chat", json={"prompt": HARD}, headers=h).json()
    assert first["route"] == "frontier"
    assert second["route"] == "local" and second["reason"] == "frontier_quota_exceeded"


def test_health_is_minimal_and_status_needs_auth(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, frontier=True)
    assert c.get("/health").json() == {"status": "ok"}
    assert c.get("/v1/status").status_code == 401
    st = c.get("/v1/status", headers=h).json()
    assert st["frontier"] == "configured" and "local_model" in st


def test_audit_uses_keyed_fingerprint_not_plain_sha(tmp_path, monkeypatch):
    c, h, _, audit = make_app(tmp_path, monkeypatch)
    c.post("/v1/chat", json={"prompt": "call 98918698"}, headers=h)
    e = last_entry(audit)
    assert "prompt_sha256" not in e and len(e["prompt_hmac"]) == 64
    assert e["prompt_hmac"] != hashlib.sha256(b"call 98918698").hexdigest()
    assert "98918698" not in audit.read_text()


def test_llm_triage_promotes_open_ended_hard_prompt(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True, env={"DIFFICULTY_LLM": "1"})
    import httpx as _h
    def handler(req):
        seen.append((req.url.host, json.loads(req.content)))
        if req.url.host == "api.anthropic.com":
            return _h.Response(200, json={"content": [{"type": "text", "text": "frontier says hi"}]})
        if "triage requests" in json.loads(req.content).get("prompt", ""):
            return _h.Response(200, json={"response": '{"difficulty":"hard"}'})
        return _h.Response(200, json={"response": "local"})
    import gateway.app as m
    m.app.state.transport = _h.MockTransport(handler)
    r = c.post("/v1/chat", json={"prompt": "Why do my pods restart every few minutes with clean logs?"}, headers=h).json()
    assert r["route"] == "frontier" and r["reason"] == "hard_by_llm_triage"


def test_llm_triage_never_applies_to_pii(tmp_path, monkeypatch):
    c, h, seen, _ = make_app(tmp_path, monkeypatch, frontier=True, env={"DIFFICULTY_LLM": "1"})
    r = c.post("/v1/chat", json={"prompt": "call 98918698 about the pods"}, headers=h).json()
    assert r["route"] == "local" and r["reason"] == "pii_detected"
    assert not any("triage requests" in b.get("prompt", "") for _, b in seen)


def test_llm_triage_failure_keeps_keyword_decision(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, frontier=True, env={"DIFFICULTY_LLM": "1"})
    r = c.post("/v1/chat", json={"prompt": "What is a firewall?"}, headers=h).json()
    assert r["route"] == "local"      # mock replies with non-JSON for the triage call -> no promotion


def test_status_counters(tmp_path, monkeypatch):
    c, h, _, _ = make_app(tmp_path, monkeypatch, frontier=True)
    c.post("/v1/chat", json={"prompt": HARD}, headers=h)
    c.post("/v1/chat", json={"prompt": "hi"}, headers={"Authorization": "Bearer bad"})
    st = c.get("/v1/status", headers=h).json()["counters"]
    assert st["route:frontier"] == 1 and st["event:auth_failed"] == 1


def test_egress_ledger_records_what_left_only_for_frontier(tmp_path, monkeypatch):
    from gateway.audit import fingerprint, load_key
    c, h, seen, audit = make_app(tmp_path, monkeypatch, frontier=True)
    c.post("/v1/chat", json={"prompt": HARD}, headers=h)
    c.post("/v1/chat", json={"prompt": "call 98918698"}, headers=h)
    lines = [json.loads(x) for x in audit.read_text().splitlines()]
    sent = [b["messages"][0]["content"] for host, b in seen if host == "api.anthropic.com"]
    assert len(sent) == 1
    assert lines[0]["egress"] == {"hmac": fingerprint(sent[0], load_key(audit)), "chars": len(sent[0])}
    assert lines[1]["egress"] is None and lines[1]["route"] == "local"
