import re
from playwright.sync_api import Page, expect


def test_checkout_form_invalid_zip_shows_error(page: Page) -> None:
    """J10 — Validation du formulaire de commande."""
    # Étape 1 : se connecter
    page.goto("/login")
    page.get_by_label("E-mail").fill("alice@novashop.test")
    page.get_by_label("Mot de passe").fill("Password123!")
    page.get_by_test_id("login-submit").click()
    # Attendre la redirection vers la page produits
    expect(page).to_have_url(re.compile(r"/products$"))

    # Étape 2 : ajouter le produit « Enceinte portable Wave » deux fois
    page.get_by_test_id("add-to-cart-7").click()
    page.get_by_test_id("add-to-cart-7").click()
    # Vérifier que le compteur du panier indique 2 articles
    expect(page.get_by_test_id("nav-cart")).to_have_text(re.compile(r"Panier \(2\)"))

    # Étape 3 : accéder au panier puis à la page de paiement
    page.get_by_test_id("nav-cart").click()
    expect(page).to_have_url(re.compile(r"/cart$"))
    # S'assurer que le lien "Passer la commande" est visible avant le clic
    passer_commande_link = page.get_by_role("link", name="Passer la commande")
    expect(passer_commande_link).to_be_visible()
    passer_commande_link.click()
    # Vérification : on est bien sur la page de checkout
    expect(page).to_have_url(re.compile(r"/checkout$"))

    # Étape 4 : saisir un code postal invalide et soumettre
    page.get_by_label("Code postal").fill("12A")
    page.get_by_role("button", name="Confirmer la commande").click()
    # Vérification : le message d'erreur du code postal apparaît
    expect(page.get_by_text("Le code postal doit contenir 4 chiffres.")).to_be_visible()
    # Vérification : l'utilisateur reste sur le formulaire de checkout
    expect(page).to_have_url(re.compile(r"/checkout$"))
