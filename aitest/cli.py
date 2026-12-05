"""Interface en ligne de commande : python -m aitest <commande> [options]."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import ROOT
from .config import load_config, load_journeys

RUNS = ROOT / "runs"


def _cfg(a) -> dict:
    return load_config(a.config, {"llm.provider": a.provider, "llm.model": a.model,
                                  "llm.base_url": a.base_url, "llm.cache_mode": a.cache_mode,
                                  "healing.give_changelog": True if a.changelog else None})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="aitest", description="Lumen E2E — tests end-to-end générés par IA")
    ap.add_argument("command", choices=["snapshot", "generate", "evaluate", "heal", "report", "all"])
    ap.add_argument("--run", default="grounded", help="nom du dossier de résultats dans runs/")
    ap.add_argument("--variant", choices=["grounded", "naive"], default=None)
    ap.add_argument("--no-feedback", action="store_true", help="désactive la boucle de correction")
    ap.add_argument("--journeys", help="sous-ensemble, ex. J01,J04")
    ap.add_argument("--baseline", default="naive", help="run de comparaison pour le rapport")
    ap.add_argument("--runs", type=int, help="nombre d'exécutions pour la stabilité")
    ap.add_argument("--provider"), ap.add_argument("--model"), ap.add_argument("--base-url")
    ap.add_argument("--cache-mode", choices=["live", "cached", "replay"])
    ap.add_argument("--changelog", action="store_true", help="fournit les notes de version à l'IA")
    ap.add_argument("--config")
    a = ap.parse_args(argv)
    cfg = _cfg(a)
    journeys = load_journeys(cfg)
    only = a.journeys.split(",") if a.journeys else None
    run_dir = RUNS / a.run

    from .dom import capture_version
    from .evaluate import evaluate
    from .generate import generate
    from .heal import heal
    from .metrics import compute
    from .report import build_report

    if a.command == "snapshot":
        for v in (1, 2):
            snaps = capture_version(cfg, v, RUNS / "_snapshots")
            print(f"v{v} : {len(snaps)} écrans capturés -> runs/_snapshots/dom_v{v}.json")
        return 0
    if a.command == "generate":
        variant = a.variant or cfg["generation"]["variant"]
        print(f"▶ Génération ({variant}, modèle {cfg['llm']['model']}) -> runs/{a.run}")
        generate(cfg, run_dir, variant, feedback=not a.no_feedback, only=only, journeys=journeys)
    elif a.command == "evaluate":
        evaluate(cfg, run_dir, a.runs)
    elif a.command == "heal":
        heal(cfg, run_dir, journeys)
    elif a.command == "report":
        pass
    elif a.command == "all":
        print("▶ 1/5 Génération — variante ancrée (DOM + règles + rétroaction)")
        generate(cfg, RUNS / "grounded", "grounded", feedback=True, only=only, journeys=journeys)
        print("▶ 2/5 Génération — ligne de base naïve (sans DOM, sans rétroaction)")
        generate(cfg, RUNS / "naive", "naive", feedback=False, only=only, journeys=journeys)
        print("▶ 3/5 Stabilité et couverture")
        evaluate(cfg, RUNS / "grounded", a.runs)
        evaluate(cfg, RUNS / "naive", a.runs)
        print("▶ 4/5 Auto-réparation v1 -> v2")
        heal(cfg, RUNS / "grounded", journeys)
        run_dir, a.baseline = RUNS / "grounded", "naive"
        print("▶ 5/5 Rapport")
    # métriques + rapport (après toute commande sauf snapshot)
    m = compute(run_dir, len(journeys))
    base_dir = RUNS / a.baseline
    base = compute(base_dir, len(journeys)) if base_dir.exists() and base_dir != run_dir else None
    out = build_report(cfg, run_dir, m, base, journeys)
    print(f"✔ Rapport : {out.relative_to(ROOT)}")
    print(json.dumps({k: v for k, v in m.get("generation", {}).items()
                      if k.endswith("_pct") or k == "robustness_avg"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
