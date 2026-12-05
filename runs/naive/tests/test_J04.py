import pytest
from playwright.sync_api import Page, expect

# Assumptions about selectors (adjust if the actual app differs)
CATALOG_LINK = "a[href*='catalog']"
SEARCH_INPUT = "input[name='search']"
SEARCH_BUTTON = "button[type='submit'][name='searchButton']"
PRODUCT_ITEM = ".product-item"
PRODUCT_NAME = ".product-name"

@pytest.mark.usefixtures("page")
def test_search_product_by_keyword(page: Page, base_url: str):
    """J04 — Recherche d'un produit par mot‑clé.

    Étapes :
    1. Ouvrir le catalogue
    2. Rechercher « casque »

    Vérifications :
    - Un seul produit doit être affiché
    - Le produit affiché doit être « Casque audio Studio X »
    """
    # 1. Ouvrir le catalogue
    page.goto(f"{base_url}/catalog")
    # Attendre que la page du catalogue soit chargée
    expect(page.locator(CATALOG_LINK)).to_be_visible()

    # 2. Rechercher « casque »
    page.fill(SEARCH_INPUT, "casque")
    page.click(SEARCH_BUTTON)

    # Attendre les résultats de recherche
    results = page.locator(PRODUCT_ITEM)
    expect(results).to_have_count(1)

    # Vérifier le nom du produit affiché
    product_name = results.first.locator(PRODUCT_NAME)
    expect(product_name).to_have_text("Casque audio Studio X")

    # Optionnel : vérifier que le produit possède un lien vers la page détaillée
    expect(product_name).to_be_visible()
