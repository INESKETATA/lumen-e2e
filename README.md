# Lumen E2E — tests end-to-end d'interface web générés et réparés par IA

> **Projet 4 — Génération de tests end-to-end d'interface web** · Projets de test logiciel assistés par l'IA · 3ᵉ année Génie Informatique

Lumen E2E est un pipeline qui **génère** des tests Playwright à partir de parcours utilisateurs en langage naturel,
les **exécute** sur une vraie application web, les **adapte** automatiquement quand l'interface évolue, et
**évalue** de façon critique ce que l'IA a produit : taux de scripts exécutables, tests instables, couverture des
parcours, robustesse des sélecteurs, réparations valides et **fausses réparations** qui masqueraient un vrai bug.

```
 parcours (YAML)  ─┐
                   ├─►  LLM  ─►  JSON {code, sélecteurs, hypothèses}  ─►  validation statique  ─►  Playwright (v1)
 captures DOM v1  ─┘      ▲                                                                       │
                          └──────────────── erreur d'exécution (boucle de correction) ◄───────────┘

 NovaShop v2 (UI modifiée + régression)  ─►  tests en échec  ─►  LLM « réparateur »  ─►  TEST_OBSOLETE → test adapté
                                                                                        APP_BUG       → régression signalée
 oracles : v1+bug · v2 sans bug · v2 avec bug  ─►  métriques  ─►  tableau de bord HTML + résultats Markdown
```

---

## Sommaire
1. [Démarrage rapide (5 minutes)](#1-démarrage-rapide)
2. [Utiliser votre propre modèle](#2-utiliser-votre-propre-modèle)
3. [Le système sous test : NovaShop v1 → v2](#3-le-système-sous-test--novashop-v1--v2)
4. [Architecture et choix justifiés](#4-architecture-et-choix-justifiés)
5. [Prompt engineering](#5-prompt-engineering)
6. [Métriques et protocole d'évaluation](#6-métriques-et-protocole-dévaluation)
7. [Structure du dépôt](#7-structure-du-dépôt)
8. [Reproductibilité et CI](#8-reproductibilité-et-ci)

---

## 1. Démarrage rapide

Prérequis : Python 3.11+.

```bash
git clone <votre-depot> lumen-e2e && cd lumen-e2e
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
make install                                          # ou : pip install -r requirements.txt && python -m playwright install chromium
make demo                                             # pipeline complet hors ligne (≈ 15 min)
```

`make demo` rejoue les réponses du modèle enregistrées dans `cache/llm/` (mode **replay**) : aucune clé API
n'est nécessaire, et le résultat est identique sur toutes les machines. Ouvrez ensuite
**`runs/grounded/report.html`** dans un navigateur.

Explorer l'application à la main :

```bash
make app-v1     # http://127.0.0.1:5001  (alice@novashop.test / Password123!)
make app-v2     # la nouvelle interface, avec la régression injectée
```

Rejouer un test généré et ouvrir sa trace Playwright :

```bash
python -m pytest runs/grounded/tests/test_J09.py --base-url http://127.0.0.1:5001 --headed
python -m playwright show-trace runs/grounded/traces_v1/<dossier>/trace.zip
```

## 2. Utiliser votre propre modèle

Le client LLM ne dépend d'aucun SDK : choisissez le fournisseur dans `config.yaml` ou en ligne de commande.

| Fournisseur | Commande | Clé |
|---|---|---|
| Anthropic (Claude) | `python -m aitest all --provider anthropic --model claude-sonnet-5-5` | `ANTHROPIC_API_KEY` |
| OpenAI | `python -m aitest all --provider openai --model <modèle>` | `OPENAI_API_KEY` |
| Google Gemini | `python -m aitest all --provider gemini --model <modèle>` | `GEMINI_API_KEY` |
| Ollama (local, gratuit) | `python -m aitest all --provider ollama --model qwen2.5-coder:14b` | — |
| Compatible OpenAI (Groq, Mistral, OpenRouter, LM Studio) | `--provider openai_compat --base-url https://api.groq.com/openai/v1 --model <modèle>` | `LLM_API_KEY` |
| **Manuel (sans clé)** | `--provider manual --model <nom-libre>` | — |

**Mode manuel** : chaque prompt est écrit dans `cache/pending/<id>.prompt.md`. Collez-le dans n'importe quelle
interface de chat, enregistrez la réponse dans `cache/pending/<id>.response.txt`, puis relancez la commande.
Les réponses sont mises en cache : relancer ne coûte rien et rend la démonstration reproductible.

Commandes étape par étape :

```bash
python -m aitest snapshot                                   # captures DOM v1 et v2
python -m aitest generate --run grounded                    # génération ancrée + boucle de correction
python -m aitest generate --run naive --variant naive --no-feedback   # ligne de base
python -m aitest evaluate --run grounded --runs 5           # stabilité (5 exécutions) + couverture
python -m aitest heal --run grounded                        # auto-réparation v1 → v2
python -m aitest heal --run grounded --changelog            # variante : l'IA reçoit les notes de version
python -m aitest report --run grounded --baseline naive     # tableau de bord
python -m aitest generate --run essai --journeys J01,J09    # sous-ensemble de parcours
```

## 3. Le système sous test : NovaShop v1 → v2

NovaShop (`sut/`) est une boutique Flask conçue pour exercer les difficultés réelles du test E2E :

- **13 parcours** (`journeys/user_journeys.yaml`) : connexion, erreurs, compte bloqué, recherche, filtres et tri,
  panier, quantités, commande, validation de formulaire, redirection, historique, déconnexion ;
- **contenu asynchrone** avec **latence aléatoire** (150 à 900 ms) : un test sans attente correcte devient instable ;
- **v2** (`APP_VERSION=2`) : 10 changements d'interface typés dans `sut/CHANGELOG_v2.yaml` (libellés, identifiants,
  menu déroulant, recherche instantanée, **paiement en deux étapes**…) ;
- **régression injectée** (`INJECT_BUG=1`) : le total du panier ignore les quantités. Elle sert d'oracle pour
  détecter les **fausses réparations** ;
- un **contrat de testabilité** : des `data-testid` stables, dont certains ont été volontairement renommés en v2.

## 4. Architecture et choix justifiés

| Choix | Justification |
|---|---|
| **Playwright (Python)** | attentes automatiques, assertions web-first `expect`, sélecteurs par rôle d'accessibilité, traces rejouables ; moins de code d'attente que Selenium. |
| **pytest + pytest-playwright** | isolation par test (contexte navigateur neuf), JUnit XML exploitable par la CI, écosystème connu. |
| **Agent unique avec boucles d'outils** plutôt qu'un système multi-agents | chaque étape a un retour objectif (analyse statique, exécution réelle) : la boucle « générer → exécuter → corriger » apporte l'essentiel du gain sans coût de coordination. Deux rôles de prompt distincts (générateur, réparateur) suffisent. |
| **Ancrage DOM** (arbre ARIA + attributs) | le modèle choisit des sélecteurs qui existent au lieu de les inventer ; l'arbre ARIA est exactement ce que voit `get_by_role`. |
| **Sortie JSON structurée** | code + sélecteurs + hypothèses déclarées : vérifiable automatiquement et traçable dans le journal. |
| **Client HTTP sans SDK, multi-fournisseur + cache** | comparaison de modèles, modèle local possible, démo et CI déterministes (`replay`). |
| **Oracles automatiques** (v1+bug, v2 sans bug, v2 avec bug) | la qualité des réparations est mesurée sans jugement manuel. |

Modules (`aitest/`) : `dom.py` (captures), `llm.py` (fournisseurs, cache, journal), `prompts/` (prompts versionnés),
`validate.py` (analyse statique, robustesse), `generate.py`, `runner.py`, `evaluate.py`, `heal.py`, `metrics.py`, `report.py`, `cli.py`.

## 5. Prompt engineering

Les prompts sont des fichiers Markdown versionnés (`aitest/prompts/`, identifiant `prompt_id` en tête) :

- **`gen-grounded-v3`** : rôle, environnement d'exécution imposé, ordre de priorité des sélecteurs, interdits
  (XPath, `nth-child`, `sleep`, `wait_for_timeout`), une assertion par résultat attendu, **schéma JSON strict**,
  et un **exemple** pris dans une autre application, pour ne pas souffler la réponse ;
- **`gen-naive-v1`** : ligne de base volontairement minimale (texte du parcours seul) pour l'étude d'ablation ;
- **`fix-v2`** : renvoie l'erreur réduite à l'essentiel (ligne du test en échec + message Playwright dédoublonné) ;
- **`heal-v2`** : diagnostic `TEST_OBSOLETE` / `APP_BUG` avec une **règle d'or** : ne jamais affaiblir une
  assertion métier pour faire passer un test.

Chaque appel est tracé dans `runs/<run>/prompt_log.jsonl` (+ version lisible `prompt_log.md`) : étape, parcours,
version du prompt, tokens, latence, coût, prompt complet, réponse.

## 6. Métriques et protocole d'évaluation

| Métrique | Définition |
|---|---|
| Taux de scripts exécutables | tests verts sur v1 **au 1er essai** et **après rétroaction** |
| Tests instables | tests dont le résultat varie sur N exécutions avec latence aléatoire |
| Couverture des parcours | parcours ciblés par un test vert et stable / 13 |
| Couverture des routes | routes de l'application effectivement visitées (journal serveur) |
| Robustesse des sélecteurs | moyenne pondérée par stratégie (`data-testid` 1 · rôle 0,9 · libellé 0,85 · texte 0,5 · classe CSS 0,15 · XPath 0) |
| Survie v1 → v2 | tests passant sur v2 sans modification ; survie des sélecteurs par stratégie |
| Réparations valides | tests réparés verts sur v2 **sans** bug |
| **Fausses réparations** | tests sensibles au bug (rouges sur v1+bug) devenus verts sur v2 **avec** bug |
| Exactitude du diagnostic | verdict de l'IA vs vérité terrain |
| Coût / effort | tokens, appels, coût estimé, temps IA vs écriture manuelle (`manual_effort.yaml`) |

**Étude d'ablation** : même modèle, variante ancrée (DOM + règles + rétroaction) contre variante naïve (texte seul).

> ⚠️ Les chiffres de `make demo` proviennent des réponses de démonstration enregistrées. Pour le rapport final,
> relancez le pipeline avec le modèle de votre choix (idéalement deux modèles, par exemple un modèle cloud et un modèle local)
> et reportez **vos** résultats.

## 7. Structure du dépôt

```
sut/                     NovaShop (Flask) : v1, v2, bug injecté, CHANGELOG_v2.yaml
journeys/                13 parcours utilisateurs (dénominateur de la couverture)
aitest/                  le pipeline (voir §4) + prompts/ versionnés + templates/conftest.py
cache/llm/               réponses LLM enregistrées (démo hors ligne, CI)
runs/grounded/           run principal : tests/, tests_healed/, report.html, results.md, prompt_log.*
runs/naive/              ligne de base
tests/                   tests unitaires du pipeline
docs/                    trame du rapport et plan de soutenance
config.yaml              modèle, prix, latence, nombre d'exécutions…
manual_effort.yaml       vos mesures de temps (temps gagné vs temps de correction)
```

## 8. Reproductibilité et CI

- `make test` : tests unitaires du pipeline (validation statique, parsing, prompts, cache).
- `.github/workflows/e2e-ai.yml` : à chaque push, exécution du pipeline complet en mode `replay`, publication du
  rapport, des tests générés et des traces Playwright en artefacts, et résumé dans l'onglet *Actions*.
  Un déclenchement manuel (`workflow_dispatch`) permet de choisir un vrai fournisseur (clé en secret du dépôt).
- Les captures DOM sont normalisées (dates masquées, numéros de commande réinitialisés) afin que les prompts,
  et donc les clés de cache, soient identiques d'une machine à l'autre.

---
*Application de démonstration et tests réalisés uniquement dans un environnement local prévu à cet effet.*
