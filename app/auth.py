"""HTTP Basic Auth dependency for /admin/* routes.

Reads ADMIN_PASSWORD from the environment. The password must be at least
8 characters — if it is missing or too short, the app refuses to start.
"""

import os
import secrets
import time

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

_ADMIN_PASSWORD: str | None = None
_security = HTTPBasic()

_failed_attempts: list[float] = []
_LOCKOUT_WINDOW = 300  # seconds to track failed attempts
_LOCKOUT_THRESHOLD = 10  # failures before lockout
_LOCKOUT_DURATION = 900  # 15 minutes lockout
_lockout_until: float = 0.0


def validate_admin_password() -> None:
    """Called at startup to ensure ADMIN_PASSWORD is configured safely.

    Raises RuntimeError if the variable is missing or under 8 characters.
    """
    global _ADMIN_PASSWORD
    password = os.environ.get("ADMIN_PASSWORD", "")
    if len(password) < 8:
        raise RuntimeError(
            "ADMIN_PASSWORD environment variable must be set and "
            "be at least 8 characters long."
        )
    _ADMIN_PASSWORD = password


def require_admin(
    credentials: HTTPBasicCredentials = Depends(_security),
) -> str:
    """FastAPI dependency that enforces HTTP Basic Auth on admin routes.

    The username is ignored — only the password matters for single-admin v1.
    Returns the username on success (for logging).
    """
    global _failed_attempts, _lockout_until

    if time.monotonic() < _lockout_until:
        raise HTTPException(
            status_code=429,
            detail="Too many failed attempts. Try again later.",
        )

    if _ADMIN_PASSWORD is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin auth not configured.",
        )

    password_correct = secrets.compare_digest(
        credentials.password.encode("utf-8"),
        _ADMIN_PASSWORD.encode("utf-8"),
    )
    if not password_correct:
        now = time.monotonic()
        _failed_attempts.append(now)
        cutoff = now - _LOCKOUT_WINDOW
        _failed_attempts = [t for t in _failed_attempts if t > cutoff]
        if len(_failed_attempts) >= _LOCKOUT_THRESHOLD:
            _lockout_until = now + _LOCKOUT_DURATION
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
            headers={"WWW-Authenticate": "Basic realm='aqnas admin'"},
        )

    _failed_attempts.clear()
    _lockout_until = 0.0

    return credentials.username


def require_htmx_header(request: Request) -> None:
    """Reject mutating requests that don't come from HTMX.

    Simple CSRF mitigation — browsers won't add custom headers in
    cross-origin form submissions.
    """
    if request.headers.get("HX-Request") != "true":
        raise HTTPException(status_code=403, detail="Forbidden.")
