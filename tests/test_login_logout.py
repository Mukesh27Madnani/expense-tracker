import pytest

import database.db as db
from app import app as flask_app

GENERIC_ERROR = b"Invalid email or password."


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    db.create_user("Alice", "alice@example.com", "password123")
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


def login(client, email="alice@example.com", password="password123"):
    return client.post("/login", data={"email": email, "password": password})


def test_get_login_renders_form(client):
    resp = client.get("/login")
    assert resp.status_code == 200
    assert b"Sign in" in resp.data


def test_valid_login_sets_session_and_redirects(client):
    resp = login(client)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/profile")
    with client.session_transaction() as s:
        assert s["user_id"]
        assert s["user_name"] == "Alice"


def test_demo_user_can_login(client):
    resp = login(client, "demo@spendly.com", "demo123")
    assert resp.status_code == 302


def test_email_is_case_insensitive(client):
    assert login(client, "  ALICE@Example.com ").status_code == 302


@pytest.mark.parametrize(
    "email,password",
    [("alice@example.com", "wrongpass1"), ("nobody@example.com", "password123")],
)
def test_bad_credentials_show_generic_error(client, email, password):
    resp = login(client, email, password)
    assert resp.status_code == 200
    assert GENERIC_ERROR in resp.data
    with client.session_transaction() as s:
        assert "user_id" not in s


def test_email_repopulated_password_not_echoed(client):
    resp = login(client, "alice@example.com", "wrongpass1")
    assert b'value="alice@example.com"' in resp.data
    assert b"wrongpass1" not in resp.data


def test_logged_in_user_redirected_from_login(client):
    login(client)
    resp = client.get("/login")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/profile")


def test_navbar_logged_in_and_out(client):
    out = client.get("/").data
    assert b"Sign in" in out and b"Get started" in out and b"Sign out" not in out
    login(client)
    inn = client.get("/").data
    assert b"Alice" in inn and b"Sign out" in inn and b"Get started" not in inn


def test_logout_clears_session(client):
    login(client)
    resp = client.get("/logout")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")
    with client.session_transaction() as s:
        assert "user_id" not in s
        assert "user_name" not in s


def test_logout_when_logged_out(client):
    assert client.get("/logout").status_code == 302


def test_hash_never_leaks(client):
    user = db.get_user_by_email("alice@example.com")
    resp = login(client)
    page = client.get("/").data
    cookies = " ".join(resp.headers.getlist("Set-Cookie"))
    assert user["password_hash"].encode() not in page
    assert user["password_hash"] not in cookies
