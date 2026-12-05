import re
from playwright.sync_api import Page, expect


def test_remove_item_from_cart(page: Page) -> None:
    """J08 — Retirer un article du panier."""
    # Étape : se rendre sur la page produits (l'utilisateur est déjà connecté)
    page.goto("/products")
    # Étape : ajouter la "Lampe de bureau LED" au panier
    page.get_by_test_id("add-to-cart-9").click()
    # Vérification : le compteur du panier passe à 1 avant d'ouvrir le panier
    expect(page.get_by_test_id("nav-cart")).to_have_text(re.compile(r"Panier \(1\)"))
    # Étape : ouvrir le panier
    page.get_by_test_id("nav-cart").click()
    # Vérification : le panier contient bien la ligne du produit ajouté
    expect(page.get_by_test_id("cart-line-9")).to_be_visible()
    # Étape : retirer l'article du panier
    page.get_by_test_id("cart-line-9").get_by_role("button", name="Retirer").click()
    # Vérification : le panier est vide
    expect(page.get_by_test_id("cart-empty")).to_have_text("Votre panier est vide.")
    # Vérification supplémentaire : le compteur du panier revient à 0
    expect(page.get_by_test_id("nav-cart")).to_have_text(re.compile(r"Panier \(0\)"))
