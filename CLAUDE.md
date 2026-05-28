# aqnas.xyz — Claude instructions

## What this project is

The main Aqnas website. Brand presence, public Problems Board (The Gap), and
the forge cycle made visible. FastAPI + Tailwind CSS v4 + Alpine.js + HTMX on Oracle Cloud
Ubuntu 24.04.

This project IS the Aqnas brand in operation — every decision here must reflect
the brand guide in ~/.claude/CLAUDE.md exactly.

## Current state

Live at: https://aqnas.xyz
Hosting: Oracle Cloud Ubuntu 24.04 (Arm)
Stack: FastAPI + uv + Uvicorn, Caddy (auto HTTPS), SQLite WAL
Repo: GitHub (aqnas-xyz)

Package layout: `app/` (self-contained — templates and static inside)
Dev: OrbStack `aqnas-dev` container, `./run.sh`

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
- `x-data="nav"` component registers via `Alpine.data()` — handles section tracking, smooth scrolling
- IntersectionObserver tracks which section is visible, updates `activeSection` and URL hash
Brand: arch/anvil SVG logo (links to top).
Links: The Gap / The Forge / The Strike — active state driven by Alpine reactive data.

## Logo mark (do not modify without brand-designer approval)

SVG arch/anvil mark. Used in nav (24x29px) and hero (larger).
Outer arch: Alabaster #F8FAFC
Strike bar: Cinnabar #E34234
Path: M 0 60 L 0 15 L 15 0 L 35 0 L 50 15 L 50 60 L 35 60 L 35 25 L 15 25 L 15 60 Z
Strike rect: x=20 y=35 width=10 height=25

On dark (Obsidian) backgrounds: use Alabaster arch, Cinnabar bar (current).
On light (Alabaster) backgrounds: use Obsidian arch, Cinnabar bar.

File: `app/static/icons/logo-dark-bg.svg` (dark bg variant), `app/static/favicon.svg` (light bg variant).

## CSS conventions

Tailwind CSS v4 with `@theme` in `app/static/src/input.css`. Compiled output
(`app/static/style.css`) is gitignored — built by `run.sh` (watch) and `deploy/run.sh` (minified).

Brand colors (use as Tailwind utilities like `bg-obsidian`, `text-cinnabar`):
--color-obsidian: #0F172A (dark background)
--color-cinnabar: #E34234 (accent)
--color-alabaster: #F8FAFC (light text / light background)
--color-alabaster-dim: #F1F5F9 (subtle background)
--color-slate: #94A3B8 (muted text)
--color-slate-mid: #64748B (medium text)
--color-surface-dark: #1E293B (dark surface)
--color-border: #E2E8F0 (light border)
--color-border-dark: #334155 (dark border)

Components exceeding 10 utility classes are extracted to `@layer components` in the
same file. See `.nav`, `.hero`, `.problem-card`, `.admin-*` patterns there.

## Events to track

Problem voted:   problem_voted    (info, no email)
Problem submitted: problem_submitted (info, action-required email)
Page viewed:     page_viewed_home (info, no email)
Section viewed:  section_viewed   (info, no email)
Admin action:    admin_status_changed (info, no email)

## Deployment

GitHub Actions (`.github/workflows/deploy.yml`):
  Push to main → SSH into production as `deploy` → runs `bash deploy/run.sh` in the repo at `/opt/aqnas-xyz/aqnas-xyz/`.

The workflow is a thin SSH shell; all deploy logic lives in `deploy/run.sh`. The script does:

1. `sg aqnas-xyz -c "git fetch origin main && git reset --hard origin/main"` — server is reproducible from origin/main, not source-of-truth itself
2. `uv sync --frozen --no-dev` — production skips dev deps
3. Auto-install `tailwindcss` standalone CLI if missing, then build `app/static/style.css --minify`
4. Sync `infra/aqnas-xyz.caddy` to `/etc/caddy/conf.d/aqnas-xyz.caddy` if changed (then `sudo systemctl reload caddy`)
5. `sudo systemctl restart aqnas-xyz`
6. Health check: `http://127.0.0.1:8011/health` × 5 retries × 2s

GitHub secrets: `SSH_HOST` (production IP), `SSH_PRIVATE_KEY` (deploy user's SSH key).

## Development workflow

Local: OrbStack `aqnas-dev` container
  Start: ./run.sh (uvicorn --reload)
  URL: http://localhost:8000

## Key constraints

- Cinnabar (accent) must not exceed 15% of any layout — enforce in every template
- Logo SVG is not modified without explicit brand-designer approval
- The Gap/Forge/Strike naming is fixed — do not rename sections in code or copy
- No "About" page, no "Services" page, no founder name/photo
- Submit form: no name required, email optional only
- No user accounts in v1 — vote deduplication by IP only

## Reference docs

Detailed specs live in `.claude/` agent docs:
- `.claude/aqnas-data-model.md` — schema, constraints, query patterns
- `.claude/aqnas-site-structure.md` — template tree, CSS vars, component patterns
- `.claude/aqnas-deploy-config.md` — server topology, systemd, Caddy, backups
