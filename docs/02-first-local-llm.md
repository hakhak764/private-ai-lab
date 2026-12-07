# 02 — First private LLM running locally (2026-12-07)

## Result
- Ollama 0.40.21 running as a local API on `127.0.0.1:11434` (CPU only, no GPU)
- Model: `qwen2.5:1.5b` (986 MB) — answered an Arabic prompt fully offline
- Verified the model download with Ollama's sha256 digest check

## Problems solved (real troubleshooting)
1. **Install script failed** — missing `zstd` → installed it with apt.
2. **Unstable connection** — the script's download kept timing out and restarted from zero each time.
   Fix: downloaded the tarball with `wget -c --tries=0` (resumable), then extracted it manually.
3. **`llama-server binary not found`** — two Ollama copies existed: a broken partial one in `/usr/local`
   (from the interrupted install) and a complete one in `/usr`. `which ollama` showed the broken one was running.
   Fix: extracted the complete archive into `/usr/local` and removed the duplicate in `/usr`.
4. **`bind: address already in use`** — a second `ollama serve` was started; port 11434 was already held by the first. Expected behaviour.

## Lessons
- First question when a tool "can't find its files": `which <tool>`.
- On a slow or unstable link, always use resumable downloads.
- Small models prove the architecture, not answer quality — larger models go on the server.
