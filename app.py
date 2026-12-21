import os
import sqlite3

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import create_user, get_db, get_user_by_email, init_db, seed_db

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


@app.route("/profile")
def profile():
    if not session.get("user_id"):
        return redirect(url_for("login"))

    # Hardcoded placeholder data — real queries are wired up in Step 5.
    name = session.get("user_name", "")
    user = {
        "name": name,
        "email": "demo@spendly.com",
        "member_since": "January 2026",
        "initials": "".join(p[0] for p in name.split()[:2]).upper() or "?",
    }
    stats = {
        "total_spent": "3,461.24",
        "transaction_count": 8,
        "top_category": "Bills",
    }
    transactions = [
        {"date": "25 Dec 2026", "description": "Dinner out", "category": "Food", "amount": "180.75"},
        {"date": "20 Dec 2026", "description": "Miscellaneous", "category": "Other", "amount": "120.00"},
        {"date": "16 Dec 2026", "description": "New shoes", "category": "Shopping", "amount": "899.99"},
        {"date": "12 Dec 2026", "description": "Movie night", "category": "Entertainment", "amount": "300.00"},
        {"date": "08 Dec 2026", "description": "Pharmacy", "category": "Health", "amount": "450.00"},
        {"date": "05 Dec 2026", "description": "Electricity bill", "category": "Bills", "amount": "1,200.00"},
        {"date": "03 Dec 2026", "description": "Metro card top-up", "category": "Transport", "amount": "60.00"},
        {"date": "01 Dec 2026", "description": "Groceries", "category": "Food", "amount": "250.50"},
    ]
    categories = [
        {"name": "Bills", "total": "1,200.00", "percent": 35},
        {"name": "Shopping", "total": "899.99", "percent": 26},
        {"name": "Health", "total": "450.00", "percent": 13},
        {"name": "Food", "total": "431.25", "percent": 12},
        {"name": "Entertainment", "total": "300.00", "percent": 9},
        {"name": "Other", "total": "120.00", "percent": 3},
        {"name": "Transport", "total": "60.00", "percent": 2},
    ]
    return render_template(
        "profile.html",
        user=user,
        stats=stats,
        transactions=transactions,
        categories=categories,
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
