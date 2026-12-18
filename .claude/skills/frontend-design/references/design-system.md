# Spendly design system

Taken from `static/css/style.css` and `templates/`. If the repo has changed since then, trust the repo.

## Tokens (`:root`)

```css
--ink: #0f0f0f;          /* primary text, primary button bg */
--ink-soft: #2d2d2d;     /* labels, secondary text */
--ink-muted: #6b6b6b;    /* subtitles, meta, nav links */
--ink-faint: #a0a0a0;    /* placeholders, footer copy */
--paper: #f7f6f3;        /* page bg, input bg */
--paper-warm: #f0ede6;   /* alternate section bg */
--paper-card: #ffffff;   /* card surfaces */
--accent: #1a472a;       /* forest green: brand, focus, hover of primary */
--accent-light: #e8f0eb; /* badge / selected bg */
--accent-2: #c17f24;     /* amber highlight */
--accent-2-light: #fdf3e3;
--danger: #c0392b;
--danger-light: #fdecea;
--border: #e4e1da;
--border-soft: #eeebe4;  /* dividers inside cards, bar tracks */

--font-display: 'DM Serif Display', Georgia, serif;
--font-body: 'DM Sans', system-ui, sans-serif;

--max-width: 1200px;
--auth-width: 440px;

--radius-sm: 6px;   /* buttons, inputs */
--radius-md: 12px;  /* cards */
--radius-lg: 20px;  /* hero / feature panels */
```

The landing page also uses two extra chart colours inline: `#5b7fa6` (blue) and `#8b5e83` (plum). If a category colour scale is needed, promote them to tokens, for example:

```css
--cat-food: var(--accent-2);
--cat-transport: #8b5e83;
--cat-bills: var(--accent);
--cat-health: #5b7fa6;
--cat-entertainment: #b5523b;
--cat-shopping: #4f7d74;
--cat-other: var(--ink-faint);
```

Add these only once, in `:root`, the first time a design needs them.

## Typography

| Use | Font | Size | Notes |
|---|---|---|---|
| Hero title | display | clamp(2.5rem, 5vw, 4rem) | line-height 1.1, letter-spacing -0.02em; `<em>` italic in accent |
| Page / auth title | display | 2rem | |
| Section / CTA title | display | clamp(1.75rem, 3vw, 2.5rem) | |
| Card title | display | 1.2rem | |
| Big number (total) | display | 1.75rem+ | |
| Body | body | 1rem / 0.9rem | line-height 1.6–1.7 |
| Label | body 500 | 0.85rem | `--ink-soft` |
| Eyebrow / meta label | body 500–600 | 0.75–0.8rem | uppercase, letter-spacing 0.06–0.08em, `--ink-muted` |

Body weights loaded: 300, 400, 500, 600. Don't use 700 for DM Sans.

## Existing components (reuse these)

- **Navbar** `.navbar > .nav-inner > .nav-brand (.brand-icon ◈ + .brand-name) + .nav-links (a, a.nav-cta)`: sticky, 60px high, paper bg, bottom border.
- **Buttons** `.btn-primary` (ink bg → accent on hover), `.btn-ghost` (transparent, border, ink on hover), `.btn-submit` (full-width form submit). All use `--radius-sm`, 0.9–0.95rem, weight 500.
- **Forms** `.form-group > label + .form-input`. Inputs have a paper bg, 1px border, accent border on focus, `--ink-faint` placeholder.
- **Error banner** `.auth-error`: danger-light bg, danger text, `#f5c6c2` border. Rendered with `{% if error %}`.
- **Cards** `.auth-card`, `.feature-card`: white, 1px border, `--radius-md`, 2rem padding.
- **Badge / pill** `.hero-badge`: accent-light bg, accent text, uppercase 0.75rem, radius 999px.
- **Category bars** `.mock-bar-row` grid `80px 1fr 60px`, `.mock-bar-track` 6px with `--border-soft`, `.mock-bar` fill. A good pattern for category breakdowns.
- **Sections** `.features` (paper-warm band with top/bottom border, 5rem padding), `.cta-section` (centred, 6rem padding).
- **Footer**: ink bg, amber brand icon.

## Layout and spacing

- Content is centred in `max-width: var(--max-width)` with `padding: 0 2rem` (1rem on mobile).
- Section vertical padding is 3–6rem. Card padding is 2rem (1.25rem on mobile).
- Gaps: 0.5 / 0.75 / 1 / 1.5 / 2 / 4rem.
- `.main-content` min-height is `calc(100vh - 60px - 100px)`.

## Breakpoints

```css
@media (max-width: 900px) { /* grids → 1 column, hide decorative visuals */ }
@media (max-width: 600px) { /* tighter padding, hide secondary nav links */ }
```

## Motion

Use `transition: <prop> 0.2s` for hover and focus, and `0.6s ease` for bar widths. Nothing bouncy. Respect `prefers-reduced-motion` when adding anything beyond colour transitions.

## Logged-in navigation

`base.html` currently only has logged-out links (Sign in / Get started). App pages will need a logged-in variant (Dashboard, Add expense, Profile, Log out). When a design needs it, propose a `{% if session.get('user_id') %}` branch in `base.html` rather than a second navbar.