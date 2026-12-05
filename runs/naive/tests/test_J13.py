import pytest
from playwright.sync_api import Page, expect

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def login(page: Page) -> Page:
    """Log in with a valid user before each test.

    Assumes the base_url is configured in the Playwright pytest fixture and that
    the login page is reachable at ``/login``.
    """
    # Navigate to the login page
    page.goto("/login")

    # Fill credentials (valid account)
    page.fill("input[name='email']", "alice@novashop.test")
    page.fill("input[name='password']", "Password123!")

    # Submit the form
    page.click("button[type='submit']")

    # Wait until we are redirected to the authenticated landing page (dashboard)
    expect(page).to_have_url("/dashboard")
    return page

# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

def test_logout(page: Page, login: Page) -> None:
    """J13 — Déconnexion

    1. Se connecter (handled by the ``login`` fixture).
    2. Se déconnecter.
    3. Vérifier le message de confirmation et la redirection vers la page de connexion.
    """
    # Click the logout button – assumed to be present on every authenticated page
    page.click("button#logout")

    # 1️⃣ Verify the logout confirmation message is displayed
    logout_message = page.locator("text=Vous êtes déconnecté.")
    expect(logout_message).to_be_visible()

    # 2️⃣ Verify the user is redirected to the login page
    expect(page).to_have_url("/login")

    # Optionally, ensure the login form is visible again
    expect(page.locator("input[name='email']")).to_be_visible()
    expect(page.locator("input[name='password']")).to_be_visible()
