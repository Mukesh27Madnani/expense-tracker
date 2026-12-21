import re

import pytest

import database.db as db
from app import app as flask_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    uid = db.create_user("Alice Smith", "alice@example.com", "password123")
    conn = db.get_db()
    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        [
            (uid, 10.0, "Food", "2026-12-01", "Lunch"),
            (uid, 20.0, "Bills", "2026-12-02", "Phone"),
            (uid, 30.0, "Transport", "2026-12-03", "Taxi"),
        ],
    )
    conn.commit()
    conn.close()
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


@pytest.fixture
def logged_in(client):
    client.post("/login", data={"email": "alice@example.com", "password": "password123"})
    return client


def page(c):
    return c.get("/profile").get_data(as_text=True)


def test_profile_logged_out_redirects_to_login(client):
    resp = client.get("/profile")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_profile_logged_in_returns_200(logged_in):
    assert logged_in.get("/profile").status_code == 200


def test_profile_shows_user_name_and_email(logged_in):
    html = page(logged_in)
    assert "Alice Smith" in html
    assert re.search(r"[\w.+-]+@[\w-]+\.\w+", html.split("</nav>", 1)[1])


def test_profile_shows_at_least_three_stats(logged_in):
    html = page(logged_in)
    assert len(re.findall(r'class="[^"]*stat-value', html)) >= 3


def test_profile_transaction_table_has_three_rows(logged_in):
    body = page(logged_in).split("<tbody", 1)[1].split("</tbody>", 1)[0]
    assert body.count("<tr") >= 3


def test_profile_category_breakdown_has_three_categories(logged_in):
    html = page(logged_in)
    section = html.split("by category", 1)[1]
    assert len(re.findall(r'class="cat-name"', section)) >= 3


def test_navbar_shows_username_and_logout_link(logged_in):
    nav = page(logged_in).split("</nav>", 1)[0]
    assert "Alice Smith" in nav
    assert "/logout" in nav


def test_profile_template_has_no_hex_colours_or_inline_styles():
    with open("templates/profile.html", encoding="utf-8") as f:
        src = f.read()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src)
    assert "style=" not in src
