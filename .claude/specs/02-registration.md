# Spec: Registration

## Overview
Make the existing `/register` page functional. Today `GET /register` only renders a static form and the form's POST has no handler. This step adds a POST handler that validates input, creates a user with a hashed password, and redirects to the login page. It is the first write path into the `users` table and is required before login (Step 3) can work.

## Depends on
- Step 1 — Database Setup (`users` table, `get_db()`, `init_db()`).

## Routes
- `GET /register` — render the registration form (existing, unchanged behaviour) — public
- `POST /register` — validate form, create user, redirect to `/login` on success; re-render the form with an error on failure — public

Implemented as one `@app.route("/register", methods=["GET", "POST"])` view.

## Database changes
No database changes. The `users` table in `database/db.py` already has `name`, `email` (UNIQUE), `password_hash` and `created_at`.

Add one helper to `database/db.py`:
- `create_user(name, email, password)` — hashes the password with `generate_password_hash`, inserts with a parameterised query, returns the new user id. Lets `sqlite3.IntegrityError` propagate for duplicate emails so the route can handle it.

## Templates
- **Create:** none
- **Modify:**
  - `templates/register.html` — repopulate `name` and `email` after a failed submit (never the password); add `minlength="8"` to the password input. The existing `{% if error %}` block is reused.

## Files to change
- `app.py` — import `request`, `redirect`, `url_for`; make `/register` accept GET and POST; add validation and the redirect
- `database/db.py` — add `create_user()`
- `templates/register.html` — repopulate fields on error

## Files to create
- `tests/test_registration.py` — pytest tests for the registration route (pytest and pytest-flask are already in `requirements.txt`)

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only; never build SQL with string formatting
- Passwords hashed with werkzeug (`generate_password_hash`); never store or log plain text
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- Validation, server-side (the HTML `required` attributes are not enough):
  - `name`, `email`, `password` must all be non-empty after `.strip()` (do not strip the password)
  - Email must contain `@` and a `.` after it (basic check, no new library)
  - Password must be at least 8 characters
- Normalise email with `.strip().lower()` before checking and storing
- Duplicate email: catch `sqlite3.IntegrityError`, show "An account with that email already exists." — do not reveal anything else
- On any validation error return HTTP 200 with the form re-rendered and `error` set (one message at a time)
- On success `redirect(url_for("login"))`. Do not log the user in; sessions arrive in Step 3
- Always close DB connections (`try/finally`), as the existing helpers do
- Do not touch the other placeholder routes
- Note: no `CLAUDE.md` exists in the repo root, so conventions here come from `01-database-setup.md` and the existing code

## Definition of done
- [ ] `GET /register` still renders the form with no error
- [ ] Submitting a valid name, email and 8+ character password redirects to `/login` (302)
- [ ] The new row exists in `users`, and `password_hash` is a werkzeug hash (not the plain password)
- [ ] Submitting the same email again shows "An account with that email already exists." and creates no second row
- [ ] The same email in different case (e.g. `Demo@Spendly.com`) is treated as a duplicate
- [ ] A password shorter than 8 characters shows an error and creates no row
- [ ] An empty or whitespace-only name or email shows an error and creates no row
- [ ] An email without `@` shows an error and creates no row
- [ ] After a failed submit, name and email are still filled in and the password field is empty
- [ ] `pytest tests/test_registration.py` passes
- [ ] App starts without errors and the demo user (`demo@spendly.com`) is unaffected
