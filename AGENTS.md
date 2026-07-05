# aqnas.xyz — Codex instructions

## Core principles

- **Brand naming is fixed:** The Gap (#gap), The Forge (#forge), The Strike (#strike) — never rename in code or copy.
- **Cinnabar ≤ 15%:** Accent color must never exceed 15% of any layout. Enforce in every template.
- **FastAPI + Tailwind v4 + Alpine.js + HTMX:** Stack is Oracle Cloud Ubuntu 24.04, SQLite, Caddy.

## Site structure

Cards show title, tagline, divider, story — all dynamic from database.
`base.jinja2` composes pages via `{% include %}` of partials, with `{% block content %}` for sections.

## CSS conventions

- Tailwind v4 with `@theme` in `app/static/src/input.css`. Output (`style.css`) is tracked in the repo — rebuild with `tailwindcss --input app/static/src/input.css --output app/static/style.css --minify` before committing when `input.css` changes.
- Dev: `./run.sh` (Tailwind watcher + uvicorn).
- Components > 10 utility classes → extract to `@layer components` in `input.css`.
- Current component classes: `.nav`, `.hero`, `.problem-card`, `.admin-*`, `.sortable-ghost`, `.sortable-drag`.

## Frontend

- Alpine.js: `nav` (IntersectionObserver, smooth scroll, hash sync) + `reveal` (scroll entrance). Registered in `partials/alpine_init.jinja2`.
- Admin: SortableJS (`admin.js`) + HTMX. JS targets IDs/data attributes, not utility classes.
- No standalone public JS file.

## Database (`app/models.py`)

- SQLite, WAL mode. Production: `/opt/aqnas-xyz/data/app.db`. Local: `./app.db`.
- Tables: `problem` (gap/forge/strike), `vote` (per-IP unique), `submission`.
- Seed: two starter cards on first empty startup. Migrations: manual.

## Deploy

Push to `main` → GitHub Actions SSHes as `deploy` → runs `deploy/run.sh` (5 steps: fetch+reset, `uv sync --frozen --no-dev`, Caddy sync+reload, service restart, health check).

## Server

- **Users:** `aqnas-xyz` (app, no sudo), `deploy` (CI, limited sudo), `ubuntu` (manual admin).
- **Sandboxing:** `NoNewPrivileges=true`, `ProtectSystem=strict`, `ProtectHome=true`, `PrivateTmp=true`, `ReadWritePaths=/opt/aqnas-xyz/data`.
- Backups every 6h: SQLite `.backup`, integrity check, rclone sync, prune > 7 days.

## Auth & security

- Admin: HTTP Basic Auth (password only, min 8 chars, brute-force lockout 10×/5min → 15min lock). Mutating routes require `HX-Request: true` (CSRF).
- Rate limits: `/submit` 5/IP/hr, `/problems/{id}/vote` 20/IP/min, `/admin/*` 60/IP/min.
- Secrets (`.env`, `app.db`, backups) — never in git.
