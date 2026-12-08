"""Tamper-evident audit log: JSON lines, each entry chained to the previous one by SHA-256.

The prompt itself is never stored — only its hash, length and the PII types found.
Editing, deleting or reordering any line breaks the chain and is detected by verify().
"""
import hashlib
import json
import threading
import time
from pathlib import Path

GENESIS = "0" * 64


def _digest(entry: dict) -> str:
    body = json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()


class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._prev = GENESIS
        if self.path.exists():
            lines = self.path.read_text(encoding="utf-8").splitlines()
            if lines:
                self._prev = json.loads(lines[-1])["hash"]

    def append(self, **fields) -> str:
        with self._lock:
            entry = {"ts": round(time.time(), 3), **fields, "prev": self._prev}
            entry["hash"] = _digest(entry)
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
            self._prev = entry["hash"]
            return entry["hash"]


def verify(path: str | Path) -> tuple[bool, int, str]:
    """Return (ok, number_of_entries, message)."""
    prev = GENESIS
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    for n, line in enumerate(lines, start=1):
        entry = json.loads(line)
        claimed = entry.pop("hash")
        if entry.get("prev") != prev:
            return False, n, f"line {n}: chain broken (prev hash mismatch — line deleted or reordered?)"
        if _digest(entry) != claimed:
            return False, n, f"line {n}: content modified (hash mismatch)"
        prev = claimed
    return True, len(lines), f"OK — {len(lines)} entries, chain intact"
