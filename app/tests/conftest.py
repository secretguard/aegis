"""
pytest configuration and shared fixtures for the Aegis test suite.

DATABASE NOTE:
Most tests run against an in-memory SQLite database for speed.
The SQL injection test (test_sqli.py) MUST be run against the real
MariaDB container — the pymysql/db.text() %-escaping bug that was
discovered during development (see Task 1 in the session history)
only manifests against real MariaDB and is completely invisible in
SQLite. Run the SQLi test with:

    docker compose exec flask pytest tests/test_sqli.py -v

All other tests can be run anywhere:

    pytest tests/ -v --ignore=tests/test_sqli.py
"""
import pytest

from app import create_app
from models import db as _db


@pytest.fixture(scope="session")
def app():
    """Create application for testing with an in-memory SQLite database."""
    test_config = {
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,            # Disable CSRF for test client
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "SECRET_KEY": "test-secret-key",
        "SHOW_DEBUG_ERRORS": False,
    }
    application = create_app(test_config)

    with application.app_context():
        yield application


@pytest.fixture(scope="function")
def db(app):
    """Provide a clean database for each test."""
    with app.app_context():
        _db.drop_all()
        _db.create_all()
        yield _db
        _db.session.remove()


@pytest.fixture(scope="function")
def client(app):
    """Flask test client."""
    return app.test_client()


@pytest.fixture(scope="function")
def seeded_db(db):
    """
    Seed a minimal set of test data:
      - 1 admin user  (test@aegistest.com / Password123!)
      - 1 customer    (customer@test.com / weakpw)
      - 1 category    (Electronics)
      - 1 product     (Test Product, in stock)
    Returns a dict of the seeded objects.
    """
    from models.user import User
    from models.category import Category
    from models.product import Product

    admin = User(
        first_name="Test", last_name="Admin",
        email="test@aegistest.com",
        password="Password123!",    # Stored plaintext (CWE-256 intact)
        role="admin", is_active=True,
    )
    customer = User(
        first_name="Jane", last_name="Doe",
        email="customer@test.com",
        password="weakpw",           # Single short password (CWE-521 intact)
        role="customer", is_active=True,
    )
    category = Category(name="Electronics", slug="electronics",
                        description="Electronics")
    db.session.add_all([admin, customer, category])
    db.session.flush()

    product = Product(
        name="Test Product", slug="test-product",
        description="A test product.",
        price="999.00", stock=10,
        category_id=category.id,
        created_by_id=admin.id,
        is_active=True,
    )
    db.session.add(product)
    db.session.commit()

    return {
        "admin": admin,
        "customer": customer,
        "category": category,
        "product": product,
    }
