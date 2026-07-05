"""SQLite database engine, session factory, and pragma configuration."""

import logging
import os

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

logger = logging.getLogger(__name__)

_DEFAULT_DB_PATH = "app.db"

_database_url = os.environ.get("DATABASE_URL", _DEFAULT_DB_PATH)
DATABASE_URL = f"sqlite:///{_database_url}"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)


@event.listens_for(Engine, "connect")
def _set_sqlite_pragmas(dbapi_connection, connection_record):
    """Set SQLite pragmas on every new connection.

    WAL mode enables concurrent readers alongside a single writer.
    busy_timeout prevents immediate SQLITE_BUSY errors under contention.
    wal_autocheckpoint and journal_size_limit prevent unbounded WAL growth.
    foreign_keys enforces referential integrity.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.execute("PRAGMA busy_timeout = 5000")
    cursor.execute("PRAGMA wal_autocheckpoint = 1000")
    cursor.execute("PRAGMA journal_size_limit = 67108864")
    cursor.execute("PRAGMA foreign_keys = ON")

    # Verify WAL mode was actually set (could fail on read-only or
    # unsupported filesystems).
    result = cursor.execute("PRAGMA journal_mode").fetchone()
    if result[0] != "wal":
        logger.warning(
            "SQLite journal_mode is '%s', expected 'wal'", result[0]
        )
    else:
        logger.info("SQLite pragmas applied (journal_mode=wal)")

    cursor.close()


def init_db() -> None:
    """Create all tables defined in SQLModel metadata.

    Call once at application startup (FastAPI lifespan).
    """
    SQLModel.metadata.create_all(engine)
    logger.info("Database tables created/verified at %s", _database_url)

    # ── manual migration: add columns that were added after initial deploy ──
    _migrate_add_columns(engine)


def _migrate_add_columns(engine) -> None:
    """Add columns that may be missing on existing databases."""
    import sqlalchemy as sa

    inspector = sa.inspect(engine)
    existing = {c["name"] for c in inspector.get_columns("problem")}

    NEW_COLUMNS: dict[str, str] = {
        "url": "VARCHAR(500)",
        "service_name": "VARCHAR(120)",
        "short_description": "VARCHAR(300)",
        "github_url": "VARCHAR(500)",
    }

    to_add = {name: typ for name, typ in NEW_COLUMNS.items() if name not in existing}
    if not to_add:
        return

    with engine.connect() as conn:
        for name, typ in to_add.items():
            conn.execute(
                sa.text(f"ALTER TABLE problem ADD COLUMN {name} {typ}")
            )
        conn.commit()

    logger.info("Migrated %d new column(s) on table 'problem'", len(to_add))


def get_session():
    """FastAPI dependency that yields a SQLModel Session.

    Usage:
        @app.get("/example")
        def example(session: Session = Depends(get_session)):
            ...
    """
    with Session(engine) as session:
        yield session


def seed_problems() -> None:
    """Insert starter problem cards when the table is empty.

    Import is inside the function to avoid circular imports
    (database ↔ models).
    """
    from sqlalchemy import func
    from sqlmodel import select

    from app.models import Problem

    with Session(engine) as session:
        count = session.exec(select(func.count(Problem.id))).one()
        if count > 0:
            logger.info("Problems table already has %d rows — skipping seed", count)
            return

        seeds = [
            Problem(
                title="The jargon wall",
                tagline="Your dev team speaks in tickets and commits. You need answers.",
                story=(
                    "You run a business. Your dev team sends updates full of"
                    " jargon and ticket numbers. You have ten seconds — you"
                    " need a scoreboard, not a lab report."
                ),
                status="gap",
                sort_order=0,
            ),
            Problem(
                title="The price tag trap",
                tagline=(
                    "Your showroom runs on stickers and spreadsheets."
                    " Your customers left ten minutes ago."
                ),
                story=(
                    "You run a showroom. Every price change means peeling off"
                    " stickers and slapping on new ones. Customers browse,"
                    " walk out, and buy online. Your foot traffic is a"
                    " revolving door — and nothing is making them stay."
                ),
                status="gap",
                sort_order=1,
            ),
            Problem(
                title="The double dig",
                tagline=(
                    "Your wiki is out of date. Your agent reads it,"
                    " trusts it, then has to read the code anyway."
                ),
                story=(
                    "You build with AI agents. The wiki was written once"
                    " and never kept up. Your agent reads it hoping to"
                    " save time, finds it's wrong or missing, and digs"
                    " through the codebase anyway. You pay for the wiki"
                    " read, then pay again for the dig."
                ),
                status="gap",
                sort_order=2,
            ),
        ]

        for problem in seeds:
            session.add(problem)

        session.commit()
        logger.info("Seeded %d problem cards", len(seeds))
