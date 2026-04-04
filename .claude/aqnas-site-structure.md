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

Fixed top nav (`.nav` component class — `position: fixed`, `z-index: 100`).
Semi-transparent obsidian background with backdrop blur.
- Left: arch/anvil SVG logo (links to `#` / top of page)
- Right: three links → The Gap / The Forge / The Strike
- Active state: `is-active` class set via IntersectionObserver in `static/main.js`

Active link class: `.nav-link.is-active` (Alabaster text + Cinnabar bottom border)

## Hero section

Full viewport height (`.hero` component class). Centered content:
1. Logo mark SVG (larger version, `w-20 h-auto mb-md lg:w-[100px]`)
2. AQNAS wordmark (`<h1>` with Tailwind utilities for responsive sizing)
3. Tagline: "Notice the gap. Forge solutions. Strike." (line-broken)
4. `<hr>` — Cinnabar horizontal rule (`w-12 h-[3px] bg-cinnabar border-none`)
5. Scroll hint link (`.hero-scroll-hint` component class) → scrolls to `#gap`

Do not modify the hero tagline. It is brand copy.

## Problem card structure

Every problem card uses the `.problem-card` component class with Tailwind utilities for children:

```html
<article class="problem-card">
  <h3 class="font-heading text-[clamp(1.25rem,2.5vw,1.5rem)] font-bold text-obsidian mb-2 normal-case tracking-normal leading-[1.4]">{{ problem.title }}</h3>
  <p class="text-[1.0625rem] text-obsidian leading-normal font-medium">{{ problem.tagline }}</p>
  <hr class="w-8 h-0.5 bg-cinnabar border-none my-sm" />
  <p class="text-[0.9375rem] text-slate leading-[1.7]">{{ problem.story }}</p>
</article>
```

Cards start `opacity: 0; transform: translateY(20px)` and reveal via
IntersectionObserver adding `.is-visible` (staggered with `transitionDelay`).

## Section structure

```html
<section id="[gap|forge|strike]" class="section">
  <div class="text-center mb-lg">
    <p class="text-xs tracking-[0.2em] uppercase text-cinnabar font-heading font-bold mb-xs">The [Gap|Forge|Strike]</p>
    <h2 class="text-[clamp(1.5rem,3vw,2rem)] text-obsidian font-heading font-bold uppercase tracking-[0.08em] leading-[1.2]">[Section heading]</h2>
  </div>
  <div class="grid grid-cols-1 gap-md flex-1 content-center w-full">
    <!-- cards or empty state -->
  </div>
</section>
```

Empty state text (use exactly — brand copy):
- Gap: "No problems spotted yet. We're watching."
- Forge: "Nothing on the anvil. The fire is lit and waiting."
- Strike: "Nothing shipped yet. Strikes that matter take time to land."

## CSS architecture

Tailwind CSS v4 with `@theme` in `app/static/src/input.css`. Compiled output
(`app/static/style.css`) is gitignored — built by `run.sh` (watch) and `deploy.sh` (minified).

### Brand colors (use as Tailwind utilities like `bg-obsidian`, `text-cinnabar`)

```css
--color-obsidian:      #0F172A   /* dark background */
--color-cinnabar:      #E34234   /* accent — max 15% of layout */
--color-alabaster:     #F8FAFC   /* light text / light background */
--color-alabaster-dim: #F1F5F9   /* subtle background */
--color-slate:         #94A3B8   /* muted text */
--color-slate-mid:     #64748B   /* medium text */
--color-surface-dark:  #1E293B   /* dark surface */
--color-border:        #E2E8F0   /* light border */
--color-border-dark:   #334155   /* dark border */
```

Font stacks: `--font-heading: 'Space Grotesk'`, `--font-body: 'Inter'`

### Component classes (extracted at >10 utility classes)

Public: `.nav`, `.nav-link`, `.hero`, `.hero-scroll-hint`, `.section`, `.problem-card`
Admin: `.admin-input`, `.admin-btn`, `.admin-column-label`, `.admin-card`, `.admin-delete-btn`
SortableJS: `.sortable-ghost`, `.sortable-drag`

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
├── src/
│   └── input.css                   — Tailwind v4 source (@theme, @layer components)
├── style.css                       — compiled output (gitignored, built at runtime)
├── main.js                         — nav, scroll reveal, section observer
├── admin.js                        — SortableJS, HTMX wiring, empty states
├── icons/
│   └── logo-dark-bg.svg            — arch/anvil mark (Alabaster arch, for dark bg)
├── favicon.svg                     — arch/anvil mark (Obsidian arch, for light bg)
├── og-image.png
└── vendor/
    └── Sortable.min.js
```
