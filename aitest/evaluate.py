"""Étape 2 — Exécutions répétées : stabilité (tests instables) et couverture des routes visitées."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from .runner import run_pytest
from .server import running_sut


def evaluate(cfg: dict, run_dir: Path, runs: int | None = None) -> dict:
    runs = runs or cfg["evaluation"]["flakiness_runs"]
    tests_dir = run_dir / "tests"
    suite = sorted(tests_dir.glob("test_J*.py"))
    route_log = run_dir / "routes.log"
    route_log.unlink(missing_ok=True)
    outcomes: dict[str, list[str]] = {p.name: [] for p in suite}
    durations: dict[str, list[float]] = {p.name: [] for p in suite}
    with running_sut(cfg, version=1, route_log=route_log) as base:
        for i in range(runs):
            print(f"• Exécution {i + 1}/{runs} de la suite ({len(suite)} fichiers)", flush=True)
            res = run_pytest(cfg, suite, base, run_dir / "junit" / f"stability_{i}.xml",
                             artifacts=run_dir / "traces_v1" if i == 0 else None)
            for p in suite:
                r = res.get(p.name, {"outcome": "error", "duration": 0})
                outcomes[p.name].append(r["outcome"])
                durations[p.name].append(r.get("duration", 0))
    visited = Counter(l.strip() for l in route_log.read_text(encoding="utf-8").splitlines()) \
        if route_log.exists() else Counter()
    ref = cfg["evaluation"]["ui_routes"]
    out = {
        "runs": runs,
        "outcomes": outcomes,
        "durations": durations,
        "routes_visited": dict(visited),
        "routes_reference": ref,
        "routes_covered": [r for r in ref if visited.get(r)],
    }
    (run_dir / "stability.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
