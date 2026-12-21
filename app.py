import os
import sqlite3
from datetime import date, datetime, timedelta

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    create_user,
    get_category_totals,
    get_db,
    get_expense_summary,
    get_expenses,
    get_user_by_email,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)
# Production must set SECRET_KEY; the fallback is for local development only.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")


@app.context_processor
def inject_current_user():
    return {"current_user_name": session.get("user_name")}


with app.app_context():
    init_db()
    seed_db()


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_template("register.html")

    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    def fail(message):
        return render_template("register.html", error=message, name=name, email=email)

    if not name or not email or not password:
        return fail("All fields are required.")
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        return fail("Please enter a valid email address.")
    if len(password) < 8:
        return fail("Password must be at least 8 characters.")

    try:
        create_user(name, email, password)
    except sqlite3.IntegrityError:
        return fail("An account with that email already exists.")

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = get_user_by_email(email)
    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html", error="Invalid email or password.", email=email
        )

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


def _parse_date(value):
    """Return (iso_string_or_None, is_valid). Empty input is valid and None."""
    value = (value or "").strip()
    if not value:
        return None, True
    try:
        return datetime.strptime(value, "%Y-%m-%d").date().isoformat(), True
    except ValueError:
        return None, False


def _fmt_date(iso):
    return datetime.strptime(iso, "%Y-%m-%d").strftime("%d %b %Y")


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    row = get_user_by_id(user_id)
    if row is None:
        session.clear()
        return redirect(url_for("login"))

    start, start_ok = _parse_date(request.args.get("start"))
    end, end_ok = _parse_date(request.args.get("end"))
    error = None
    if not start_ok or not end_ok:
        error = "Enter dates in YYYY-MM-DD format."
        start = end = None
    elif start and end and start > end:
        error = "Start date must be on or before end date."
        start = end = None

    total, count, top = get_expense_summary(user_id, start, end)
    expenses = get_expenses(user_id, start, end)
    cat_rows = get_category_totals(user_id, start, end)

    name = row["name"]
    try:
        member_since = datetime.strptime(row["created_at"][:10], "%Y-%m-%d").strftime("%B %Y")
    except (TypeError, ValueError):
        member_since = ""
    user = {
        "name": name,
        "email": row["email"],
        "member_since": member_since,
        "initials": "".join(p[0] for p in name.split()[:2]).upper() or "?",
    }
    stats = {
        "total_spent": f"{total:,.2f}",
        "transaction_count": count,
        "top_category": top or "\u2014",
    }
    transactions = [
        {
            "date": _fmt_date(e["date"]),
            "description": e["description"] or "",
            "category": e["category"],
            "amount": f"{e['amount']:,.2f}",
        }
        for e in expenses
    ]
    categories = [
        {
            "name": c["category"],
            "total": f"{c['total']:,.2f}",
            "percent": round(c["total"] / total * 100) if total else 0,
        }
        for c in cat_rows
    ]

    today = date.today()
    presets = [
        {"label": "This month", "start": today.replace(day=1).isoformat(), "end": today.isoformat()},
        {"label": "Last 30 days", "start": (today - timedelta(days=30)).isoformat(), "end": today.isoformat()},
    ]
    for p in presets:
        p["active"] = (p["start"], p["end"]) == (start, end)
    all_active = not start and not end

    if start and end:
        range_label = f"{_fmt_date(start)} \u2013 {_fmt_date(end)}"
    elif start:
        range_label = f"From {_fmt_date(start)}"
    elif end:
        range_label = f"Until {_fmt_date(end)}"
    else:
        range_label = ""

    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
        filters={"start": start or "", "end": end or ""},
        presets=presets,
        all_active=all_active,
        range_label=range_label,
        error=error,
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
