import re
import pytest
from playwright.sync_api import Page, expect


def test_order_history_shows_recent_order(page: Page) -> None:
    """J12 — Historique des commandes."""
    # Étape : se rendre sur la page de connexion
    page.goto("/login")
    # Étape : saisir les identifiants
    page.get_by_label("E-mail").fill("alice@novashop.test")
    page.get_by_label("Mot de passe").fill("Password123!")
    page.get_by_test_id("login-submit").click()
    # Vérification : connexion réussie (panier affiché à 0)
    expect(page.get_by_test_id("nav-cart")).to_have_text(re.compile(r"Panier \(0\)"))
    # Étape : ajouter le produit « Enceinte portable Wave » au panier
    page.get_by_test_id("add-to-cart-7").click()
    # Étape : ouvrir le panier
    page.get_by_test_id("nav-cart").click()
    # Étape : mettre la quantité à 2
    page.get_by_label("Quantité pour Enceinte portable Wave").fill("2")
    page.get_by_test_id("cart-line-7").get_by_role("button", name="Mettre à jour").click()
    # Vérification : sous‑total et total du panier
    expect(page.get_by_test_id("line-subtotal")).to_have_text("598,00 TND")
    expect(page.get_by_test_id("cart-total")).to_have_text("Total : 598,00 TND")
    # Étape : passer la commande
    page.get_by_role("link", name="Passer la commande").click()
    # Étape : remplir le formulaire de livraison
    page.get_by_label("Nom complet").fill("Alice Ben Salah")
    page.get_by_label("Adresse").fill("1 Rue de Test")
    page.get_by_label("Ville").fill("Tunis")
    page.get_by_label("Code postal").fill("1000")
    # Étape : remplir les informations de carte bancaire
    page.get_by_label("Numéro de carte").fill("4111111111111111")
    page.get_by_label("Date d'expiration (MM/AA)").fill("12/30")
    page.get_by_label("CVV").fill("123")
    # Étape : confirmer la commande
    page.get_by_role("button", name="Confirmer la commande").click()
    # Vérification : numéro de commande affiché
    order_number = page.get_by_test_id("order-number").inner_text().strip()
    expect(page.get_by_test_id("order-number")).to_have_text(re.compile(r"#\d+"))
    # Étape : accéder à l'historique des commandes
    page.get_by_role("link", name="Voir mes commandes").click()
    # Vérification : la commande apparaît dans l'historique avec le même numéro et le bon total
    expect(page.get_by_test_id("order-row")).to_have_text(re.compile(re.escape(order_number)))
    expect(page.get_by_test_id("order-row")).to_have_text("598,00 TND")
