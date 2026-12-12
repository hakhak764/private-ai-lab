"""Tamper-evident audit log: JSON lines, each entry chained to the previous one.

Without a key the chain uses plain SHA-256 (legacy v0.1 format: detects accidental edits only).
With a secret key the chain uses HMAC-SHA256: someone who can write the file but does not hold the key
cannot re-compute a valid chain, so edits, deletions and forged entries are detected.

Each entry carries a sequence number. Deleting the *tail* of the log leaves a valid chain, so it can only be
caught against an external anchor ("<entries>:<last hash>") that the operator stores off the server:
`verify(path, key, anchor=...)`.

The prompt itself is never stored. Appends are safe across threads *and* processes (flock on the log file).
"""
import fcntl
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

GENESIS = "0" * 64


def load_key(audit_path: str | Path) -> bytes:
    """Secret for HMAC: env AUDIT_HMAC_KEY (hex), else a 0600 key file next to the log (created once)."""
    env = os.getenv("AUDIT_HMAC_KEY")
    if env:
        return bytes.fromhex(env.strip())
    kf = Path(audit_path).with_suffix(".key")
    if not kf.exists():
        fd = os.open(kf, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    return bytes.fromhex(kf.read_text().strip())


def _digest(entry: dict, key: bytes | None) -> str:
    body = json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hmac.new(key, body, hashlib.sha256).hexdigest() if key else hashlib.sha256(body).hexdigest()


def fingerprint(data: str, key: bytes | None) -> str:
    """Keyed fingerprint of a prompt: cannot be dictionary-attacked without the key (plain SHA could)."""
    raw = data.encode()
    return hmac.new(key, raw, hashlib.sha256).hexdigest() if key else hashlib.sha256(raw).hexdigest()


def _last_line(f) -> str | None:
    f.seek(0, os.SEEK_END)
    size = f.tell()
    chunk = 8192
    while True:
        start = max(0, size - chunk)
        f.seek(start)
        lines = [ln for ln in f.read(size - start).decode("utf-8").split("\n") if ln.strip()]
        if len(lines) >= 2 or start == 0:
            return lines[-1] if lines else None
        chunk *= 4


class AuditLog:
    def __init__(self, path: str | Path, key: bytes | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.key = key
        self._lock = threading.Lock()

    def append(self, **fields) -> str:
        with self._lock, open(self.path, "ab+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)  # serialises other processes too
            try:
                last = _last_line(f)
                prev, seq = (GENESIS, 0)
                if last:
                    e = json.loads(last)
                    prev, seq = e["hash"], e.get("seq", 0)
                entry = {"seq": seq + 1, "ts": round(time.time(), 3), **fields, "prev": prev}
                entry["hash"] = _digest(entry, self.key)
                f.write((json.dumps(entry, ensure_ascii=False) + "\n").encode("utf-8"))
                f.flush()
                os.fsync(f.fileno())
                return entry["hash"]
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)


def anchor(path: str | Path) -> str:
    """'<entries>:<last hash>' — store this OFF the server to detect deletion of the log's tail."""
    lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
    return f"{len(lines)}:{json.loads(lines[-1])['hash']}" if lines else f"0:{GENESIS}"


def verify(path: str | Path, key: bytes | None = None, anchor: str | None = None) -> tuple[bool, int, str]:
    """Return (ok, number_of_entries, message). `anchor` is a previously saved '<n>:<hash>'."""
    prev = GENESIS
    lines = [ln for ln in Path(path).read_text(encoding="utf-8").splitlines() if ln.strip()]
    hashes = []
    for n, line in enumerate(lines, start=1):
        entry = json.loads(line)
        claimed = entry.pop("hash")
        if entry.get("prev") != prev:
            return False, n, f"line {n}: chain broken (prev hash mismatch — line deleted or reordered?)"
        if _digest(entry, key) != claimed:
            return False, n, f"line {n}: content modified (hash mismatch)"
        if "seq" in entry and entry["seq"] != n:
            return False, n, f"line {n}: sequence number {entry['seq']} out of order"
        prev = claimed
        hashes.append(claimed)
    if anchor:
        a_n, a_hash = anchor.split(":")
        a_n = int(a_n)
        if len(lines) < a_n:
            return False, len(lines), f"log truncated: anchor says {a_n} entries, found {len(lines)}"
        if a_n and hashes[a_n - 1] != a_hash:
            return False, a_n, f"entry {a_n} does not match the anchor hash (history rewritten)"
    return True, len(lines), f"OK — {len(lines)} entries, chain intact"
