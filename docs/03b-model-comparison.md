# 03b — Small vs medium model, same questions (2026-12-08)

| Prompt | qwen2.5:1.5b | qwen3:8b |
|---|---|---|
| "Capital of Tunisia? One word." (Arabic) | "ال capital هو تونس" — mixed languages, ignored the constraint | "تونس" — correct, followed the constraint |
| 3 sentences: why a Tunisian law firm needs private AI | contradictory paragraphs | 3 coherent, relevant sentences; minor Arabic spelling/grammar errors |

Takeaway: 8B is the first usable tier on a laptop CPU. Polished Arabic remains a weak spot even at 8B — an opportunity for Arabic-aware tooling.
