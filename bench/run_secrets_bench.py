"""Measure secret / client-term detection on a synthetic set. All 'secrets' are fabricated and assembled from
fragments at run time so that no real-looking credential is stored in the repository.
    python bench/run_secrets_bench.py [-v]
Types: SECRET, TERM. Same metrics as the PII benchmark (recall per type, leak rate, false alarms on clean lines)."""
import random
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.pii import detect  # noqa: E402
from metrics import evaluate, print_report  # noqa: E402

rnd = random.Random(7)
def tok(n, alpha=string.ascii_letters + string.digits): return "".join(rnd.choice(alpha) for _ in range(n))

TERMS = ["Project Falcon", "Acme Holdings", "Orion-7", "مشروع النسر"]
LINES = [
    f"here is my key [SECRET:{'sk' + '-' + 'ant' + '-' + tok(40)}] can you test it",
    f"OPENAI_API_KEY=[SECRET:{'sk' + '-' + tok(48)}] in the .env",
    f"aws id [SECRET:{'AK' + 'IA' + tok(16, string.ascii_uppercase + string.digits)}] for the prod account",
    f"aws_secret_access_key = [SECRET:{tok(40)}]",
    f"git remote uses [SECRET:{'gh' + 'p_' + tok(36)}] as token",
    f"slack bot [SECRET:{'xo' + 'xb-' + tok(12, string.digits) + '-' + tok(24)}] posted twice",
    f"maps key [SECRET:{'AI' + 'za' + tok(35)}] is restricted",
    f"billing: [SECRET:{'sk' + '_live_' + tok(24)}]",
    f"Authorization: [SECRET:{'Bea' + 'rer ' + tok(40)}]",
    f"jwt [SECRET:{'ey' + 'J' + tok(20) + '.' + 'ey' + 'J' + tok(30) + '.' + tok(30)}] expired yesterday",
    "-----BEGIN RSA PRIVATE KEY-----\n[SECRET:MIIEowIBAAKCAQEA" + tok(60) + "\n-----END RSA PRIVATE KEY-----]",
    f"DATABASE_URL=postgres://admin:[SECRET:{tok(14)}]@db.internal:5432/app",
    "the admin password is [SECRET:hunter2024!] please reset it",
    "password: [SECRET:Tr0ub4dor&3] for the vpn",
    "mot de passe : [SECRET:Soleil2024!] pour le portail",
    "كلمة المرور: [SECRET:Zx9#mKq2] للنظام الداخلي",
    "DB_PASSWORD=[SECRET:s3cr3tValue99] # staging",
    'const apiKey = "[SECRET:' + tok(36) + ']";',
    "token = '[SECRET:" + tok(30, string.ascii_lowercase + string.digits) + "]'",
    f"just paste this somewhere safe [SECRET:{tok(44, string.ascii_letters + string.digits + '+/')}]",
    f"{{\"client_secret\": \"[SECRET:{tok(32)}]\"}}",
    "my pwd=[SECRET:Q!w2e3r4t5] never share",
    "api_key: [SECRET:" + tok(32, string.ascii_lowercase + string.digits) + "]",
    "the new passcode word is blue but the secret = [SECRET:" + tok(18) + "]",
    # client terms
    "Please summarise the risks of [TERM:Project Falcon] for the board",
    "email draft about [TERM:Acme Holdings] acquisition timing",
    "status of [TERM:orion-7] migration?",
    "ملخص عن [TERM:مشروع النسر] للإدارة",
    "compare PROJECT FALCON and the old plan, [TERM:Acme Holdings] is the buyer",
    "تقرير عن [TERM:Project Falcon] وتكلفته",
    # clean (tricky) lines: nothing should be flagged
    "How do I reset my password on the settings page?",
    "password: <your-password> goes in the config template",
    "The password is incorrect, show an error message",
    "explain the token bucket algorithm for rate limiting",
    "commit 9fceb02d0ae598e95dc970b74767f19372d61af8 fixed the bug",
    "request id 550e8400-e29b-41d4-a716-446655440000 timed out",
    "Bearer of bad news: the release slipped",
    "our password policy requires twelve characters",
    "what is a good api key rotation policy?",
    "the falcon is a bird of prey and orion is a constellation",
    "write a poem about secret santa",
    "SELECT name FROM users WHERE id = 5",
    "convert 1500 USD to EUR and explain the formula",
    "ما هي سياسة كلمات المرور الجيدة؟",
    "quelle est la différence entre un jeton et un cookie ?",
    "supercalifragilisticexpialidociousandmoreandmore is a long word",
]

def predict(text):
    return [(e.type, e.start, e.end) for e in detect(text, terms=TERMS) if e.type in ("SECRET", "TERM")]

if __name__ == "__main__":
    print_report(evaluate(LINES, predict), "-v" in sys.argv)
