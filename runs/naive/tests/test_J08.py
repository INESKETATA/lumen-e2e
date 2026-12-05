import pytest
from playwright.sync_api import Page, expect

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="function")
def login(page: Page) -> Page:
    """Log in with a valid user before each test.

    Assumes the login page is reachable at ``/login`` and that a successful
    login redirects to ``/account``.
    """
    page.goto("/login")
    page.fill("input[name='email']", "alice@novashop.test")
    page.fill("input[name='password']", "Password123!")
    page.click("button[type='submit']")
    # Verify we are logged in – adjust the URL if the app behaves differently.
    expect(page).to_have_url("/account")
    return page

# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------

def test_remove_item_from_cart(page: Page, login: Page) -> None:
    """End‑to‑end scenario J08 – retirer un article du panier.

    1. Ajouter « Lampe de bureau LED » au panier.
    2. Ouvrir le panier et retirer l'article.
    3. Vérifier que le message « Votre panier est vide. » apparaît.
    """
    # ---------------------------------------------------------------
    # 1️⃣  Ajouter le produit au panier
    # ---------------------------------------------------------------
    page.goto("/products")
    # Le produit est identifié par son texte visible.
    product_card = page.locator("text=Lampe de bureau LED")
    product_card.scroll_into_view_if_needed()
    # Bouton d'ajout – on part du principe qu'il porte le texte «Ajouter au panier».
    product_card.locator("button:has-text('Ajouter au panier')").click()

    # ---------------------------------------------------------------
    # 2️⃣  Ouvrir le panier
    # ---------------------------------------------------------------
    page.click("a[href='/cart']")
    expect(page).to_have_url("/cart")

    # ---------------------------------------------------------------
    # 3️⃣  Retirer l'article du panier
    # ---------------------------------------------------------------
    # On cible la ligne du tableau contenant le nom du produit puis le bouton «Retirer».
    remove_button = page.locator("tr:has-text('Lampe de bureau LED') >> button:has-text('Retirer')")
    remove_button.click()

    # ---------------------------------------------------------------
    # 4️⃣  Vérifier le message d'« panier vide »
    # ---------------------------------------------------------------
    empty_message = page.locator("text=Votre panier est vide.")
    expect(empty_message).to_be_visible()

    # Optionnel : s'assurer que le tableau du panier ne contient plus de lignes de produit.
    expect(page.locator("tr:has-text('Lampe de bureau LED')")).to_have_count(0)
