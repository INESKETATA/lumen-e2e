"""Tests unitaires du pipeline (on teste aussi l'outil qui teste !)."""
import pytest

from aitest import prompts
from aitest.config import load_config, load_journeys
from aitest.llm import LLMClient, LLMError
from aitest.runner import summarize_failure
from aitest.validate import parse_llm_json, static_check

GOOD = '''import re
from playwright.sync_api import Page, expect


def test_ok(page: Page) -> None:
    page.goto("/login")
    page.get_by_label("E-mail").fill("a@b.c")
    page.get_by_test_id("login-submit").click()
    expect(page.get_by_role("heading", name="Nos produits")).to_be_visible()
'''


def test_parse_json_plain_and_fenced():
    assert parse_llm_json('{"code": "x"}')["code"] == "x"
    assert parse_llm_json('Voici :\n```json\n{"code": "y"}\n```')["code"] == "y"


def test_parse_falls_back_to_python_block():
    d = parse_llm_json("Pas de JSON\n```python\ndef test_a(): pass\n```")
    assert "def test_a" in d["code"] and "_format_error" in d


def test_parse_rejects_garbage():
    with pytest.raises(ValueError):
        parse_llm_json("rien d'exploitable")


def test_static_check_accepts_robust_test():
    r = static_check(GOOD)
    assert r.ok and r.expect_count == 1 and r.robustness > 0.85
    assert {s["strategy"] for s in r.selectors} == {"label", "test_id", "role"}


@pytest.mark.parametrize("snippet, message", [
    ("    import time\n    time.sleep(2)\n", "time.sleep"),
    ("    page.wait_for_timeout(500)\n", "wait_for_timeout"),
    ("    page.locator(\"//div[@id='x']\").click()\n", "XPath"),
    ("    page.locator('ul li:nth-child(2)').click()\n", "nth-child"),
])
def test_static_check_rejects_flaky_patterns(snippet, message):
    r = static_check(GOOD.rstrip() + "\n" + snippet)
    assert not r.ok and any(message in e for e in r.errors)


def test_static_check_requires_assertion_and_syntax():
    assert not static_check("def test_x(page):\n    page.goto('/')\n").ok
    assert "syntaxe" in static_check("def test_x(:\n").errors[0]


def test_css_class_selector_is_fragile():
    r = static_check(GOOD + '    page.locator(".product-card").click()\n')
    css = [s for s in r.selectors if s["method"] == "locator"][0]
    assert css["strategy"] == "css_class" and css["weight"] < 0.3


def test_summarize_failure_points_to_test_line():
    msg = ('>       page.get_by_role("link", name="X").click()\n'
           'runs/a/tests/test_J12.py:32: \n'
           '>           raise rewrite_error(error)\n'
           'E   playwright._impl._errors.Error: strict mode violation\n'
           'E   playwright._impl._errors.Error: strict mode violation\n')
    out = summarize_failure(msg)
    assert "test_J12.py, ligne 32" in out and 'name="X"' in out
    assert out.count("strict mode violation") == 1


def test_prompt_rendering_and_ids():
    cfg = load_config()
    j = load_journeys(cfg)[0]
    sys_t = prompts.load("generate_grounded.system")
    assert prompts.prompt_id(sys_t) == "gen-grounded-v3"
    user = prompts.render(prompts.load("generate_grounded.user"), **prompts.journey_fields(j), context="CTX")
    assert "{{" not in user and j["title"] in user and "CTX" in user


def test_journeys_are_well_formed():
    js = load_journeys(load_config())
    assert len(js) == 13 and len({j["id"] for j in js}) == 13
    assert all(j["steps"] and j["expected"] and j["pages"] for j in js)


def test_cache_key_deterministic_and_replay_miss_is_explicit(tmp_path):
    cfg = load_config(overrides={"llm.provider": "replay", "llm.model": "modele-inexistant"})
    k1 = LLMClient._cache_key("m", 0.2, "s", "u")
    assert k1 == LLMClient._cache_key("m", 0.2, "s", "u") != LLMClient._cache_key("m", 0.2, "s", "u2")
    with pytest.raises(LLMError, match="absente du cache"):
        LLMClient(cfg).complete("s", "u", step="t")
