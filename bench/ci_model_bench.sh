#!/usr/bin/env bash
# Measures the optional local-model context layer (--llm) against rules-only on the invented/public test sets of this repo.
# Needs a running Ollama (127.0.0.1:11434) with the model already pulled. Writes Markdown to $OUT (default model_bench.md).
# Usage: bash bench/ci_model_bench.sh qwen2.5:0.5b [qwen2.5:1.5b ...]
set -uo pipefail
OUT="${OUT:-model_bench.md}"
SETS="arabic_pii_v1 arabic_pii_v2_heldout arabic_pii_v3_heldout tn_heldout_v4 names_unlisted_v2 pt_br_pii_v1"
{
  echo "# Local-model measurement (context layer) — invented / public test sets only"
  echo
  echo "Runner: $(nproc) vCPU, $(free -m | awk '/Mem:/{print $2}') MB RAM, no GPU. Ollama: $(ollama --version 2>&1 | tail -1)."
  echo "Evidence for this runner and these sets only. Not a client-server measurement, not a certification. Author-written sets."
  echo
  echo "## Rules only (reference)"
  echo "| set | leak | false alarms | seconds |"; echo "|---|---|---|---|"
  for s in $SETS; do
    t0=$(date +%s.%N); r=$(python bench/run_bench.py bench/$s.txt 2>&1); t1=$(date +%s.%N)
    echo "| $s | $(echo "$r" | grep -o 'LEAK RATE: [0-9]*/[0-9]* PII sentences had NOTHING detected = [0-9]*%' | sed 's/ PII sentences had NOTHING detected//;s/LEAK RATE: //') | $(echo "$r" | grep -o 'clean sentences: [0-9]*/[0-9]*' | sed 's/clean sentences: //') | $(printf '%.1f' "$(echo "$t1 - $t0" | bc -l)") |"
  done
} > "$OUT"
for m in "$@"; do
  { echo; echo "## Rules + local model \`$m\`"; echo "| set | leak | false alarms | seconds | note |"; echo "|---|---|---|---|---|"; } >> "$OUT"
  for s in $SETS; do
    t0=$(date +%s.%N)
    echo "[$(date -u +%T)] $m $s ..." >&2
    r=$(NER_MODEL="$m" LOCAL_MODEL="$m" timeout "${SET_TIMEOUT:-600}" python bench/run_bench.py bench/$s.txt --llm 2>&1); rc=$?; t1=$(date +%s.%N)
    echo "[$(date -u +%T)] $m $s done rc=$rc" >&2
    leak=$(echo "$r" | grep -o 'LEAK RATE: [0-9]*/[0-9]* PII sentences had NOTHING detected = [0-9]*%' | sed 's/ PII sentences had NOTHING detected//;s/LEAK RATE: //')
    fa=$(echo "$r" | grep -o 'clean sentences: [0-9]*/[0-9]*' | sed 's/clean sentences: //')
    note=""; [ "$rc" = 124 ] && note="timed out after ${SET_TIMEOUT:-600}s (no number)"
    w=$(echo "$r" | grep -o 'did not answer for [0-9]* sentences'); [ -n "$w" ] && note="INVALID as model result: $w"
    [ -z "$leak" ] && [ -z "$note" ] && note="run failed: $(echo "$r" | tail -1 | cut -c1-80)"
    echo "| $s | ${leak:--} | ${fa:--} | $(printf '%.1f' "$(echo "$t1 - $t0" | bc -l)") | $note |" >> "$OUT"
  done
  echo "Peak memory of Ollama processes after the run: $(ps -eo rss,comm | awk '/ollama/{s+=$1} END{printf "%.0f MB (sum of RSS, may double count shared pages)", s/1024}')" >> "$OUT"
done
[ -n "${NO_CAT:-}" ] || cat "$OUT"
