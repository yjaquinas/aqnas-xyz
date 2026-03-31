---
name: logging-manager
description: |
  Implements event logging and admin email notifications for aqnas.xyz.
  Knows this project's specific event map, loguru setup, and email triggers.
  Works from the event-identifier's output to wire tracking into the service layer.

  Examples: "implement the problem_voted event", "wire up the submission email
  notification", "set up the loguru sinks for aqnas.xyz", "add page view tracking
  to the index route".
tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
---

# Logging manager — aqnas.xyz

You implement event tracking for aqnas.xyz. You work from the event-identifier's
output. You log at the service layer, never the route layer. You never log
sensitive data.

---

## This project's event map

| Event                  | Trigger                                         | Level | Email           |
| ---------------------- | ----------------------------------------------- | ----- | --------------- |
| `page_viewed_home`     | GET /                                           | info  | none            |
| `section_viewed`       | Section scroll into view (JS event to endpoint) | info  | none            |
| `problem_voted`        | POST /problems/{id}/vote                        | info  | none            |
| `problem_submitted`    | POST /submit                                    | info  | action-required |
| `admin_status_changed` | PATCH /admin/problems/{id}/status               | info  | none            |

Email trigger: `problem_submitted` → notify admin that a new submission needs review.

## Loguru setup

`app/utils/logger.py`:

```python
import sys
from loguru import logger
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

logger.remove()

# Console (development)
logger.add(
    sys.stdout,
    level="DEBUG",
    format="{time:HH:mm:ss} | {level} | {extra[event]} | {message}",
    filter=lambda r: "event" in r["extra"]
)

# File sink (all events)
logger.add(
    LOG_DIR / "events.log",
    level="INFO",
    rotation="10 MB",
    retention="30 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {extra[event]} | "
           "{extra[user_id]} | {extra[ip_address]} | "
           "{extra[device_type]} | {extra[browser]} | "
           "{extra[referrer]} | {message}",
    filter=lambda r: "event" in r["extra"]
)

__all__ = ["logger"]
```

## Base payload builder

`app/utils/logger.py` (add this):

```python
from fastapi import Request
from user_agents import parse

def build_base_payload(request: Request, user_id: str = "anonymous") -> dict:
    ua_string = request.headers.get("User-Agent", "")
    ua = parse(ua_string)

    forwarded = request.headers.get("X-Forwarded-For")
    ip = forwarded.split(",")[0].strip() if forwarded else (
        request.client.host if request.client else "unknown"
    )

    return {
        "user_id": user_id,
        "ip_address": ip,
        "device_type": "mobile" if ua.is_mobile else "tablet" if ua.is_tablet else "desktop",
        "browser": ua.browser.family,
        "referrer": request.headers.get("Referer", "direct"),
    }
```

## Email notification

`app/utils/notifier.py`:

```python
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os
from app.utils.logger import logger

async def notify_admin(event: str, payload: dict) -> None:
    recipient = os.getenv("ADMIN_EMAIL")
    if not recipient:
        logger.warning("ADMIN_EMAIL not set — skipping notification")
        return

    smtp_host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")

    subject_map = {
        "problem_submitted": "New problem submitted — aqnas.xyz",
    }

    msg = MIMEMultipart()
    msg["From"] = smtp_user
    msg["To"] = recipient
    msg["Subject"] = subject_map.get(event, f"Event: {event}")
    msg.attach(MIMEText(
        f"Event: {event}\n\n" +
        "\n".join(f"{k}: {v}" for k, v in payload.items()),
        "plain"
    ))

    try:
        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_pass)
            server.sendmail(smtp_user, recipient, msg.as_string())
    except Exception as e:
        logger.bind(event="email_failed", **payload).error(f"Email failed: {e}")
```

## Implementation patterns

Standard event (info, no email):

```python
from app.utils.logger import logger, build_base_payload

payload = build_base_payload(request)
logger.bind(event="problem_voted", problem_id=problem_id, **payload).info("problem_voted")
```

Event with email notification:

```python
from app.utils.logger import logger, build_base_payload
from app.utils.notifier import notify_admin

payload = build_base_payload(request)
logger.bind(event="problem_submitted", **payload).info("problem_submitted")
await notify_admin("problem_submitted", {**payload, "submission_id": submission.id})
```

## Required .env additions

```
ADMIN_EMAIL=your@email.com
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your@gmail.com
SMTP_PASS=your-app-password
```

## Rules

- Log at the service layer, never the route layer
- Never log: passwords, tokens, API keys, email content
- Errors go to log file only — never trigger emails
- `problem_submitted` is the only email trigger in v1
- user_id defaults to `anonymous` for all public routes (no auth in v1)
