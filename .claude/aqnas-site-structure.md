---
description: Apply when working on any aqnas.xyz template, frontend component, section layout, navigation, or user-facing copy. Provides the live site structure, section vocabulary, component patterns, and CSS variables for this project.
---

# aqnas.xyz site structure

## Three sections — fixed names, fixed order

The Hunt   → `id="hunt"`   Problems on the radar. Status: `hunt` in database.
The Forge  → `id="forge"`  Solutions in progress. Status: `forge` in database.
The Strike → `id="strike"` Problems solved. Status: `strike` in database.

These names are final. Do not rename, abbreviate, or paraphrase them in
templates, copy, routes, or database values.

## Navigation

Fixed top nav. Auto-hides on scroll down, reappears on scroll up.
- Left: arch/anvil SVG logo (links to `#` / top of page)
- Right: three links → The Hunt / The Forge / The Strike
- Active state: Cinnabar color on the link for currently visible section

Nav CSS class: `.nav` with `.is-visible` toggled by scroll behavior.
Active link class: `.nav__link.is-active`

## Hero section

Full viewport height. Centered content:
1. Logo mark SVG (larger version)
2. AQNAS wordmark (`<h1 class="hero__wordmark">`)
3. Tagline: "Hunt problems. Forge solutions. Land the strike."
4. `<hr class="hero__accent">` — Cinnabar horizontal rule (the one strike)
5. Scroll hint link

Do not modify the hero tagline. It is brand copy.

## Problem card structure

Every problem card follows this exact structure:

```html
<article class="problem-card">
  <h3 class="problem-card__title">{{ problem.title }}</h3>
  <p class="problem-card__tagline">{{ problem.tagline }}</p>
  <hr class="problem-card__divider">
  <p class="problem-card__story">{{ problem.story }}</p>
</article>
```

- Title: punchy, specific, named frustration ("The jargon wall")
- Tagline: cost or context in one line (Slate color, smaller)
- Divider: Slate `<hr>`
- Story: concrete scene paragraph, third person

## Section structure

```html
<section id="[hunt|forge|strike]" class="section">
  <div class="section__header">
    <p class="section__label">The [Hunt|Forge|Strike]</p>
    <h2 class="section__title">[Section heading]</h2>
  </div>
  <div class="section__grid">
    <!-- cards or empty state -->
  </div>
</section>
```

Empty state text (use exactly — brand copy):
- Forge: "Nothing on the anvil. The fire is lit and waiting."
- Strike: "Nothing shipped yet. Strikes that matter take time to land."

## CSS variables

```css
--bg:     #0F172A  /* Obsidian */
--fg:     #F8FAFC  /* Alabaster */
--accent: #E34234  /* Cinnabar — max 15% of layout */
--muted:  #94A3B8  /* Slate */
```

Use these variables. Never hardcode color hex values in templates.
In Tailwind: `bg-[var(--bg)]`, `text-[var(--accent)]`.

## Logo SVG (do not modify)

Used at two sizes:
- Nav: `width="24" height="29"`
- Hero: larger (set by CSS)

SVG path and rect are fixed. Any logo modifications require brand-designer approval.

## Current template files (static → migration target)

Current (static):
- `index.html` — single file, all three sections
- `style.css` — CSS custom properties + all styles
- `main.js` — nav active state, IntersectionObserver

Target (FastAPI migration):
- `templates/base.jinja2` — base layout
- `templates/pages/index.jinja2` — full page
- `templates/partials/*.jinja2` — fragments for HTMX
