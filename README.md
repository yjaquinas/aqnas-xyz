# AQNAS

Notice the gap. Forge solutions. Strike.

AQNAS finds real-world frustrations and builds focused solutions for them. No meetings. No hand-holding. Problems in, solutions out.

Website: https://aqnas.xyz

## How it works

The site tracks work across three stages:

- **The Gap** — problems we're looking at right now
- **The Forge** — solutions being built
- **The Strike** — problems solved and shipped

## Run locally

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```sh
export ADMIN_PASSWORD="your-password-at-least-8-characters"
sh run.sh
```

Starts a FastAPI dev server (uvicorn --reload) at `localhost:8000`.

## Admin

Kanban board at `/admin/board` (HTTP Basic Auth). Drag cards between Gap / Forge / Strike columns. Create and delete cards from the board.

## Tech

FastAPI + Jinja2 + HTMX + SortableJS, SQLite WAL, deployed on Oracle Cloud Ubuntu 24.04.

- `app/` — self-contained package (routes, templates, static, database)
- `infra/` — Caddyfile, systemd unit, backup and hardening scripts
- `deploy.sh` — production deploy (called by GitHub Actions on push to main)
