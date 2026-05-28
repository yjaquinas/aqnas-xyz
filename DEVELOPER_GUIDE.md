# Developer Guide — aqnas.xyz

How the infrastructure works, how to develop locally, and what to do when things break.

---

## 1. Repo structure

```
aqnas-xyz/
├── app/                       # FastAPI application (self-contained)
│   ├── main.py                # App factory, routes, lifespan hook
│   ├── models.py              # SQLModel tables: Problem, Vote, Submission
│   ├── database.py            # SQLite engine, pragmas, session factory, seed data
│   ├── auth.py                # Admin HTTP Basic Auth with brute-force lockout
│   ├── rate_limit.py          # slowapi rate limiting (per-IP via X-Real-IP)
│   ├── initialize.py          # Startup orchestrator
│   ├── templating.py          # Jinja2 config
│   ├── routes/admin.py        # Admin CRUD routes (Kanban board)
│   ├── static/                # CSS, JS, images, vendor libs
│   │   ├── src/input.css      # Tailwind v4 source (style.css is gitignored, built at runtime)
│   │   ├── admin.js           # SortableJS drag-and-drop, HTMX wiring
│   │   └── vendor/            # Third-party JS (Sortable.min.js)
│   └── templates/
│       ├── base.jinja2        # Shell: includes partials, defines blocks
│       ├── partials/          # nav, hero, head_meta, alpine_init, problem_card, section
│       ├── pages/             # index.jinja2
│       └── admin/             # board.jinja2, partials/board_card.jinja2
├── infra/                     # Server config and operational scripts
│   ├── aqnas-xyz.caddy        # Per-site Caddy config: TLS, headers, static files
│   ├── aqnas-xyz.service      # systemd unit (uvicorn, sandboxed)
│   ├── harden.sh              # VM hardening: UFW, fail2ban, SSH, auto-updates
│   ├── backup.sh              # SQLite .backup + integrity check + rclone
│   ├── backup-cron            # /etc/cron.d schedule: every 6h
│   └── orbstack-staging.sh    # Local staging container setup
├── deploy/
│   └── run.sh                 # Deploy entry point — called by GitHub Actions (sg+fetch+reset, uv sync, tailwind, caddy sync, restart, health check)
├── .github/workflows/
│   └── deploy.yml             # Thin SSH shell that calls deploy/run.sh
├── run.sh                     # Local dev server (Tailwind watcher + uvicorn)
├── CLAUDE.md                  # Project-level Claude Code context
├── DEVELOPER_GUIDE.md         # This file
├── pyproject.toml
└── uv.lock
```

### Infra file locations on server

| Repo file | Server location |
|-----------|----------------|
| `infra/aqnas-xyz.caddy` | `/etc/caddy/conf.d/aqnas-xyz.caddy` |
| `infra/aqnas-xyz.service` | `/etc/systemd/system/aqnas-xyz.service` |
| `infra/backup-cron` | `/etc/cron.d/aqnas-xyz-backup` |
| `infra/harden.sh` | Run once directly (`sudo ./harden.sh`) |
| `deploy/run.sh` | Lives in repo at `/opt/aqnas-xyz/aqnas-xyz/deploy/run.sh`; called by GitHub Actions via SSH |

---

## 2. Server users

| User | Purpose | Scope |
|------|---------|-------|
| `aqnas-xyz` | Runs the app via systemd | Owns `/opt/aqnas-xyz/aqnas-xyz/` (repo), `/opt/aqnas-xyz/data/`, `/opt/aqnas-xyz/backups/`. No sudo, no login shell. |
| `deploy` | GitHub Actions deploys | In `aqnas-xyz` group (group-write to repo via setgid). Sudoers wildcards: `systemctl restart *`, `systemctl reload caddy`, `systemctl status *`, `cp /opt/*/?*/infra/*.caddy /etc/caddy/conf.d/*.caddy`. No `.env` read access (`.env` is mode 600 owned by service user). |
| `ubuntu` | Manual admin (you) | Full sudo. Nothing automated uses this user. |

Blast radius containment: app exploit = trapped in `aqnas-xyz` (no sudo, `NoNewPrivileges=true`). Deploy key leak = can push code but can't read `.env` or escalate. See the studio's `deploy-procedure` skill at `~/.claude/skills/deploy-procedure/SKILL.md` for the full ownership model and `safe.directory` exceptions for both `deploy` and `aqnas-xyz` users.

### systemd sandboxing (`infra/aqnas-xyz.service`)

`NoNewPrivileges=true`, `ProtectSystem=strict`, `ProtectHome=true`, `PrivateTmp=true`, `ReadWritePaths=/opt/aqnas-xyz/data`.

---

## 3. Deploy flow

Push to `main` → GitHub Actions SSHes into the production host as `deploy` → runs `bash deploy/run.sh` in this repo.

The workflow itself is a thin SSH one-liner. All deploy logic lives in `deploy/run.sh`, which runs six steps:

1. `sg "aqnas-xyz" -c "git fetch origin main && git reset --hard origin/main"` — `sg` activates the `aqnas-xyz` group so git's internal file writes land with consistent group ownership; `reset --hard` ensures the server is reproducible from origin/main (any server-side divergence is discarded).
2. `uv sync --frozen --no-dev` — honors `uv.lock`; skips dev deps in production.
3. Auto-install `tailwindcss` standalone CLI if not on PATH (detects aarch64/x86_64, downloads from GitHub releases), then `tailwindcss --input app/static/src/input.css --output app/static/style.css --minify`. Skipped entirely if `input.css` is missing (non-Tailwind projects).
4. Caddy config sync: if `infra/aqnas-xyz.caddy` differs from `/etc/caddy/conf.d/aqnas-xyz.caddy`, copies via `sudo cp` and `sudo systemctl reload caddy`. Sudoers wildcard `cp /opt/*/?*/infra/*.caddy /etc/caddy/conf.d/*.caddy` (installed by studio's `init-server.sh`) makes this passwordless.
5. `sudo systemctl restart aqnas-xyz`
6. Health check: curls `http://127.0.0.1:8011/health` up to 5 times (2s intervals). Fails if no HTTP 200.

Concurrency: second deploy waits for first (never cancels). Job timeout: 5 minutes.

GitHub secrets required:
- `SSH_HOST` — production host IP or DNS
- `SSH_PRIVATE_KEY` — deploy user's SSH private key (paste contents including the `-----BEGIN`/`-----END` markers)

---

## 4. Architecture

```
Internet → Cloudflare DNS → Oracle Cloud VM (Ubuntu 24.04 Arm)
  ├── Caddy (80/443, auto TLS)
  │   ├── /static/* → file_server from /opt/aqnas-xyz/aqnas-xyz/app/static/
  │   ├── /* → reverse_proxy 127.0.0.1:8011 (sets X-Real-IP)
  │   └── www.aqnas.xyz → 301 → aqnas.xyz
  ├── uvicorn (2 workers, systemd as aqnas-xyz user)
  │   ├── / — public Gap/Forge/Strike board
  │   ├── /health — {"status": "ok"}
  │   └── /admin/* — HTTP Basic Auth Kanban board
  └── SQLite WAL → /opt/aqnas-xyz/data/app.db
```

### Network security

- Ingress: ports 22, 80, 443 only (Oracle Cloud security list + UFW)
- fail2ban: 3 SSH failures in 10 min → 1 hour ban
- SSH: key-based only, `PermitRootLogin prohibit-password`
- Unattended security upgrades enabled (no auto-reboot)

### Security headers (Caddy)

CSP (`default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://unpkg.com https://static.cloudflareinsights.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; connect-src 'self' https://cloudflareinsights.com; object-src 'none'; base-uri 'self'; form-action 'self'`), HSTS (1 year, preload), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, Server header removed.

---

## 5. CSS architecture

Tailwind CSS v4 with `@theme` in `app/static/src/input.css`. The compiled output
(`app/static/style.css`) is gitignored and built at runtime:

- **Dev:** `run.sh` spawns `tailwindcss --watch` in background alongside uvicorn
- **Prod:** `deploy/run.sh` runs `tailwindcss --minify` before restarting the service

### Build pipeline

```
app/static/src/input.css  →  tailwindcss CLI  →  app/static/style.css (gitignored)
```

`input.css` uses three Tailwind v4 directives:
- `@import "tailwindcss"` — pulls in the framework
- `@source "../../templates/**/*.jinja2"` and `@source "../../static/*.js"` — tells Tailwind which files to scan for utility classes
- `@theme { ... }` — defines brand colors, fonts, spacing, and radius

### Component extraction convention

When a single element exceeds ~10 Tailwind utility classes, extract it to a named class in `@layer components` inside `input.css`. Current component classes:

| Class | Purpose |
|-------|---------|
| `.nav` | Fixed header bar with backdrop blur |
| `.nav-link` | Navigation link with hover/active states |
| `.hero` | Full-screen centered hero layout |
| `.hero-scroll-hint` | Absolute-positioned scroll indicator |
| `.section` | Full-height Gap/Forge/Strike section |
| `.problem-card` | Problem card with entrance animation |
| `.admin-input` | Shared input/textarea styling |
| `.admin-btn` | Admin action button |
| `.admin-column-label` | Kanban column header |
| `.admin-card` | Draggable admin card |
| `.admin-delete-btn` | Card delete button |
| `.sortable-ghost` / `.sortable-drag` | SortableJS drag states |

### Frontend interactivity

Public interactivity uses two Alpine.js components registered in `partials/alpine_init.jinja2`:
- `nav` — active section tracking (IntersectionObserver), smooth scrolling, URL hash sync
- `reveal` — entrance animation on scroll (used by problem cards)

Nav markup with `x-data="nav"` lives in `partials/nav.jinja2`.
No standalone public JS file. Admin board uses SortableJS (`admin.js`).

### JS-targeted elements

Admin JavaScript targets elements via IDs and data attributes — not raw utility classes:

| Selector | File | Purpose |
|----------|------|---------|
| `[data-status]` | admin.js | Column identification |
| `#gap-cards`, `#forge-cards`, `#strike-cards` | admin.js | SortableJS containers |
| `[data-empty]` | admin.js | Empty state visibility toggle |

---

## 6. Database

- **Production:** `/opt/aqnas-xyz/data/app.db` (via `DATABASE_URL` env var)
- **Local dev:** `./app.db` in working directory (default)

### Pragmas (set on every connection)

WAL mode, 5s busy timeout, 1000-page autocheckpoint, 64 MiB journal limit, foreign keys ON.

### Schema (`app/models.py`)

- **`problem`** — `id`, `title` (120), `tagline` (200), `story`, `status` (gap/forge/strike), `sort_order`, `vote_count`, `created_at`
- **`vote`** — `id`, `problem_id` (FK), `ip_address`, `created_at`. Unique on `(problem_id, ip_address)`.
- **`submission`** — `id`, `description`, `email` (optional), `created_at`, `reviewed`

Seeding: on first startup, if `problem` is empty, two starter cards are inserted. Migrations: manual (Alembic planned).

---

## 7. Backups

Every 6 hours via cron (`infra/backup-cron`, runs as `aqnas-xyz`):

1. SQLite `.backup` (WAL-safe snapshot)
2. `PRAGMA integrity_check` on backup (deletes if corrupt)
3. `rclone` sync to remote (if configured, backups < 48h old)
4. Prune local backups > 7 days

Files: `/opt/aqnas-xyz/backups/app-YYYYMMDDHHMM.db`. Log: `/var/log/aqnas-xyz-backup.log`.

---

## 8. Local development

### Quick start

```bash
./run.sh    # Tailwind watcher (background) + uvicorn --reload on :8000
```

No `.env` needed. Database auto-created with seed data.

### Full staging (with Caddy)

```bash
sudo systemctl start caddy
sudo systemctl start aqnas-xyz
```

### Environment

OrbStack Ubuntu 24.04 (`aqnas-dev`). Setup: `infra/orbstack-staging.sh` creates users, directories, installs packages, symlinks repo to `/opt/aqnas-xyz/aqnas-xyz`.

---

## 9. Monitoring and break-glass

### Monitoring

- **UptimeRobot:** up/down on `https://aqnas.xyz`
- **Health:** `GET /health` → `{"status": "ok"}`
- **App logs:** `journalctl -u aqnas-xyz -f`
- **Caddy logs:** `/var/log/caddy/aqnas-xyz-access.log` (50 MiB rotation, 5 files, 7 days)
- **Backup logs:** `/var/log/aqnas-xyz-backup.log`
- **Studio-wide status:** `studio-status` from local studio root (Layer 0 status query — see studio's `infrastructure/server/scripts/README.md`)

### Break-glass (can't SSH in)

1. Oracle Cloud Console → Compute → Instances → select VM
2. Console Connection → Launch Cloud Shell Connection (serial console)
3. Log in as `ubuntu`, fix the issue

Serial console bypasses the network entirely.

---

## Appendix: Secrets and auth

### Secrets

| Secret | Location | Used by |
|--------|----------|---------|
| `ADMIN_PASSWORD` | `/opt/aqnas-xyz/.env` (prod) | `aqnas-xyz.service` → `app/auth.py` |
| `SSH_HOST` | GitHub repo secret | `deploy.yml` — production host IP/DNS |
| `SSH_PRIVATE_KEY` | GitHub repo secret | `deploy.yml` — SSH key for `deploy` user |

**Not in git:** `.env`, `app.db`, backup files, secret values.

### Rate limiting

| Endpoint | Limit |
|----------|-------|
| `POST /submit` | 5/IP/hour |
| `POST /problems/{id}/vote` | 20/IP/min |
| `/admin/*` | 60/IP/min |

### Admin auth

HTTP Basic Auth (password only, username ignored). Min 8 chars or app won't start. Brute-force lockout: 10 failures in 5 min → locked 15 min. Constant-time comparison. Mutating routes require `HX-Request: true` header (CSRF check).
