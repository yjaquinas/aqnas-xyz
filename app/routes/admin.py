"""Admin Kanban board routes.

All routes require HTTP Basic Auth via the require_admin dependency
and are rate-limited to 60 requests per IP per minute.

Mutating routes (POST, PATCH, DELETE) additionally require the
HX-Request header as a lightweight CSRF check.
"""

import logging

from fastapi import APIRouter, Body, Depends, Form, Request
from fastapi.responses import RedirectResponse, Response
from sqlmodel import Session, select

from app.auth import require_admin, require_htmx_header
from app.database import get_session
from app.models import Problem, ProblemCreate, ProblemMove, ProblemUpdate
from app.rate_limit import ADMIN_LIMIT, limiter
from app.templating import templates

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/")
@limiter.limit(ADMIN_LIMIT)
async def admin_root(request: Request):
    """Redirect /admin/ to the Kanban board."""
    return RedirectResponse(url="/admin/board", status_code=302)


@router.get("/board")
@limiter.limit(ADMIN_LIMIT)
def admin_board(request: Request, session: Session = Depends(get_session)):
    """Render the full Kanban board page."""
    problems = session.exec(
        select(Problem).order_by(Problem.sort_order)
    ).all()

    gap_problems = [p for p in problems if p.status == "gap"]
    forge_problems = [p for p in problems if p.status == "forge"]
    strike_problems = [p for p in problems if p.status == "strike"]

    return templates.TemplateResponse(
        request,
        "admin/board.jinja2",
        {
            "gap_problems": gap_problems,
            "forge_problems": forge_problems,
            "strike_problems": strike_problems,
        },
    )


@router.post("/problems", dependencies=[Depends(require_htmx_header)])
@limiter.limit(ADMIN_LIMIT)
def create_problem(
    request: Request,
    title: str = Form(),
    tagline: str = Form(),
    story: str = Form(),
    session: Session = Depends(get_session),
):
    """Create a new problem card in The Gap column."""
    data = ProblemCreate(title=title, tagline=tagline, story=story)

    sort_order = session.exec(
        select(Problem).where(Problem.status == "gap")
    ).all()
    sort_order = len(sort_order)

    problem = Problem(
        title=data.title,
        tagline=data.tagline,
        story=data.story,
        status="gap",
        sort_order=sort_order,
    )
    session.add(problem)
    session.commit()
    session.refresh(problem)

    return templates.TemplateResponse(
        request,
        "admin/partials/board_card.jinja2",
        {"problem": problem},
    )


@router.patch(
    "/problems/{problem_id}/move",
    dependencies=[Depends(require_htmx_header)],
)
@limiter.limit(ADMIN_LIMIT)
def move_problem(
    request: Request,
    problem_id: int,
    move: ProblemMove = Body(),
    session: Session = Depends(get_session),
):
    """Move a problem card between columns and/or reorder within a column."""
    problem = session.get(Problem, problem_id)
    if not problem:
        return Response(status_code=404)

    if problem.status != move.status:
        logger.info(
            "Problem %d moved: %s → %s (IP: %s)",
            problem_id,
            problem.status,
            move.status,
            request.headers.get("X-Real-IP", request.client.host if request.client else "unknown"),
        )

    problem.status = move.status
    problem.sort_order = move.sort_order
    session.add(problem)
    session.commit()

    return {"ok": True}


@router.delete(
    "/problems/{problem_id}",
    dependencies=[Depends(require_htmx_header)],
)
@limiter.limit(ADMIN_LIMIT)
def delete_problem(
    request: Request,
    problem_id: int,
    session: Session = Depends(get_session),
):
    """Delete a problem card from the board."""
    problem = session.get(Problem, problem_id)
    if not problem:
        return Response(status_code=404)

    session.delete(problem)
    session.commit()

    return Response(status_code=200)


@router.patch(
    "/problems/{problem_id}",
    dependencies=[Depends(require_htmx_header)],
)
@limiter.limit(ADMIN_LIMIT)
def update_problem(
    request: Request,
    problem_id: int,
    title: str = Form(),
    tagline: str = Form(),
    story: str = Form(),
    url: str | None = Form(default=None),
    service_name: str | None = Form(default=None),
    short_description: str | None = Form(default=None),
    github_url: str | None = Form(default=None),
    session: Session = Depends(get_session),
):
    """Update a problem card (title, tagline, story, plus strike fields)."""
    problem = session.get(Problem, problem_id)
    if not problem:
        return Response(status_code=404)

    data = ProblemUpdate(
        title=title,
        tagline=tagline,
        story=story,
        url=url or None,
        service_name=service_name or None,
        short_description=short_description or None,
        github_url=github_url or None,
    )

    problem.title = data.title
    problem.tagline = data.tagline
    problem.story = data.story
    problem.url = data.url
    problem.service_name = data.service_name
    problem.short_description = data.short_description
    problem.github_url = data.github_url

    session.add(problem)
    session.commit()

    return templates.TemplateResponse(
        request,
        "admin/partials/board_card.jinja2",
        {"problem": problem},
    )
