"""Calcul des métriques quantitatives à partir des artefacts d'un run.

Métriques du sujet 4 :
  * taux de scripts exécutables (premier essai / après rétroaction) ;
  * stabilité : proportion de tests instables (résultats différents sur N exécutions) ;
  * couverture des parcours utilisateurs (et couverture des routes de l'application) ;
Métriques complémentaires :
  * robustesse des sélecteurs (score pondéré par stratégie) ;
  * auto-réparation : taux de survie v1->v2, réparations valides, fausses réparations,
    exactitude du diagnostic TEST_OBSOLETE / APP_BUG ;
  * coût : tokens, latence, coût estimé, temps gagné vs temps de correction humaine.
"""
from __future__ import annotations

import ast
import json
from collections import Counter
from pathlib import Path

import yaml

from . import ROOT
from .validate import analyse_selectors


def _load(p: Path):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def _pct(a: float, b: float) -> float | None:
    return round(100 * a / b, 1) if b else None


def _cost(calls: list[dict]) -> dict:
    return {
        "calls": len(calls),
        "input_tokens": sum(c.get("input_tokens", 0) for c in calls),
        "output_tokens": sum(c.get("output_tokens", 0) for c in calls),
        "latency_s": round(sum(c.get("latency_s", 0) for c in calls), 1),
        "cost_usd": round(sum(c.get("cost_usd", 0) for c in calls), 4),
    }


def compute(run_dir: Path, total_journeys: int) -> dict:
    gen = _load(run_dir / "generation.json")
    stab = _load(run_dir / "stability.json")
    heal = _load(run_dir / "healing.json")
    m: dict = {"run": run_dir.name}
    if gen:
        recs = gen["records"]
        n = len(recs)
        first = [r["attempts"][0] for r in recs if r["attempts"]]
        final_att = [r["attempts"][-1] for r in recs if r["attempts"]]
        sel = [s for a in final_att for s in (a.get("selectors") or [])]
        strat = Counter(s["strategy"] for s in sel)
        err_kinds = Counter(a["error_kind"] for r in recs for a in r["attempts"] if a.get("error_kind"))
        m["generation"] = {
            "variant": gen["variant"], "model": gen["model"], "provider": gen["provider"],
            "feedback": gen["feedback"], "journeys": n,
            "format_ok_first_pct": _pct(sum(a["format_ok"] for a in first), n),
            "static_ok_first_pct": _pct(sum(a["static_ok"] for a in first), n),
            "executable_first_pct": _pct(sum(a["passed"] for a in first), n),
            "executable_final_pct": _pct(sum(r["final_passed"] for r in recs), n),
            "avg_rounds_used": round(sum(r["rounds_used"] for r in recs) / n, 2) if n else 0,
            "error_kinds": dict(err_kinds),
            "selector_strategies": dict(strat),
            "selector_count": len(sel),
            "robustness_avg": round(sum(s["weight"] for s in sel) / len(sel), 3) if sel else None,
            "warnings": dict(Counter(w for a in final_att for w in (a.get("warnings") or []))),
            "expects_per_test": round(sum(a.get("expect_count", 0) for a in final_att) / n, 1) if n else 0,
            "cost": _cost(gen["llm_calls"]),
            "per_journey": [{"journey": r["journey"], "title": r["title"], "priority": r["priority"],
                             "first_try": r["first_try_passed"], "final": r["final_passed"],
                             "rounds": r["rounds_used"],
                             "robustness": (r["attempts"][-1].get("robustness") if r["attempts"] else None),
                             "error_kinds": [a["error_kind"] for a in r["attempts"] if a.get("error_kind")]}
                            for r in recs],
        }
    if stab:
        outc = stab["outcomes"]
        flaky = [f for f, o in outc.items() if len(set(o)) > 1]
        always = [f for f, o in outc.items() if set(o) == {"passed"}]
        covered_j = sorted({f.replace("test_", "").replace(".py", "") for f in always})
        dur = [d for ds in stab["durations"].values() for d in ds]
        m["stability"] = {
            "runs": stab["runs"], "tests": len(outc), "flaky": flaky,
            "flaky_pct": _pct(len(flaky), len(outc)),
            "stable_pass_pct": _pct(len(always), len(outc)),
            "journey_coverage_pct": _pct(len(covered_j), total_journeys),
            "journeys_covered": covered_j,
            "route_coverage_pct": _pct(len(stab["routes_covered"]), len(stab["routes_reference"])),
            "routes_missing": [r for r in stab["routes_reference"] if r not in stab["routes_covered"]],
            "avg_test_duration_s": round(sum(dur) / len(dur), 2) if dur else None,
            "outcomes": outc,
        }
    if heal:
        pt = heal["per_test"]
        healed = [t for t in pt if t["healed"]]
        bugs = [t for t in healed if t["bug_sensitive"]]
        # Survie des sélecteurs v1 -> v2, par stratégie (quels sélecteurs l'évolution casse-t-elle ?)
        surv: dict[str, list[int]] = {}
        for t in pt:
            orig_p, heal_p = run_dir / "tests" / t["file"], run_dir / "tests_healed" / t["file"]
            if not (orig_p.exists() and heal_p.exists()):
                continue
            try:
                o = {(x["method"], x["value"], x["strategy"]) for x in analyse_selectors(ast.parse(orig_p.read_text()))}
                h = {(x["method"], x["value"]) for x in analyse_selectors(ast.parse(heal_p.read_text()))}
            except SyntaxError:
                continue
            for meth, val, strat in o:
                kept, total = surv.setdefault(strat, [0, 0])
                surv[strat] = [kept + ((meth, val) in h), total + 1]
        m["healing"] = {
            "selector_survival": {k: {"kept": v[0], "total": v[1], "pct": _pct(v[0], v[1])}
                                  for k, v in sorted(surv.items())},
            "suite_size": len(pt),
            "survival_pct": _pct(sum(t["survived_v2"] for t in pt), len(pt)),
            "to_heal": len(healed),
            "repair_valid_pct": _pct(sum(t.get("repair_valid", False) for t in healed), len(healed)),
            "bug_sensitive_tests": len(bugs),
            "bug_detected": sum(1 for t in bugs if t.get("repair_valid") and not t["after_v2_bug"]),
            "false_repairs": sum(t.get("masks_bug", False) for t in healed),
            "verdict_accuracy_pct": _pct(sum(t.get("verdict_correct", False) for t in healed), len(healed)),
            "outcomes": dict(Counter(t["outcome"] for t in pt)),
            "per_test": pt,
            "cost": _cost(heal["llm_calls"]),
        }
    effort = ROOT / "manual_effort.yaml"
    if effort.exists() and gen:
        e = yaml.safe_load(effort.read_text(encoding="utf-8")) or {}
        mins_manual = e.get("manual_minutes_per_test")
        corr = e.get("correction_minutes_total")
        if mins_manual:
            ai_minutes = (m["generation"]["cost"]["latency_s"] + sum(r["wall_time_s"] for r in gen["records"])) / 60
            m["effort"] = {"manual_minutes_estimated": round(mins_manual * len(gen["records"]), 1),
                           "ai_minutes": round(ai_minutes, 1), "correction_minutes": corr,
                           "notes": e.get("notes", "")}
    (run_dir / "metrics.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return m
