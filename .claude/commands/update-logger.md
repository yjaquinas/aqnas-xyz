---
name: update-logger
description: Audit aqnas.xyz for trackable events and implement loguru event logging and admin email notifications.
argument-hint: "[--scope 'specific routes or services to audit']"
---

# Update logger

Implement or update event logging for aqnas.xyz.

Parse arguments:

- `--scope`: limit audit to specific routes or services (audits full codebase if omitted)

---

## Phase 1 — Audit

Invoke the `event-identifier` agent to scan the codebase:

- Map all routes and the user actions they represent
- Scan for existing logging calls
- Classify each event: log level + email trigger
- Identify events not yet tracked

Reference the known event map from CLAUDE.md:

- `page_viewed_home`, `section_viewed`, `problem_voted`,
  `problem_submitted`, `admin_status_changed`

Identify any new events introduced since the last logging update.

---

## Phase 2 — Review

Present the event map:

```
Existing events (already implemented): N
New events proposed: N

[Table of new events with level and email trigger]

Implement all proposed events? [y / select / revise / n]
```

Never proceed without confirmation.

---

## Phase 3 — Implement

Invoke the `logging-manager` agent to implement confirmed events:

- Set up loguru sinks if not already configured (`app/utils/logger.py`)
- Build the `build_base_payload()` helper if missing
- Set up `notify_admin()` in `app/utils/notifier.py` if missing
- Wire each event at the service layer (never route layer)
- Only `problem_submitted` triggers email in v1

---

## Phase 4 — Update README

Add or update the event registry in README.md:

```markdown
## Event registry

| Event                  | Trigger                           | Level | Email           |
| ---------------------- | --------------------------------- | ----- | --------------- |
| `page_viewed_home`     | GET /                             | info  | none            |
| `problem_voted`        | POST /problems/{id}/vote          | info  | none            |
| `problem_submitted`    | POST /submit                      | info  | action-required |
| `admin_status_changed` | PATCH /admin/problems/{id}/status | info  | none            |
```

---

## Phase 5 — Verify

Invoke `qa-verifier` to confirm:

- No syntax errors from logging additions
- Email notify called only on `problem_submitted`
- Errors never trigger email
- No sensitive data in log payloads (no passwords, tokens, email content)

---

## Rules

- Never hardcode credentials — `.env` only
- Never log raw user agent strings — use `user-agents` library
- Never auto-commit
- Errors go to log file only — never email
