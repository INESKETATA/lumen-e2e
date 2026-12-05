import re
from playwright.sync_api import Page, expect


def test_filter_by_category_and_sort_by_price(page: Page) -> None:
    """J05 — Filtrer par catégorie et trier par prix."""
    # Étape : se connecter en tant qu'Alice
    page.goto("/login")
    page.get_by_placeholder("Email").fill("alice@novashop.test")
    page.get_by_placeholder("Password").fill("Password123!")
    page.get_by_role("button", name="Se connecter").click()
    # Vérification : l'utilisateur est affiché dans l'en-tête
    expect(page.get_by_test_id("current-user")).to_have_text("Alice Ben Salah")
    # Étape : ouvrir le catalogue
    page.goto("/products")
    # Étape : choisir la catégorie « Audio »
    page.get_by_label("Catégorie").select_option(label="Audio")
    # Étape : choisir le tri « Prix croissant »
    page.get_by_label("Trier par").select_option(label="Prix croissant")
    # Étape : lancer la recherche
    page.get_by_role("button", name="Rechercher").click()
    # Vérification : 4 produits affichés
    expect(page.get_by_test_id("product-card")).to_have_count(4)
    # Vérification : le compteur de résultats indique 4 produits
    expect(page.get_by_test_id("result-count")).to_have_text(re.compile(r"4\s+produits"))
    # Vérification : le premier produit est « Écouteurs sans fil Buds »
    expect(page.get_by_role("heading", name="Écouteurs sans fil Buds")).to_be_visible()
