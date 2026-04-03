# Developer Guide — aqnas.xyz

This guide explains how the aqnas.xyz infrastructure is organized, why each
decision was made, and what the day-to-day development workflow looks like.
It is written for any developer who needs to understand, maintain, or extend
the project.

---

## 1. Repo structure

```
aqnas/
├── app/                          # Self-contained FastAPI application
│   ├── main.py                   # App factory, routes, lifespan hook
│   ├── models.py                 # SQLModel tables: Problem, Vote, Submission
│   ├── database.py               # SQLite engine, pragmas, session factory, seed data
│   ├── auth.py                   # Admin HTTP Basic Auth with brute-force lockout
│   ├── rate_limit.py             # slowapi rate limiting (per-IP via X-Real-IP)
│   ├── initialize.py             # Startup orchestrator: validate password, init DB, seed
│   ├── templating.py             # Jinja2 template engine configuration
│   ├── routes/
│   │   └── admin.py              # Admin CRUD routes (Kanban board)
│   ├── static/                   # CSS, JS, images, vendor libs
│   │   ├── style.css             # Main stylesheet (CSS custom properties)
│   │   ├── main.js               # Client-side JS (scroll, nav, observers)
│   │   ├── admin.css             # Admin board styles
│   │   ├── admin.js              # Admin board JS (Sortable drag-and-drop)
│   │   ├── favicon.svg           # Logo mark (light background variant)
│   │   ├── og-image.png          # Open Graph social preview image
│   │   ├── icons/
│   │   │   └── logo-dark-bg.svg  # Logo mark (dark background variant)
│   │   └── vendor/
│   │       └── Sortable.min.js   # SortableJS for admin drag-and-drop
│   └── templates/                # Jinja2 templates
│       ├── base.jinja2           # Base layout (nav, hero, footer)
│       ├── pages/
│       │   └── index.jinja2      # Public page: Gap, Forge, Strike sections
│       ├── partials/
│       │   ├── problem_card.jinja2  # Single problem card partial
│       │   └── section.jinja2       # Section partial (gap/forge/strike)
│       └── admin/
│           ├── board.jinja2         # Admin Kanban board page
│           └── partials/
│               └── board_card.jinja2  # Admin board card partial
├── infra/                        # Server-side configuration (not app code)
│   ├── Caddyfile                 # Reverse proxy config: TLS, security headers, static files
│   ├── aqnas-web.service         # systemd unit: runs uvicorn as aqnas user with sandboxing
│   ├── harden.sh                 # VM hardening: UFW, fail2ban, SSH lockdown, unattended-upgrades
│   ├── backup.sh                 # SQLite .backup + integrity check + rclone to remote
│   ├── backup-cron               # /etc/cron.d schedule: every 6 hours as aqnas user
│   └── orbstack-staging.sh       # Sets up local OrbStack container to mirror production layout
├── .github/workflows/
│   └── deploy.yml                # GitHub Actions: SSH deploy on push to main
├── deploy.sh                     # Deploy script: git pull → uv sync → restart → health check
├── run.sh                        # Local dev server: sets fallback ADMIN_PASSWORD, runs uvicorn --reload
├── pyproject.toml                # Python project metadata and dependencies (managed by uv)
└── uv.lock                      # Locked dependency versions
```

### Where each infra file gets installed on the server

| Repo file | Server location | Installed by |
|-----------|----------------|--------------|
| `infra/Caddyfile` | `/etc/caddy/Caddyfile` | Manual copy or `orbstack-staging.sh` |
| `infra/aqnas-web.service` | `/etc/systemd/system/aqnas-web.service` | Manual copy or `orbstack-staging.sh` |
| `infra/backup-cron` | `/etc/cron.d/aqnas-backup` | Manual copy or `orbstack-staging.sh` |
| `infra/harden.sh` | Run once on the server (`sudo ./harden.sh`) | Not installed — executed directly |
| `infra/backup.sh` | Called by the cron job at `/opt/aqnas/infra/backup.sh` | See note below |
| `deploy.sh` | `/opt/aqnas/deploy.sh` — called by GitHub Actions | Part of the repo at `/opt/aqnas/app/deploy.sh` |

**Note on backup.sh path:** The `backup-cron` file references `/opt/aqnas/infra/backup.sh`, but
the repo is cloned to `/opt/aqnas/app/`, which means the actual path on the server is
`/opt/aqnas/app/infra/backup.sh`. This is a known mismatch. On production, either a symlink
or a path adjustment is needed.

**Note on deploy.sh path:** Similarly, `deploy.yml` calls `/opt/aqnas/deploy.sh`, but the
repo is at `/opt/aqnas/app/`, so the file is at `/opt/aqnas/app/deploy.sh`. On the server,
this is resolved by the deploy user's setup (either a symlink or the PATH configuration).

---

## 2. Server user separation (principle of least privilege)

Three users exist on the production VM, each with a different scope:

| User | Purpose | Can do | Cannot do |
|------|---------|--------|-----------|
| `aqnas` | Runs the app via systemd | Read code at `/opt/aqnas/app/`, write to `/opt/aqnas/data/` and `/opt/aqnas/backups/` | Modify system files, sudo, install packages, log in interactively (shell is `/usr/sbin/nologin`) |
| `deploy` | Deploys code via GitHub Actions SSH | `git pull` in `/opt/aqnas/app/`, `uv sync`, `sudo systemctl restart aqnas-web` | Access the database directly, broad sudo, modify system configs |
| `ubuntu` | Manual admin access (you) | Full sudo for debugging and maintenance | Nothing automated uses this user |

### Why not just one user?

Blast radius containment. If the application is exploited, the attacker is trapped in the
`aqnas` user, which cannot modify system files, install packages, or escalate privileges
(the systemd unit enforces `NoNewPrivileges=true`). If the deploy SSH key leaks from GitHub,
the attacker can deploy code but cannot read the database file or pivot to root — the `deploy`
user only has permission to run `sudo systemctl restart aqnas-web`, not arbitrary sudo commands.

### systemd sandboxing (from `infra/aqnas-web.service`)

The `aqnas-web.service` unit applies these restrictions to the application process:

- `NoNewPrivileges=true` — the process cannot gain new privileges via setuid/setgid
- `ProtectSystem=strict` — the entire filesystem is read-only except explicitly allowed paths
- `ProtectHome=true` — `/home`, `/root`, and `/run/user` are inaccessible
- `PrivateTmp=true` — the process gets its own `/tmp` that other processes cannot see
- `ReadWritePaths=/opt/aqnas/data` — the only writable directory (where `app.db` lives)

---

## 3. Deploy flow

When you push to `main`, the following happens automatically:

### Step by step

1. **GitHub Actions triggers** — `.github/workflows/deploy.yml` fires on any push to the
   `main` branch.

2. **Actions SSHs into the VM** — Uses `appleboy/ssh-action@v1` to connect to the Oracle
   Cloud VM as the `deploy` user. The connection details come from GitHub repo secrets:
   - `SERVER_HOST` — the VM's public IP address
   - `DEPLOY_KEY` — the SSH private key for the `deploy` user

3. **`deploy.sh` runs on the server** — The action executes `/opt/aqnas/deploy.sh`, which
   performs four steps:
   - `git pull origin main` — pulls the latest code into `/opt/aqnas/app/`
   - `uv sync --frozen` — installs/updates Python dependencies from the lockfile
   - `sudo systemctl restart aqnas-web` — restarts the FastAPI application
   - Health check loop — curls `http://127.0.0.1:8000/health` up to 5 times (2-second
     intervals, 10-second timeout per attempt). If it never gets HTTP 200, the deploy
     is marked as failed and diagnostic commands are printed.

4. **systemd starts the app as `aqnas`** — The `aqnas-web.service` unit runs:
   ```
   /opt/aqnas/app/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
   ```
   The app binds only to localhost. The `.env` file at `/opt/aqnas/.env` is loaded via
   `EnvironmentFile=` in the systemd unit, providing `ADMIN_PASSWORD` to the process.

5. **Caddy reverse-proxies requests** — Caddy listens on ports 80 and 443, terminates
   TLS (automatic via Let's Encrypt), and forwards requests to `127.0.0.1:8000`. Static
   files under `/static/*` are served directly by Caddy, bypassing FastAPI entirely.

### Concurrency guard

The `deploy.yml` uses a concurrency group named `production-deploy` with
`cancel-in-progress: false`. This means if you push twice in quick succession, the second
deploy waits for the first to finish — it never cancels a running deploy.

### Job timeout

The entire deploy job has a `timeout-minutes: 5` limit. The SSH command itself has a
`command_timeout: 3m` limit. If either is exceeded, the job fails.

---

## 4. Server architecture

```
Internet → Cloudflare DNS → Oracle Cloud VM (Ubuntu 24.04 Arm)
                              ├── Caddy (ports 80/443, auto TLS via Let's Encrypt)
                              │   ├── /static/* → file_server from /opt/aqnas/app/app/static/
                              │   ├── /* → reverse_proxy 127.0.0.1:8000
                              │   │         (sets X-Real-IP header for rate limiting)
                              │   ├── www.aqnas.xyz → 301 redirect to aqnas.xyz
                              │   ├── Security headers: CSP, HSTS, X-Frame-Options, etc.
                              │   ├── Gzip compression enabled
                              │   └── Access logs → /var/log/caddy/aqnas-access.log
                              │         (50 MiB rotation, 5 files kept, 7-day retention)
                              ├── uvicorn (2 workers, systemd-managed as aqnas user)
                              │   └── FastAPI app (app.main:app)
                              │       ├── / — public page (Gap/Forge/Strike board)
                              │       ├── /health — returns {"status": "ok"}
                              │       └── /admin/* — HTTP Basic Auth protected Kanban board
                              └── SQLite WAL → /opt/aqnas/data/app.db
```

### Network security

- **Oracle Cloud security list:** Only TCP ports 22 (SSH), 80 (HTTP), and 443 (HTTPS) are
  open for ingress.
- **UFW on the VM:** Same ports allowed as defense-in-depth (configured by `infra/harden.sh`).
  Default policy: deny incoming, allow outgoing.
- **fail2ban:** Protects SSH from brute force. After 3 failed attempts within 10 minutes,
  the IP is banned for 1 hour.
- **SSH:** Password authentication is disabled. Key-based authentication only.
  `PermitRootLogin` is set to `prohibit-password`.
- **Unattended upgrades:** Security patches are automatically installed. No automatic reboots.

### Caddy security headers (from `infra/Caddyfile`)

```
Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'self'; form-action 'self'
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Referrer-Policy: strict-origin-when-cross-origin
Strict-Transport-Security: max-age=31536000; includeSubDomains; preload
Server header: removed
```

---

## 5. Database

### Engine and location

- **Production:** `/opt/aqnas/data/app.db` — path set via `DATABASE_URL` environment
  variable in `infra/aqnas-web.service`
- **Local development:** `./app.db` in the working directory (the default when
  `DATABASE_URL` is not set, per `app/database.py`)

### SQLite pragmas (set on every connection in `app/database.py`)

| Pragma | Value | Why |
|--------|-------|-----|
| `journal_mode` | WAL | Concurrent readers alongside a single writer |
| `busy_timeout` | 5000 ms | Prevents immediate SQLITE_BUSY errors under write contention |
| `wal_autocheckpoint` | 1000 pages | Prevents unbounded WAL file growth |
| `journal_size_limit` | 64 MiB | Caps WAL file size on disk |
| `foreign_keys` | ON | Enforces referential integrity (e.g., Vote.problem_id → Problem.id) |

### Schema (from `app/models.py`)

Three tables:

- **`problem`** — The core entity. Fields: `id`, `title` (max 120), `tagline` (max 200),
  `story`, `status` (constrained to `gap`/`forge`/`strike` via CHECK), `sort_order`,
  `vote_count`, `created_at`. Status determines which section the card appears in.

- **`vote`** — One upvote per IP per problem. Fields: `id`, `problem_id` (FK to problem),
  `ip_address`, `created_at`. Uniqueness enforced by `UNIQUE(problem_id, ip_address)`.

- **`submission`** — Visitor-submitted problem suggestions. Fields: `id`, `description`,
  `email` (optional), `created_at`, `reviewed` (boolean).

### Concurrency

With 2 uvicorn workers, two processes can read the database concurrently. Writes serialize
through SQLite's WAL mode with a 5-second busy timeout. This is fine at the current traffic
scale.

### Migrations

Schema changes are currently handled manually. Alembic will be added when migrations become
frequent.

### Seeding

On first startup, if the `problem` table is empty, `app/database.py:seed_problems()` inserts
two starter problem cards ("The jargon wall" and "The price tag trap") with status `gap`.

---

## 6. Backup strategy

### Schedule

Every 6 hours via cron. The cron job is defined in `infra/backup-cron` and installed to
`/etc/cron.d/aqnas-backup` on the server. It runs as the `aqnas` user.

### What `infra/backup.sh` does

1. **Checks** that the source database exists at `/opt/aqnas/data/app.db`
2. **Creates a backup** using SQLite's `.backup` command — this is WAL-safe (it creates a
   consistent snapshot even while the application is writing)
3. **Verifies integrity** — runs `PRAGMA integrity_check` on the backup file. If it fails,
   the backup file is deleted and the script exits with an error
4. **Syncs to remote storage** — if `rclone` is installed, copies backups less than 48 hours
   old to `remote:aqnas-backups` (the rclone remote must be configured separately)
5. **Prunes local backups** — deletes local backup files older than 7 days

### File locations

- **Backup directory:** `/opt/aqnas/backups/`
- **Backup filenames:** `app-YYYYMMDDHHMM.db`
- **Log output:** `/var/log/aqnas-backup.log`
- **File permissions:** `umask 077` — backup files are readable only by the owner

---

## 7. Local development

### Environment

- **Container:** OrbStack Ubuntu 24.04 (`ubuntu-staging`), mirrors the production OS
- **Setup script:** `infra/orbstack-staging.sh` creates the `aqnas` user, directory
  structure (`/opt/aqnas/data`, `/opt/aqnas/backups`), symlinks `/opt/aqnas/app` to the host
  repo, installs Caddyfile and systemd unit, installs system packages (Python 3.12, Caddy,
  sqlite3, uv, rclone)

### Starting the dev server

```bash
./run.sh
```

This does two things:
1. Sets `ADMIN_PASSWORD` to a fallback value (`local-dev-password-minimum-32-characters-long`)
   if not already set in the environment
2. Runs `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`

The app is then available at `http://localhost:8000`.

### Database

Local development uses `./app.db` in the working directory (the default when the
`DATABASE_URL` environment variable is not set). The database is created automatically on
first startup, and seed data is inserted if the `problem` table is empty.

### Secrets

**No `.env` file is needed for local development.** The only secret is `ADMIN_PASSWORD`,
which `run.sh` sets to a default value. In production, this comes from `/opt/aqnas/.env`
loaded by the systemd unit's `EnvironmentFile=` directive.

### Full staging (with Caddy)

If you need to test the full Caddy-to-uvicorn stack locally:

```bash
sudo systemctl start caddy
sudo systemctl start aqnas-web
```

Note: Caddy TLS will not work locally (no valid domain). Use `http://localhost:8000` directly
for development.

---

## 8. Monitoring and break-glass procedures

### Monitoring

- **UptimeRobot:** Binary up/down monitoring of `https://aqnas.xyz`
- **Health endpoint:** `GET /health` returns `{"status": "ok"}` with HTTP 200 when the app
  is running. This is the same endpoint used by the post-deploy health check in `deploy.sh`.
- **Application logs:** `journalctl -u aqnas-web -f` on the server (follows the systemd
  journal for the aqnas-web service)
- **Caddy access logs:** `/var/log/caddy/aqnas-access.log` (rotated at 50 MiB, 5 files
  kept, 7-day retention)
- **Backup logs:** `/var/log/aqnas-backup.log` (appended by cron)

### Break-glass procedure

If you cannot SSH into the server (firewall misconfigured, SSH daemon crashed, key lost):

1. Log into the **Oracle Cloud Console** at https://cloud.oracle.com
2. Navigate to **Compute** → **Instances**
3. Select the aqnas VM instance
4. Click **Console Connection** → **Launch Cloud Shell Connection** (serial console)
5. Log in as the `ubuntu` user
6. Diagnose and fix the issue (e.g., `sudo ufw allow 22/tcp`, `sudo systemctl restart sshd`)

This serial console connection bypasses the network entirely — it works even if the VM's
firewall is completely locked down or the SSH daemon is not running.

---

## Appendix: Secrets and credentials

### Where secrets live

| Secret | Location | Used by |
|--------|----------|---------|
| `ADMIN_PASSWORD` | `/opt/aqnas/.env` on the production server | `aqnas-web.service` via `EnvironmentFile=` → `app/auth.py` |
| `SERVER_HOST` | GitHub repo secret (Settings → Secrets → Actions) | `.github/workflows/deploy.yml` — the VM's public IP |
| `DEPLOY_KEY` | GitHub repo secret (Settings → Secrets → Actions) | `.github/workflows/deploy.yml` — SSH private key for `deploy` user |
| `ADMIN_PASSWORD` (dev) | Set automatically by `run.sh` | Not a real secret — fallback value for local development |

### What is NOT committed to the repo

- `/opt/aqnas/.env` — exists only on the production server, never in git
- The actual values of `SERVER_HOST` and `DEPLOY_KEY` — stored only in GitHub's encrypted secrets
- `app.db` — the SQLite database file (created at runtime, not tracked)
- Backup files — stored in `/opt/aqnas/backups/` on the server and synced to rclone remote

### Rate limiting (from `app/rate_limit.py`)

Rate limits use the client's real IP address, extracted from the `X-Real-IP` header that
Caddy sets on proxied requests:

| Endpoint | Limit |
|----------|-------|
| `POST /submit` | 5 per IP per hour |
| `POST /problems/{id}/vote` | 20 per IP per minute |
| All `/admin/*` routes | 60 per IP per minute |

### Admin auth (from `app/auth.py`)

- HTTP Basic Auth — only the password matters (username is ignored in v1)
- Password must be at least 8 characters or the app refuses to start
- Brute-force lockout: after 10 failed attempts within 5 minutes, all admin auth is locked
  for 15 minutes
- Constant-time password comparison via `secrets.compare_digest`
- Mutating admin routes (POST, PATCH, DELETE) also require the `HX-Request: true` header
  as a lightweight CSRF check
