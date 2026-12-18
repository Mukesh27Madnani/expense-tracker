# Spec: Login and Logout

## Overview
Make `/login` and `/logout` functional. Today `GET /login` only renders a static form, its POST has no handler, and `/logout` is a placeholder string. This step verifies credentials against the stored werkzeug hash, starts a Flask session on success, and lets the user end it. It builds on Registration (Step 2), which now redirects to `/login`. It is also the foundation for the logged-in features that follow (profile, expenses), which need to know who the current user is.

## Depends on
- Step 1 — Database Setup (`users` table, `get_db()`, seeded demo user `demo@spendly.com` / `demo123`)
- Step 2 — Registration (users can be created with hashed passwords)

## Routes
- `GET /login` — render the sign-in form; if already logged in, redirect to `/profile` — public
- `POST /login` — verify email and password; on success store the user in the session and redirect to `/profile`; on failure re-render the form with an error — public
- `GET /logout` — clear the session and redirect to `/` (landing) — public (a no-op if not logged in)

`/login` becomes `methods=["GET", "POST"]`. `/logout` replaces its placeholder. `/profile` stays a placeholder until Step 4 and is only the redirect target.

## Database changes
No database changes. Add one lookup helper to `database/db.py`:
- `get_user_by_email(email)` — `SELECT * FROM users WHERE email = ?` (parameterised), returns a `sqlite3.Row` or `None`. Always closes the connection.

## Templates
- **Create:** none
- **Modify:**
  - `templates/login.html` — repopulate `email` after a failed submit (never the password)
  - `templates/base.html` — navbar shows "Sign in" and "Get started" when logged out; when logged in it shows the user's name and a "Sign out" link to `url_for('logout')`

## Files to change
- `app.py` — set `app.secret_key`; import `session`; implement `login` (GET and POST) and `logout`; add a context processor (or `before_request`) exposing the current user's name to templates
- `database/db.py` — add `get_user_by_email()`
- `templates/login.html` — repopulate email on error
- `templates/base.html` — conditional navbar links

## Files to create
- `tests/test_login_logout.py` — pytest tests for login and logout

## New dependencies
No new dependencies. Flask's built-in signed-cookie `session` is enough.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only; never build SQL with string formatting
- Passwords hashed with werkzeug; verify with `check_password_hash`, never compare plain text
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- `app.secret_key` read from the `SECRET_KEY` environment variable, with a clearly marked development fallback (e.g. `"dev-only-change-me"`). Do not commit a real secret
- Normalise the submitted email with `.strip().lower()` before the lookup (registration stores it lowercased)
- Store only `session["user_id"]` and `session["user_name"]`; never the hash
- Use one generic error for both an unknown email and a wrong password: "Invalid email or password." Do not reveal which was wrong
- Failed login returns HTTP 200 with the form re-rendered and `error` set
- On success call `session.clear()` first, then set the user keys, then redirect
- `logout` calls `session.clear()` and redirects to `url_for("landing")`
- Redirect only to fixed internal endpoints; no `next` parameter in this step (avoids open-redirect issues)
- Do not touch the other placeholder routes or change the registration behaviour (it still redirects to `/login` and does not auto-login)

## Definition of done
- [ ] `GET /login` renders the form with no error
- [ ] Logging in as `demo@spendly.com` / `demo123` redirects to `/profile` (302)
- [ ] A user registered in Step 2 can log in with their own credentials
- [ ] Email is case-insensitive (`Demo@Spendly.com` logs in)
- [ ] A wrong password and an unknown email both show exactly "Invalid email or password."
- [ ] After a failed login the email is still filled in and the password field is empty
- [ ] After login the navbar shows the user's name and "Sign out"; "Sign in" and "Get started" are hidden
- [ ] When logged out the navbar still shows "Sign in" and "Get started"
- [ ] Visiting `/login` while logged in redirects to `/profile`
- [ ] `GET /logout` clears the session and redirects to `/`; the navbar returns to the logged-out state
- [ ] After logout, `session` has no `user_id`
- [ ] `/logout` while logged out does not error
- [ ] `pytest tests/test_login_logout.py` passes, and the existing `tests/test_registration.py` still passes
- [ ] No password or hash appears in any rendered page or cookie value
- [ ] Note: no `CLAUDE.md` exists in the repo root, so conventions come from earlier specs and the existing code
