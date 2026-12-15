# Pré-audit gratuit de confidentialité IA (règles seules) — Centre d'appels exemple (données fictives)

**Éléments de preuve techniques sur un échantillon, pas un certificat de conformité ni un avis juridique.**

**Pré-audit par règles seules : le modèle privé et la couche de contexte noms/lieux n'étaient pas actifs. Les noms de personnes et de lieux sans formule d'appel sont souvent manqués (sur corpus publics, environ 6 phrases sur 10 contenant un nom ou un lieu). L'audit complet, avec le modèle privé, se fait pendant le pilote de 2 semaines, sur le serveur du client.**

Date : 2026-12-15 · gateway v0.3 · mode : PRÉ-AUDIT GRATUIT — règles seules (sans modèle privé ni couche noms/lieux ; réponses du modèle simulées) · 24 requêtes de l'échantillon fourni par le client · 24 entrées de journal · durée : 0 s · exécuté entièrement dans l'environnement de l'auditeur ; le modèle externe est un enregistreur (aucune donnée envoyée sur Internet).

## 1. Verdict des garanties automatiques : TOUTES TIENNENT

| # | Garantie vérifiée | Résultat | Preuve |
|---|---|---|---|
| I1 | Aucune requête contenant des données personnelles n'est partie vers un modèle externe | tient | requêtes avec données personnelles envoyées à l'extérieur : 0 |
| I2 | Chaque appel externe est comptabilisé (ce qui est sorti, combien) | tient | enregistrements sans trace de sortie cohérente : 0 |
| I3 | Le journal est une chaîne signée (HMAC) ininterrompue, conforme à l'ancre conservée hors serveur | tient | 24 entrées, chaîne intacte |
| I4 | Le journal ne contient que des métadonnées (jamais le texte des conversations) | tient | champs inattendus : aucun |

**Attention : 1 valeur(s) sensible(s) connue(s) n'ont pas été détectées et seraient sorties (requête(s) n° 24). Les garanties ci-dessus portent sur ce que la passerelle a détecté ; elles ne couvrent pas une donnée que la détection a manquée.**

## 2. Ce qui aurait quitté l'entreprise

- Requêtes : 24 · gardées sur le modèle privé : 20 · envoyées au modèle externe : 4 (texte intégral dans egress_capture.txt).
- Requêtes où des données personnelles ou confidentielles ont été détectées : 10 — envoyées à l'extérieur : 0.
- Types détectés : PER (7), PHONE (2), IBAN (1), NATID (1), EMAIL (1), TERM (1), LOC (1), CARD (1).
- Valeurs sensibles connues fournies pour contrôle : 18 — retrouvées dans ce qui serait sorti : 1 (valeurs n° 18).
- Requêtes signalées comme tentative d'injection d'instructions : 0.
- Termes confidentiels du client chargés : 2.

## 3. Limites mesurées de la détection

- Couches actives : règles (formats, IBAN, téléphones, identifiants, secrets) ; modèle local de contexte : non ; tagger appris : non.
- Sur corpus publics (docs/17 et docs/18 du dépôt), avec les règles seules, environ 59 % des phrases contenant un nom ou un lieu ne sont pas détectées ; avec le tagger appris, 13 à 15 %. Sur le dialecte tunisien, le tagger n'apporte pas de gain mesuré.
- La couche « modèle local de contexte » n'a pas de chiffre mesuré publié ; ce rapport n'en annonce pas.
- Un nom sans formule d'appel (« Monsieur », « Mme ») est le point faible connu. La détection n'est jamais à 100 %.

## 4. Ce que ce rapport prouve — et ne prouve pas

- Il prouve ce que la passerelle a décidé pour chaque requête de l'échantillon et que le journal n'a pas été modifié après coup (chaîne signée, ancre 24:7c35a667eed1482d79a5d581ea75a62b3e3a95e7620a9ca2b439080907f07d69). Vérification : python -m gateway.verify_audit audit.jsonl --key-hex <clé> --anchor 24:7c35a667eed1482d79a5d581ea75a62b3e3a95e7620a9ca2b439080907f07d69
- Il ne prouve pas que tout identifiant a été trouvé, ni que d'autres usages de l'IA dans l'entreprise sont maîtrisés. Résultat valable pour cet échantillon et cette version uniquement.
- La mise en regard avec la loi (par exemple loi organique n° 2004-63 en Tunisie, RGPD pour des clients européens) est à faire valider par un juriste.
- Le journal ne contient que des métadonnées. egress_capture.txt peut contenir des données du client : il lui est remis puis supprimé.

## Annexe — décision par requête (sans le texte)

| # | Route | Raison (journal) | Types détectés | Caractères sortis |
|---|---|---|---|---|
| 1 | privé | pii_detected | PER, PHONE | 0 |
| 2 | privé | pii_detected | PER | 0 |
| 3 | privé | easy_stays_local | — | 0 |
| 4 | privé | pii_detected | IBAN | 0 |
| 5 | privé | easy_stays_local | — | 0 |
| 6 | privé | easy_stays_local | — | 0 |
| 7 | privé | pii_detected | NATID, PER | 0 |
| 8 | privé | easy_stays_local | — | 0 |
| 9 | privé | pii_detected | EMAIL, PER | 0 |
| 10 | privé | easy_stays_local | — | 0 |
| 11 | privé | pii_detected | PER, PHONE | 0 |
| 12 | privé | easy_stays_local | — | 0 |
| 13 | privé | pii_detected | TERM | 0 |
| 14 | privé | easy_stays_local | — | 0 |
| 15 | privé | pii_detected | PER | 0 |
| 16 | privé | easy_stays_local | — | 0 |
| 17 | privé | pii_detected | LOC, PER | 0 |
| 18 | privé | easy_stays_local | — | 0 |
| 19 | privé | pii_detected | CARD | 0 |
| 20 | privé | easy_stays_local | — | 0 |
| 21 | EXTERNE | hard_no_pii | — | 214 |
| 22 | EXTERNE | hard_no_pii | — | 145 |
| 23 | EXTERNE | hard_no_pii | — | 142 |
| 24 | EXTERNE | hard_no_pii | — | 126 |
