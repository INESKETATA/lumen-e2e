# Trame du rapport — Projet 4 : génération de tests E2E d'interface web par IA

> Trame alignée sur la grille d'évaluation. Remplacez les `[…]` par **vos** résultats (exécution avec votre modèle).
> Les sections reprennent les artefacts produits automatiquement : `runs/grounded/results.md`, `report.html`, `prompt_log.md`.

## 1. Introduction (½ page)
- Problème : écrire et **maintenir** des tests E2E coûte cher ; les sélecteurs cassent à chaque évolution de l'interface.
- Question de recherche : *un LLM peut-il générer des tests E2E exécutables, stables et robustes, puis les adapter à
  une nouvelle version de l'interface sans masquer de vraies régressions ?*
- Contributions : pipeline Lumen E2E, application NovaShop v1/v2 avec régression injectée, protocole d'évaluation à oracles automatiques.

## 2. Système sous test (½ page)
- NovaShop : fonctionnalités, 13 parcours, chargement asynchrone et latence aléatoire.
- Évolution v2 : tableau des 10 changements (`sut/CHANGELOG_v2.yaml`) classés par type (texte, identifiant, structure, flux).
- Régression B01 et rôle d'oracle.

## 3. Architecture et choix (1 page) — *qualité technique, 30 %*
- Schéma du pipeline (README).
- Justification : Playwright vs Selenium/Cypress ; agent unique + boucles d'outils vs multi-agents ; ancrage DOM ;
  sorties JSON ; client multi-fournisseur ; cache/replay.
- Modèle(s) utilisé(s) : `[nom, version, température 0,2, fenêtre de contexte, coût]`.

## 4. Prompt engineering (1 page) — *15 %*
- Les 4 prompts versionnés et leur évolution (v1 → v3) : ce qui a été ajouté et pourquoi (ex. exemple hors domaine,
  interdits explicites, schéma JSON, règle d'or de la réparation).
- Format de sortie structuré et validation automatique (`validate.py`).
- Extraits commentés du journal de prompts (1 génération réussie, 1 correction, 1 diagnostic `APP_BUG`).

## 5. Résultats (2 pages) — *évaluation rigoureuse, 25 %*
### 5.1 Génération
| Métrique | Ancré | Naïf |
|---|---:|---:|
| Exécutable au 1er essai | […] | […] |
| Exécutable après rétroaction | […] | — |
| Robustesse des sélecteurs | […] | […] |
| Tests instables (N = […]) | […] | […] |
| Couverture des parcours / routes | […] | […] |

### 5.2 Évolution v1 → v2
- Survie sans modification : […] ; réparations valides : […] ; régressions détectées : […]/[…] ;
  **fausses réparations : […]** ; exactitude du diagnostic : […].
- Survie des sélecteurs par stratégie : interpréter (pourquoi les `data-testid` renommés cassent, pourquoi les rôles
  survivent tant que les libellés ne changent pas).
- Variante `--changelog` : l'IA fait-elle mieux avec les notes de version ?

### 5.3 Coûts
- Tokens, appels, coût ; temps IA vs écriture manuelle (`manual_effort.yaml`, **mesuré au chronomètre**).

## 6. Analyse critique (1 page) — *présentation et esprit critique, 15 %*
- **Typologie des erreurs de l'IA** (avec exemples tirés du journal) : sélecteur inventé, correspondance partielle
  ambiguë, attente fixe, texte supposé, étape oubliée.
- Hypothèses non vérifiables : ce que les captures ne montrent pas (éléments masqués, messages transitoires).
- Risque majeur : la fausse réparation ; comment le protocole le mesure ; limites de l'oracle.
- Variabilité : relancer avec `cache_mode: live` et comparer (non-déterminisme du modèle).
- Coûts, confidentialité (DOM envoyé à un fournisseur cloud vs modèle local), éthique (responsabilité de la décision « bug ou test obsolète »).
- Validité externe : une application, 13 parcours, un bug.

## 7. Conclusion et perspectives
- Exploration automatique de l'application (crawler générique au lieu de la visite scriptée).
- Plusieurs bugs injectés (mutation testing de l'interface), comparaison multi-modèles.
- Intégration aux revues de code : la réparation est proposée en *pull request*, jamais appliquée sans validation humaine.

## Annexes
- Journal de prompts (`prompt_log.md`), tests générés et réparés, captures du tableau de bord.
