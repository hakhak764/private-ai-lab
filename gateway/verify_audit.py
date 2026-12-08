import sys
from .audit import verify

ok, n, msg = verify(sys.argv[1] if len(sys.argv) > 1 else "audit/audit.jsonl")
print(("✅ " if ok else "❌ ") + msg)
sys.exit(0 if ok else 1)
