"""aqnas.xyz FastAPI application."""

from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse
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


@app.get("/health")
async def health():
    return {"status": "ok"}
