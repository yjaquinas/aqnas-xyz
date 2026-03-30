---
name: update-documents
description: Update aqnas.xyz project documentation to reflect current codebase state — README, CLAUDE.md, and DEVELOPER_GUIDE.md.
argument-hint: "[readme | claude | dev | all (default)]"
allowed-tools: Bash(git log:*), Bash(git diff:*), Bash(git ls-files:*), Read, Write
model: claude-sonnet-4-6
---

# Update documents

Update documentation for: **$ARGUMENTS**

Parse arguments:
- `readme` → README.md only
- `claude` → CLAUDE.md only
- `dev` → DEVELOPER_GUIDE.md only
- `all` or no argument → all three files

---

## Step 1 — Analyze codebase

```bash
git ls-files app/         # All source files
git log --oneline -10     # Recent changes
git diff HEAD~5 --stat    # What changed recently
```

Read key files: `app/main.py`, `pyproject.toml`, `app/init/database.py`,
any new routes or services added since last documentation update.

---

## Step 2 — Read current docs

Read the files that will be updated. Identify:
- Outdated sections (routes that changed, dependencies that were added)
- Missing information (new patterns not yet documented)
- Structural improvements needed

---

## Step 3 — Propose changes

Show a before/after summary with line count statistics:

```
Proposed changes:

README.md:       +8 lines, -3 lines (current: 45 → new: 50)
CLAUDE.md:       +12 lines, -2 lines (current: 87 → new: 97)
DEVELOPER_GUIDE: +5 lines, -0 lines (current: 62 → new: 67)
```

Ask: "Apply these updates? [y / revise / n]"

---

## Documentation standards

**README.md** — for non-technical visitors and future users:
- Simple language — a 10-year-old should understand what this site does
- What aqnas.xyz is and what The Hunt/Forge/Strike means
- How to run it locally: `uv sync` then `./run.sh`
- How to submit a problem (user perspective)
- Event registry table (updated to current state)
- Emojis welcome here

**CLAUDE.md** — for Claude Code (this file lives at `.claude/CLAUDE.md` inside the project):
- Project architecture and current state
- Stack with actual versions (read from `pyproject.toml`)
- Route map (keep in sync with actual routes)
- Data model (keep in sync with SQLModel definitions)
- Patterns to follow
- Current TODOs
- No emojis

**DEVELOPER_GUIDE.md** — for human developers, only non-obvious things:
- Why WAL mode is enabled (concurrent reads during Caddy + uvicorn setup)
- Why votes use IP deduplication instead of sessions (no auth in v1)
- How HTMX partial detection works in this project
- How to add a new problem status (if ever needed)
- How to promote a submission to a Hunt problem
- Gotchas: Caddy forwards real IP in X-Forwarded-For — use `get_client_ip()`

---

## Rules

- Never auto-commit documentation changes
- DEVELOPER_GUIDE.md: ruthlessly selective — only what cannot be understood
  by reading the code
- CLAUDE.md route map must exactly match current routes — check `app/routes/`
- If codebase has no meaningful changes: say so and stop
