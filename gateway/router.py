"""Routing policy for the hybrid gateway.

Order of decisions (first match wins) — privacy always beats cost/quality:
  1. PII / secrets / client terms found (or the PII layer could not verify) -> local   (never leaves the private model)
  1b. prompt-injection suspected                     -> local   (flagged in the audit log)
  2. client asked for mode="local"                   -> local
  3. frontier API not configured                     -> local
  3b. PII context layer (local LLM) not active       -> local   (fail-closed: rules alone miss ~60% of names)
  4. client asked for mode="frontier"                -> frontier (already PII-free by rule 1)
  5. difficulty == "hard"                            -> frontier
  6. otherwise (easy)                                -> local   (cheaper, faster, nothing leaves)

Difficulty is a transparent heuristic (no model call, no data sent anywhere).
It is intentionally simple and explainable; the returned score is logged so it can be tuned later.
"""
import re
from dataclasses import dataclass

HARD_THRESHOLD = 3

# (regex, weight, label) — English / French / Arabic cues for tasks a small local model does poorly.
_CUES = [
    (re.compile(r"```|\bdef \w+\(|\bclass \w+|\bSELECT\b.+\bFROM\b|\bfunction\s*\(", re.I | re.S), 2, "code"),
    (re.compile(r"\b(debug|refactor|stack ?trace|traceback|algorithm|complexity|architectures?|"
                r"optimi[sz]e|prove|derive|theorem|equation|integral|regex)\b|"
                r"\b(algorithme|complexité|démontre[rz]?|équation|optimise[rz]?)\b|"
                r"(خوارزمية|برهن|معادلة|تصحيح الأخطاء|هندسة النظام)", re.I), 2, "technical"),
    (re.compile(r"\b(analy[sz]e|compare|evaluate|trade-?offs?|step[- ]by[- ]step|pros and cons|"
                r"strategy|root cause|design a|plan for)\b|"
                r"\b(analyse[rz]?|compare[rz]?|évalue[rz]?|étape par étape|stratégie|cause racine)\b|"
                r"(حلل|قارن|قيّم|خطوة بخطوة|استراتيجية|السبب الجذري)", re.I), 2, "analysis"),
    (re.compile(r"\b(write|draft|compose)\b.{0,40}\b(report|essay|article|proposal|policy|contract)\b|"
                r"\b(rédige[rz]?|écris)\b.{0,40}\b(rapport|article|proposition|politique)\b|"
                r"(اكتب|صغ).{0,40}(تقرير|مقال|مقترح|سياسة)", re.I | re.S), 2, "long_form"),
]


@dataclass
class Decision:
    route: str            # "local" | "frontier"
    reason: str
    difficulty: str       # "easy" | "hard"
    score: int
    cues: list[str]


def score_difficulty(prompt: str) -> tuple[int, list[str]]:
    score, cues = 0, []
    for rx, weight, label in _CUES:
        hits = {m.group(0).lower() for m in rx.finditer(prompt)}
        if hits:
            # one passing keyword is not enough to call a request hard; several distinct ones are
            score += weight + (1 if len(hits) >= 2 else 0)
            cues.append(label)
    n = len(prompt)
    if n > 1500:
        score += 2
        cues.append("very_long")
    elif n > 600:
        score += 1
        cues.append("long")
    if prompt.count("?") + prompt.count("؟") >= 3:
        score += 1
        cues.append("multi_question")
    return score, cues


def decide(prompt: str, *, pii_found: bool, mode: str, frontier_ok: bool, pii_verified: bool = True,
           injection: bool = False) -> Decision:
    score, cues = score_difficulty(prompt)
    difficulty = "hard" if score >= HARD_THRESHOLD else "easy"

    def d(route: str, reason: str) -> Decision:
        return Decision(route, reason, difficulty, score, cues)

    if pii_found:
        return d("local", "pii_detected")
    if injection:
        return d("local", "injection_suspected")      # a suspected instruction-override never goes to the external model
    if mode == "local":
        return d("local", "client_requested_local")
    if not frontier_ok:
        return d("local", "frontier_not_configured")
    if not pii_verified:
        return d("local", "pii_layer_not_verified")
    if mode == "frontier":
        return d("frontier", "client_requested_frontier")
    if difficulty == "hard":
        return d("frontier", "hard_no_pii")
    return d("local", "easy_stays_local")
