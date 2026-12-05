# Plan de soutenance (15 min + démo)

| Temps | Contenu | Support |
|---|---|---|
| 0:00 – 1:30 | Problème : coût de maintenance des tests E2E ; question de recherche | 1 diapositive |
| 1:30 – 3:00 | NovaShop v1 → v2 : montrer les deux interfaces et la régression cachée | `make app-v1` / `make app-v2` |
| 3:00 – 5:00 | Architecture : schéma du pipeline, choix justifiés (agent unique + boucles d'outils) | README §4 |
| 5:00 – 6:30 | Prompt engineering : prompt ancré vs naïf, schéma JSON, règle d'or | `aitest/prompts/` |
| 6:30 – 10:00 | **Démo en direct** (voir script ci-dessous) | terminal + navigateur |
| 10:00 – 13:00 | Résultats : tableau de bord (ablation, stabilité, réparation, fausses réparations) | `report.html` |
| 13:00 – 15:00 | Esprit critique : erreurs de l'IA, coût, limites, éthique ; perspectives | 1 diapositive |

## Script de démo (≈ 3 min 30)
1. `python -m aitest generate --run live --journeys J12` → montrer l'échec au 1er essai (ambiguïté « Mes commandes »),
   puis la correction automatique (`prompt_log.md`).
2. `python -m pytest runs/grounded/tests/test_J09.py --base-url http://127.0.0.1:5001 --headed` → le parcours d'achat joué à l'écran.
3. Montrer `runs/grounded/tests_healed/test_J09.py` à côté de l'original : paiement en deux étapes ajouté,
   **assertion 598,00 TND conservée**, verdict `APP_BUG`.
4. Ouvrir `report.html` : 0 fausse réparation, 3/3 régressions détectées.
5. `playwright show-trace` sur un échec : la trace temporelle comme preuve.

## Plan B si le réseau ou l'API tombe
Tout fonctionne hors ligne : `make demo` (mode `replay`).

## Questions probables du jury
- *Pourquoi ne pas avoir utilisé un système multi-agents ?* → retour objectif à chaque étape, coût, simplicité, résultats.
- *Comment savez-vous qu'une réparation est correcte ?* → trois oracles automatiques, pas de jugement manuel.
- *Votre IA ne triche-t-elle pas en lisant le bug ?* → elle ne voit que l'intention, le code, l'erreur et les captures v2 ;
  le CHANGELOG n'est fourni que dans la variante `--changelog`, mesurée séparément.
- *Et si le modèle change ?* → client multi-fournisseur : relancer avec un autre modèle, comparer les métriques.
