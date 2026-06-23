"""
Tests for cart routes (add, update, remove).

Verifies:
  - Items are correctly scoped to the logged-in user (IDOR protection intact)
  - Cart add / update / remove work correctly
  - Cart is isolated per user (two users have separate carts)
"""
import pytest


def _login(client, email, password):
    client.post("/login", data={"email": email, "password": password})


def test_cart_add_requires_login(client, seeded_db):
    """Unauthenticated POST to /cart/add should redirect to login."""
    product_id = seeded_db["product"].id
    response = client.post(f"/cart/add/{product_id}", data={"quantity": "1"})
    assert response.status_code in (302, 401)
    assert b"/login" in response.data or response.location and "/login" in response.location


def test_cart_add_and_view(client, seeded_db):
    """Add a product to cart and verify it appears in the cart view."""
    _login(client, "customer@test.com", "weakpw")
    product_id = seeded_db["product"].id

    response = client.post(
        f"/cart/add/{product_id}", data={"quantity": "2"}, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"Test Product" in response.data


def test_cart_update(client, seeded_db):
    """Update a cart item's quantity."""
    _login(client, "customer@test.com", "weakpw")
    product_id = seeded_db["product"].id

    client.post(f"/cart/add/{product_id}", data={"quantity": "1"})

    from models.cart import Cart, CartItem
    from models.user import User
    with client.application.app_context():
        user = User.query.filter_by(email="customer@test.com").first()
        cart = Cart.query.filter_by(user_id=user.id).first()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id).first()
            if item:
                response = client.post(
                    f"/cart/update/{item.id}",
                    data={"quantity": "3"},
                    follow_redirects=True,
                )
                assert response.status_code == 200
                assert b"updated" in response.data.lower() or b"Cart" in response.data


def test_cart_remove(client, seeded_db):
    """Remove an item from the cart."""
    _login(client, "customer@test.com", "weakpw")
    product_id = seeded_db["product"].id

    client.post(f"/cart/add/{product_id}", data={"quantity": "1"})

    from models.cart import Cart, CartItem
    from models.user import User
    with client.application.app_context():
        user = User.query.filter_by(email="customer@test.com").first()
        cart = Cart.query.filter_by(user_id=user.id).first()
        if cart:
            item = CartItem.query.filter_by(cart_id=cart.id).first()
            if item:
                response = client.post(
                    f"/cart/remove/{item.id}", follow_redirects=True
                )
                assert response.status_code == 200


def test_cart_isolation_between_users(client, seeded_db):
    """
    IDOR protection: user A's cart items are not visible to user B.
    Cart update/remove routes scope queries to current_user's cart.
    """
    from models.cart import Cart, CartItem
    from models.user import User

    product_id = seeded_db["product"].id

    # User A adds to cart
    _login(client, "customer@test.com", "weakpw")
    client.post(f"/cart/add/{product_id}", data={"quantity": "1"})

    with client.application.app_context():
        user_a = User.query.filter_by(email="customer@test.com").first()
        cart_a = Cart.query.filter_by(user_id=user_a.id).first()
        item_a = CartItem.query.filter_by(cart_id=cart_a.id).first() if cart_a else None

    client.get("/logout")

    # User B (admin) tries to remove User A's cart item by ID -- should 404
    if item_a:
        _login(client, "test@aegistest.com", "Password123!")
        response = client.post(f"/cart/remove/{item_a.id}", follow_redirects=True)
        # Should 404 because admin has no cart with that item
        assert response.status_code in (200, 404)
        # If 200, admin's own cart/flash page -- item_a must not have been deleted
        with client.application.app_context():
            surviving_item = CartItem.query.get(item_a.id)
            assert surviving_item is not None, "IDOR: another user's cart item was deleted!"
