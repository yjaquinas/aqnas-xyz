---
description: Apply when working on deployment, server configuration, systemd, Caddy, DNS, OrbStack setup, or any infrastructure work for aqnas.xyz.
---

# aqnas.xyz deploy config

## Current state

Live: https://aqnas.xyz on Cloudflare Pages (static HTML/CSS/JS)
Migration target: Oracle Cloud Ubuntu 24.04 with FastAPI backend

## Target topology

```
Internet → Cloudflare DNS → Oracle Cloud Ubuntu 24.04
                                    ↓
                             Caddy (ports 80/443)
                             - Auto TLS via Let's Encrypt
                             - Reverse proxy to uvicorn
                             - Serves /static/ directly
                                    ↓
                        uvicorn (127.0.0.1:8000)
                        - 2 workers
                        - FastAPI app.main:app
```

## Server paths

App root: `/opt/aqnas-xyz/`
Database: `/opt/aqnas-xyz/app.db`
Logs: `/opt/aqnas-xyz/logs/`
Static files: `/opt/aqnas-xyz/app/static/`
Env file: `/opt/aqnas-xyz/.env` (never in git)
Caddy config: `/etc/caddy/Caddyfile`
systemd unit: `/etc/systemd/system/aqnas-web.service`

## systemd service name

`aqnas-web.service`

Commands:
```bash
sudo systemctl start aqnas-web
sudo systemctl stop aqnas-web
sudo systemctl restart aqnas-web
sudo systemctl status aqnas-web
journalctl -u aqnas-web -f          # live logs
journalctl -u aqnas-web -n 50       # last 50 lines
```

## Caddy domain config

Primary: `aqnas.xyz` → reverse_proxy `127.0.0.1:8000`
Redirect: `www.aqnas.xyz` → `https://aqnas.xyz` (permanent)

Caddy handles TLS automatically. Never configure TLS manually.
Caddy serves `/static/*` directly from the filesystem (faster than FastAPI).

## Security headers (applied in Caddyfile)

```
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 1; mode=block
Referrer-Policy: strict-origin-when-cross-origin
Strict-Transport-Security: max-age=31536000; includeSubDomains
```

## Client IP extraction

Caddy forwards real client IP via `X-Forwarded-For` header.
Always use this function to extract IP — never `request.client.host` in production:

```python
def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
```

## OrbStack local staging

Container name: `aqnas-dev`
Base image: Ubuntu 24.04
Projects mount: `~/projects/aqnas-xyz` (auto-mounted by OrbStack)
Claude Code runs inside this container for project isolation.

Local dev URL: `http://localhost:8000` (no Caddy needed locally)
Run: `./run.sh` (uvicorn --reload)

## DNS migration checklist (Cloudflare Pages → Oracle Cloud)

Run in this order to minimize downtime:

```
[ ] 1. Oracle Cloud instance live and passing health checks
[ ] 2. Caddy configured and serving on the server IP
[ ] 3. FastAPI app running and responding to curl
[ ] 4. Set DNS TTL to 60 seconds in Cloudflare
[ ] 5. Add A record: aqnas.xyz → [oracle-ip], proxy OFF
[ ] 6. Test at IP: curl http://[oracle-ip]
[ ] 7. Wait for TTL propagation (~60s)
[ ] 8. Enable Cloudflare proxy (orange cloud)
[ ] 9. Verify HTTPS: curl -I https://aqnas.xyz
[ ] 10. Restore TTL to 300 seconds
[ ] 11. Disable / archive Cloudflare Pages project
```

## Deploy command

```bash
cd /opt/aqnas-xyz
git pull origin main
uv sync --frozen
sudo systemctl restart aqnas-web
sleep 2
curl -sf https://aqnas.xyz | grep -q "AQNAS" && echo "OK" || echo "FAILED"
```

## Environment variables required in production .env

```
APP_NAME=aqnas.xyz
DEBUG=false
DATABASE_URL=sqlite:////opt/aqnas-xyz/app.db
SECRET_KEY=[32-byte hex string]
ADMIN_EMAIL=[notification recipient]
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=[gmail address]
SMTP_PASS=[app password]
```

`DEBUG=false` is mandatory in production. `DEBUG=true` must never reach production.
