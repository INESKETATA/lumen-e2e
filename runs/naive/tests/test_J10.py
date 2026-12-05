import pytest
from playwright.sync_api import Page, expect

@pytest.fixture
def login(page: Page) -> Page:
    """Se connecte avec un compte valide et retourne la page authentifiée."""
    # page est déjà configurée avec base_url
    page.goto("/")
    page.click("text=Login")
    page.fill("input[name='email']", "alice@novashop.test")
    page.fill("input[name='password']", "Password123!")
    page.click("button:has-text('Sign In')")
    # Attendre que la navigation vers le tableau de bord soit terminée
    expect(page).to_have_url("/dashboard")
    return page

def test_invalid_postal_code(login: Page):
    """J10 — Validation du formulaire de commande avec un code postal invalide."""
    page = login

    # 1️⃣ Ajouter un produit au panier
    page.goto("/products")
    # On suppose que le premier produit possède un bouton "Add to cart"
    page.click("text=Add to cart")

    # 2️⃣ Aller au panier puis au formulaire de commande
    page.click("a[href='/cart']")
    page.click("button:has-text('Proceed to checkout')")

    # 3️⃣ Saisir un code postal invalide et soumettre le formulaire
    page.fill("input[name='postalCode']", "12A")
    page.click("button:has-text('Place Order')")

    # ✅ Vérifier le message d'erreur attendu
    error_message = page.locator("text=Le code postal doit contenir 4 chiffres.")
    expect(error_message).to_be_visible()

    # ✅ Vérifier que l'utilisateur reste sur la page du formulaire (pas de redirection)
    expect(page).to_have_url("/checkout")
