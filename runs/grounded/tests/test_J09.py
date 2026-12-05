import re
from playwright.sync_api import Page, expect


def test_complete_order_j09(page: Page) -> None:
    """J09 — Commande complète (parcours d'achat nominal)."""
    # Étape 1 : se connecter avec Alice
    page.goto("/login")
    page.get_by_label("E-mail").fill("alice@novashop.test")
    page.get_by_label("Mot de passe").fill("Password123!")
    page.get_by_test_id("login-submit").click()

    # Étape 2 : ajouter « Enceinte portable Wave » au panier en quantité 2
    page.goto("/products")
    page.get_by_role("link", name="Enceinte portable Wave").click()
    page.get_by_label("Quantité").fill("2")
    page.get_by_test_id("detail-add").click()

    # Vérification : le panier indique 2 × Enceinte portable Wave et le total
    page.get_by_test_id("nav-cart").click()
    expect(page.get_by_test_id("cart-total")).to_have_text("Total : 598,00 TND")

    # Étape 3 : passer la commande
    page.get_by_role("link", name="Passer la commande").click()
    page.get_by_label("Nom complet").fill("Alice Ben Salah")
    page.get_by_label("Adresse").fill("Rue de la République 123")
    page.get_by_label("Ville").fill("Tunis")
    page.get_by_label("Code postal").fill("1000")
    page.get_by_label("Numéro de carte").fill("4111 1111 1111 1111")
    page.get_by_label("Date d'expiration (MM/AA)").fill("12/29")
    page.get_by_label("CVV").fill("123")
    page.get_by_role("button", name="Confirmer la commande").click()

    # Vérifications : numéro de commande et montant payé
    expect(page.get_by_test_id("order-number")).to_have_text(re.compile(r"#\d+"))
    expect(page.get_by_test_id("order-total")).to_have_text("Montant payé : 598,00 TND")
