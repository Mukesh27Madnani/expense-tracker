# Icons in Spendly

## Current state
The app uses Unicode glyphs as icons: `◈` (brand), `₹`, `◎`, `◷`. Keep `◈` as the brand mark. It is part of the identity.

## Approach for new UI: inline SVG via a Jinja macro
Spendly has no build step and no icon font, so use **inline SVG** with Lucide-style 24×24 stroke icons (Lucide is ISC-licensed). Inline SVG inherits `currentColor`, scales with font size, needs no network request, and can be made accessible.

Create `templates/partials/icons.html` once (or add to it if it exists):

```jinja
{% macro icon(name, size=20, label=None) -%}
<svg class="icon" width="{{ size }}" height="{{ size }}" viewBox="0 0 24 24"
     fill="none" stroke="currentColor" stroke-width="1.75"
     stroke-linecap="round" stroke-linejoin="round"
     {% if label %}role="img" aria-label="{{ label }}"{% else %}aria-hidden="true"{% endif %}>
  {%- if name == 'plus' -%}<path d="M12 5v14M5 12h14"/>
  {%- elif name == 'pencil' -%}<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>
  {%- elif name == 'trash-2' -%}<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><path d="M10 11v6M14 11v6"/>
  {# …add only the icons the design uses… #}
  {%- endif -%}
</svg>
{%- endmacro %}
```

Use it with `{% from "partials/icons.html" import icon %}` and then `{{ icon('plus') }}`.

CSS (add once):
```css
.icon { flex-shrink: 0; vertical-align: -0.2em; }
```

Rules:
- Use 1.75 stroke width and 20px by default. Use 16px inline with small text and 24px in empty states and feature tiles.
- Decorative icons next to text get `aria-hidden`. Icon-only buttons put `aria-label` on the **button**, not the svg.
- Only add the icons a design actually uses, so the macro stays small.
- Draw paths from the real Lucide icon of that name. Don't improvise shapes.

## Category → icon (Lucide names)

| Category | Icon | Why |
|---|---|---|
| Food | `utensils` | universal for meals |
| Transport | `bus` (or `car`) | Spendly's seed data uses metro/transit |
| Bills | `receipt` | a bill is a receipt |
| Health | `heart-pulse` | medical, not just "love" |
| Entertainment | `clapperboard` (or `ticket`) | movies/events |
| Shopping | `shopping-bag` | |
| Other | `circle-ellipsis` | neutral "more" |

Show category icons inside a 36–40px rounded tile (`--radius-sm` or `999px`) with the category's tint as the background and its colour as the stroke, so each category is recognisable at a glance.

## Action → icon

| Action | Icon |
|---|---|
| Add expense | `plus` |
| Edit | `pencil` |
| Delete | `trash-2` |
| Filter | `sliders-horizontal` |
| Search | `search` |
| Date / period | `calendar` |
| Previous / next month | `chevron-left` / `chevron-right` |
| Profile | `user` |
| Log out | `log-out` |
| Spending up / down | `trending-up` / `trending-down` |
| Empty state | `wallet` or `receipt` |
| Success / error | `circle-check` / `circle-alert` |

Icons support labels and never replace them. The exception is universally understood icon-only buttons (edit, delete, close) inside a row, and those must have `aria-label`.