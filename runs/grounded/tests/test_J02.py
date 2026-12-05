import re
import pytest
from playwright.sync_api import Page, expect


def test_login_shows_error_on_wrong_password(page: Page) -> None:
    """J02 — Connexion refusée (mot de passe incorrect)."""
    # Étape : ouvrir la page de connexion
    page.goto("/login")
    # Étape : saisir l'e-mail valide d'Alice
    page.get_by_label("E-mail").fill("alice@novashop.test")
    # Étape : saisir un mauvais mot de passe
    page.get_by_label("Mot de passe").fill("wrongPassword")
    # Étape : valider la connexion
    page.get_by_test_id("login-submit").click()
    # Vérification : le message d'erreur est affiché
    expect(page.get_by_role("alert")).to_have_text("Identifiants incorrects.")
    # Vérification : l'utilisateur reste sur la page de connexion
    expect(page).to_have_url(re.compile(r"/login$"))
