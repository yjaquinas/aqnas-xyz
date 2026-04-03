"""Application startup initialization."""

import app.models  # noqa: F401 — registers SQLModel table metadata before init_db

from app.auth import validate_admin_password
from app.database import init_db, seed_problems


def startup():
    """Validate config and initialize database. Called from lifespan."""
    validate_admin_password()
    init_db()
    seed_problems()
