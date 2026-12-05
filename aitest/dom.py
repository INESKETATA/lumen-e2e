"""Capture du contexte d'interface (« ancrage DOM ») fourni à l'IA.

Une visite scriptée parcourt les états clés de l'application et enregistre pour
chacun : l'URL, l'arbre d'accessibilité ARIA (rôles + noms accessibles, ce que
voit ``get_by_role``) et la liste des attributs de test (data-testid, id, name).

Ce contexte permet au LLM de choisir des sélecteurs qui EXISTENT réellement,
au lieu de les inventer — c'est la différence principale entre les variantes
de prompt ``naive`` et ``grounded``.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from .server import running_sut

ALICE = ("alice@novashop.test", "Password123!")

_ATTR_JS = r"""
() => {
  const out = [];
  const label = el => {
    if (el.labels && el.labels.length) return el.labels[0].innerText.trim();
    return el.getAttribute('aria-label') || '';
  };
  const visible = el => el.checkVisibility ? el.checkVisibility() : !!el.offsetWidth;
  document.querySelectorAll('[data-testid], input, select, textarea, button').forEach(el => {
    if (el.closest('#toast')) return;
    const tag = el.tagName.toLowerCase();
    const parts = [`<${tag}`];
    for (const a of ['data-testid', 'id', 'name', 'type', 'placeholder', 'aria-label']) {
      const v = el.getAttribute(a);
      if (v) parts.push(`${a}="${v}"`);
    }
    let line = parts.join(' ') + '>';
    const lab = label(el);
    if (lab && ['input', 'select', 'textarea'].includes(tag)) line += ` label="${lab}"`;
    const txt = ((visible(el) ? el.innerText : el.textContent) || '').replace(/\s+/g, ' ').trim().slice(0, 60);
    if (txt && !['input', 'select', 'textarea'].includes(tag)) line += ` texte="${txt}"`;
    if (!visible(el)) line += ' (masqué)';
    out.push(line);
  });
  return [...new Set(out)];
}
"""


def _normalize(text: str) -> str:
    return re.sub(r"\b\d{2}/\d{2}/\d{4}\b", "JJ/MM/AAAA", text)


def _snap(page: Page, key: str, state: str) -> dict:
    page.wait_for_load_state("networkidle")
    url = re.sub(r"^https?://[^/]+", "", page.url)
    return {
        "key": key, "state": state, "url": url, "title": page.title(),
        "aria": _normalize(page.locator("body").aria_snapshot()),
        "attributes": [_normalize(a) for a in page.evaluate(_ATTR_JS)],
    }


def _submit_main_form(page: Page) -> None:
    page.locator("main form button[type=submit]").last.click()


def _wait_products(page: Page) -> None:
    page.wait_for_function("document.querySelector('[data-testid=result-count]').textContent.length > 0")


def capture(base_url: str, version: int) -> dict[str, dict]:
    snaps: dict[str, dict] = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        # ------------------------------------------------ visiteur anonyme
        ctx = browser.new_context(base_url=base_url)
        page = ctx.new_page()
        page.request.post("/__test__/reset")
        page.goto("/login")
        snaps["login"] = _snap(page, "login", "visiteur non connecté")
        page.locator("input[name=email]").fill(ALICE[0])
        page.locator("input[name=password]").fill("mauvais-mot-de-passe")
        _submit_main_form(page)
        snaps["login_error"] = _snap(page, "login_error", "après une connexion refusée (mot de passe incorrect)")
        page.goto("/product/2")
        snaps["product_detail"] = _snap(page, "product_detail", "fiche du produit « Clavier mécanique K2 » (id 2)")
        page.goto("/cart")
        snaps["cart_empty"] = _snap(page, "cart_empty", "panier vide")
        page.request.post("/api/cart", data={"product_id": 9, "qty": 1})
        page.goto("/checkout")
        snaps["login_redirect"] = _snap(page, "login_redirect",
                                        "visiteur non connecté redirigé après avoir lancé la commande")
        ctx.close()

        # ------------------------------------------------ utilisateur connecté
        ctx = browser.new_context(base_url=base_url)
        page = ctx.new_page()
        page.goto("/login")
        page.locator("input[name=email]").fill(ALICE[0])
        page.locator("input[name=password]").fill(ALICE[1])
        _submit_main_form(page)
        _wait_products(page)
        snaps["products"] = _snap(page, "products",
                                  "catalogue juste après connexion d'Alice (chargement asynchrone terminé)")
        page.request.post("/api/cart", data={"product_id": 7, "qty": 2})
        page.goto("/cart")
        snaps["cart_filled"] = _snap(page, "cart_filled", "panier contenant 2 × « Enceinte portable Wave » (id 7)")
        page.goto("/checkout")
        snaps["checkout"] = _snap(page, "checkout", "formulaire de commande (première page)")
        page.locator("[name=zip]").fill("12A")
        _submit_main_form(page)
        snaps["checkout_errors"] = _snap(page, "checkout_errors",
                                         "formulaire de commande soumis avec code postal « 12A » et champs vides")
        for name, val in {"fullname": "Alice Ben Salah", "address": "12 rue de Marseille",
                          "city": "Tunis", "zip": "1000"}.items():
            page.locator(f"[name={name}]").fill(val)
        if version == 2:
            _submit_main_form(page)
            snaps["checkout_payment"] = _snap(page, "checkout_payment", "étape de paiement")
        for name, val in {"card": "4111 1111 1111 1111", "expiry": "12/29", "cvv": "123"}.items():
            page.locator(f"[name={name}]").fill(val)
        _submit_main_form(page)
        snaps["confirmation"] = _snap(page, "confirmation", "page de confirmation après une commande réussie")
        page.goto("/orders")
        snaps["orders"] = _snap(page, "orders", "historique contenant une commande")
        page.evaluate("document.querySelector(\"form[action='/logout']\").submit()")
        page.wait_for_url("**/login")
        snaps["logged_out"] = _snap(page, "logged_out", "juste après la déconnexion")
        page.request.post("/__test__/reset")
        ctx.close()
        browser.close()
    return snaps


def capture_version(cfg: dict, version: int, out_dir: Path) -> dict[str, dict]:
    """Capture (ou relit) les instantanés d'une version de l'application."""
    out = out_dir / f"dom_v{version}.json"
    if out.exists():
        return json.loads(out.read_text(encoding="utf-8"))
    with running_sut(cfg, version=version, latency=False) as base:
        snaps = capture(base, version)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snaps, ensure_ascii=False, indent=1), encoding="utf-8")
    return snaps


def render_context(snaps: dict[str, dict], keys: list[str] | None = None) -> str:
    """Met en forme les instantanés sélectionnés pour un prompt."""
    blocks = []
    for k in keys or list(snaps):
        if k not in snaps:
            # ex. checkout_payment n'existe qu'en v2 : on l'ignore silencieusement
            continue
        s = snaps[k]
        blocks.append(
            f"### Écran `{k}` — {s['url']} — état : {s['state']}\n"
            f"Arbre d'accessibilité (ARIA) :\n```yaml\n{s['aria']}\n```\n"
            f"Attributs utilisables :\n```\n" + "\n".join(s["attributes"]) + "\n```")
    return "\n\n".join(blocks)
