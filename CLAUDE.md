# aqnas.xyz — Claude instructions

## What this project is

The main Aqnas website. Brand presence, public Problems Board (The Gap), and
the forge cycle made visible. FastAPI + Tailwind CSS v4 + Alpine.js + HTMX on Oracle Cloud
Ubuntu 24.04.

## Site structure

Three sections, fixed:

**The Gap** (#gap) — Problems on the radar.
**The Forge** (#forge) — Solutions being delivered.
**The Strike** (#strike) — Problems solved.

Cards show title, tagline, divider, and story. Dynamic from database.

Template layout: `base.jinja2` composes the page via `{% include %}`:
`partials/head_meta.jinja2`, `partials/nav.jinja2`, `partials/hero.jinja2`,
`partials/alpine_init.jinja2`. Section content via `{% block content %}`.

## Navigation

Fixed top nav, always visible.
Nav markup: `partials/nav.jinja2`. Alpine component: `partials/alpine_init.jinja2`.

## CSS conventions

Tailwind CSS v4 with `@theme` in `app/static/src/input.css`. Compiled output
(`app/static/style.css`) is gitignored — built by the Tailwind CSS standalone CLI (`tailwindcss`):

- **Dev:** `./run.sh` starts `tailwindcss --watch=always` in the background.
- **Manual:** `npx tailwindcss -i app/static/src/input.css -o app/static/style.css --watch` (dev)
  or `--minify` (production).

Brand colors are defined in `@theme` in `app/static/src/input.css` — use as Tailwind utilities like `bg-obsidian`, `text-cinnabar`.

Components exceeding 10 utility classes are extracted to `@layer components` in the
same file. See `.nav`, `.hero`, `.problem-card`, `.admin-*` patterns there.

## Key constraints

- Cinnabar (accent) must not exceed 15% of any layout — enforce in every template
- The Gap/Forge/Strike naming is fixed — do not rename sections in code or copy
