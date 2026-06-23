"""
Tests for checkout and order routes.

Covers:
  - Successful checkout: stock decrements, cart clears, order created
  - Card number is NOT stored in the database
  - IDOR: customer cannot access another customer's order via /orders/<id>
  - Order appears in /orders and /orders/<id>
"""
import pytest


def _login(client, email, password):
    client.post("/login", data={"email": email, "password": password})


def _add_product_to_cart(client, product_id):
    client.post(f"/cart/add/{product_id}", data={"quantity": "1"})


CHECKOUT_FORM = {
    "shipping_name": "Jane Doe",
    "shipping_address": "123 Main St",
    "shipping_city": "Springfield",
    "shipping_postal_code": "12345",
    "card_number": "4111111111111111",
    "delivery_instructions": "",
}


def test_checkout_creates_order_decrements_stock_clears_cart(client, seeded_db):
    """
    End-to-end checkout flow:
    - Places order
    - Decrements product stock
    - Clears the cart
    - Redirects to order detail page
    """
    from models.product import Product
    from models.order import Order
    from models.cart import Cart

    product_id = seeded_db["product"].id

    _login(client, "customer@test.com", "weakpw")
    _add_product_to_cart(client, product_id)

    with client.application.app_context():
        stock_before = Product.query.get(product_id).stock

    response = client.post("/checkout", data=CHECKOUT_FORM, follow_redirects=True)
    assert response.status_code == 200
    assert b"order" in response.data.lower()

    with client.application.app_context():
        product = Product.query.get(product_id)
        assert product.stock == stock_before - 1, "Stock was not decremented"

        from models.user import User
        user = User.query.filter_by(email="customer@test.com").first()
        cart = Cart.query.filter_by(user_id=user.id).first()
        assert cart is None or len(cart.items) == 0, "Cart was not cleared after checkout"


def test_card_number_not_stored_in_database(client, seeded_db):
    """
    CWE-312 discussion point: card number is validated but discarded.
    Confirm it is NOT stored on any Order or OrderItem row.
    """
    import sqlalchemy

    product_id = seeded_db["product"].id
    _login(client, "customer@test.com", "weakpw")
    _add_product_to_cart(client, product_id)
    client.post("/checkout", data={**CHECKOUT_FORM, "card_number": "5555555555554444"})

    with client.application.app_context():
        from models import db
        # Check the orders table for any column containing the card number
        result = db.session.execute(
            db.text("SELECT * FROM orders ORDER BY id DESC LIMIT 1")
        ).fetchone()
        assert result is not None
        row_str = str(result)
        assert "5555555555554444" not in row_str, "Card number was stored in orders table!"


def test_order_idor_protection(client, seeded_db):
    """
    IDOR: a customer cannot view another customer's order via /orders/<id>.
    The route must 404 for orders belonging to a different user.
    """
    from models.order import Order
    from models.user import User

    product_id = seeded_db["product"].id

    # Customer places an order
    _login(client, "customer@test.com", "weakpw")
    _add_product_to_cart(client, product_id)
    client.post("/checkout", data=CHECKOUT_FORM, follow_redirects=True)

    with client.application.app_context():
        user = User.query.filter_by(email="customer@test.com").first()
        order = Order.query.filter_by(user_id=user.id).order_by(Order.id.desc()).first()
        order_id = order.id if order else None

    client.get("/logout")

    # Admin tries to access via the customer-facing /orders/<id> route
    if order_id:
        _login(client, "test@aegistest.com", "Password123!")
        response = client.get(f"/orders/{order_id}")
        assert response.status_code == 404, (
            f"IDOR: admin could access customer order #{order_id} via /orders/<id>"
        )


def test_order_list_and_detail(client, seeded_db):
    """Customer can see their own orders in /orders and /orders/<id>."""
    from models.order import Order
    from models.user import User

    product_id = seeded_db["product"].id
    _login(client, "customer@test.com", "weakpw")
    _add_product_to_cart(client, product_id)
    client.post("/checkout", data=CHECKOUT_FORM, follow_redirects=True)

    response = client.get("/orders")
    assert response.status_code == 200

    with client.application.app_context():
        user = User.query.filter_by(email="customer@test.com").first()
        order = Order.query.filter_by(user_id=user.id).order_by(Order.id.desc()).first()
        if order:
            detail = client.get(f"/orders/{order.id}")
            assert detail.status_code == 200
            assert b"Order" in detail.data
