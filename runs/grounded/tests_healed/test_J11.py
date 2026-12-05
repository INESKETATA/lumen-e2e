import re
import pytest
from playwright.sync_api import Page, expect


def test_order_requires_login(page: Page) -> None:
    """J11 — La commande exige une connexion (adapté à la nouvelle interface)."""
    # Étape 1 : se rendre sur la page produits
    page.goto("/products")

    # Étape 2 : ajouter le produit "Enceinte portable Wave" au panier (id 7)
    page.get_by_test_id("add-7").click()

    # Vérification : le compteur du panier passe à 1 (nouveau test‑id et libellé)
    expect(page.get_by_test_id("header-cart")).to_have_text(re.compile(r"1"))

    # Étape 3 : ouvrir le panier
    page.get_by_test_id("header-cart").click()

    # Vérification : le lien "Valider le panier" est visible
    expect(page.get_by_role("link", name="Valider le panier")).to_be_visible()

    # Étape 4 : lancer la commande
    page.get_by_role("link", name="Valider le panier").click()

    # Vérification : redirection vers la page de connexion (acceptation du paramètre ?next=...)
    expect(page).to_have_url(re.compile(r".*/login.*"))

    # Vérification : le message d'obligation de connexion est affiché
    expect(page.get_by_text("Veuillez vous connecter pour continuer.")).to_be_visible()
