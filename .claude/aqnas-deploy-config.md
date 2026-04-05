---
description: Apply when working on deployment, server configuration, systemd, Caddy, DNS, OrbStack setup, or any infrastructure work for aqnas.xyz.
---

# aqnas.xyz deploy config

## Current state

Live: https://aqnas.xyz on Oracle Cloud Ubuntu 24.04 (Arm)
Stack: FastAPI + Caddy + systemd + SQLite WAL

## Topology

```
Internet → Cloudflare DNS → Oracle Cloud Ubuntu 24.04
                                    ↓
                             Caddy (ports 80/443)
                             - Auto TLS via Let's Encrypt
                             - Reverse proxy to uvicorn
                             - Serves /static/ directly
                             - X-Real-IP header forwarded
                                    ↓
                        uvicorn (127.0.0.1:8000)
                        - 2 workers
                        - app.main:app
```

## Server paths

```
/opt/aqnas/
├── app/          → git repo (source code)
├── data/         → app.db (SQLite, writable)
├── backups/      → backup files (aqnas:aqnas)
├── .env          → environment variables (never in git)
└── infra/        → backup.sh (symlinked or copied)

/etc/caddy/Caddyfile          → imports /etc/caddy/conf.d/*.caddy
/etc/caddy/conf.d/aqnas.caddy → aqnas reverse proxy + security headers
/etc/caddy/conf.d/kumdo-exam.caddy → kumdo-exam reverse proxy
/etc/systemd/system/aqnas.service
/etc/cron.d/aqnas-backup      → SQLite backup every 6 hours
/var/log/caddy/aqnas-access.log
```

## systemd service

Service name: `aqnas.service`

```bash
sudo systemctl start|stop|restart|status aqnas
journalctl -u aqnas -f          # live logs
journalctl -u aqnas -n 50       # last 50 lines
```

## Caddy

Primary: `aqnas.xyz` → reverse_proxy `127.0.0.1:8000`
Redirect: `www.aqnas.xyz` → `https://aqnas.xyz` (permanent)
Static: `/static/*` served directly by Caddy from `/opt/aqnas/app/app/static/` (bypasses FastAPI)

Security headers set in Caddyfile: CSP, nosniff, DENY framing,
strict-origin-when-cross-origin referrer, HSTS with preload. Server header removed.

## Client IP extraction

Caddy forwards real client IP via `X-Real-IP` header (set in Caddyfile
`header_up X-Real-IP {remote_host}`). The rate limiter in
`app/rate_limit.py` reads this header. Never rely on
`request.client.host` in production — it will always be `127.0.0.1`.

## OrbStack local staging

Container: `ubuntu-staging` (Ubuntu 24.04)
Setup script: `infra/orbstack-staging.sh` (run as root inside container)
Host repo at `/home/aquinas/aqnas` is auto-mounted, symlinked to `/opt/aqnas/app`

Local dev: `./run.sh` → Tailwind watcher (background) + uvicorn --reload on `http://localhost:8000`
Full staging: `systemctl start caddy && systemctl start aqnas`

## Deploy

Script: `deploy.sh` — called by GitHub Actions via SSH or manually on server.

Steps:
1. `git pull origin main`
2. `uv sync --frozen`
3. `tailwindcss --input app/static/src/input.css --output app/static/style.css --minify`
4. Copy `infra/aqnas.caddy` to `/etc/caddy/conf.d/aqnas.caddy` and reload Caddy (skipped if unchanged)
5. `sudo systemctl restart aqnas`
6. Health check loop (5 retries, 2s interval, checks `GET /health` for HTTP 200)

## Environment variables (production .env)

```
ADMIN_PASSWORD=[minimum 8 characters]
DATABASE_URL=/opt/aqnas/data/app.db
```

`ADMIN_PASSWORD` is validated at startup — app refuses to start if missing or
under 8 characters. Global lockout activates after 10 failed attempts (15-minute
cooldown). Additional env vars (SMTP, etc.) added as features require them.

## VM hardening (already applied)

`infra/harden.sh`: UFW (ports 22/80/443 only), fail2ban (SSH jail),
password SSH disabled, unattended security upgrades.

## Backup

`infra/backup.sh`: SQLite `.backup` command → integrity check → rclone sync →
prune local backups older than 7 days. Runs every 6 hours via cron.
