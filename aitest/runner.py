"""Exécution des tests générés avec pytest-playwright et collecte des résultats (JUnit XML)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from . import ROOT

CONFTEST = ROOT / "aitest" / "templates" / "conftest.py"


def prepare_dir(tests_dir: Path) -> None:
    tests_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(CONFTEST, tests_dir / "conftest.py")


def journey_of(file_name: str) -> str:
    m = re.search(r"(J\d+)", file_name)
    return m.group(1) if m else "?"


def run_pytest(cfg: dict, targets: list[Path], base_url: str, junit: Path,
               artifacts: Path | None = None, timeout_s: int = 900) -> dict[str, dict]:
    """Exécute pytest et renvoie {fichier: {outcome, message, duration, test}}."""
    junit.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", *map(str, targets), "--base-url", base_url,
           "--browser", cfg["playwright"].get("browser", "chromium"), "-p", "no:cacheprovider",
           "-q", "--junitxml", str(junit), "-o", "junit_family=xunit2", "--rootdir", str(targets[0].parent)]
    if artifacts:
        cmd += ["--tracing", "retain-on-failure", "--screenshot", "only-on-failure", "--output", str(artifacts)]
    env = os.environ | {"E2E_EXPECT_TIMEOUT_MS": str(cfg["playwright"]["expect_timeout_ms"]),
                        "E2E_ACTION_TIMEOUT_MS": str(cfg["playwright"]["action_timeout_ms"])}
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout_s)
    results: dict[str, dict] = {}
    if junit.exists():
        for case in ET.parse(junit).getroot().iter("testcase"):
            file_ = (case.get("file") or case.get("classname", "").split(".")[-1] + ".py").split("/")[-1]
            outcome, message = "passed", ""
            for tag in ("failure", "error"):
                el = case.find(tag)
                if el is not None:
                    outcome = "failed" if tag == "failure" else "error"
                    message = (el.get("message") or "") + "\n" + (el.text or "")
            if case.find("skipped") is not None:
                outcome = "skipped"
            prev = results.get(file_)
            # un fichier peut contenir plusieurs tests : il est vert seulement si tous le sont
            if prev and prev["outcome"] != "passed":
                continue
            results[file_] = {"test": case.get("name"), "outcome": outcome, "message": message,
                              "duration": float(case.get("time", 0))}
    # fichiers non collectés (erreur d'import, de collecte)
    for t in targets:
        if t.is_file() and t.name not in results:
            results[t.name] = {"test": None, "outcome": "error", "duration": 0.0,
                               "message": "Collecte impossible :\n" + (proc.stdout[-3000:] + proc.stderr[-1500:])}
    return results


def summarize_failure(message: str, code: str | None = None, max_lines: int = 40) -> str:
    """Réduit une trace d'échec à l'essentiel pour un prompt : ligne fautive DU TEST + lignes E."""
    lines = message.splitlines()
    culprit, last = None, None
    for l in lines:
        if l.startswith(">"):
            last = l.lstrip("> ").strip()
        m = re.search(r"(test_J\d+\.py):(\d+):", l)
        if m and last:
            culprit = f"{last}   ({m.group(1)}, ligne {m.group(2)})"
    errs = [l[1:].rstrip() for l in lines if l.startswith("E ")]
    seen, uniq = set(), []
    for e in errs:  # pytest répète l'erreur à chaque frame : on dédoublonne
        if e.strip() and e not in seen:
            seen.add(e)
            uniq.append(e)
    parts = []
    if culprit:
        parts.append("Ligne du test en échec : " + culprit)
    parts.append("\n".join((uniq or lines)[:max_lines]))
    return "\n".join(parts).strip()[:3500]
