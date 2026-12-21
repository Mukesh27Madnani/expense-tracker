import re
from datetime import date, timedelta

import pytest

import database.db as db
from app import app as flask_app

ALICE = ("Alice Smith", "alice@example.com", "password123")
BOB = ("Bob Jones", "bob@example.com", "password456")

# (amount, category, date, description) for Alice
ALICE_EXPENSES = [
    (10.0, "Food", "2026-12-01", "DescAAA"),
    (20.0, "Bills", "2026-12-05", "DescBBB"),
    (30.0, "Food", "2026-12-10", "DescCCC"),
    (40.0, "Transport", "2026-12-11", "DescDDD"),
    (5.0, "Bills", "2026-12-31", "DescEEE"),
]
ALL_DESCS = ["DescAAA", "DescBBB", "DescCCC", "DescDDD", "DescEEE"]

ERR_CLASS = "filter-error"


def _insert(uid, rows):
    conn = db.get_db()
    conn.executemany(
        "INSERT INTO expenses (user_id, amount, category, date, description) VALUES (?, ?, ?, ?, ?)",
        [(uid, a, c, d, desc) for a, c, d, desc in rows],
    )
    conn.commit()
    conn.close()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    alice = db.create_user(*ALICE)
    bob = db.create_user(*BOB)
    _insert(alice, ALICE_EXPENSES)
    _insert(bob, [(999.0, "Shopping", "2026-12-05", "BobSecretItem")])
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


@pytest.fixture
def logged_in(client):
    client.post("/login", data={"email": ALICE[1], "password": ALICE[2]})
    return client


def get(c, **params):
    resp = c.get("/profile", query_string=params)
    return resp, resp.get_data(as_text=True)


def tbody(html):
    return html.split("<tbody", 1)[1].split("</tbody>", 1)[0]


def present(html):
    body = tbody(html)
    return [d for d in ALL_DESCS if d in body]


def stat_values(html):
    vals = re.findall(r'class="stat-value">([^<]*)<', html)
    assert len(vals) >= 3, "expected three stat values"
    return vals[:3]


def cat_section(html):
    return html.split("by category", 1)[1]


def cat_names(html):
    return re.findall(r'class="cat-name">([^<]*)<', cat_section(html))


def cat_percents(html):
    return [int(x) for x in re.findall(r'<progress[^>]*value="(\d+)"', cat_section(html))]


def input_value(html, name):
    m = re.search(r'<input[^>]*name="%s"[^>]*>' % name, html)
    assert m, "no input named %s" % name
    v = re.search(r'value="([^"]*)"', m.group(0))
    return v.group(1) if v else ""


# ---------------------------------------------------------------- auth guard

class TestAuthGuard:
    def test_logged_out_redirects_to_login(self, client):
        resp = client.get("/profile")
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    def test_logged_out_with_filter_params_still_redirects(self, client):
        resp = client.get("/profile?start=2026-12-01&end=2026-12-10")
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]

    def test_logged_out_does_not_leak_expenses(self, client):
        resp = client.get("/profile?start=2026-12-01", follow_redirects=True)
        html = resp.get_data(as_text=True)
        assert not any(d in html for d in ALL_DESCS)


# ---------------------------------------------------------------- unfiltered

class TestUnfiltered:
    def test_no_params_returns_200(self, logged_in):
        resp, _ = get(logged_in)
        assert resp.status_code == 200

    def test_no_params_shows_all_own_expenses_from_db(self, logged_in):
        _, html = get(logged_in)
        assert present(html) == ALL_DESCS

    def test_no_params_stats_match_db(self, logged_in):
        _, html = get(logged_in)
        total, count, top = stat_values(html)
        assert "105.00" in total
        assert count.strip() == "5"
        # Food and Transport tie at 40.00, so either is a valid top category
        assert top.strip() in ("Food", "Transport")

    def test_no_params_no_error(self, logged_in):
        _, html = get(logged_in)
        assert ERR_CLASS not in html

    def test_rows_ordered_by_date_desc(self, logged_in):
        _, html = get(logged_in)
        body = tbody(html)
        positions = [body.index(d) for d in ["DescEEE", "DescDDD", "DescCCC", "DescBBB", "DescAAA"]]
        assert positions == sorted(positions), "expected newest first"

    def test_data_not_hardcoded_reflects_new_insert(self, logged_in):
        uid = db.get_db().execute("SELECT id FROM users WHERE email = ?", (ALICE[1],)).fetchone()["id"]
        _insert(uid, [(1.0, "Health", "2026-11-15", "DescNEW")])
        _, html = get(logged_in)
        assert "DescNEW" in tbody(html)


# ---------------------------------------------------------------- range filter

class TestRangeFilter:
    def test_range_shows_only_in_range(self, logged_in):
        _, html = get(logged_in, start="2026-12-02", end="2026-12-10")
        assert present(html) == ["DescBBB", "DescCCC"]

    def test_range_bounds_inclusive(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-10")
        assert present(html) == ["DescAAA", "DescBBB", "DescCCC"]

    def test_single_day_range(self, logged_in):
        _, html = get(logged_in, start="2026-12-05", end="2026-12-05")
        assert present(html) == ["DescBBB"]

    def test_stats_update_to_filtered_range(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-10")
        total, count, top = stat_values(html)
        assert "60.00" in total
        assert count.strip() == "3"
        assert top.strip() == "Food"

    def test_category_breakdown_only_filtered(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-10")
        names = cat_names(html)
        assert sorted(names) == ["Bills", "Food"]
        assert "Transport" not in names

    def test_category_percentages_sum_about_100(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-10")
        pcts = cat_percents(html)
        assert pcts, "expected percentage bars"
        assert 98 <= sum(pcts) <= 102
        # Food 40/60 = 67, Bills 20/60 = 33
        assert sorted(pcts) == [33, 67]

    def test_category_percentages_unfiltered_sum_about_100(self, logged_in):
        _, html = get(logged_in)
        assert 98 <= sum(cat_percents(html)) <= 102

    def test_categories_ordered_by_total_desc(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-31")
        pcts = cat_percents(html)
        assert pcts == sorted(pcts, reverse=True)

    def test_panel_titles_reflect_range(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-10")
        assert html.count("01 Dec 2026") >= 2
        assert html.count("10 Dec 2026") >= 2

    @pytest.mark.parametrize("start,end,expected", [
        ("2026-12-11", None, ["DescDDD", "DescEEE"]),
        ("2026-12-31", None, ["DescEEE"]),
        (None, "2026-12-01", ["DescAAA"]),
        (None, "2026-12-05", ["DescAAA", "DescBBB"]),
    ])
    def test_open_ended_ranges(self, logged_in, start, end, expected):
        params = {}
        if start:
            params["start"] = start
        if end:
            params["end"] = end
        resp, html = get(logged_in, **params)
        assert resp.status_code == 200
        assert present(html) == expected
        assert ERR_CLASS not in html

    def test_empty_start_and_end_treated_as_unfiltered(self, logged_in):
        resp, html = get(logged_in, start="", end="")
        assert resp.status_code == 200
        assert present(html) == ALL_DESCS
        assert ERR_CLASS not in html


# ---------------------------------------------------------------- empty state

class TestEmptyState:
    def test_no_match_shows_empty_state_and_zero_stats(self, logged_in):
        resp, html = get(logged_in, start="2025-01-01", end="2025-01-31")
        assert resp.status_code == 200
        assert present(html) == []
        assert "empty-state" in html
        total, count, top = stat_values(html)
        assert "0.00" in total or total.strip().endswith("0")
        assert count.strip() == "0"
        assert cat_names(html) == []
        assert ERR_CLASS not in html

    def test_user_with_no_expenses_no_crash(self, client):
        uid = db.create_user("Carol", "carol@example.com", "pw123456")
        assert uid
        client.post("/login", data={"email": "carol@example.com", "password": "pw123456"})
        resp, html = get(client)
        assert resp.status_code == 200
        assert "empty-state" in html
        assert stat_values(html)[1].strip() == "0"

    def test_empty_range_percentages_no_divide_by_zero(self, logged_in):
        resp, _ = get(logged_in, start="2000-01-01", end="2000-01-02")
        assert resp.status_code == 200


# ---------------------------------------------------------------- validation

class TestValidation:
    def test_start_after_end_shows_error(self, logged_in):
        resp, html = get(logged_in, start="2026-12-10", end="2026-12-01")
        assert resp.status_code == 200
        assert ERR_CLASS in html

    def test_start_after_end_falls_back_to_unfiltered(self, logged_in):
        _, html = get(logged_in, start="2026-12-10", end="2026-12-01")
        assert present(html) == ALL_DESCS
        assert stat_values(html)[1].strip() == "5"

    @pytest.mark.parametrize("params", [
        {"start": "abc"},
        {"end": "abc"},
        {"start": "abc", "end": "xyz"},
        {"start": "2026-13-01"},
        {"start": "2026-02-30"},
        {"end": "12/01/2026"},
        {"start": "2026-12-01", "end": "not-a-date"},
        {"start": "99999-01-01"},
        {"start": "%00"},
        {"start": "x" * 5000},
    ])
    def test_malformed_dates_show_error_no_crash(self, logged_in, params):
        resp, html = get(logged_in, **params)
        assert resp.status_code == 200, "must not 500"
        assert ERR_CLASS in html
        assert present(html) == ALL_DESCS

    @pytest.mark.parametrize("value", [
        "'; DROP TABLE expenses; --",
        "2026-12-01' OR '1'='1",
        "1 OR 1=1",
        '" OR ""="',
        "2026-12-01; DELETE FROM expenses",
    ])
    @pytest.mark.parametrize("key", ["start", "end"])
    def test_sql_injection_values_are_safe(self, logged_in, key, value):
        resp, html = get(logged_in, **{key: value})
        assert resp.status_code == 200
        assert "BobSecretItem" not in html
        assert present(html) == ALL_DESCS
        conn = db.get_db()
        n = conn.execute("SELECT COUNT(*) AS n FROM expenses").fetchone()["n"]
        conn.close()
        assert n == len(ALICE_EXPENSES) + 1, "expenses table must be untouched"

    def test_error_message_escapes_html(self, logged_in):
        _, html = get(logged_in, start="<script>alert(1)</script>")
        assert "<script>alert(1)</script>" not in html

    def test_valid_range_has_no_error(self, logged_in):
        _, html = get(logged_in, start="2026-12-01", end="2026-12-10")
        assert ERR_CLASS not in html

    def test_start_equal_to_end_is_valid(self, logged_in):
        _, html = get(logged_in, start="2026-12-05", end="2026-12-05")
        assert ERR_CLASS not in html

    def test_filtering_does_not_modify_db(self, logged_in):
        get(logged_in, start="2026-12-01", end="2026-12-10")
        conn = db.get_db()
        n = conn.execute("SELECT COUNT(*) AS n FROM expenses").fetchone()["n"]
        conn.close()
        assert n == len(ALICE_EXPENSES) + 1


# ---------------------------------------------------------------- user isolation

class TestIsolation:
    @pytest.mark.parametrize("params", [
        {},
        {"start": "2026-12-01", "end": "2026-12-31"},
        {"start": "2026-12-05", "end": "2026-12-05"},
        {"start": "2026-12-05"},
        {"end": "2026-12-31"},
    ])
    def test_first_user_never_sees_other_users_expenses(self, logged_in, params):
        _, html = get(logged_in, **params)
        assert "BobSecretItem" not in html
        assert "999.00" not in html
        assert "Shopping" not in html

    def test_second_user_sees_only_own_expenses(self, client):
        client.post("/login", data={"email": BOB[1], "password": BOB[2]})
        _, html = get(client, start="2026-12-01", end="2026-12-31")
        assert "BobSecretItem" in tbody(html)
        assert present(html) == []
        total, count, _ = stat_values(html)
        assert "999.00" in total
        assert count.strip() == "1"

    def test_other_users_totals_not_included_in_stats(self, logged_in):
        _, html = get(logged_in, start="2026-12-05", end="2026-12-05")
        total, count, top = stat_values(html)
        assert "20.00" in total
        assert count.strip() == "1"
        assert top.strip() == "Bills"


# ---------------------------------------------------------------- form / presets

class TestFilterBarAndPresets:
    def test_filter_form_uses_get_with_date_inputs(self, logged_in):
        _, html = get(logged_in)
        form = re.search(r"<form[^>]*>", html.split("</nav>", 1)[1]).group(0)
        assert "get" in form.lower()
        assert re.search(r'<input[^>]*type="date"[^>]*name="start"', html) or \
            re.search(r'<input[^>]*name="start"[^>]*type="date"', html)
        assert re.search(r'<input[^>]*type="date"[^>]*name="end"', html) or \
            re.search(r'<input[^>]*name="end"[^>]*type="date"', html)

    def test_apply_button_and_clear_link_present(self, logged_in):
        _, html = get(logged_in)
        assert "Apply" in html
        assert "Clear" in html

    def test_preset_labels_present(self, logged_in):
        _, html = get(logged_in)
        for label in ("This month", "Last 30 days", "All time"):
            assert label in html

    def test_inputs_empty_when_unfiltered(self, logged_in):
        _, html = get(logged_in)
        assert input_value(html, "start") == ""
        assert input_value(html, "end") == ""

    def test_inputs_repopulated_with_applied_values(self, logged_in):
        _, html = get(logged_in, start="2026-12-02", end="2026-12-10")
        assert input_value(html, "start") == "2026-12-02"
        assert input_value(html, "end") == "2026-12-10"

    def test_inputs_repopulated_with_only_start(self, logged_in):
        _, html = get(logged_in, start="2026-12-02")
        assert input_value(html, "start") == "2026-12-02"
        assert input_value(html, "end") == ""

    def test_inputs_repopulated_with_only_end(self, logged_in):
        _, html = get(logged_in, end="2026-12-10")
        assert input_value(html, "start") == ""
        assert input_value(html, "end") == "2026-12-10"

    def test_malicious_value_not_reflected_into_inputs(self, logged_in):
        _, html = get(logged_in, start='"><script>alert(1)</script>')
        assert "<script>alert(1)</script>" not in html

    def test_clear_link_points_to_plain_profile(self, logged_in):
        _, html = get(logged_in, start="2026-12-02", end="2026-12-10")
        m = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*Clear\s*</a>', html)
        assert m, "Clear link not found"
        assert m.group(1).rstrip("?") == "/profile"

    def test_all_time_link_returns_unfiltered_view(self, logged_in):
        _, html = get(logged_in, start="2026-12-02", end="2026-12-10")
        m = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*All time\s*</a>', html)
        assert m, "All time link not found"
        resp = logged_in.get(m.group(1))
        body = resp.get_data(as_text=True)
        assert present(body) == ALL_DESCS

    def test_this_month_preset_range(self, logged_in):
        _, html = get(logged_in)
        today = date.today()
        m = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*This month\s*</a>', html)
        assert m, "This month link not found"
        href = m.group(1).replace("&amp;", "&")
        assert "start=%s" % today.replace(day=1).isoformat() in href
        assert "end=%s" % today.isoformat() in href

    def test_last_30_days_preset_range(self, logged_in):
        _, html = get(logged_in)
        today = date.today()
        m = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*Last 30 days\s*</a>', html)
        assert m, "Last 30 days link not found"
        href = m.group(1).replace("&amp;", "&")
        assert "start=%s" % (today - timedelta(days=30)).isoformat() in href
        assert "end=%s" % today.isoformat() in href

    def test_this_month_preset_filters_correctly(self, logged_in):
        today = date.today()
        uid = db.get_db().execute("SELECT id FROM users WHERE email = ?", (ALICE[1],)).fetchone()["id"]
        first = today.replace(day=1)
        _insert(uid, [
            (7.0, "Food", today.isoformat(), "PresetToday"),
            (8.0, "Food", first.isoformat(), "PresetFirst"),
            (9.0, "Food", (first - timedelta(days=1)).isoformat(), "PresetLastMonth"),
        ])
        _, html = get(logged_in)
        href = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*This month\s*</a>', html).group(1)
        body = tbody(logged_in.get(href.replace("&amp;", "&")).get_data(as_text=True))
        assert "PresetToday" in body
        assert "PresetFirst" in body
        assert "PresetLastMonth" not in body

    def test_last_30_days_preset_filters_correctly(self, logged_in):
        today = date.today()
        uid = db.get_db().execute("SELECT id FROM users WHERE email = ?", (ALICE[1],)).fetchone()["id"]
        _insert(uid, [
            (7.0, "Food", today.isoformat(), "Last30Today"),
            (8.0, "Food", (today - timedelta(days=30)).isoformat(), "Last30Edge"),
            (9.0, "Food", (today - timedelta(days=60)).isoformat(), "Last30Old"),
        ])
        _, html = get(logged_in)
        href = re.search(r'<a[^>]*href="([^"]*)"[^>]*>\s*Last 30 days\s*</a>', html).group(1)
        body = tbody(logged_in.get(href.replace("&amp;", "&")).get_data(as_text=True))
        assert "Last30Today" in body
        assert "Last30Old" not in body


# ---------------------------------------------------------------- template hygiene

def test_profile_template_has_no_hex_colours_or_inline_styles():
    with open("templates/profile.html", encoding="utf-8") as f:
        src = f.read()
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", src)
    assert "style=" not in src
