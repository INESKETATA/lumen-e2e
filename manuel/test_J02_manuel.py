import re
from playwright.sync_api import Page, expect


def test_mauvais_mot_de_passe(page: Page) -> None:
    # 1. Ouvrir la page de connexion
    page.goto("/login")

    # 2. Remplir l'e-mail et un mauvais mot de passe
    page.get_by_label("E-mail").fill("alice@novashop.test")
    page.get_by_label("Mot de passe").fill("faux123")

    # 3. Cliquer sur le bouton de connexion
    page.get_by_role("button", name="Se connecter").click()

    # 4. Vérifier le message d'erreur
    expect(page.get_by_role("alert")).to_have_text("Identifiants incorrects.")

    # 5. Vérifier qu'on reste sur la page de connexion
    expect(page).to_have_url(re.compile(r"/login"))