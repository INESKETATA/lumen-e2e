"""Validation des sorties de l'IA : extraction JSON, analyse statique, robustesse des sélecteurs."""
from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field

LOCATOR_METHODS = {"get_by_test_id", "get_by_role", "get_by_label", "get_by_placeholder",
                   "get_by_text", "get_by_alt_text", "get_by_title", "locator"}

# Poids de robustesse par stratégie de sélection (1 = très stable, 0 = fragile)
STRATEGY_WEIGHT = {"test_id": 1.0, "role": 0.9, "label": 0.85, "placeholder": 0.6,
                   "text": 0.5, "css_id": 0.5, "css_attr": 0.6, "css_class": 0.15, "xpath": 0.0,
                   "css_structural": 0.0, "other": 0.3}

FORBIDDEN = [  # (regex, message) -> erreurs bloquantes
    (r"\btime\.sleep\s*\(", "time.sleep() interdit : utiliser les attentes automatiques de expect()"),
    (r"\.wait_for_timeout\s*\(", "wait_for_timeout() interdit (attente fixe, source d'instabilité)"),
    (r"xpath=|[\"']//", "Sélecteur XPath interdit"),
    (r"nth-child|nth-of-type", "Sélecteur structurel (nth-child) interdit"),
]
WARNINGS = [
    (r"\.nth\(\s*\d+\s*\)|\.first\b|\.last\b", "Sélection par position (.nth/.first/.last)"),
    (r"networkidle", "networkidle : attente fragile et lente"),
    (r"\bassert\s+[^\n]*\.(is_visible|inner_text|text_content)\(", "Assertion non web-first (assert + lecture directe)"),
]


@dataclass
class StaticReport:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    test_functions: list[str] = field(default_factory=list)
    selectors: list[dict] = field(default_factory=list)
    expect_count: int = 0
    robustness: float = 0.0

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def parse_llm_json(text: str) -> dict:
    """Extrait l'objet JSON d'une réponse LLM (tolère les blocs ``` et le texte parasite)."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    start, end = t.find("{"), t.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(t[start:end + 1], strict=False)
        except json.JSONDecodeError:
            pass
    m = re.search(r"```python\s*(.*?)```", text, re.S)
    if m:  # repli : code Python hors JSON
        return {"code": m.group(1), "_format_error": "JSON invalide, code extrait d'un bloc python"}
    raise ValueError("Réponse non conforme : aucun objet JSON ni bloc de code exploitable.")


def _classify_css(sel: str) -> str:
    s = sel.strip()
    if s.startswith(("xpath=", "//", "(//")):
        return "xpath"
    if "data-testid" in s:
        return "test_id"
    if s.startswith("text=") or ":has-text(" in s or ":text(" in s:
        return "text"
    if "nth" in s or ">" in s or len(s.split()) > 2:
        return "css_structural"
    if re.match(r"^#[\w-]+$", s):
        return "css_id"
    if "." in s and not s.startswith("["):
        return "css_class"
    if s.startswith("[") or re.match(r"^\w+\[", s):
        return "css_attr"
    return "other"


def analyse_selectors(tree: ast.AST) -> list[dict]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr in LOCATOR_METHODS:
            arg = node.args[0] if node.args else None
            val = arg.value if isinstance(arg, ast.Constant) and isinstance(arg.value, str) else ast.unparse(arg) if arg else ""
            m = node.func.attr
            strategy = {"get_by_test_id": "test_id", "get_by_role": "role", "get_by_label": "label",
                        "get_by_placeholder": "placeholder", "get_by_text": "text",
                        "get_by_alt_text": "label", "get_by_title": "label"}.get(m) or _classify_css(val)
            found.append({"method": m, "value": val, "strategy": strategy,
                          "weight": STRATEGY_WEIGHT[strategy], "line": node.lineno})
    return found


def static_check(code: str) -> StaticReport:
    rep = StaticReport(ok=False)
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        rep.errors.append(f"Erreur de syntaxe ligne {e.lineno} : {e.msg}")
        return rep
    rep.test_functions = [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    if not rep.test_functions:
        rep.errors.append("Aucune fonction de test (def test_...) au niveau module.")
    for rx, msg in FORBIDDEN:
        if re.search(rx, code):
            rep.errors.append(msg)
    for rx, msg in WARNINGS:
        if re.search(rx, code):
            rep.warnings.append(msg)
    if re.search(r"page\.goto\(\s*[\"']https?://", code):
        rep.warnings.append("URL absolue codée en dur (utiliser des URL relatives)")
    rep.selectors = analyse_selectors(tree)
    rep.expect_count = sum(1 for n in ast.walk(tree) if isinstance(n, ast.Call)
                           and isinstance(n.func, ast.Name) and n.func.id == "expect")
    if rep.expect_count == 0:
        rep.errors.append("Aucune assertion expect(...) : le test ne vérifie rien.")
    if rep.selectors:
        rep.robustness = round(sum(s["weight"] for s in rep.selectors) / len(rep.selectors), 3)
    rep.ok = not rep.errors
    return rep
