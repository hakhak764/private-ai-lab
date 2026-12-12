"""Context-aware PER/LOC detection with the private local model (Ollama). Nothing leaves the machine."""
import json
import os

import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
# NER_MODEL wins; else the same model the gateway answers with (always installed on the server); else the lab default.
NER_MODEL = os.getenv("NER_MODEL") or os.getenv("LOCAL_MODEL") or "qwen3:8b"

PROMPT = """You detect personal data in customer messages written in any Arabic dialect (Gulf, Egyptian, Levantine, Maghrebi), Arabizi/Franco (Arabic in Latin letters with digits like 3, 7, 9), English or French — often mixed in one message.

Extract ONLY:
- PER: names of persons — first names, family names, nicknames and kunyas (e.g. "أبو سالم", "Abdo"), even a single first name used alone.
- LOC: specific places — addresses, streets, districts, neighbourhoods, buildings, malls, cities.

Do NOT extract:
- ordinary words that can also be names when used with their normal meaning ("أنا سعيد" = I am happy, "كريم" = generous, "أمل" = hope, "جميلة" = beautiful);
- roles without a name (العميل, the customer, el livreur), companies' product codes, dates, prices, numbers.

Copy each entity EXACTLY as it appears in the message. Answer with JSON only:
{"entities":[{"type":"PER","text":"..."},{"type":"LOC","text":"..."}]}  — or {"entities":[]} if none.

Examples:
Message: العميل أبو سالم ساكن في حي العليا وطلبه تأخر
{"entities":[{"type":"PER","text":"أبو سالم"},{"type":"LOC","text":"حي العليا"}]}
Message: ana sa3id barcha bel service, merci
{"entities":[]}
Message: please call Hiba at the Marina office in Dubai
{"entities":[{"type":"PER","text":"Hiba"},{"type":"LOC","text":"Marina"},{"type":"LOC","text":"Dubai"}]}

Message: """


def llm_entities(text: str, client: httpx.Client | None = None) -> list[tuple[str, int, int]]:
    """Return (type, start, end) spans found by the local model. Raises on model/transport errors."""
    payload = {"model": NER_MODEL, "prompt": PROMPT + text, "stream": False, "format": "json",
               "options": {"temperature": 0}}
    if NER_MODEL.startswith("qwen3"):
        payload["think"] = False
    own = client is None
    client = client or httpx.Client(timeout=120)
    try:
        r = client.post(f"{OLLAMA_URL}/api/generate", json=payload)
        r.raise_for_status()
        data = json.loads(r.json().get("response", "{}"))
    finally:
        if own:
            client.close()

    spans = []
    for ent in data.get("entities", []):
        etype, frag = ent.get("type"), (ent.get("text") or "").strip()
        if etype not in ("PER", "LOC") or len(frag) < 2:
            continue
        hay, needle = text, frag
        pos = hay.find(needle)
        if pos < 0:  # tolerate case differences in Latin script
            hay, needle = text.lower(), frag.lower()
            pos = hay.find(needle)
        while pos >= 0:  # every occurrence; text the model invented is simply ignored
            spans.append((etype, pos, pos + len(needle)))
            pos = hay.find(needle, pos + len(needle))
    return spans
