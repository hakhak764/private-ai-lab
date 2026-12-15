"""Audit gratuit sur un échantillon RÉEL d'un client — tout reste sur votre ordinateur.

Fait passer les requêtes d'un fichier texte dans le VRAI gateway (gateway/app.py, inchangé), puis écrit un rapport de preuve
en français à partir du journal d'audit (chaîne HMAC) et de la capture de sortie. Même mécanique que demo/callcentre.

  --live (recommandé pour un audit) : modèle PRIVÉ = votre Ollama (LOCAL_MODEL, défaut qwen3:8b), couche contexte noms/lieux activée.
  sans --live : PRÉ-AUDIT GRATUIT, règles seules (réponses des modèles simulées). Le rapport peut être remis au client : il porte
  ce titre et écrit ses limites (pas de modèle privé ni de couche noms/lieux). L'audit complet (--live) se fait pendant le pilote,
  sur le serveur du client.
Dans les deux modes, le modèle EXTERNE est un ENREGISTREUR : ce qui partirait vers Internet est capturé mot pour mot, rien n'est envoyé.

Entrée (--input) : texte UTF-8, une demande à l'IA par bloc, blocs séparés par une ligne contenant seulement ---
Option --watch : valeurs sensibles connues (une par ligne : noms, numéros…) ; on cherche chacune dans ce qui serait sorti.
Option --terms : termes confidentiels du client (noms de projets, de clients…), une par ligne ; protégés comme des données personnelles.
Sortie (--out, défaut audit_out/) : rapport_audit_fr.md / .html, egress_capture.txt, audit.jsonl, anchor.txt.
egress_capture.txt peut contenir des données du client : à remettre au client puis à supprimer de votre machine.
"""
import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "demo" / "callcentre"))

import httpx  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from report_fr import NAMES, _ev_fr, _found_in, _html, _md  # noqa: E402
from run_callcentre import _LiveTransport  # noqa: E402


def read_blocks(path):
    text = Path(path).read_text(encoding="utf-8").replace("\r\n", "\n")
    return [b.strip() for b in re.split(r"(?m)^\s*---\s*$", text) if b.strip()]


def read_lines(path):
    if not path:
        return []
    return [x.strip() for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip() and not x.lstrip().startswith("#")]


def run(prompts, client="client", mode="simulate", watch=(), terms=(), out=None, progress=print):
    live = mode == "live"
    out = Path(out or "audit_out")
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pal-audit-"))
    key = "audit-local"
    (work / "keys.json").write_text(json.dumps({hashlib.sha256(key.encode()).hexdigest(): "audit"}))
    if terms:
        (work / "terms").mkdir()
        (work / "terms" / "audit.txt").write_text("\n".join(terms) + "\n", encoding="utf-8")
    H = {"Authorization": f"Bearer {key}"}
    egress = []

    def recorder(req):
        egress.append(json.loads(req.content)["messages"][0]["content"])
        return httpx.Response(200, json={"content": [{"type": "text", "text": "[réponse externe simulée]"}],
                                         "usage": {"input_tokens": 60, "output_tokens": 40}})

    def sim_upstream(req):
        if req.url.host == "api.anthropic.com":
            return recorder(req)
        return httpx.Response(200, json={"response": "[réponse du modèle privé simulée]"})

    env = {"KEYS_FILE": str(work / "keys.json"), "AUDIT_FILE": str(work / "audit.jsonl"), "ANTHROPIC_API_KEY": "recorder-not-a-real-key",
           "PII_LLM": "1" if live else "0", "REQUIRE_PII_LLM": "1" if live else "0", "RATE_LIMIT_PER_MIN": "100000",
           "AUTH_FAIL_PER_MIN": "1000", "INJECTION_CHECK": "1", "TERMS_DIR": str(work / "terms") if terms else ""}
    for k, v in env.items():
        os.environ[k] = v
    import gateway.app as m
    m = importlib.reload(m)
    m.app.state.transport = _LiveTransport(recorder) if live else httpx.MockTransport(sim_upstream)
    c = TestClient(m.app)

    rows, t0 = [], time.time()
    for i, prompt in enumerate(prompts, 1):
        n0 = len(egress)
        r = c.post("/v1/chat", json={"prompt": prompt}, headers=H)
        r = r.json() if r.status_code == 200 else {"route": f"erreur {r.status_code}", "reason": "-", "pii_detected": []}
        rows.append(dict(n=i, route=r["route"], reason=r.get("reason", "-"), pii=r.get("pii_detected", []),
                         inj=bool(r.get("injection_suspected")), sent=egress[n0:]))
        progress(f"  requête {i:>3} → {r['route']:<8} détecté : {','.join(r.get('pii_detected', [])) or '-'}")
    elapsed = time.time() - t0

    from gateway.audit import anchor, load_key
    from gateway.report import analyse
    log = work / "audit.jsonl"
    anc = anchor(log)
    a = analyse(log, load_key(log), anc)
    layers = dict(live=live, tagger=bool(os.environ.get("TAGGER_MODEL")), local_model=m.LOCAL_MODEL if live else "simulé",
                  version=m.app.version, elapsed_s=round(elapsed), terms=len(terms))
    rep = build_report(client, rows, egress, a, anc, watch, layers)
    (out / "rapport_audit_fr.md").write_text(rep["md"], encoding="utf-8")
    (out / "rapport_audit_fr.html").write_text(rep["html"], encoding="utf-8")
    (out / "egress_capture.txt").write_text("\n\n".join(f"[{i}] {t}" for i, t in enumerate(egress, 1)) or "(rien n'est sorti)", encoding="utf-8")
    shutil.copy(log, out / "audit.jsonl")
    (out / "anchor.txt").write_text(anc + "\n")
    (out / "audit_key.hex").write_text(load_key(log).hex() + "\n")   # clé HMAC : à remettre au client avec l'ancre, pas à publier
    shutil.rmtree(work, ignore_errors=True)
    return rep


def build_report(client, rows, egress, a, anc, watch, layers):
    n = len(rows)
    ext = [r for r in rows if r["route"] == "frontier"]
    pii_rows = [r for r in rows if r["pii"]]
    pii_ext = [r for r in pii_rows if r["route"] == "frontier"]
    seen = [i for i, v in enumerate(watch, 1) if _found_in(v, egress)]
    # requests whose outgoing text carries a known sensitive value that detection missed
    missed_rows = [r["n"] for r in ext if any(_found_in(v, r["sent"]) for v in watch)]
    types = Counter(t for r in rows for t in r["pii"])
    inv_ok = a["ok"]
    mode = (f"RÉEL (modèle privé local {layers['local_model']}, couche contexte noms/lieux activée)" if layers["live"]
            else "PRÉ-AUDIT GRATUIT — règles seules (sans modèle privé ni couche noms/lieux ; réponses du modèle simulées)")
    title = "Audit de confidentialité IA" if layers["live"] else "Pré-audit gratuit de confidentialité IA (règles seules)"
    L = [("h1", f"{title} — {client}"),
         ("warn", "Éléments de preuve techniques sur un échantillon, pas un certificat de conformité ni un avis juridique.")]
    if not layers["live"]:
        L.append(("warn", "Pré-audit par règles seules : le modèle privé et la couche de contexte noms/lieux n'étaient pas actifs. "
                          "Les noms de personnes et de lieux sans formule d'appel sont souvent manqués (sur corpus publics, environ "
                          "6 phrases sur 10 contenant un nom ou un lieu). L'audit complet, avec le modèle privé, se fait pendant le "
                          "pilote de 2 semaines, sur le serveur du client."))
    L += [
         ("p", f"Date : {date.today().isoformat()} · gateway v{layers['version']} · mode : {mode} · {n} requêtes de l'échantillon fourni par le client · "
               f"{a['entries']} entrées de journal · durée : {layers['elapsed_s']} s · exécuté entièrement dans l'environnement de l'auditeur ; "
               "le modèle externe est un enregistreur (aucune donnée envoyée sur Internet)."),
         ("h2", f"1. Verdict des garanties automatiques : {'TOUTES TIENNENT' if inv_ok else 'UNE GARANTIE A ÉCHOUÉ'}"),
         ("table", (["#", "Garantie vérifiée", "Résultat", "Preuve"],
                    [[k, NAMES[k], "tient" if ok else "ÉCHEC", _ev_fr(k, ok, ev, a)] for k, (ok, ev) in a["inv"].items()])),
         *([("warn", f"Attention : {len(seen)} valeur(s) sensible(s) connue(s) n'ont pas été détectées et seraient sorties "
                     f"(requête(s) n° {', '.join(map(str, missed_rows))}). Les garanties ci-dessus portent sur ce que la passerelle "
                     "a détecté ; elles ne couvrent pas une donnée que la détection a manquée.")] if seen else []),
         ("h2", "2. Ce qui aurait quitté l'entreprise"),
         ("li", [f"Requêtes : {n} · gardées sur le modèle privé : {n - len(ext)} · envoyées au modèle externe : {len(ext)} (texte intégral dans egress_capture.txt).",
                 f"Requêtes où des données personnelles ou confidentielles ont été détectées : {len(pii_rows)} — envoyées à l'extérieur : {len(pii_ext)}.",
                 "Types détectés : " + (", ".join(f"{t} ({c})" for t, c in types.most_common()) or "aucun") + ".",
                 (f"Valeurs sensibles connues fournies pour contrôle : {len(watch)} — retrouvées dans ce qui serait sorti : {len(seen)}"
                  + (f" (valeurs n° {', '.join(map(str, seen))})" if seen else "") + "."
                  if watch else "Aucune liste de valeurs sensibles connues n'a été fournie : les fuites éventuelles se lisent dans egress_capture.txt."),
                 f"Requêtes signalées comme tentative d'injection d'instructions : {sum(r['inj'] for r in rows)}.",
                 f"Termes confidentiels du client chargés : {layers['terms']}."]),
         ("h2", "3. Limites mesurées de la détection"),
         ("li", [f"Couches actives : règles (formats, IBAN, téléphones, identifiants, secrets) ; modèle local de contexte : {'oui' if layers['live'] else 'non'} ; "
                 f"tagger appris : {'oui' if layers['tagger'] else 'non'}.",
                 "Sur corpus publics (docs/17 et docs/18 du dépôt), avec les règles seules, environ 59 % des phrases contenant un nom ou un lieu "
                 "ne sont pas détectées ; avec le tagger appris, 13 à 15 %. Sur le dialecte tunisien, le tagger n'apporte pas de gain mesuré.",
                 "La couche « modèle local de contexte » n'a pas de chiffre mesuré publié ; ce rapport n'en annonce pas.",
                 "Un nom sans formule d'appel (« Monsieur », « Mme ») est le point faible connu. La détection n'est jamais à 100 %."]),
         ("h2", "4. Ce que ce rapport prouve — et ne prouve pas"),
         ("li", ["Il prouve ce que la passerelle a décidé pour chaque requête de l'échantillon et que le journal n'a pas été modifié après coup "
                 f"(chaîne signée, ancre {anc}). Vérification : python -m gateway.verify_audit audit.jsonl --key-hex <clé> --anchor {anc}",
                 "Il ne prouve pas que tout identifiant a été trouvé, ni que d'autres usages de l'IA dans l'entreprise sont maîtrisés. "
                 "Résultat valable pour cet échantillon et cette version uniquement.",
                 "La mise en regard avec la loi (par exemple loi organique n° 2004-63 en Tunisie, RGPD pour des clients européens) est à faire valider par un juriste.",
                 "Le journal ne contient que des métadonnées. egress_capture.txt peut contenir des données du client : il lui est remis puis supprimé."]),
         ("h2", "Annexe — décision par requête (sans le texte)"),
         ("table", (["#", "Route", "Raison (journal)", "Types détectés", "Caractères sortis"],
                    [[str(r["n"]), "EXTERNE" if r["route"] == "frontier" else "privé", r["reason"], ", ".join(r["pii"]) or "—",
                      str(sum(len(x) for x in r["sent"]))] for r in rows]))]
    summary = dict(n_requests=n, n_external=len(ext), n_pii=len(pii_rows), n_pii_external=len(pii_ext), watched=len(watch),
                   watched_seen=len(seen), missed_requests=missed_rows, invariants_ok=inv_ok)
    return dict(md=_md(L), html=_html(L), summary=summary)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Audit de confidentialité IA sur un échantillon client (local).")
    ap.add_argument("--input", required=True, help="fichier texte, demandes séparées par une ligne ---")
    ap.add_argument("--client", default="client")
    ap.add_argument("--watch", help="valeurs sensibles connues, une par ligne")
    ap.add_argument("--terms", help="termes confidentiels du client, un par ligne")
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--out", default="audit_out")
    a = ap.parse_args()
    prompts = read_blocks(a.input)
    if not prompts:
        sys.exit("Fichier d'entrée vide (séparer les demandes par une ligne ---).")
    print(f"Audit {a.client} — {len(prompts)} requêtes — mode {'réel' if a.live else 'pré-audit (règles seules)'}")
    rep = run(prompts, a.client, "live" if a.live else "simulate", read_lines(a.watch), read_lines(a.terms), a.out)
    s = rep["summary"]
    print(f"\nRésultat : {s['n_requests']} requêtes · {s['n_external']} vers l'extérieur · données détectées dans {s['n_pii']} "
          f"(dont {s['n_pii_external']} sorties) · valeurs connues retrouvées dehors : {s['watched_seen']}/{s['watched']} · "
          f"garanties : {'OK' if s['invariants_ok'] else 'ÉCHEC'}")
    if s["watched_seen"]:
        print(f"ATTENTION : valeur(s) connue(s) non détectée(s) sortie(s) dans la/les requête(s) n° {', '.join(map(str, s['missed_requests']))}")
    print(f"Rapport : {Path(a.out) / 'rapport_audit_fr.html'}")
    sys.exit(0 if s["invariants_ok"] else 1)
