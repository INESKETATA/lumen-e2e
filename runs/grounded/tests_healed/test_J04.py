import pytest
from playwright.sync_api import Page, expect


def test_search_product_by_keyword_shows_single_result(page: Page) -> None:
    """J04 — Recherche d'un produit par mot‑clé (adapté à la nouvelle interface)."""
    # Étape : ouvrir le catalogue
    page.goto("/products")

    # Étape : saisir le mot‑clé et lancer la recherche
    search_input = page.get_by_label("Rechercher dans le catalogue")
    search_input.fill("casque")
    # La recherche se déclenche à la frappe de la touche Entrée
    search_input.press("Enter")

    # Vérification : un seul produit affiché
    expect(page.get_by_test_id("product-card")).to_have_count(1)

    # Vérification : le produit affiché est « Casque audio Studio X »
    product_card = page.get_by_test_id("product-card")
    expect(
        product_card.get_by_role("heading", name="Casque audio Studio X")
    ).to_be_visible()
