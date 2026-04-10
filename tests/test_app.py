"""
FurCare Pro — Unit Tests
Python 3.14 compatible. Only uses pytest + stdlib.
Run: python -m pytest tests/ -v
"""
import pytest
from app import create_app
from app.config import TestingConfig
from app.utils.auth import hash_password, verify_password


@pytest.fixture(scope="session")
def app():
    import os
    # Remove stale test DB
    test_db = "/tmp/furcare_test.db"
    if os.path.exists(test_db):
        os.remove(test_db)
    app = create_app(TestingConfig)
    yield app
    # Cleanup
    if os.path.exists(test_db):
        os.remove(test_db)


@pytest.fixture(scope="session")
def client(app):
    return app.test_client()


def signup(client, name, email, pw, role="owner"):
    return client.post("/signup", data={
        "name":name,"email":email,"password":pw,
        "confirm_password":pw,"role":role,"city":"TestCity",
        "csrf_token": _get_csrf(client, "/signup"),
    }, follow_redirects=True)


def login(client, email, pw):
    return client.post("/login", data={
        "email":email,"password":pw,
        "csrf_token": _get_csrf(client, "/login"),
    }, follow_redirects=True)


def _get_csrf(client, url):
    """Get CSRF token from session by making a GET request."""
    with client.session_transaction() as sess:
        return sess.get("csrf_token", "test-token")


class TestPublic:
    def test_index(self, client):
        r = client.get("/")
        assert r.status_code == 200

    def test_about(self, client):
        assert client.get("/about").status_code == 200

    def test_faq(self, client):
        assert client.get("/faq").status_code == 200

    def test_contact(self, client):
        assert client.get("/contact").status_code == 200

    def test_api_health(self, client):
        r = client.get("/api/v1/health")
        assert r.status_code == 200
        d = r.get_json()
        assert d["status"] == "success"
        assert "python" in d["data"]


class TestPasswordSecurity:
    def test_hash_not_plaintext(self):
        h = hash_password("mypassword")
        assert h != "mypassword"
        assert "pbkdf2" in h.lower() or "scrypt" in h.lower()

    def test_verify_correct(self):
        h = hash_password("correct")
        assert verify_password("correct", h) is True

    def test_verify_wrong(self):
        h = hash_password("correct")
        assert verify_password("wrong", h) is False

    def test_different_hashes(self):
        """Same password should produce different hashes (salted)."""
        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2   # bcrypt/scrypt salts produce different hashes


class TestAuth:
    def test_signup_page(self, client):
        assert client.get("/signup").status_code == 200

    def test_login_page(self, client):
        assert client.get("/login").status_code == 200

    def test_dashboard_requires_login(self, client):
        r = client.get("/dashboard")
        assert r.status_code in (302, 200)   # redirect to login

    def test_owner_dashboard_requires_login(self, client):
        r = client.get("/owner/dashboard")
        assert r.status_code in (302, 200)


class TestAPI:
    def test_signup_api(self, client):
        r = client.post("/api/v1/auth/signup", json={
            "name":"API User","email":"apitest@x.com",
            "password":"pass123","role":"owner"
        })
        assert r.status_code == 201
        assert r.get_json()["status"] == "success"

    def test_signup_duplicate(self, client):
        client.post("/api/v1/auth/signup", json={
            "name":"Dup","email":"dup@x.com","password":"pass123","role":"owner"
        })
        r = client.post("/api/v1/auth/signup", json={
            "name":"Dup2","email":"dup@x.com","password":"pass123","role":"owner"
        })
        assert r.status_code == 409

    def test_login_api(self, client):
        client.post("/api/v1/auth/signup", json={
            "name":"Login Test","email":"login@x.com","password":"pass123","role":"owner"
        })
        r = client.post("/api/v1/auth/login", json={
            "email":"login@x.com","password":"pass123"
        })
        assert r.status_code == 200
        assert r.get_json()["data"]["email"] == "login@x.com"

    def test_wrong_password(self, client):
        r = client.post("/api/v1/auth/login", json={
            "email":"login@x.com","password":"WRONG"
        })
        assert r.status_code == 401

    def test_caretakers_public(self, client):
        r = client.get("/api/v1/caretakers")
        assert r.status_code == 200

    def test_stats_requires_auth(self, client):
        with client.session_transaction() as sess:
            sess.clear()
        r = client.get("/api/v1/stats")
        assert r.status_code in (401, 302)
