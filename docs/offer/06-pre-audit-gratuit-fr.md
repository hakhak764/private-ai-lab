# Pré-audit gratuit : ce que vos équipes envoient à l'IA

**Pour les centres d'appels, cabinets et services clients qui utilisent (ou veulent utiliser) ChatGPT, Claude ou un autre modèle externe sur des demandes de clients.**

## La question à laquelle nous répondons
Si vos téléconseillers collaient leurs demandes réelles dans un modèle d'IA externe, **quelles données de vos clients sortiraient de l'entreprise ?** Noms, téléphones, numéros de carte, IBAN, identifiants nationaux, termes confidentiels de vos donneurs d'ordre.

## Comment ça se passe
1. Vous nous envoyez environ **20 demandes représentatives**, anonymisées par vos soins (remplacez les vrais noms et numéros par des faux de même forme). Une demande par bloc, séparées par une ligne `---`.
2. En option : une liste des valeurs fictives que vous avez glissées (pour vérifier qu'aucune ne sort) et vos **termes confidentiels** (nom d'un donneur d'ordre, d'un projet).
3. Nous passons l'échantillon dans notre passerelle, **en mode règles seules**, dans notre environnement. Rien n'est envoyé sur Internet : le modèle externe est remplacé par un enregistreur.
4. Vous recevez un **rapport en français** : ce qui serait resté privé, ce qui serait sorti (texte exact), les types de données détectés, et les limites de la détection écrites noir sur blanc. Le journal est signé (HMAC) : vous pouvez vérifier vous-même qu'il n'a pas été modifié.

Délai : 48 heures ouvrées après réception de l'échantillon. Gratuit, sans engagement.

## Exemple de résultat (données entièrement fictives)
Échantillon de 24 demandes de centre d'appels écrit par nous : [rapport complet](exemple-pre-audit/rapport_audit_fr.md).

- 10 demandes contenaient des données détectées (téléphone, IBAN, carte, identifiant national, e-mail, nom avec formule d'appel, terme confidentiel) : **aucune ne serait sortie**.
- 4 demandes sans donnée détectée, jugées complexes, seraient parties vers le modèle externe.
- **Une de ces 4 contenait un nom de famille seul (« Brevik »), sans « Monsieur » ni prénom : les règles l'ont manqué et il serait sorti.** Le rapport le signale en tête.

C'est le point faible connu des règles seules, et c'est pour cela que l'audit complet existe.

## Ce que le pré-audit ne fait pas
- Le modèle privé et la couche de contexte noms/lieux ne sont pas actifs. Sur des corpus publics (arabe, français), les règles seules manquent environ 6 phrases sur 10 contenant un nom de personne ou de lieu.
- Ce n'est ni un certificat de conformité ni un avis juridique. La mise en regard avec la loi organique n° 2004-63 (Tunisie), la loi 09-08 (Maroc) ou le RGPD est à faire valider par un juriste.
- Le résultat vaut pour l'échantillon envoyé et la version testée, pas pour tous vos usages de l'IA.

## Et ensuite, si le résultat vous intéresse
| Étape | Contenu | Prix (HT) |
|---|---|---|
| Pré-audit | Ce document | Gratuit |
| Pilote 2 semaines | Passerelle installée sur **votre** serveur, avec le modèle privé et la couche noms/lieux ; audit complet sur vos vraies demandes ; rapport de preuve | 1 500 TND · 900 EUR, déduits de l'installation si signée sous 30 jours |
| Installation | Déploiement durci, documentation, formation courte | 4 500 TND · 2 500 EUR |
| Suivi mensuel | Rapport de preuve mensuel, re-mesure de la détection, mises à jour, support aux heures ouvrées | 750 TND · 400 EUR / mois, 3 mois minimum |

## Ce que nous pouvons prouver aujourd'hui
Chaque chiffre de cette page vient du registre des affirmations du projet ([05-claims-register.md](05-claims-register.md)). Nous n'annonçons jamais 100 % de détection. Le code de la passerelle est public : [github.com/hakhak764/private-ai-lab](https://github.com/hakhak764/private-ai-lab).
