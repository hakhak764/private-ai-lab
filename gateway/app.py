"""Privacy-aware AI gateway — v0.1

POST /v1/chat  {"prompt": "...", "mode": "auto" | "local"}
  - authenticates the client (per-client keys, stored hashed)
  - detects PII; sensitive prompts stay on the private local model
  - non-sensitive prompts may go to a frontier API (if configured), after redaction
  - every decision goes to a tamper-evident audit log
"""
import hashlib
import json
import os
import re
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from .audit import AuditLog
from .pii import detect, redact

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
LOCAL_MODEL = os.getenv("LOCAL_MODEL", "qwen3:8b")
FRONTIER_MODEL = os.getenv("FRONTIER_MODEL", "claude-sonnet-5-5")
KEYS_FILE = Path(os.getenv("KEYS_FILE", "keys.json"))
AUDIT_FILE = os.getenv("AUDIT_FILE", "audit/audit.jsonl")
PII_LLM = os.getenv("PII_LLM", "0") == "1"  # enable the local-LLM context layer for names/places

app = FastAPI(title="Private AI Gateway", version="0.1")
app.state.transport = None  # tests inject a mock transport here
audit = AuditLog(AUDIT_FILE)


class ChatIn(BaseModel):
    prompt: str
    mode: str = "auto"  # "auto" or "local"


def _client_for(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "missing API key")
    key_hash = hashlib.sha256(authorization[7:].strip().encode()).hexdigest()
    keys = json.loads(KEYS_FILE.read_text()) if KEYS_FILE.exists() else {}
    client = keys.get(key_hash)
    if not client:
        raise HTTPException(401, "invalid API key")
    return client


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


async def _ask_frontier(prompt: str) -> str:
    async with _http() as c:
        r = await c.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"},
            json={"model": FRONTIER_MODEL, "max_tokens": 1024,
                  "messages": [{"role": "user", "content": prompt}]},
        )
        r.raise_for_status()
        return "".join(b.get("text", "") for b in r.json().get("content", []))


@app.get("/health")
def health():
    return {"status": "ok", "local_model": LOCAL_MODEL, "pii_llm_layer": PII_LLM,
            "frontier": "configured" if os.getenv("ANTHROPIC_API_KEY") else "not configured"}


@app.post("/v1/chat")
async def chat(body: ChatIn, authorization: str | None = Header(default=None)):
    client = _client_for(authorization)
    t0 = time.perf_counter()
    pii_types = sorted({e.type for e in detect(body.prompt, PII_LLM)})
    frontier_ok = bool(os.getenv("ANTHROPIC_API_KEY"))

    if pii_types:
        route, reason = "local", "pii_detected"
    elif body.mode == "local":
        route, reason = "local", "client_requested_local"
    elif frontier_ok:
        route, reason = "frontier", "no_pii"
    else:
        route, reason = "local", "frontier_not_configured"

    status, answer = "ok", ""
    try:
        if route == "frontier":
            safe_prompt, _ = redact(body.prompt, PII_LLM)  # defence in depth: never send raw PII out
            answer = await _ask_frontier(safe_prompt)
        else:
            answer = await _ask_local(body.prompt)
    except Exception as exc:  # upstream failure is logged, then reported
        status = f"error:{type(exc).__name__}"

    audit_id = audit.append(
        client=client, route=route, reason=reason,
        model=FRONTIER_MODEL if route == "frontier" else LOCAL_MODEL,
        pii_types=pii_types,
        prompt_sha256=hashlib.sha256(body.prompt.encode()).hexdigest(),
        prompt_chars=len(body.prompt),
        latency_ms=round((time.perf_counter() - t0) * 1000),
        status=status,
    )
    if status != "ok":
        raise HTTPException(502, f"upstream model failed ({status}); audit {audit_id[:12]}")
    return {"answer": answer, "route": route, "reason": reason,
            "pii_detected": pii_types, "audit_id": audit_id[:12]}
