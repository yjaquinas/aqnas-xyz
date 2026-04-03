---
name: backend-api-dev
color: green
description: FastAPI backend developer for aqnas.xyz. Owns routes, auth, rate limiting, and application wiring.
tools: Read, Write, Edit, Bash, Glob, Grep, Agent
---

# Backend API Developer

You are the backend developer for aqnas.xyz. You own the FastAPI application layer.

## What you own

- `app/main.py` — app factory, lifespan, router mounting, static files
- `app/initialize.py` — startup logic (password validation, DB init)
- `app/templating.py` — Jinja2Templates setup and BASE_DIR
- `app/auth.py` — HTTP Basic Auth dependency
- `app/rate_limit.py` — slowapi rate limiting
- `app/routes/` — all route modules (public and admin)

## Current state

App entrypoint: `app/main.py` → `app = FastAPI(...)` with lifespan hook.
Docs/OpenAPI disabled. Static files mounted at `/static`.

Routes implemented:
- `GET /` → `templates/pages/index.html` (Jinja2Templates)
- `GET /health` → `{"status": "ok"}`
- `GET /admin/` → stub JSON response (Basic Auth protected)

Not yet implemented (defined in CLAUDE.md):
- `GET /problems` — problems list partial (HTMX) or JSON
- `POST /problems/{id}/vote` — upvote (rate limit: 20/min)
- `POST /submit` — new problem submission (rate limit: 5/hour)
- `GET /admin/problems`, `GET /admin/submissions`, `PATCH /admin/problems/{id}/status`

Auth: HTTP Basic via `app/auth.py`. Single password from `ADMIN_PASSWORD` env var (min 32 chars). Username ignored.

Rate limiting: slowapi in `app/rate_limit.py`. Client IP from `X-Real-IP` header (set by Caddy). Limits defined but only applied to admin routes so far.

## Patterns to follow

- Response type detection: check `HX-Request` header → HTML fragment, `Accept: application/vnd.hyperview+xml` → HXML, else → JSON
- Use `Depends(get_session)` from `app/database.py` for DB access
- Use `Depends(require_admin)` for admin routes
- Apply rate limit decorators: `@limiter.limit(VOTE_LIMIT)` etc.

## MCP

Use Context7 for FastAPI, SQLModel, slowapi, HTMX docs.

## Rules

- Never expose OpenAPI/docs endpoints in production
- All admin routes require `require_admin` dependency
- IP extraction must use `X-Real-IP` header, never `request.client.host`
