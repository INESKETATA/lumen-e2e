import re
from playwright.sync_api import Page, expect


def test_remove_item_from_cart(page: Page) -> None:
    """J08 — Retirer un article du panier (adapté à la nouvelle interface)."""
    # Étape : se rendre sur la page produits (l'utilisateur est déjà connecté)
    page.goto("/products")

    # Étape : ajouter la "Lampe de bureau LED" au panier (id 9)
    page.get_by_test_id("add-9").click()

    # Vérification : le compteur du panier passe à 1 (nouveau format "🛒 1")
    expect(page.get_by_test_id("header-cart")).to_have_text(re.compile(r"🛒\s*1"))

    # Étape : ouvrir le panier
    page.get_by_test_id("header-cart").click()

    # Vérification : le panier contient bien la ligne du produit ajouté
    expect(page.get_by_test_id("cart-line-9")).to_be_visible()

    # Étape : retirer l'article du panier (nouveau libellé du bouton "Supprimer")
    page.get_by_test_id("cart-line-9").get_by_role("button", name=re.compile(r"Supprimer")).click()

    # Vérification : le panier est vide
    expect(page.get_by_test_id("cart-empty")).to_have_text("Votre panier est vide.")

    # Vérification supplémentaire : le compteur du panier revient à 0
    expect(page.get_by_test_id("header-cart")).to_have_text(re.compile(r"🛒\s*0"))
