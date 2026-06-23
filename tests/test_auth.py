"""
Tests for authentication routes.

Covers:
  - CWE-521: weak password (1-char) accepted at registration
  - CWE-256: plaintext password comparison at login
  - Register / login / logout flows
"""
import pytest


def test_register_weak_password_accepted(client, seeded_db):
    """
    CWE-521: A 1-character password should be accepted at registration,
    demonstrating the absence of minimum-length enforcement.
    """
    response = client.post("/register", data={
        "first_name": "Alice",
        "last_name": "Test",
        "email": "alice@test.com",
        "password": "a",              # Single character -- should succeed
        "confirm_password": "a",
    }, follow_redirects=True)
    assert response.status_code == 200
    # After redirect to /login, should see the login page (not validation error)
    assert b"Login" in response.data or b"Account created" in response.data


def test_register_duplicate_email_rejected(client, seeded_db):
    """Registering with an already-registered email should fail."""
    response = client.post("/register", data={
        "first_name": "Dup",
        "last_name": "User",
        "email": "customer@test.com",   # already seeded
        "password": "anypassword",
        "confirm_password": "anypassword",
    }, follow_redirects=True)
    assert b"already exists" in response.data


def test_login_plaintext_comparison(client, seeded_db):
    """
    CWE-256: Login compares passwords as plaintext strings.
    The seeded user's password is 'Password123!' stored verbatim.
    Login should succeed when that exact string is submitted.
    """
    response = client.post("/login", data={
        "email": "test@aegistest.com",
        "password": "Password123!",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Welcome back" in response.data


def test_login_wrong_password_rejected(client, seeded_db):
    """Submitting an incorrect password should be rejected."""
    response = client.post("/login", data={
        "email": "test@aegistest.com",
        "password": "WrongPassword",
    }, follow_redirects=True)
    assert b"Invalid email or password" in response.data


def test_logout(client, seeded_db):
    """Logging out should redirect to home and clear the session."""
    client.post("/login", data={
        "email": "customer@test.com",
        "password": "weakpw",
    })
    response = client.get("/logout", follow_redirects=True)
    assert response.status_code == 200
    # Should now show Login/Register in navbar (not logged-in state)
    assert b"Login" in response.data


def test_forgot_password_no_leak(client, seeded_db):
    """Forgot password should show success message regardless of whether email exists."""
    for email in ["test@aegistest.com", "nonexistent@nowhere.com"]:
        response = client.post("/forgot-password", data={
            "email": email,
        }, follow_redirects=True)
        assert b"If an account with that email exists" in response.data
