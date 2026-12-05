import re
from playwright.sync_api import Page, expect


def test_modify_quantity_in_cart_shows_correct_totals(page: Page) -> None:
    """J07 — Modifier la quantité dans le panier (adapté à la nouvelle interface)."""
    # Étape 1 : ouvrir le catalogue
    page.goto("/products")

    # Étape 2 : ajouter la "Souris ergonomique M5" au panier
    page.get_by_test_id("add-3").click()
    # Vérifier que le compteur du panier passe à 1 (synchronisation)
    expect(page.get_by_test_id("header-cart")).to_have_text(re.compile(r"🛒\s*1"))

    # Étape 3 : ouvrir le panier
    page.get_by_test_id("header-cart").click()

    # Attendre que la ligne du produit soit visible
    cart_line = page.get_by_test_id("cart-line-3")
    expect(cart_line).to_be_visible()

    # Étape 4 : modifier la quantité à 3
    cart_line.get_by_role("spinbutton", name="Quantité pour Souris ergonomique M5").fill("3")
    cart_line.get_by_role("button", name="Actualiser").click()

    # Vérification : sous‑total de la ligne
    expect(cart_line.get_by_test_id("line-subtotal")).to_have_text("357,00 TND")
    # Vérification : total du panier
    expect(page.get_by_test_id("cart-total")).to_have_text("Total : 357,00 TND")
