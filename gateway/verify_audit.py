"""Usage: python -m gateway.verify_audit [audit.jsonl] [--key-file F | --key-hex H] [--anchor N:HASH] [--print-anchor]

--print-anchor prints '<entries>:<last hash>' — save it somewhere the gateway server cannot write
(your laptop, a ticket, a git commit). Verifying later with --anchor detects deleted entries at the end of the log."""
import argparse
import os
import sys
from pathlib import Path

from .audit import anchor as make_anchor, verify

ap = argparse.ArgumentParser()
ap.add_argument("path", nargs="?", default="audit/audit.jsonl")
ap.add_argument("--key-file")
ap.add_argument("--key-hex", default=os.getenv("AUDIT_HMAC_KEY"))
ap.add_argument("--anchor")
ap.add_argument("--print-anchor", action="store_true")
a = ap.parse_args()

key = bytes.fromhex(Path(a.key_file).read_text().strip()) if a.key_file else (bytes.fromhex(a.key_hex) if a.key_hex else None)
ok, n, msg = verify(a.path, key, a.anchor)
print(("✅ " if ok else "❌ ") + msg + ("" if key else "  [no key: legacy SHA-256 mode]"))
if ok and a.print_anchor:
    print("anchor:", make_anchor(a.path))
sys.exit(0 if ok else 1)
