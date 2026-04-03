"""Rate limiting middleware using slowapi.

Limits:
- POST /submit:             5 requests per IP per hour
- POST /problems/{id}/vote: 20 requests per IP per minute
- All /admin/*:             60 requests per IP per minute
"""

from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from starlette.requests import Request
from starlette.responses import JSONResponse


def _get_client_ip(request: Request) -> str:
    """Extract client IP from X-Real-IP header set by Caddy."""
    real_ip = request.headers.get("X-Real-IP")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=_get_client_ip)

# Rate limit strings for use as decorators on route handlers.
SUBMIT_LIMIT = "5/hour"
VOTE_LIMIT = "20/minute"
ADMIN_LIMIT = "60/minute"


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Return a clean 429 response without leaking internals."""
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded. Try again later."},
    )
