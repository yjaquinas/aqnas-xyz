"""SQLModel table definitions and Pydantic schemas for The Gap board."""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel
from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlmodel import Field, SQLModel


# ---------------------------------------------------------------------------
# Table models
# ---------------------------------------------------------------------------


class Problem(SQLModel, table=True):
    """A problem tracked on The Gap / Forge / Strike board."""

    __tablename__ = "problem"
    __table_args__ = (
        CheckConstraint(
            "status IN ('gap', 'forge', 'strike')",
            name="ck_problem_status",
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(max_length=120)
    tagline: str = Field(max_length=200)
    story: str
    status: str = Field(default="gap")
    sort_order: int = Field(default=0)
    vote_count: int = Field(default=0)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    url: str | None = Field(default=None, max_length=500)
    service_name: str | None = Field(default=None, max_length=120)
    short_description: str | None = Field(default=None, max_length=300)
    github_url: str | None = Field(default=None, max_length=500)


class Vote(SQLModel, table=True):
    """One upvote per IP per problem."""

    __tablename__ = "vote"
    __table_args__ = (
        UniqueConstraint(
            "problem_id", "ip_address", name="uq_vote_problem_ip"
        ),
    )

    id: int | None = Field(default=None, primary_key=True)
    problem_id: int = Field(foreign_key="problem.id")
    ip_address: str
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )


class Submission(SQLModel, table=True):
    """A problem suggestion submitted by a visitor."""

    __tablename__ = "submission"

    id: int | None = Field(default=None, primary_key=True)
    description: str
    email: str | None = Field(default=None)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    reviewed: bool = Field(default=False)


# ---------------------------------------------------------------------------
# Pydantic request/response schemas (NOT database tables)
# ---------------------------------------------------------------------------


class ProblemCreate(BaseModel):
    """Schema for creating a new problem via the admin API."""

    title: str = Field(max_length=120)
    tagline: str = Field(max_length=200)
    story: str


class ProblemUpdate(BaseModel):
    """Schema for updating a problem (admin edit modal)."""

    title: str = Field(max_length=120)
    tagline: str = Field(max_length=200)
    story: str
    url: str | None = None
    service_name: str | None = None
    short_description: str | None = None
    github_url: str | None = None


class ProblemMove(BaseModel):
    """Schema for moving a problem between Gap / Forge / Strike."""

    status: Literal["gap", "forge", "strike"]
    sort_order: int
