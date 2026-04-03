---
description: Apply when working on any aqnas.xyz template, frontend component, section layout, navigation, or user-facing copy. Provides the live site structure, section vocabulary, component patterns, and CSS variables for this project.
---

# aqnas.xyz site structure

## Three sections — fixed names, fixed order

The Gap    → `id="gap"`    Problems on the radar. Status: `gap` in database.
The Forge  → `id="forge"`  Solutions in progress. Status: `forge` in database.
The Strike → `id="strike"` Problems solved. Status: `strike` in database.

These names are final. Do not rename, abbreviate, or paraphrase them in
templates, copy, routes, or database values.

## Navigation

Fixed top nav (`position: fixed`, `z-index: 100`). Semi-transparent obsidian
background with backdrop blur.
- Left: arch/anvil SVG logo (links to `#` / top of page)
- Right: three links → The Gap / The Forge / The Strike
- Active state: `is-active` class set via IntersectionObserver in `static/main.js`

Active link class: `.nav__link.is-active` (Alabaster text + Cinnabar bottom border)

## Hero section

Full viewport height. Centered content:
1. Logo mark SVG (larger version, `width` set by CSS)
2. AQNAS wordmark (`<h1 class="hero__wordmark">`)
3. Tagline: "Notice the gap. Forge solutions. Strike." (line-broken)
4. `<hr class="hero__accent">` — Cinnabar horizontal rule
5. Scroll hint link → scrolls to `#gap`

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

Cards start `opacity: 0; transform: translateY(20px)` and reveal via
IntersectionObserver adding `.is-visible` (staggered with `transitionDelay`).

## Section structure

```html
<section id="[gap|forge|strike]" class="section">
  <div class="section__header">
    <p class="section__label">The [Gap|Forge|Strike]</p>
    <h2 class="section__title">[Section heading]</h2>
  </div>
  <div class="section__grid">
    <!-- cards or empty state -->
  </div>
</section>
```

Full-bleed background wrappers: `.section-wrap--gap` (Alabaster),
`.section-wrap--forge` (Obsidian, dark theme overrides), `.section-wrap--strike` (Alabaster-dim).

Empty state text (use exactly — brand copy):
- Forge: "Nothing on the anvil. The fire is lit and waiting."
- Strike: "Nothing shipped yet. Strikes that matter take time to land."

## CSS variables (actual names in `static/style.css`)

```css
--obsidian:     #0F172A   /* dark background */
--cinnabar:     #E34234   /* accent — max 15% of layout */
--alabaster:    #F8FAFC   /* light text / light background */
--slate:        #94A3B8   /* muted text */
--border:       #E2E8F0   /* card borders (light theme) */
--alabaster-dim: #F1F5F9  /* Strike section background */
--surface-dark: #1E293B   /* card background in dark sections */
--border-dark:  #334155   /* card borders in dark sections */
--slate-mid:    #64748B   /* empty state text */
```

Font stacks: `--font-heading: 'Space Grotesk'`, `--font-body: 'Inter'`

## Logo SVG (do not modify)

Used at two sizes:
- Nav: `width="24" height="29"`
- Hero: CSS-controlled (80px default, 100px at 1024px+)

SVG path and rect are fixed. Any logo modifications require brand-designer approval.

## Current template files

```
app/templates/
├── base.jinja2                     — layout (head, nav, hero, footer)
├── pages/
│   └── index.jinja2                — public page (extends base)
├── partials/
│   ├── section.jinja2              — parameterized section (Gap/Forge/Strike)
│   └── problem_card.jinja2         — single problem card
└── admin/
    ├── board.jinja2                — kanban board (standalone)
    └── partials/
        └── board_card.jinja2       — admin card with delete button

app/static/
├── icons/
│   └── logo-dark-bg.svg            — arch/anvil mark (Alabaster arch, for dark bg)
├── favicon.svg                     — arch/anvil mark (Obsidian arch, for light bg)
├── og-image.png
├── style.css
├── admin.css
├── main.js
├── admin.js
└── vendor/
    └── Sortable.min.js
```
