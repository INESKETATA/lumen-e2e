import pytest
from playwright.sync_api import Page, expect

# Assumptions about the UI (see "assumptions" field below)
# - The catalogue page is reachable at "/catalog" relative to the base_url.
# - Category filter is a <select> element with id "category-filter".
# - Sorting control is a <select> element with id "sort-filter".
# - The option for "Audio" category has the visible label "Audio".
# - The option for price ascending has the value "price_asc" (or visible label "Prix croissant").
# - Each product is rendered inside an element with the CSS class "product-item".
# - Inside each "product-item" the product name is in an element with the CSS class "product-name".
# - The page updates the product list synchronously after changing the filters (no additional navigation).

@pytest.mark.usefixtures("page")
def test_filter_category_sort_price(page: Page) -> None:
    """J05 — Filtrer par catégorie et trier par prix.

    Steps:
    1. Open the catalogue.
    2. Choose the category "Audio" and sort by "Prix croissant".
    3. Verify that exactly 4 products are displayed and that the first product is
       "Écouteurs sans fil Buds".
    """
    # 1. Ouvrir le catalogue
    page.goto("/catalog")
    # Attendre que le filtre soit présent
    category_select = page.locator("select#category-filter")
    expect(category_select).to_be_visible()

    # 2. Choisir la catégorie « Audio »
    category_select.select_option(label="Audio")

    # 2b. Choisir le tri « Prix croissant »
    sort_select = page.locator("select#sort-filter")
    expect(sort_select).to_be_visible()
    # Le libellé visible peut être "Prix croissant" ou la valeur "price_asc"
    # On tente d'abord par label, sinon on utilise la valeur.
    try:
        sort_select.select_option(label="Prix croissant")
    except Exception:
        sort_select.select_option(value="price_asc")

    # Attendre que la liste de produits se rafraîchisse
    product_items = page.locator(".product-item")
    expect(product_items).to_have_count(4, timeout=5000)

    # 3. Vérifier le premier produit
    first_product_name = product_items.nth(0).locator(".product-name")
    expect(first_product_name).to_have_text("Écouteurs sans fil Buds")

    # Optionnel : vérifier que les produits sont bien triés par prix croissant
    # (exemple de récupération des prix si les prix sont dans un élément .product-price)
    # prices = [float(p.inner_text().replace('€', '').strip()) for p in product_items.locator('.product-price').all()]
    # assert prices == sorted(prices), "Products are not sorted by ascending price"
