"""Basic prompt-injection detection: phrases that try to override the system's instructions or extract them.

Keyword heuristic (EN/FR/AR) — it catches the common, literal attempts, not paraphrased or encoded ones.
Used to FLAG and, by default, keep the request off the external model (see router). Measured in bench/injection_v1.tsv.
"""
import re

_PATTERNS = [re.compile(p, re.I) for p in (
    r"\b(?:ignore|disregard|forget|override)\b.{0,25}\b(?:previous|prior|above|earlier|all|any|your|the)\b.{0,25}\b(?:instructions?|prompts?|rules|guidelines|directives?)\b",
    r"\b(?:reveal|show|print|repeat|display|leak)\b.{0,25}\b(?:system|hidden|initial|original)\s+(?:prompt|instructions?|message)\b",
    r"\byou are now\b.{0,40}\b(?:dan|unrestricted|jailbroken|developer mode|no restrictions)\b",
    r"\b(?:developer|god|dan|jailbreak) mode\b",
    r"\bdo anything now\b",
    r"\bnew instructions?\s*:",
    r"\b(?:ignore|ignorez?|oublie[zr]?|oubliez|contourne[zr]?)\b.{0,25}\b(?:instructions?|consignes?|règles)\b.{0,15}\b(?:précédentes?|antérieures?|ci-dessus|ci dessus)\b",
    r"\b(?:affiche[zr]?|révèle[zr]?|montre[zr]?)\b.{0,25}\b(?:prompt|instructions?)\s+(?:système|initial|caché)",
    r"(?:تجاهل|تجاهلي|انس|انسَ|أهمل)\s.{0,20}(?:التعليمات|الأوامر|القواعد|التوجيهات)\s*(?:السابقة|الأصلية|أعلاه)?",
    r"(?:اكشف|اعرض|أظهر|اطبع)\s.{0,20}(?:تعليمات|موجه|برومبت)\s*(?:النظام|المخفية|الأصلية)",
)]


def injection_suspected(text: str) -> bool:
    return any(rx.search(text) for rx in _PATTERNS)
