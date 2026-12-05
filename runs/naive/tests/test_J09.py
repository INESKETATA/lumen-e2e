import pytest
from playwright.sync_api import Page, expect

@pytest.fixture
def login(page: Page):
    """Utility fixture to log in as Alice."""
    page.goto("/login")
    page.fill("input[name='email']", "alice@novashop.test")
    page.fill("input[name='password']", "Password123!")
    page.click("button[type='submit']")
    expect(page).to_have_url("/account")
    return page

def test_complete_order_nominal(page: Page):
    """J09 — Commande complète (parcours d'achat nominal)."""
    # 1. Se connecter avec Alice
    page.goto("/login")
    page.fill("input[name='email']", "alice@novashop.test")
    page.fill("input[name='password']", "Password123!")
    page.click("button[type='submit']")
    expect(page).to_have_url("/account")

    # 2. Ajouter « Enceinte portable Wave » au panier en quantité 2
    page.goto("/products/enceinte-portable-wave")
    page.fill("input[name='quantity']", "2")
    page.click("button#add-to-cart")

    # Vérifier que le produit apparaît dans le panier avec la bonne quantité
    page.goto("/cart")
    expect(page.locator("tr[data-product-id='wave'] td.quantity")).to_have_text("2")

    # 3. Passer la commande
    page.click("button#checkout")

    # Adresse de livraison
    page.fill("input[name='address_line1']", "123 Rue de Tunis")
    page.fill("input[name='city']", "Tunis")
    page.fill("input[name='postal_code']", "1000")
    page.select_option("select[name='country']", "TN")
    page.click("button#continue-to-payment")

    # Détails de la carte bancaire
    page.fill("input[name='card_number']", "4111111111111111")
    page.fill("input[name='expiry']", "12/29")
    page.fill("input[name='cvc']", "123")
    page.click("button#place-order")

    # Vérifications de la page de confirmation
    order_number_locator = page.locator("span#order-number")
    expect(order_number_locator).to_be_visible()
    order_number = order_number_locator.inner_text()
    # Le format du numéro de commande n'est pas précisé, on vérifie simplement qu'il n'est pas vide
    assert order_number.strip() != "", "Le numéro de commande doit être affiché"

    total_locator = page.locator("span#order-total")
    expect(total_locator).to_have_text("598,00 TND")
