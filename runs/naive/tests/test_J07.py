import pytest
from playwright.sync_api import Page, expect

# Assumptions about selectors (to be adapted to the real application)
PRODUCT_CARD_SELECTOR = "div[data-test-id='product-card']"
PRODUCT_TITLE_SELECTOR = "h2[data-test-id='product-title']"
ADD_TO_CART_BUTTON_SELECTOR = "button[data-test-id='add-to-cart']"
CART_LINK_SELECTOR = "a[data-test-id='cart-link']"
CART_ITEM_ROW_SELECTOR = "tr[data-test-id='cart-item']"
CART_ITEM_TITLE_SELECTOR = "td[data-test-id='cart-item-title']"
CART_ITEM_QUANTITY_INPUT_SELECTOR = "input[data-test-id='cart-item-quantity']"
CART_ITEM_SUBTOTAL_SELECTOR = "td[data-test-id='cart-item-subtotal']"
CART_TOTAL_SELECTOR = "span[data-test-id='cart-total']"
LOGIN_EMAIL_SELECTOR = "input[data-test-id='login-email']"
LOGIN_PASSWORD_SELECTOR = "input[data-test-id='login-password']"
LOGIN_SUBMIT_SELECTOR = "button[data-test-id='login-submit']"

@pytest.fixture(scope="function", autouse=True)
def login(page: Page):
    """Log in before each test using the valid account."""
    page.goto("/login")
    page.fill(LOGIN_EMAIL_SELECTOR, "alice@novashop.test")
    page.fill(LOGIN_PASSWORD_SELECTOR, "Password123!")
    page.click(LOGIN_SUBMIT_SELECTOR)
    # Wait for navigation to the home page (or any element that indicates a successful login)
    expect(page).to_have_url("**/home")
    yield
    # Optional: log out after test if needed
    # page.click("button[data-test-id='logout']")

def test_modify_quantity_in_cart(page: Page):
    """J07 — Modifier la quantité dans le panier.
    Steps:
    1. Ajouter « Souris ergonomique M5 » au panier depuis le catalogue.
    2. Ouvrir le panier et passer la quantité à 3.
    Expected results:
    - Le sous‑total de la ligne est de 357,00 TND.
    - Le total du panier est de 357,00 TND.
    """
    # 1. Go to the catalogue page
    page.goto("/catalogue")

    # Locate the product card that contains the exact product name
    product_cards = page.locator(PRODUCT_CARD_SELECTOR)
    target_card = product_cards.filter(has_text="Souris ergonomique M5")
    expect(target_card).to_have_count(1)

    # Click the "Add to cart" button inside that card
    add_button = target_card.locator(ADD_TO_CART_BUTTON_SELECTOR)
    add_button.click()

    # 2. Open the cart
    page.click(CART_LINK_SELECTOR)
    expect(page).to_have_url("**/cart")

    # Verify the product is present in the cart
    cart_item = page.locator(CART_ITEM_ROW_SELECTOR).filter(has_text="Souris ergonomique M5")
    expect(cart_item).to_have_count(1)

    # Change quantity to 3
    quantity_input = cart_item.locator(CART_ITEM_QUANTITY_INPUT_SELECTOR)
    quantity_input.fill("3")
    # Trigger any UI update (blur or press Enter)
    quantity_input.press("Enter")

    # Wait for the subtotal and total to be updated
    expected_subtotal = "357,00 TND"
    expected_total = "357,00 TND"
    subtotal_cell = cart_item.locator(CART_ITEM_SUBTOTAL_SELECTOR)
    expect(subtotal_cell).to_have_text(expected_subtotal, timeout=5000)

    total_span = page.locator(CART_TOTAL_SELECTOR)
    expect(total_span).to_have_text(expected_total, timeout=5000)

    # Additional sanity check: unit price * quantity = subtotal
    # (Assuming unit price is displayed elsewhere, omitted here for brevity)
