import pytest
from playwright.sync_api import Page, expect

@pytest.fixture
def login(page: Page):
    def _login(email, password):
        page.goto("/")
        page.click("text=Login")
        page.fill("input[name='email']", email)
        page.fill("input[name='password']", password)
        page.click("button:has-text('Sign In')")
        expect(page.locator("text=Logout")).to_be_visible()
    return _login

def test_order_history_appears(page: Page, login):
    # Credentials for a valid user
    email = "alice@novashop.test"
    password = "Password123!"

    # 1️⃣ Log in
    login(email, password)

    # 2️⃣ Add a product to the cart (first product on the catalogue)
    page.goto("/products")
    page.click("text=Add to cart")

    # 3️⃣ Go to the cart and start checkout
    page.click("a[href='/cart']")
    page.click("button:has-text('Checkout')")

    # 4️⃣ Place the order (shipping / payment steps are assumed to be pre‑filled for the test user)
    page.click("button:has-text('Place Order')")

    # 5️⃣ Capture the order number shown on the confirmation page
    order_number = page.locator("span.order-number").inner_text().strip()
    expect(order_number).not_to_be_empty()

    # 6️⃣ Open the order‑history page
    page.click("a[href='/account']")
    page.click("a[href='/account/orders']")

    # 7️⃣ Verify the newly created order appears in the list
    order_row = page.locator(f"text={order_number}")
    expect(order_row).to_be_visible()
