"""Memory (peak RSS) and per-call latency of detect(), rules only vs rules + Presidio. Run in the Presidio env.
    python bench/measure_resources.py [--presidio]   (one mode per process, so RSS numbers are not mixed)"""
import resource, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from gateway.pii import detect
from metrics import load, parse

use = "--presidio" in sys.argv
texts = [parse(l)[0] for l in load(str(Path(__file__).parent / "arabic_pii_v3_heldout.txt"))]
rss = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
before = rss(); t0 = time.time(); detect(texts[0], False, use); first = time.time() - t0
lat = []
for t in texts:
    t0 = time.perf_counter(); detect(t, False, use); lat.append((time.perf_counter() - t0) * 1000)
lat.sort()
print(f"mode={'rules+Presidio' if use else 'rules only'} sentences={len(lat)} RSS_before={before:.0f}MB peak_RSS={rss():.0f}MB "
      f"first_call={first:.1f}s median={statistics.median(lat):.1f}ms p95={lat[int(.95*len(lat))-1]:.1f}ms max={lat[-1]:.1f}ms")
