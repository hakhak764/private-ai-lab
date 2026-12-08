# 03 — Models, intelligence size, and target architecture (2026-12-07)

## What a model is
A model is a large file of numbers (weights). Parameter count ≈ capacity (knowledge, reasoning).
Quantization compresses weights; rule of thumb ≈ 0.6 GB RAM per billion parameters at 4-bit.

## Tiers
| Tier | Example | Hardware | Role in this lab |
|---|---|---|---|
| Test | qwen2.5:1.5b | any laptop | architecture proof (done) |
| Small/medium | qwen3:8b | 16 GB laptop | first usable quality (done) |
| Strong open | gpt-oss-120b | one 80 GB GPU | on-demand demos |
| Top open | DeepSeek V4-Pro class | multi-GPU node | out of scope for now |
| Frontier | Claude Opus 5.5 | closed — API only | "hard tasks" tier behind the gateway |

## Target architecture: privacy-aware AI gateway
1. Classify each request (sensitive or not).
2. Sensitive → private open model on the client's own infrastructure; nothing leaves.
3. Non-sensitive, hard → frontier model via API, after automatic PII redaction.
4. Every request logged (who, what, which model, cost) in a tamper-evident audit trail.
