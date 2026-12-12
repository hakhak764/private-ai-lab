"""Verify that the gold PER/LOC tokens of a probe file are absent from every lexicon (so the probe really measures unseen names)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import gateway.names as n
from metrics import load, parse
lex = {w.lower() for w in n.FIRST_AR | n.FIRST_LAT | n.SURNAMES_LAT | n.SURNAMES_AR | n.CITIES_AR | n.CITIES_LAT | n.AMBIG_AR}
lex |= {p.lower() for p in n.TN_PLACES_AR + n.TN_PLACES_LAT}
hits = []
for line in load(sys.argv[1]):
    text, gold = parse(line)
    for t, s, e in gold:
        if t in ("PER", "LOC"):
            span = text[s:e].lower()
            toks = [w for w in span.replace("،", " ").replace(",", " ").split()]
            bad = [w for w in toks + [span] if w in lex or (w[:1] in "وبلف" and w[1:] in lex) or (w.startswith("ال") and w[2:] in lex)]
            if bad:
                hits.append((text[s:e], bad))
print(f"gold PER/LOC spans containing a lexicon word: {len(hits)}"); [print("  ", h) for h in hits]
