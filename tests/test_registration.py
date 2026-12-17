import pytest
from werkzeug.security import check_password_hash

import database.db as db
from app import app as flask_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


def users():
    conn = db.get_db()
    try:
        return conn.execute("SELECT * FROM users").fetchall()
    finally:
        conn.close()


def post(client, name="Alice", email="alice@example.com", password="password123"):
    return client.post("/register", data={"name": name, "email": email, "password": password})


def test_get_renders_form(client):
    assert client.get("/register").status_code == 200


def test_valid_registration_redirects_and_hashes(client):
    resp = post(client)
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/login")
    rows = users()
    assert len(rows) == 1
    assert rows[0]["password_hash"] != "password123"
    assert check_password_hash(rows[0]["password_hash"], "password123")


def test_duplicate_email_rejected(client):
    post(client)
    resp = post(client)
    assert resp.status_code == 200
    assert b"already exists" in resp.data
    assert len(users()) == 1


def test_duplicate_email_case_insensitive(client):
    post(client)
    resp = post(client, email="ALICE@Example.com")
    assert b"already exists" in resp.data
    assert len(users()) == 1


def test_short_password_rejected(client):
    resp = post(client, password="short12")
    assert b"at least 8" in resp.data
    assert users() == []


@pytest.mark.parametrize("name", ["", "   "])
def test_blank_name_rejected(client, name):
    resp = post(client, name=name)
    assert resp.status_code == 200
    assert users() == []


def test_invalid_email_rejected(client):
    resp = post(client, email="not-an-email")
    assert b"valid email" in resp.data
    assert users() == []


def test_fields_repopulated_but_not_password(client):
    resp = post(client, name="Bob", email="bob@example.com", password="short")
    assert b'value="Bob"' in resp.data
    assert b'value="bob@example.com"' in resp.data
    assert b"short" not in resp.data.replace(b"Min. 8", b"").replace(b"at least 8", b"")
