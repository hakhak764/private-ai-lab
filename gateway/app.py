"""Privacy-aware AI gateway — v0.1

POST /v1/chat  {"prompt": "...", "mode": "auto" | "local" | "frontier"}
  - authenticates the client (per-client keys, stored hashed)
  - detects PII; sensitive prompts stay on the private local model
  - non-sensitive HARD prompts go to Claude (if configured), after redaction; easy ones stay local
  - if Claude fails, a PII-free prompt falls back to the local model
  - every decision (route, reason, difficulty, token usage) goes to a tamper-evident audit log
"""
import asyncio
import hashlib
import json
import os
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field

from .audit import AuditLog, fingerprint, load_key
from .pii import detect, redact
from .router import decide
from .secrets import load_terms
from .injection import injection_suspected

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "qwen3:8b")
FRONTIER_MODEL = os.getenv("FRONTIER_MODEL", "claude-sonnet-5-5")
KEYS_FILE = Path(os.getenv("KEYS_FILE", "keys.json"))
AUDIT_FILE = os.getenv("AUDIT_FILE", "audit/audit.jsonl")
INJECTION_CHECK = os.getenv("INJECTION_CHECK", "1") == "1"
INJECTION_BLOCK_FRONTIER = os.getenv("INJECTION_BLOCK_FRONTIER", "1") == "1"
OUTPUT_SCAN = os.getenv("OUTPUT_SCAN", "1") == "1"
PII_PRESIDIO = os.getenv("PII_PRESIDIO", "0") == "1"  # optional extra PER/LOC layer (gateway/presidio_layer.py)
PII_LLM = os.getenv("PII_LLM", "0") == "1"  # enable the local-LLM context layer for names/places
# Fail-closed: without the context layer, names/places are mostly invisible, so nothing may leave the machine.
REQUIRE_PII_LLM = os.getenv("REQUIRE_PII_LLM", "1") == "1"
MAX_PROMPT_CHARS = int(os.getenv("MAX_PROMPT_CHARS", "8000"))
RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "30"))          # per client key
AUTH_FAIL_PER_MIN = int(os.getenv("AUTH_FAIL_PER_MIN", "20"))            # per source IP
FRONTIER_DAILY_TOKENS = int(os.getenv("FRONTIER_DAILY_TOKENS", "0"))     # per client, 0 = unlimited
# Optional: ask the PRIVATE local model whether an "easy" (by keywords) prompt is really hard. Off by default —
# adds one local call per request and its accuracy has not been measured on real traffic yet.
DIFFICULTY_LLM = os.getenv("DIFFICULTY_LLM", "0") == "1"

app = FastAPI(title="Private AI Gateway", version="0.3")
app.state.transport = None  # tests inject a mock transport here
audit = AuditLog(AUDIT_FILE, load_key(AUDIT_FILE))


class ChatIn(BaseModel):
    prompt: str = Field(min_length=1, max_length=MAX_PROMPT_CHARS)
    mode: Literal["auto", "local", "frontier"] = "auto"


_hits: dict[tuple[str, str], deque] = defaultdict(deque)   # in-memory sliding windows (reset on restart)
_tokens: dict[tuple[str, str], int] = defaultdict(int)
counters: dict[str, int] = defaultdict(int)                  # route / reason / event counts since start       # frontier tokens per client per UTC day


def _rate_ok(bucket: str, who: str, limit: int) -> bool:
    now, q = time.monotonic(), _hits[(bucket, who)]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= limit:
        return False
    q.append(now)
    return True


def _source_ip(request: Request) -> str:
    # behind Caddy on loopback the real address arrives in X-Forwarded-For (set by Caddy, not by the client)
    xff = request.headers.get("x-forwarded-for", "")
    return xff.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def _client_for(authorization: str | None, request: Request) -> str:
    ip = _source_ip(request)
    if not _rate_ok("auth_fail_peek", ip, AUTH_FAIL_PER_MIN * 5):  # hard stop for floods, even before hashing
        raise HTTPException(429, "too many requests")
    client = None
    if authorization and authorization.startswith("Bearer "):
        key_hash = hashlib.sha256(authorization[7:].strip().encode()).hexdigest()
        keys = json.loads(KEYS_FILE.read_text()) if KEYS_FILE.exists() else {}
        client = keys.get(key_hash)
    if client:
        return client
    if not _rate_ok("auth_fail", ip, AUTH_FAIL_PER_MIN):
        raise HTTPException(429, "too many failed attempts")
    counters["event:auth_failed"] += 1
    audit.append(event="auth_failed", source_ip=ip,
                 reason="missing_key" if not authorization else "invalid_key")
    raise HTTPException(401, "missing API key" if not authorization else "invalid API key")


def _http() -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=180, transport=app.state.transport)


async def _ask_local(prompt: str) -> str:
    payload = {"model": LOCAL_MODEL, "prompt": prompt, "stream": False}
    if LOCAL_MODEL.startswith("qwen3"):
        payload["think"] = False
    async with _http() as c:
        r = await c.post(f"{OLLAMA_URL}/api/generate", json=payload)
        r.raise_for_status()
        text = r.json().get("response", "")
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


async def _ask_frontier(prompt: str) -> tuple[str, dict]:
    async with _http() as c:
        r = await c.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
            json={"model": FRONTIER_MODEL, "max_tokens": 1024,
                  "messages": [{"role": "user", "content": prompt}]},
        )
        r.raise_for_status()
        data = r.json()
        usage = data.get("usage", {})
        return ("".join(b.get("text", "") for b in data.get("content", [])),
                {"input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens")})


_TRIAGE = ("You triage requests for an AI gateway. Answer JSON only: {\"difficulty\":\"easy\"} or {\"difficulty\":\"hard\"}.\n"
           "hard = needs multi-step reasoning, debugging, diagnosis of an unknown cause, legal/compliance judgement, "
           "analysis or comparison of options, or long structured writing. easy = lookup, definition, translation, "
           "rewrite, short answer.\nRequest: ")


async def _llm_says_hard(prompt: str) -> bool:
    payload = {"model": LOCAL_MODEL, "prompt": _TRIAGE + prompt[:2000], "stream": False, "format": "json",
               "options": {"temperature": 0}}
    if LOCAL_MODEL.startswith("qwen3"):
        payload["think"] = False
    try:
        async with _http() as c:
            r = await c.post(f"{OLLAMA_URL}/api/generate", json=payload)
            r.raise_for_status()
            return json.loads(r.json().get("response", "{}")).get("difficulty") == "hard"
    except Exception:
        return False  # triage is an optimisation: on any failure keep the keyword decision


@app.get("/health")
def health():
    return {"status": "ok"}  # deliberately minimal: configuration is only shown to authenticated clients


@app.get("/v1/status")
def status(request: Request, authorization: str | None = Header(default=None)):
    _client_for(authorization, request)
    return {"status": "ok", "version": app.version, "local_model": LOCAL_MODEL, "pii_llm_layer": PII_LLM, "pii_presidio_layer": PII_PRESIDIO,
            "frontier": "configured" if os.getenv("ANTHROPIC_API_KEY") else "not configured",
            "frontier_allowed": bool(os.getenv("ANTHROPIC_API_KEY")) and (PII_LLM or not REQUIRE_PII_LLM),
            "difficulty_llm": DIFFICULTY_LLM, "counters": dict(counters)}


@app.post("/v1/chat")
async def chat(body: ChatIn, request: Request, authorization: str | None = Header(default=None)):
    client = _client_for(authorization, request)
    if not _rate_ok("chat", client, RATE_LIMIT_PER_MIN):
        counters["event:rate_limited"] += 1
        audit.append(event="rate_limited", client=client)
        raise HTTPException(429, "rate limit exceeded")
    t0 = time.perf_counter()
    # detection can call the local LLM (seconds): keep it off the event loop so other clients are not frozen
    terms = load_terms(client)                      # this client's confidential terms (TERMS_DIR), re-read when the file changes
    entities = await asyncio.to_thread(detect, body.prompt, PII_LLM, PII_PRESIDIO, terms)
    pii_types = sorted({e.type for e in entities})   # includes SECRET and TERM: routed exactly like PII
    injection = INJECTION_CHECK and injection_suspected(body.prompt)
    decision = decide(body.prompt, pii_found=bool(pii_types), mode=body.mode,
                      frontier_ok=bool(os.getenv("ANTHROPIC_API_KEY")),
                      pii_verified=PII_LLM or not REQUIRE_PII_LLM, injection=injection and INJECTION_BLOCK_FRONTIER)
    route, reason = decision.route, decision.reason
    if DIFFICULTY_LLM and reason == "easy_stays_local" and await _llm_says_hard(body.prompt):
        route, reason = "frontier", "hard_by_llm_triage"   # only reachable when PII-free and frontier is allowed
    day = time.strftime("%Y-%m-%d", time.gmtime())
    if route == "frontier" and FRONTIER_DAILY_TOKENS and _tokens[(client, day)] >= FRONTIER_DAILY_TOKENS:
        route, reason = "local", "frontier_quota_exceeded"

    status, answer, usage, fell_back, egress = "ok", "", {}, False, None
    try:
        if route == "frontier":
            safe_prompt, _ = redact(body.prompt, PII_LLM, entities)  # defence in depth: never send raw PII out
            # egress ledger: a keyed fingerprint + size of EXACTLY what leaves the machine (not the text itself)
            egress = {"hmac": fingerprint(safe_prompt, audit.key), "chars": len(safe_prompt)}
            try:
                answer, usage = await _ask_frontier(safe_prompt)
                _tokens[(client, day)] += (usage.get("input_tokens") or 0) + (usage.get("output_tokens") or 0)
            except Exception:
                # safe: the prompt has no PII, and the local model is private by design
                route, reason, fell_back = "local", "frontier_failed_fallback_local", True
                answer = await _ask_local(body.prompt)
        else:
            answer = await _ask_local(body.prompt)
    except Exception as exc:  # upstream failure is logged, then reported
        status = f"error:{type(exc).__name__}"

    # output side: scan the answer (rules only, no model call). Local answers legitimately repeat the user's own data,
    # so they are only flagged; an answer from the EXTERNAL model is redacted for secrets/client terms, which
    # cannot be legitimate there because the prompt that produced it contained none.
    output_flags, redacted_out = [], False
    if status == "ok" and OUTPUT_SCAN and answer:
        out_ents = await asyncio.to_thread(detect, answer, False, False, terms)
        output_flags = sorted({e.type for e in out_ents})
        if route == "frontier" and not fell_back:
            bad = [e for e in out_ents if e.type in ("SECRET", "TERM")]
            if bad:
                answer, _ = redact(answer, False, bad)
                redacted_out = True
        for f in output_flags:
            counters[f"output_flag:{f}"] += 1
    if injection:
        counters["event:injection_suspected"] += 1
    counters[f"route:{route}"] += 1
    counters[f"reason:{reason}"] += 1
    audit_id = audit.append(
        client=client, route=route, reason=reason,
        model=FRONTIER_MODEL if route == "frontier" else LOCAL_MODEL,
        pii_types=pii_types,
        difficulty=decision.difficulty, difficulty_score=decision.score, difficulty_cues=decision.cues,
        fell_back=fell_back, usage=usage, egress=egress,
        prompt_hmac=fingerprint(body.prompt, audit.key),
        prompt_chars=len(body.prompt),
        latency_ms=round((time.perf_counter() - t0) * 1000),
        status=status, injection=injection, output_flags=output_flags, output_redacted=redacted_out,
    )
    if status != "ok":
        raise HTTPException(502, f"upstream model failed ({status}); audit {audit_id[:12]}")
    return {"answer": answer, "route": route, "reason": reason, "difficulty": decision.difficulty,
            "pii_detected": pii_types, "injection_suspected": injection,
            "output_flags": output_flags, "output_redacted": redacted_out, "audit_id": audit_id[:12]}
