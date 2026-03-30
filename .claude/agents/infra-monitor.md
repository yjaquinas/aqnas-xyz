---
name: infra-monitor
description: |
  Infrastructure monitor for aqnas.xyz. Checks Oracle Cloud server health,
  Caddy status, systemd service, disk space, and log anomalies.
  NOT ACTIVE — stub only. Activate when Oracle Cloud server is live.
tools:
  - Bash
  - Read
model: claude-sonnet-4-6
---

# Infrastructure monitor — aqnas.xyz

## Status: deferred — not active until Oracle Cloud is live

## When to activate

- Oracle Cloud Ubuntu 24.04 instance is running
- aqnas.xyz is live on the server (not Cloudflare Pages)
- DNS migration is complete

## What this agent will do when activated

Run health checks on the aqnas.xyz production server:

```bash
# Service health
systemctl is-active aqnas-web
systemctl is-active caddy

# Recent errors in app logs
journalctl -u aqnas-web --since "1 hour ago" --priority=err

# Disk space
df -h /opt/aqnas-xyz

# Memory
free -h

# Response check
curl -sf -o /dev/null https://aqnas.xyz && echo "Site OK" || echo "Site DOWN"

# Log file size
du -sh /opt/aqnas-xyz/logs/
```

Report: service status, any errors in the last hour, disk usage, site
responding, and whether log rotation is keeping up.

## Stub — replace this file when the server is live
