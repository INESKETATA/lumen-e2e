import pytest
from playwright.sync_api import Page, expect

@pytest.mark.usefixtures("page")
def test_locked_account(page: Page) -> None:
    """J03 — Compte bloqué
    Vérifie que le message d'erreur approprié s'affiche lorsqu'un utilisateur
    tente de se connecter avec un compte bloqué.
    """
    # Aller à la page de connexion (assumée être /login)
    page.goto("/login")

    # Remplir le formulaire de connexion avec le compte bloqué
    page.fill("#email", "locked@novashop.test")
    page.fill("#password", "Password123!")
    page.click("button[type='submit']")

    # Vérifier que le message d'erreur est affiché
    error_message = page.locator(".alert-error")
    expect(error_message).to_be_visible()
    expect(error_message).to_have_text("Ce compte est bloqué. Contactez le support.")
