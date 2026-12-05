"""Chargement et rendu des modèles de prompts versionnés."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

DIR = Path(__file__).parent


def load(name: str) -> str:
    return (DIR / f"{name}.md").read_text(encoding="utf-8")


def prompt_id(text: str) -> str:
    m = re.search(r"prompt_id:\s*([\w.-]+)", text)
    return m.group(1) if m else "unknown"


def render(template: str, **values) -> str:
    out = template
    for k, v in values.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


def journey_fields(j: dict) -> dict:
    return {
        "journey_id": j["id"], "title": j["title"], "priority": j.get("priority", ""),
        "steps": "\n".join(f"{i}. {s}" for i, s in enumerate(j["steps"], 1)),
        "expected": "\n".join(f"- {e}" for e in j["expected"]),
        "accounts": yaml.safe_dump(j.get("_accounts", {}), allow_unicode=True, sort_keys=False).strip(),
    }
