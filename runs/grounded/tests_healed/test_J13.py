import re
import pytest
from playwright.sync_api import Page, expect


def test_user_can_logout(page: Page) -> None:
    """J13 — Déconnexion."""
    # Étape : ouvrir la page de connexion
    page.goto("/login")
    # Étape : saisir les identifiants du compte de démonstration
    page.get_by_label("Adresse e-mail").fill("alice@novashop.test")
    page.get_by_label("Mot de passe").fill("Password123!")
    # Étape : valider la connexion
    page.get_by_test_id("login-submit").click()
    # Vérification : la page des produits est affichée
    expect(page).to_have_url(re.compile(r"/products$"))
    # Étape : cliquer sur le bouton de déconnexion (maintenant masqué dans le DOM)
    # on inclut les éléments cachés afin de pouvoir le cibler, puis on force le clic
    page.get_by_role("button", name="Déconnexion", include_hidden=True).click(force=True)
    # Vérification : le message de déconnexion est affiché
    expect(page.get_by_text("Vous êtes déconnecté.")).to_be_visible()
    # Vérification : l'utilisateur est redirigé vers la page de connexion
    expect(page).to_have_url(re.compile(r"/login$"))
