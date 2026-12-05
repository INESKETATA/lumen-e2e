"""Étape 1 — Génération des tests par l'IA, avec boucle de correction guidée par l'exécution.

Pour chaque parcours :
  1. prompt (variante ``grounded`` = captures DOM + règles + exemple, ou ``naive`` = ligne de base) ;
  2. extraction de la sortie structurée JSON ;
  3. validation statique (syntaxe, interdits, assertions, robustesse des sélecteurs) ;
  4. exécution réelle avec Playwright sur NovaShop v1 ;
  5. en cas d'échec : l'erreur est renvoyée à l'IA (au plus ``max_feedback_rounds`` fois).

Chaque tentative est tracée : on peut ainsi mesurer séparément le taux de réussite
« du premier coup » et le taux après rétroaction.
"""
from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

from . import prompts
from .dom import capture_version, render_context
from .llm import LLMClient, LLMError
from .runner import prepare_dir, run_pytest, summarize_failure
from .server import running_sut
from .validate import parse_llm_json, static_check


def _log(msg: str) -> None:
    print(msg, flush=True)


def generate(cfg: dict, run_dir: Path, variant: str = "grounded", feedback: bool = True,
             only: list[str] | None = None, journeys: list[dict] | None = None) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    tests_dir = run_dir / "tests"
    # run neuf : on repart d'un journal et de tests vides (les captures DOM sont conservées)
    for stale in ["prompt_log.jsonl", "stability.json", "healing.json", "metrics.json"]:
        (run_dir / stale).unlink(missing_ok=True)
    if tests_dir.exists():
        shutil.rmtree(tests_dir)
    prepare_dir(tests_dir)
    snaps = capture_version(cfg, 1, run_dir)
    client = LLMClient(cfg, journal_path=run_dir / "prompt_log.jsonl")
    sys_t = prompts.load(f"generate_{variant}.system")
    usr_t = prompts.load(f"generate_{variant}.user")
    fix_t = prompts.load("fix.user")
    max_rounds = cfg["generation"]["max_feedback_rounds"] if feedback else 0
    records = []

    with running_sut(cfg, version=1) as base:
        for j in journeys:
            if only and j["id"] not in only:
                continue
            fields = prompts.journey_fields(j)
            ctx = render_context(snaps, j.get("pages")) if variant == "grounded" else \
                "(aucune capture : variante naïve)"
            user = prompts.render(usr_t, **fields, context=ctx)
            rec = {"journey": j["id"], "title": j["title"], "priority": j.get("priority"),
                   "variant": variant, "attempts": [], "file": f"test_{j['id']}.py"}
            t_journey = time.perf_counter()
            code = ""
            for attempt in range(max_rounds + 1):
                pid = prompts.prompt_id(sys_t if attempt == 0 else fix_t)
                att = {"attempt": attempt, "prompt_id": pid, "format_ok": False, "static_ok": False,
                       "executed": False, "passed": False, "error_kind": None, "error": None}
                try:
                    resp = client.complete(sys_t, user, step="generate" if attempt == 0 else "fix",
                                           journey=j["id"], prompt_id=pid, attempt=attempt)
                except LLMError as e:
                    att.update(error_kind="llm", error=str(e))
                    rec["attempts"].append(att)
                    _log(f"  {j['id']} ✗ appel LLM impossible : {e}")
                    break
                att.update(input_tokens=resp.input_tokens, output_tokens=resp.output_tokens,
                           latency_s=resp.latency_s)
                try:
                    data = parse_llm_json(resp.text)
                    code = data.get("code", "")
                    att["format_ok"] = "_format_error" not in data and bool(code)
                    att["assumptions"] = data.get("assumptions", [])
                except ValueError as e:
                    att.update(error_kind="format", error=str(e))
                    data, code = {}, ""
                static = static_check(code) if code else None
                if static:
                    att.update(static_ok=static.ok, robustness=static.robustness,
                               expect_count=static.expect_count, warnings=static.warnings,
                               selectors=static.selectors, static_errors=static.errors)
                if code:
                    (tests_dir / rec["file"]).write_text(code, encoding="utf-8")
                if static and not static.ok:
                    att.update(error_kind="static", error="\n".join(static.errors))
                elif static and static.ok:
                    res = run_pytest(cfg, [tests_dir / rec["file"]], base,
                                     run_dir / "junit" / f"gen_{j['id']}_{attempt}.xml")
                    r = res.get(rec["file"], {"outcome": "error", "message": "résultat introuvable"})
                    att.update(executed=r["outcome"] != "error", passed=r["outcome"] == "passed",
                               duration=r.get("duration", 0))
                    if r["outcome"] != "passed":
                        att.update(error_kind="runtime" if r["outcome"] == "failed" else "collection",
                                   error=summarize_failure(r["message"]))
                rec["attempts"].append(att)
                status = "✓" if att["passed"] else f"✗ ({att['error_kind']})"
                _log(f"  {j['id']} tentative {attempt}: {status}")
                if att["passed"] or attempt == max_rounds:
                    break
                user = prompts.render(fix_t, **fields, context=ctx, code=code or "(aucun code)",
                                      error_kind=att["error_kind"], error=att["error"] or "")
            rec["final_passed"] = bool(rec["attempts"]) and rec["attempts"][-1]["passed"]
            rec["first_try_passed"] = bool(rec["attempts"]) and rec["attempts"][0]["passed"]
            rec["rounds_used"] = len(rec["attempts"]) - 1
            rec["wall_time_s"] = round(time.perf_counter() - t_journey, 2)
            rec["has_code"] = (tests_dir / rec["file"]).exists()
            records.append(rec)

    out = {"variant": variant, "feedback": feedback, "model": cfg["llm"]["model"],
           "provider": cfg["llm"]["provider"], "records": records,
           "llm_calls": [{k: v for k, v in s.items() if k not in ("system_prompt", "user_prompt", "response")}
                         for s in client.stats]}
    (run_dir / "generation.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
