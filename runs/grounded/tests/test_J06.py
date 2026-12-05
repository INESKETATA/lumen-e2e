import re
import pytest
from playwright.sync_api import Page, expect


def test_add_product_to_cart_with_quantity(page: Page) -> None:
    """J06 — Ajouter un produit au panier depuis sa fiche avec une quantité."""
    # Étape 1 : ouvrir le catalogue
    page.goto("/products")
    # Étape 2 : cliquer sur le produit « Clavier mécanique K2 »
    page.get_by_role("link", name="Clavier mécanique K2").click()
    # Vérification : la fiche du produit est affichée
    expect(page.get_by_role("heading", name="Clavier mécanique K2")).to_be_visible()
    # Étape 3 : saisir la quantité 2
    page.get_by_role("spinbutton", name="Quantité").fill("2")
    # Étape 4 : ajouter au panier
    page.get_by_role("button", name="Ajouter au panier").click()
    # Vérification : confirmation d'ajout affichée
    expect(page.get_by_text(re.compile(r"Produit ajouté au panier", re.I))).to_be_visible()
    # Vérification : le compteur du panier indique 2
    expect(page.get_by_test_id("nav-cart")).to_have_text("Panier (2)")
    # Étape 5 : ouvrir le panier
    page.get_by_test_id("nav-cart").click()
    # Vérification : le total du panier est de 498,00 TND
    expect(page.get_by_test_id("cart-total")).to_have_text("Total : 498,00 TND")
