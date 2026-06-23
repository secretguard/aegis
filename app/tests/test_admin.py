"""
Tests for admin routes.

Covers:
  - CWE-862: any authenticated (non-admin) user can reach /admin/* routes
  - Admin product CRUD: create, edit, deactivate, activate
  - Admin order list: all orders visible
"""
import pytest


def _login(client, email, password):
    client.post("/login", data={"email": email, "password": password})


def test_admin_access_control_gap_cwe_862(client, seeded_db):
    """
    CWE-862 (Missing Authorization): A plain customer account with role='customer'
    can reach /admin/products without any role check.
    This is the intentional vulnerability -- this test confirms it is PRESENT.
    If this test fails (i.e. the customer is now blocked), the vulnerability
    has been accidentally remediated.
    """
    _login(client, "customer@test.com", "weakpw")
    response = client.get("/admin/products")
    assert response.status_code == 200, (
        "CWE-862 may have been accidentally fixed: "
        "non-admin user was blocked from /admin/products"
    )


def test_admin_product_list_accessible_to_admin(client, seeded_db):
    """Admin account can access product list."""
    _login(client, "test@aegistest.com", "Password123!")
    response = client.get("/admin/products")
    assert response.status_code == 200
    assert b"Manage Products" in response.data or b"Test Product" in response.data


def test_admin_product_create(client, seeded_db):
    """Admin can create a new product."""
    _login(client, "test@aegistest.com", "Password123!")
    category_id = seeded_db["category"].id

    response = client.post("/admin/products/new", data={
        "name": "New Lab Product",
        "description": "Created in test",
        "price": "499.00",
        "stock": "5",
        "category_id": str(category_id),
        "is_active": "y",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"New Lab Product" in response.data or b"created" in response.data.lower()


def test_admin_product_deactivate_and_activate(client, seeded_db):
    """Admin can deactivate then reactivate a product."""
    from models.product import Product

    _login(client, "test@aegistest.com", "Password123!")
    product_id = seeded_db["product"].id

    # Deactivate
    response = client.post(
        f"/admin/products/{product_id}/deactivate", follow_redirects=True
    )
    assert response.status_code == 200

    with client.application.app_context():
        p = Product.query.get(product_id)
        assert not p.is_active, "Product was not deactivated"

    # Reactivate
    client.post(f"/admin/products/{product_id}/activate")

    with client.application.app_context():
        p = Product.query.get(product_id)
        assert p.is_active, "Product was not reactivated"


def test_admin_orders_visible_to_all_authenticated_users(client, seeded_db):
    """
    CWE-862: /admin/orders is accessible to non-admin users.
    This confirms the intentional vulnerability is intact.
    """
    _login(client, "customer@test.com", "weakpw")
    response = client.get("/admin/orders")
    assert response.status_code == 200
