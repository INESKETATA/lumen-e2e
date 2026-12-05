import re
import pytest
from playwright.sync_api import Page, expect


def test_search_product_by_keyword_shows_single_result(page: Page) -> None:
    """J04 — Recherche d'un produit par mot-clé."""
    # Étape : ouvrir le catalogue
    page.goto("/products")
    # Étape : saisir le mot‑clé et lancer la recherche
    page.get_by_label("Recherche").fill("casque")
    page.get_by_role("button", name="Rechercher").click()
    # Vérification : un seul produit affiché
    expect(page.get_by_test_id("product-card")).to_have_count(1)
    # Vérification : le produit affiché est « Casque audio Studio X »
    product_card = page.get_by_test_id("product-card")
    expect(product_card.get_by_role("heading", name="Casque audio Studio X")).to_be_visible()
