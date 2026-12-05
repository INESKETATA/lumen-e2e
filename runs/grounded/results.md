# Résultats — Lumen E2E

Modèle : `openai/gpt-oss-120b` (openai_compat) — run `grounded`

| Métrique | Ancré | Naïf |
|---|---:|---:|
| Sortie JSON conforme (1er essai) | 100,0% | 84,6% |
| Validation statique OK (1er essai) | 100,0% | 84,6% |
| Exécutable au 1er essai | 53,8% | 0,0% |
| Exécutable final | 69,2% | 0,0% |
| Robustesse des sélecteurs (/100) | 91,0 | 39,0 |
| Tests instables | 0,0% | 0,0% |
| Couverture des parcours | 69,2% | 0,0% |
| Couverture des routes | 78,6% | 28,6% |

## Auto-réparation v1 → v2

- Survie sans modification : 33,3%
- Réparations valides : 66,7% (6 tests à réparer)
- Régressions détectées après réparation : 1/2
- Fausses réparations : 0
- Exactitude du diagnostic : 83,3%

| Parcours | Sensible au bug | Diagnostic IA | Résultat |
|---|---|---|---|
| J01 — Connexion réussie | non | — | sans changement |
| J02 — Connexion refusée (mot de passe incorrect) | non | — | sans changement |
| J03 — Compte bloqué | non | — | sans changement |
| J04 — Recherche d'un produit par mot-clé | non | TEST_OBSOLETE | réparé |
| J06 — Ajouter un produit au panier depuis sa fiche avec une quantité | oui | APP_BUG | échec de réparation |
| J07 — Modifier la quantité dans le panier | oui | TEST_OBSOLETE | bug détecté |
| J08 — Retirer un article du panier | non | TEST_OBSOLETE | réparé |
| J11 — La commande exige une connexion | non | TEST_OBSOLETE | réparé |
| J13 — Déconnexion | non | TEST_OBSOLETE | échec de réparation |
