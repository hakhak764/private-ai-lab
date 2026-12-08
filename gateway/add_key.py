"""Create a client API key. Only its SHA-256 hash is stored in keys.json; the key is shown once."""
import hashlib
import json
import secrets
import sys
from pathlib import Path

path = Path(sys.argv[2] if len(sys.argv) > 2 else "keys.json")
client = sys.argv[1] if len(sys.argv) > 1 else sys.exit("usage: python -m gateway.add_key <client-name> [keys.json]")
keys = json.loads(path.read_text()) if path.exists() else {}
key = secrets.token_hex(32)
keys[hashlib.sha256(key.encode()).hexdigest()] = client
path.write_text(json.dumps(keys, indent=2))
path.chmod(0o600)
print(f"client: {client}\nkey (shown once): {key}")
