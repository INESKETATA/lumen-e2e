"""NovaShop — application web de démonstration (système sous test).

Deux versions de l'interface coexistent dans le même code :

* ``APP_VERSION=1`` : interface d'origine, sur laquelle l'IA génère les tests ;
* ``APP_VERSION=2`` : interface modifiée (libellés, identifiants, navigation,
  paiement en deux étapes). Voir ``CHANGELOG_v2.yaml``.

``INJECT_BUG=1`` injecte une régression fonctionnelle réelle (le total du
panier ignore les quantités). Elle sert d'oracle pour détecter les
« fausses réparations » : un test réparé qui masque ce bug est compté comme
une erreur de l'IA.

``SUT_LATENCY_MIN_MS`` / ``SUT_LATENCY_MAX_MS`` ajoutent une latence aléatoire
aux appels asynchrones afin de révéler les tests instables (attentes
implicites, ``sleep`` fixes...).
"""
from __future__ import annotations

import itertools
import os
import random
import time
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)

APP_VERSION = int(os.environ.get("APP_VERSION", "1"))
INJECT_BUG = os.environ.get("INJECT_BUG", "0") == "1"
LAT_MIN = int(os.environ.get("SUT_LATENCY_MIN_MS", "150"))
LAT_MAX = int(os.environ.get("SUT_LATENCY_MAX_MS", "900"))
ROUTE_LOG = os.environ.get("ROUTE_LOG")  # fichier où journaliser les routes visitées

app = Flask(__name__)
app.secret_key = "novashop-demo-secret"  # application de démonstration uniquement

PRODUCTS = [
    {"id": 1, "name": "Ordinateur portable Aero 14", "category": "Informatique", "price": 2899.0,
     "description": "Ultraportable 14 pouces, 16 Go de RAM, SSD 512 Go."},
    {"id": 2, "name": "Clavier mécanique K2", "category": "Informatique", "price": 249.0,
     "description": "Clavier mécanique sans fil, switches rouges."},
    {"id": 3, "name": "Souris ergonomique M5", "category": "Informatique", "price": 119.0,
     "description": "Souris verticale rechargeable."},
    {"id": 4, "name": "Écran 27 pouces QHD", "category": "Informatique", "price": 1150.0,
     "description": "Dalle IPS 2560x1440, 75 Hz."},
    {"id": 5, "name": "Casque audio Studio X", "category": "Audio", "price": 459.0,
     "description": "Casque fermé à réduction de bruit active."},
    {"id": 6, "name": "Écouteurs sans fil Buds", "category": "Audio", "price": 189.0,
     "description": "Écouteurs Bluetooth 5.3, boîtier de charge."},
    {"id": 7, "name": "Enceinte portable Wave", "category": "Audio", "price": 299.0,
     "description": "Enceinte étanche IP67, 20 h d'autonomie."},
    {"id": 8, "name": "Microphone USB Podcast", "category": "Audio", "price": 349.0,
     "description": "Micro cardioïde USB-C pour podcast."},
    {"id": 9, "name": "Lampe de bureau LED", "category": "Maison", "price": 89.0,
     "description": "Lampe LED à intensité réglable."},
    {"id": 10, "name": "Cafetière filtre Aroma", "category": "Maison", "price": 159.0,
     "description": "Cafetière programmable 1,5 L."},
    {"id": 11, "name": "Bouilloire inox", "category": "Maison", "price": 79.0,
     "description": "Bouilloire 1,7 L, arrêt automatique."},
    {"id": 12, "name": "Diffuseur d'arômes", "category": "Maison", "price": 65.0,
     "description": "Diffuseur ultrasonique avec lumière d'ambiance."},
]
PRODUCTS_BY_ID = {p["id"]: p for p in PRODUCTS}
CATEGORIES = sorted({p["category"] for p in PRODUCTS})

USERS = {
    "alice@novashop.test": {"password": "Password123!", "name": "Alice Ben Salah", "locked": False},
    "bob@novashop.test": {"password": "Password123!", "name": "Bob Trabelsi", "locked": False},
    "locked@novashop.test": {"password": "Password123!", "name": "Compte Bloqué", "locked": True},
}

ORDERS: dict[str, list[dict]] = {}
_order_seq = itertools.count(1001)


# --------------------------------------------------------------------------- utils
def _latency() -> None:
    if LAT_MAX > 0:
        time.sleep(random.randint(LAT_MIN, max(LAT_MIN, LAT_MAX)) / 1000)


def current_user():
    email = session.get("user")
    return (email, USERS[email]) if email in USERS else (None, None)


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not session.get("user"):
            flash("Veuillez vous connecter pour continuer.", "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def get_cart() -> dict[str, int]:
    return session.setdefault("cart", {})


def cart_lines():
    lines = []
    for pid, qty in get_cart().items():
        p = PRODUCTS_BY_ID.get(int(pid))
        if p:
            lines.append({"product": p, "qty": qty, "subtotal": p["price"] * qty})
    return lines


def cart_total(lines) -> float:
    if INJECT_BUG:
        # RÉGRESSION INJECTÉE : la quantité est ignorée dans le total.
        return sum(l["product"]["price"] for l in lines)
    return sum(l["subtotal"] for l in lines)


def cart_count() -> int:
    return sum(get_cart().values())


@app.template_filter("tnd")
def tnd(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ").replace(".", ",") + " TND"


@app.context_processor
def inject_globals():
    email, user = current_user()
    return {"v2": APP_VERSION == 2, "app_version": APP_VERSION, "user": user,
            "user_email": email, "cart_count": cart_count(), "categories": CATEGORIES}


@app.after_request
def log_route(resp):
    if ROUTE_LOG and request.endpoint and request.endpoint not in ("static",) \
            and not request.path.startswith("/__test__"):
        with open(ROUTE_LOG, "a", encoding="utf-8") as fh:
            fh.write(f"{request.method} {request.url_rule.rule if request.url_rule else request.path}\n")
    return resp


# --------------------------------------------------------------------------- pages
@app.route("/")
def home():
    return redirect(url_for("products"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = USERS.get(email)
        if not email or not password:
            error = "L'e-mail et le mot de passe sont obligatoires."
        elif not user or user["password"] != password:
            error = "Identifiants incorrects."
        elif user["locked"]:
            error = "Ce compte est bloqué. Contactez le support."
        else:
            session["user"] = email
            flash(f"Bienvenue, {user['name']} !", "success")
            nxt = request.args.get("next") or url_for("products")
            return redirect(nxt if nxt.startswith("/") else url_for("products"))
    return render_template("login.html", error=error), (401 if error else 200)


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user", None)
    flash("Vous êtes déconnecté.", "info")
    return redirect(url_for("login"))


@app.route("/products")
def products():
    return render_template("products.html")


@app.route("/api/products")
def api_products():
    _latency()
    q = request.args.get("q", "").strip().lower()
    cat = request.args.get("category", "")
    sort = request.args.get("sort", "")
    items = [p for p in PRODUCTS
             if (not q or q in p["name"].lower()) and (not cat or p["category"] == cat)]
    if sort == "price_asc":
        items.sort(key=lambda p: p["price"])
    elif sort == "price_desc":
        items.sort(key=lambda p: -p["price"])
    elif sort == "name":
        items.sort(key=lambda p: p["name"])
    return jsonify(items)


@app.route("/product/<int:pid>")
def product_detail(pid: int):
    p = PRODUCTS_BY_ID.get(pid) or abort(404)
    return render_template("product.html", p=p)


@app.route("/api/cart", methods=["POST"])
def api_cart_add():
    _latency()
    data = request.get_json(silent=True) or {}
    pid = int(data.get("product_id", 0))
    qty = max(1, min(10, int(data.get("qty", 1))))
    if pid not in PRODUCTS_BY_ID:
        return jsonify({"error": "Produit introuvable"}), 404
    cart = get_cart()
    cart[str(pid)] = min(10, cart.get(str(pid), 0) + qty)
    session.modified = True
    return jsonify({"count": cart_count(), "product": PRODUCTS_BY_ID[pid]["name"]})


@app.route("/cart")
def cart():
    lines = cart_lines()
    return render_template("cart.html", lines=lines, total=cart_total(lines))


@app.route("/cart/update/<int:pid>", methods=["POST"])
def cart_update(pid: int):
    cart = get_cart()
    try:
        qty = int(request.form.get("qty", "1"))
    except ValueError:
        qty = 1
    if str(pid) in cart:
        if qty <= 0:
            cart.pop(str(pid))
        else:
            cart[str(pid)] = min(10, qty)
        session.modified = True
        flash("Panier mis à jour.", "success")
    return redirect(url_for("cart"))


@app.route("/cart/remove/<int:pid>", methods=["POST"])
def cart_remove(pid: int):
    get_cart().pop(str(pid), None)
    session.modified = True
    flash("Article retiré du panier.", "info")
    return redirect(url_for("cart"))


def _validate_shipping(form) -> dict:
    errors = {}
    if len(form.get("fullname", "").strip()) < 3:
        errors["fullname"] = "Le nom complet est obligatoire."
    if len(form.get("address", "").strip()) < 5:
        errors["address"] = "L'adresse est obligatoire."
    if not form.get("city", "").strip():
        errors["city"] = "La ville est obligatoire."
    zip_ = form.get("zip", "").strip()
    if not (zip_.isdigit() and len(zip_) == 4):
        errors["zip"] = "Le code postal doit contenir 4 chiffres."
    return errors


def _validate_payment(form) -> dict:
    errors = {}
    card = form.get("card", "").replace(" ", "")
    if not (card.isdigit() and len(card) == 16):
        errors["card"] = "Le numéro de carte doit contenir 16 chiffres."
    exp = form.get("expiry", "").strip()
    if len(exp) != 5 or exp[2] != "/" or not (exp[:2] + exp[3:]).isdigit() or not 1 <= int(exp[:2]) <= 12:
        errors["expiry"] = "La date d'expiration doit être au format MM/AA."
    cvv = form.get("cvv", "").strip()
    if not (cvv.isdigit() and len(cvv) == 3):
        errors["cvv"] = "Le CVV doit contenir 3 chiffres."
    return errors


def _place_order(shipping: dict) -> int:
    lines = cart_lines()
    oid = next(_order_seq)
    ORDERS.setdefault(session["user"], []).insert(0, {
        "id": oid, "total": cart_total(lines), "item_count": sum(l["qty"] for l in lines),
        "city": shipping.get("city", ""), "date": time.strftime("%d/%m/%Y"),
    })
    session["cart"] = {}
    session.pop("shipping", None)
    return oid


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    lines = cart_lines()
    if not lines:
        flash("Votre panier est vide.", "info")
        return redirect(url_for("cart"))
    total = cart_total(lines)
    errors, form = {}, request.form
    if APP_VERSION == 2:
        # v2 : paiement en deux étapes (livraison -> paiement)
        if request.method == "POST":
            errors = _validate_shipping(form)
            if not errors:
                session["shipping"] = {k: form.get(k, "") for k in ("fullname", "address", "city", "zip")}
                return redirect(url_for("checkout_payment"))
        return render_template("checkout.html", lines=lines, total=total, errors=errors,
                               form=form or session.get("shipping", {}), step="shipping")
    if request.method == "POST":
        errors = _validate_shipping(form) | _validate_payment(form)
        if not errors:
            return redirect(url_for("order_confirmation", oid=_place_order(dict(form))))
    return render_template("checkout.html", lines=lines, total=total, errors=errors, form=form,
                           step="single"), (422 if errors else 200)


@app.route("/checkout/payment", methods=["GET", "POST"])
@login_required
def checkout_payment():
    if APP_VERSION != 2:
        abort(404)
    lines = cart_lines()
    if not lines or "shipping" not in session:
        return redirect(url_for("checkout"))
    errors = {}
    if request.method == "POST":
        errors = _validate_payment(request.form)
        if not errors:
            return redirect(url_for("order_confirmation", oid=_place_order(session["shipping"])))
    return render_template("checkout.html", lines=lines, total=cart_total(lines), errors=errors,
                           form=request.form, step="payment"), (422 if errors else 200)


@app.route("/order/<int:oid>")
@login_required
def order_confirmation(oid: int):
    order = next((o for o in ORDERS.get(session["user"], []) if o["id"] == oid), None) or abort(404)
    return render_template("confirmation.html", order=order)


@app.route("/orders")
@login_required
def orders():
    return render_template("orders.html", orders=ORDERS.get(session["user"], []))


# --------------------------------------------------------------------------- hooks de test
@app.route("/__test__/reset", methods=["POST"])
def test_reset():
    """Réinitialise l'état serveur (isolation des tests)."""
    global _order_seq
    ORDERS.clear()
    _order_seq = itertools.count(1001)
    session.clear()
    return jsonify({"ok": True})


@app.route("/__test__/health")
def health():
    return jsonify({"ok": True, "version": APP_VERSION, "bug": INJECT_BUG})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5001"))
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
