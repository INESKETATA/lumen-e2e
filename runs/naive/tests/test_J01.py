import pytest
from playwright.sync_api import Page, expect

@pytest.mark.usefixtures("page")
def test_successful_login(page: Page) -> None:
    """J01 — Connexion réussie pour l'utilisateur Alice.

    Étapes :
    1. Ouvrir la page de connexion
    2. Saisir l'e‑mail et le mot de passe valides d'Alice
    3. Valider le formulaire

    Vérifications :
    - Redirection vers le catalogue
    - Affichage du nom complet « Alice Ben Salah » dans l'en‑tête
    """
    # 1. Ouvrir la page de connexion
    page.goto("/login")

    # 2. Saisir les identifiants valides
    page.fill('input[name="email"]', "alice@novashop.test")
    page.fill('input[name="password"]', "Password123!")

    # 3. Soumettre le formulaire
    page.click('button[type="submit"]')

    # Attendre la navigation vers le catalogue
    expect(page).to_have_url(lambda url: "/catalog" in url)

    # Vérifier que le nom de l'utilisateur apparaît dans l'en‑tête
    user_header = page.locator('.user-name')
    expect(user_header).to_have_text("Alice Ben Salah")
