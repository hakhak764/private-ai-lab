#!/usr/bin/env bash
# Measures the detector WITH the server's local model on the Arabic and Portuguese test sets. Read-only: writes nothing
# on the server, sends nothing out, calls no external API. Run it yourself on the server (Ollama must be running):
#   cd /opt/private-ai-lab && bash infra/measure-detector.sh [model]     (default model: $LOCAL_MODEL or qwen2.5:0.5b)
set -euo pipefail
cd "$(dirname "$0")/.."
export NER_MODEL="${1:-${NER_MODEL:-${LOCAL_MODEL:-qwen2.5:0.5b}}}"
PY="${PY:-.venv/bin/python}"
echo "model: $NER_MODEL   host: $(hostname)   $(date -u +%FT%TZ)"; free -m | sed -n 2p
for set in arabic_pii_v3_heldout pt_br_pii_v1; do
  echo; echo "=== $set  (rules + local model)"
  "$PY" bench/run_bench.py "bench/$set.txt" --llm | grep -E "^(Mode|Sentences|LOC|PER|PHONE|ALL|LEAK|False al)"
done
echo; echo "Compare with the 8B figures in docs/09 and the rules-only table in docs/13. Send the output back unedited."
