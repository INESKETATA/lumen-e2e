import re
from playwright.sync_api import Page, expect


def test_successful_login_redirects_to_catalog(page: Page) -> None:
    """J01 — Connexion réussie."""
    # Étape : ouvrir la page de connexion
    page.goto("/login")
    # Étape : saisir l'e‑mail valide
    page.get_by_label("E-mail").fill("alice@novashop.test")
    # Étape : saisir le mot de passe valide
    page.get_by_label("Mot de passe").fill("Password123!")
    # Étape : valider le formulaire
    page.get_by_test_id("login-submit").click()
    # Vérification : redirection vers le catalogue
    expect(page).to_have_url(re.compile(r"/products$"))
    # Vérification : le nom de l'utilisateur apparaît dans l'en‑tête
    expect(page.get_by_test_id("current-user")).to_have_text("Alice Ben Salah")
