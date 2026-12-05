import pytest
from playwright.sync_api import Page, expect

@pytest.mark.usefixtures("page")
def test_login_rejected_incorrect_password(page: Page) -> None:
    """J02 — Connexion refusée (mot de passe incorrect).

    Scénario :
    1. Ouvrir la page de connexion
    2. Saisir l'e‑mail d'Alice et un mauvais mot de passe
    3. Valider

    Vérifications :
    - Le message d'erreur « Identifiants incorrects. » est affiché
    - L'utilisateur reste sur la page de connexion
    """
    # --- Arrangements -----------------------------------------------------
    login_path = "/login"  # URL relative, base_url est configurée dans la fixture
    page.goto(login_path)

    # --- Actions ----------------------------------------------------------
    # Remplir le champ e‑mail
    page.get_by_label("Email").fill("alice@novashop.test")
    # Remplir le champ mot de passe avec une valeur incorrecte
    page.get_by_label("Mot de passe").fill("WrongPassword123")
    # Soumettre le formulaire
    page.get_by_role("button", name="Se connecter").click()

    # --- Assertions -------------------------------------------------------
    # Le message d'erreur doit être visible
    error_message = page.get_by_text("Identifiants incorrects.")
    expect(error_message).to_be_visible()

    # L'URL doit toujours pointer vers la page de connexion
    expect(page).to_have_url("**/login")
