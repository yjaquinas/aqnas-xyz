---
name: deploy
description: Deploy aqnas.xyz to staging or production. Runs pre-deploy checklist, executes deploy, and verifies the site responds correctly.
argument-hint: "staging | production"
allowed-tools: Bash(git:*), Bash(systemctl:*), Bash(curl:*), Bash(journalctl:*), Read
model: claude-sonnet-4-6
---

# Deploy

Target: **$ARGUMENTS**

If no target provided: ask "Deploy to staging or production?"

---

## Pre-deploy checklist

Run before any deploy. Stop and report if any check fails.

```bash
# 1. No uncommitted changes
git status --porcelain
# Expected: empty. If not: warn and ask to proceed.

# 2. Tests pass
python -m pytest --tb=short -q 2>&1
# Expected: all pass or no tests. Fail = stop.

# 3. App imports cleanly
python -c "from app.main import app; print('OK')"
# Expected: OK. Fail = stop.

# 4. No .env file in staged changes
git diff --cached --name-only | grep -E "^\.env$"
# Expected: no output. Match = stop immediately.

# 5. Check .env exists (not committed, but present)
test -f .env && echo "OK" || echo "WARNING: .env missing"
```

Show checklist results before proceeding.

---

## Deploy to staging (OrbStack container)

Staging environment: OrbStack `aqnas-dev` container, `http://localhost:8000`

```bash
# If running inside OrbStack container already:
git pull origin main
uv sync --frozen
systemctl restart aqnas-web 2>/dev/null || ./run.sh &

sleep 2
curl -sf http://localhost:8000 | grep -q "AQNAS" && echo "Staging OK" || echo "Staging FAILED"
```

After staging deploy:
```
Staging deployed: http://localhost:8000
Verify the site looks correct before deploying to production.

Checks:
  [ ] Home page loads
  [ ] The Hunt section shows problem cards
  [ ] Vote button visible
  [ ] Submit form visible
  [ ] No console errors

Deploy to production? [y / n]
```

Stop here if answer is not `y`.

---

## Deploy to production (Oracle Cloud)

Production: aqnas.xyz on Oracle Cloud Ubuntu 24.04

Invoke `devops-engineer` agent to execute:

```bash
# On production server via SSH
cd /opt/aqnas-xyz
git pull origin main
uv sync --frozen

# Run any pending migrations (check docs/migrations/ first)
# If pending migrations exist: show them and confirm before applying

sudo systemctl restart aqnas-web
sleep 3
```

Verify after deploy:
```bash
# Service running
systemctl is-active aqnas-web

# Site responding
curl -sf -o /dev/null -w "%{http_code}" https://aqnas.xyz
# Expected: 200

# Content check
curl -s https://aqnas.xyz | grep -q "AQNAS" && echo "Content OK"

# Recent logs clean
journalctl -u aqnas-web -n 20 --no-pager
```

---

## Deploy summary

```
Deployed: aqnas.xyz
Target:   [staging / production]
SHA:      [git commit SHA]
Time:     [timestamp]

Health checks:
  Service: [running / failed]
  HTTP:    [200 / error]
  Content: [OK / failed]

[Any warnings from logs]
```

---

## Rollback

If deploy fails or site is broken:

```bash
# On production server
cd /opt/aqnas-xyz
git log --oneline -5    # find the last good SHA
git checkout [good-sha]
uv sync --frozen
sudo systemctl restart aqnas-web
```

---

## Rules

- Never deploy to production without passing pre-deploy checklist
- Never deploy to production without staging confirmation
- Never deploy with a .env file in the commit
- Never auto-rollback — show the problem and ask
- If Oracle Cloud server is not yet live: stop and note this
