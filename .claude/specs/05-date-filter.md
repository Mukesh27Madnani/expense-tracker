# Spec: Date Filter for Profile Page

## Overview
Adds a date-range filter to `/profile` so a logged-in user can narrow the stats, transaction table and category breakdown to a chosen period. The filter is driven by `start` and `end` query-string parameters (GET form) with quick presets (This month, Last 30 days, All time). Because filtering only makes sense on real data, this step replaces the hardcoded placeholder dicts from Step 4 with parameterised queries against the `expenses` table for the logged-in user.

## Depends on
- Step 1: Database setup (`users` and `expenses` tables)
- Step 2: Registration
- Step 3: Login / Logout (session `user_id`)
- Step 4: Profile page design (`profile.html` layout and CSS classes)

## Routes
- `GET /profile` — existing route, now accepts optional `?start=YYYY-MM-DD&end=YYYY-MM-DD` — logged-in only (redirect to `/login` if not authenticated)

No new routes.

## Database changes
No database changes. `expenses.date` is stored as ISO `YYYY-MM-DD` text, so range filtering uses `date BETWEEN ? AND ?` (or `>=` / `<=` for open-ended ranges).

New helper functions in `database/db.py` (all take `user_id` and optional `start`/`end`):
- `get_user_by_id(user_id)` — name, email, created_at
- `get_expense_summary(user_id, start=None, end=None)` — total spent, transaction count, top category
- `get_expenses(user_id, start=None, end=None)` — rows ordered by date DESC, id DESC
- `get_category_totals(user_id, start=None, end=None)` — per-category totals ordered by total DESC

## Templates
- **Create:** none
- **Modify:** `templates/profile.html`
  - Add a filter bar above the stat row: `start` and `end` date inputs, an "Apply" button, a "Clear" link to `/profile`, and preset links (This month, Last 30 days, All time)
  - Re-populate inputs with the currently applied values
  - Show an inline error message when the range is invalid
  - Show an empty state in the table and category panel when no expenses match
  - Panel titles reflect the active range (e.g. "Expenses · 01 Dec 2026 – 31 Dec 2026")

## Files to change
- `app.py` — `/profile` reads/validates `start` and `end`, calls the new db helpers, formats currency/dates, computes category percentages, passes context to the template
- `database/db.py` — add the helper functions above
- `templates/profile.html` — filter bar, empty states, active-range labels
- `static/css/style.css` — styles for filter bar, preset links, empty state, error message (CSS variables only)

## Files to create
- `tests/test_date_filter.py` — pytest coverage for the filter (written via `/test-feature`)

## New dependencies
No new dependencies.

## Rules for implementation
- No SQLAlchemy or ORMs — raw `sqlite3` via `get_db()`
- Parameterised queries only — never string-format SQL, including the date bounds
- Passwords hashed with werkzeug (no auth changes in this step)
- Use CSS variables — never hardcode hex values
- All templates extend `base.html`
- No inline styles
- Auth guard stays: `session.get("user_id")` else `redirect(url_for("login"))`
- Every query must be scoped by `user_id = ?` from the session — a user must never see another user's expenses
- Validate `start`/`end` with `datetime.strptime(value, "%Y-%m-%d")`; an unparseable value is ignored and shows an error, never a 500
- If `start > end`, show an error and fall back to the unfiltered view
- Either bound may be omitted (open-ended range); both bounds are inclusive
- The filter uses GET so filtered views are bookmarkable and shareable
- Category percentages are computed from the filtered total; avoid divide-by-zero when the total is 0
- Date inputs use `type="date"`; no JavaScript is required for the filter to work

## Definition of done
- [ ] `/profile` without login still redirects to `/login`
- [ ] `/profile` with no query params shows all of the logged-in user's expenses, from the database (not hardcoded)
- [ ] `/profile?start=2026-12-01&end=2026-12-10` shows only expenses dated within that range, inclusive of both ends
- [ ] Total spent, transaction count and top category update to match the filtered range
- [ ] The category breakdown reflects only the filtered expenses and percentages sum to ~100%
- [ ] Only `start` or only `end` supplied works as an open-ended filter
- [ ] The date inputs show the currently applied values after submit
- [ ] "Clear" and "All time" return to the unfiltered view
- [ ] "This month" and "Last 30 days" presets apply the correct ranges
- [ ] A range with no matching expenses shows an empty state and zero stats, with no errors
- [ ] `start` later than `end` shows an error message and does not crash
- [ ] A malformed value such as `?start=abc` shows an error and does not crash
- [ ] A second user never sees the first user's expenses under any filter
- [ ] No hex colour values appear in `profile.html` — only CSS variables
