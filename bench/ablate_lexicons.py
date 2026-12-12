"""Ablation: how much of a result comes from the Tunisia-first LEXICONS (names, surnames, places) versus the context rules
(cues, titles, patterns)? Removes the lexicons added in names.py v0.6 and re-measures. Context rules alone generalise better
to names the author never listed, so this is the more honest number when the test set was written by the rule author.
    python bench/ablate_lexicons.py bench/tn_heldout_v4.txt"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
import gateway.names as n  # noqa: E402
import gateway.pii as pii  # noqa: E402
from metrics import evaluate, load, print_report  # noqa: E402

n.FIRST_AR -= n.TN_FIRST_AR
n.FIRST_LAT -= n.TN_FIRST_LAT
n.CITIES_AR -= set(n.TN_PLACES_AR)
n.SURNAMES_LAT.clear(); n.SURNAMES_AR.clear(); n.TN_PLACES_LAT.clear(); n.TN_PLACES_AR.clear(); n._PLACE_RX = None
print("Mode: rules only, v0.6 lexicons REMOVED (context rules + pre-v0.6 lexicons)")
print_report(evaluate(load(sys.argv[1]), lambda t: [(e.type, e.start, e.end) for e in pii.detect(t) if e.type != "UNVERIFIED"]), "-v" in sys.argv)
