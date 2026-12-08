# Laboratoire d'IA privée

🇬🇧 [English version](README.md)

Une passerelle d'IA respectueuse de la vie privée, construite étape par étape pendant mon apprentissage du DevOps et de la cybersécurité.

**Le problème :** les entreprises veulent une IA de pointe, mais ne peuvent pas envoyer leurs données sensibles (clients, contrats, santé, finance) à des API externes. Les outils d'anonymisation génériques sont surtout conçus pour l'anglais et ratent noms, numéros et adresses en arabe, en dialecte tunisien/maghrébin et dans les textes mêlant arabe et français.

**L'approche :** une passerelle qui garde les requêtes sensibles sur un modèle privé contrôlé par l'entreprise, n'envoie aux modèles de pointe que du travail anonymisé et non sensible, et journalise chaque décision dans une piste d'audit infalsifiable.

## Feuille de route
- [x] Phase 1 — Poste de travail + premier LLM local (Ollama) ; comparaison petit vs moyen modèle
- [x] Phase 2 — Serveur cloud durci : SSH par clé uniquement, pas de root, ufw, fail2ban, mises à jour de sécurité automatiques
- [x] Phase 3 — API d'IA privée derrière un reverse proxy avec TLS + authentification
- [ ] Phase 4 — **Passerelle hybride** : chaque requête vers le modèle privé ou une API de pointe ; journal d'audit infalsifiable
- [ ] Phase 5 — **Détection de données personnelles en arabe / darija / français**, avec un benchmark chiffré face à un outil générique
- [ ] Phase 6 — Supervision, sauvegardes, démo client et offre « audit de fuite de données IA »

## Journal
Voir [`docs/`](docs/) — un fichier par étape (en anglais), avec les problèmes rencontrés et leurs solutions.
