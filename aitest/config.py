"""Chargement de la configuration et des parcours utilisateurs."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import yaml

from . import ROOT


def load_config(path: str | Path | None = None, overrides: dict | None = None) -> dict[str, Any]:
    cfg = yaml.safe_load(Path(path or ROOT / "config.yaml").read_text(encoding="utf-8"))
    for dotted, value in (overrides or {}).items():
        if value is None:
            continue
        node = cfg
        *parents, leaf = dotted.split(".")
        for key in parents:
            node = node.setdefault(key, {})
        node[leaf] = value
    return cfg


def load_journeys(cfg: dict) -> list[dict]:
    data = yaml.safe_load((ROOT / cfg["generation"]["journeys_file"]).read_text(encoding="utf-8"))
    accounts = data.get("accounts", {})
    journeys = copy.deepcopy(data["journeys"])
    for j in journeys:
        j["_accounts"] = accounts
    return journeys


def journey_by_id(journeys: list[dict]) -> dict[str, dict]:
    return {j["id"]: j for j in journeys}
