"""aqnas.xyz FastAPI application."""

from contextlib import asynccontextmanager
from html.parser import HTMLParser
from urllib.parse import urljoin

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi.errors import RateLimitExceeded
from sqlmodel import Session, select

from app.database import get_session
from app.initialize import startup
from app.models import Problem
from app.rate_limit import limiter, rate_limit_exceeded_handler
from app.routes.admin import router as admin_router
from app.templating import BASE_DIR, templates


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: validate admin password, initialize database and apply pragmas."""
    startup()
    yield


app = FastAPI(
    title="aqnas",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

# --- Static files ---
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# --- Rate limiting ---
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)

# --- Routers ---
app.include_router(admin_router)


@app.get("/", response_class=HTMLResponse)
def index(request: Request, session: Session = Depends(get_session)):
    gap_problems = session.exec(
        select(Problem).where(Problem.status == "gap").order_by(Problem.sort_order)
    ).all()
    forge_problems = session.exec(
        select(Problem).where(Problem.status == "forge").order_by(Problem.sort_order)
    ).all()
    strike_problems = session.exec(
        select(Problem).where(Problem.status == "strike").order_by(Problem.sort_order)
    ).all()
    return templates.TemplateResponse(
        request,
        "pages/index.jinja2",
        {
            "gap_problems": gap_problems,
            "forge_problems": forge_problems,
            "strike_problems": strike_problems,
            "section_counts": {
                "gap": len(gap_problems),
                "forge": len(forge_problems),
                "strike": len(strike_problems),
            },
        },
    )


# ── OG metadata parser ──────────────────────────────────────────────────


class _OGParser(HTMLParser):
    """Minimal HTML parser that extracts Open Graph meta tags and favicon."""

    def __init__(self, page_url: str) -> None:
        super().__init__()
        self._page_url = page_url
        self._tags: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if tag == "meta":
            prop = attrs_dict.get("property", "") or ""
            content = attrs_dict.get("content", "") or ""
            if prop.startswith("og:") and content:
                self._tags[prop.removeprefix("og:")] = content
        elif tag == "link":
            rel = (attrs_dict.get("rel") or "").lower()
            href = attrs_dict.get("href") or ""
            if not self._tags.get("favicon") and rel in ("icon", "shortcut icon") and href:
                self._tags["favicon"] = href

    @property
    def result(self) -> dict[str, str | None]:
        og_image = self._tags.get("image")
        if og_image and not og_image.startswith(("http://", "https://", "data:")):
            og_image = urljoin(self._page_url, og_image)
        favicon = self._tags.get("favicon")
        if favicon and not favicon.startswith(("http://", "https://", "data:")):
            favicon = urljoin(self._page_url, favicon)
        return {
            "og_image": og_image,
            "og_title": self._tags.get("title"),
            "og_description": self._tags.get("description"),
            "favicon": favicon,
        }


# ── API routes ──────────────────────────────────────────────────────────


@app.get("/api/og-meta")
@limiter.limit("20/minute")
async def og_meta(request: Request, url: str):
    """Fetch and return Open Graph metadata for a given URL."""
    if not url.startswith(("http://", "https://")):
        return JSONResponse(
            {"og_image": None, "og_title": None, "og_description": None, "error": "Invalid URL"},
            status_code=400,
        )

    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; aqnas-xyz/1.0; +https://aqnas.xyz)",
        "Accept": "text/html",
    }

    try:
        async with httpx.AsyncClient(timeout=5.0, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            resp.raise_for_status()
    except httpx.TimeoutException:
        return {"og_image": None, "og_title": None, "og_description": None, "error": "timeout"}
    except httpx.HTTPStatusError:
        return {"og_image": None, "og_title": None, "og_description": None, "error": "http_error"}
    except Exception:
        return {"og_image": None, "og_title": None, "og_description": None, "error": "fetch_failed"}

    parser = _OGParser(url)
    try:
        parser.feed(resp.text)
    except Exception:
        return {"og_image": None, "og_title": None, "og_description": None, "error": "parse_failed"}

    return parser.result | {"error": None}


@app.get("/health")
async def health():
    return {"status": "ok"}
