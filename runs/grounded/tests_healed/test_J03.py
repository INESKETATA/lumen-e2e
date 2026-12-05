import re
import pytest
from playwright.sync_api import Page, expect


def test_locked_account_shows_blocked_message(page: Page) -> None:
    """J03 — Compte bloqué."""
    # Étape : ouvrir la page de connexion
    page.goto("/login")
    # Étape : saisir l'email du compte bloqué
    page.get_by_label("E-mail").fill("locked@novashop.test")
    # Étape : saisir le mot de passe
    page.get_by_label("Mot de passe").fill("Password123!")
    # Étape : soumettre le formulaire
    page.get_by_test_id("login-submit").click()
    # Vérification : le message de compte bloqué est affiché
    expect(page.get_by_role("alert")).to_have_text("Ce compte est bloqué. Contactez le support.")
