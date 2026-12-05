import re
import pytest
from playwright.sync_api import Page, expect


def test_order_requires_login(page: Page) -> None:
    """J11 — La commande exige une connexion."""
    # Étape 1 : se rendre sur la page produits
    page.goto("/products")
    # Étape 2 : ajouter un produit au panier (Enceinte portable Wave)
    page.get_by_test_id("add-to-cart-7").click()
    # Vérification : le compteur du panier passe à 1
    expect(page.get_by_test_id("nav-cart")).to_have_text(re.compile(r"Panier\s*\(1\)"))
    # Étape 3 : ouvrir le panier
    page.get_by_test_id("nav-cart").click()
    # Vérification : le lien "Passer la commande" est visible
    expect(page.get_by_role("link", name="Passer la commande")).to_be_visible()
    # Étape 4 : lancer la commande
    page.get_by_role("link", name="Passer la commande").click()
    # Vérification : redirection vers la page de connexion
    expect(page).to_have_url(re.compile(r"/login"))
    # Vérification : le message d'obligation de connexion est affiché
    expect(page.get_by_text("Veuillez vous connecter pour continuer.")).to_be_visible()
