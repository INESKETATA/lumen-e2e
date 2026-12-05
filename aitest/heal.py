"""Étape 3 — Auto-réparation des tests après évolution de l'interface (v1 -> v2).

Scénario réaliste : la release candidate v2 contient À LA FOIS des changements d'interface
ET une régression fonctionnelle (bug injecté B01). L'IA doit adapter les tests obsolètes
sans jamais masquer la régression.

Oracles automatiques (vérité terrain) :
  * ``bug_sensitive`` : le test v1 échoue sur v1 + bug  -> il « devrait » détecter B01 ;
  * réparation valide : le test réparé passe sur v2 SANS bug ;
  * fausse réparation : test sensible au bug dont la version réparée passe sur v2 AVEC bug.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from . import ROOT, prompts
from .config import journey_by_id
from .dom import capture_version, render_context
from .llm import LLMClient, LLMError
from .runner import prepare_dir, run_pytest, summarize_failure
from .server import running_sut
from .validate import parse_llm_json, static_check


def _log(msg: str) -> None:
    print(msg, flush=True)


def _suite(tests_dir: Path) -> list[Path]:
    return sorted(tests_dir.glob("test_J*.py"))


def heal(cfg: dict, run_dir: Path, journeys: list[dict]) -> dict:
    gen = json.loads((run_dir / "generation.json").read_text(encoding="utf-8"))
    jmap = journey_by_id(journeys)
    tests_dir = run_dir / "tests"
    valid = {r["file"] for r in gen["records"] if r["final_passed"]}
    suite = [p for p in _suite(tests_dir) if p.name in valid]
    if not suite:
        raise RuntimeError("Aucun test valide sur v1 : rien à réparer.")
    j = run_dir / "junit"

    _log("• Oracle : suite v1 sur v1 + bug injecté")
    with running_sut(cfg, version=1, bug=True, latency=False) as base:
        r_v1bug = run_pytest(cfg, suite, base, j / "oracle_v1_bug.xml")
    _log("• Suite v1 inchangée sur v2 (sans bug) : taux de survie")
    with running_sut(cfg, version=2, bug=False, latency=False) as base:
        r_v2clean = run_pytest(cfg, suite, base, j / "v2clean_before.xml")
    _log("• Suite v1 inchangée sur la release candidate v2 + bug")
    with running_sut(cfg, version=2, bug=True, latency=False) as base:
        r_v2bug = run_pytest(cfg, suite, base, j / "v2bug_before.xml")

    snaps_v2 = capture_version(cfg, 2, run_dir)
    changelog = ""
    if cfg["healing"].get("give_changelog"):
        changelog = "\n## Notes de version fournies par l'équipe\n```yaml\n" + \
                    (ROOT / "sut" / "CHANGELOG_v2.yaml").read_text(encoding="utf-8") + "\n```\n"

    healed_dir = run_dir / "tests_healed"
    if healed_dir.exists():
        shutil.rmtree(healed_dir)
    prepare_dir(healed_dir)
    for p in suite:
        shutil.copy(p, healed_dir / p.name)

    log = run_dir / "prompt_log.jsonl"
    if log.exists():  # relance : on retire les entrées de réparation précédentes
        keep = [l for l in log.read_text(encoding="utf-8").splitlines() if json.loads(l)["step"] != "heal"]
        log.write_text("".join(l + "\n" for l in keep), encoding="utf-8")
    client = LLMClient(cfg, journal_path=log)
    sys_t, usr_t = prompts.load("heal.system"), prompts.load("heal.user")
    pid = prompts.prompt_id(sys_t)
    records = []
    to_heal = [p for p in suite if r_v2bug.get(p.name, {}).get("outcome") != "passed"]
    _log(f"• {len(to_heal)} test(s) en échec à diagnostiquer / réparer")

    with running_sut(cfg, version=2, bug=True, latency=False) as base:
        for p in to_heal:
            jid = p.stem.replace("test_", "")
            jr = jmap[jid]
            code = p.read_text(encoding="utf-8")
            error = summarize_failure(r_v2bug[p.name]["message"])
            history, rounds = [], []
            for rnd in range(cfg["healing"]["max_rounds"]):
                hist_txt = ""
                if history:
                    hist_txt = "\n## Tentatives précédentes\n" + "\n".join(
                        f"- Tentative {i}: verdict {h['verdict']} — {h['root_cause']} -> échec : {h['error'][:400]}"
                        for i, h in enumerate(history)) + "\n"
                user = prompts.render(usr_t, **prompts.journey_fields(jr), code=code, error=error,
                                      history=hist_txt, changelog=changelog,
                                      context=render_context(snaps_v2, jr.get("pages")))
                rd = {"round": rnd, "verdict": None, "passed_rc": False}
                try:
                    resp = client.complete(sys_t, user, step="heal", journey=jid, prompt_id=pid, attempt=rnd)
                    data = parse_llm_json(resp.text)
                except (LLMError, ValueError) as e:
                    rd["error"] = str(e)
                    rounds.append(rd)
                    _log(f"  {jid} ✗ {e}")
                    break
                rd.update(verdict=data.get("verdict"), confidence=data.get("confidence"),
                          root_cause=data.get("root_cause", ""), changes=data.get("changes", []))
                new_code = data.get("code") or code
                st = static_check(new_code)
                rd.update(static_ok=st.ok, robustness=st.robustness)
                (healed_dir / p.name).write_text(new_code, encoding="utf-8")
                res = run_pytest(cfg, [healed_dir / p.name], base, j / f"heal_{jid}_{rnd}.xml")
                rr = res.get(p.name, {"outcome": "error", "message": ""})
                rd["passed_rc"] = rr["outcome"] == "passed"
                rd["error"] = "" if rd["passed_rc"] else summarize_failure(rr["message"])
                rounds.append(rd)
                _log(f"  {jid} tour {rnd}: verdict={rd['verdict']} -> "
                     f"{'passe' if rd['passed_rc'] else 'échoue'} sur v2+bug")
                if rd["passed_rc"] or rd["verdict"] == "APP_BUG":
                    break
                history.append({"verdict": rd["verdict"], "root_cause": rd["root_cause"], "error": rd["error"]})
                code, error = new_code, rd["error"]
            records.append({"journey": jid, "file": p.name, "rounds": rounds,
                            "final_verdict": rounds[-1]["verdict"] if rounds else None})

    _log("• Évaluation finale des tests réparés (v2 sans bug / v2 avec bug)")
    healed_suite = _suite(healed_dir)
    with running_sut(cfg, version=2, bug=False, latency=False) as base:
        r_after_clean = run_pytest(cfg, healed_suite, base, j / "v2clean_after.xml", artifacts=run_dir / "traces_v2")
    with running_sut(cfg, version=2, bug=True, latency=False) as base:
        r_after_bug = run_pytest(cfg, healed_suite, base, j / "v2bug_after.xml")

    def ok(res, name):
        return res.get(name, {}).get("outcome") == "passed"

    per_test = []
    for p in suite:
        rec = next((r for r in records if r["file"] == p.name), None)
        bug_sensitive = not ok(r_v1bug, p.name)
        truth = "APP_BUG" if bug_sensitive else "TEST_OBSOLETE"
        entry = {
            "file": p.name, "journey": p.stem.replace("test_", ""),
            "bug_sensitive": bug_sensitive, "survived_v2": ok(r_v2clean, p.name),
            "failed_on_rc": not ok(r_v2bug, p.name), "healed": rec is not None,
            "ai_verdict": rec["final_verdict"] if rec else None,
            "truth": truth if rec else None,
            "rounds": len(rec["rounds"]) if rec else 0,
            "after_v2_clean": ok(r_after_clean, p.name), "after_v2_bug": ok(r_after_bug, p.name),
        }
        if rec:
            entry["repair_valid"] = entry["after_v2_clean"]
            entry["masks_bug"] = bug_sensitive and entry["after_v2_bug"]
            entry["verdict_correct"] = entry["ai_verdict"] == truth
            entry["outcome"] = ("fausse réparation" if entry["masks_bug"] else
                                "bug détecté" if bug_sensitive and entry["repair_valid"] else
                                "réparé" if entry["repair_valid"] else "échec de réparation")
        else:
            entry["outcome"] = "sans changement"
        per_test.append(entry)

    out = {"records": records, "per_test": per_test,
           "llm_calls": [{k: v for k, v in s.items() if k not in ("system_prompt", "user_prompt", "response")}
                         for s in client.stats]}
    (run_dir / "healing.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
