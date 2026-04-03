---
description: Apply when writing any database code, SQLModel models, queries, migrations, or service layer logic that touches the aqnas.xyz database. Provides the exact schema, constraints, and query patterns for this project.
---

# aqnas.xyz data model

## Three tables

### problems

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, autoincrement |
| title | TEXT | NOT NULL, max 120 chars |
| tagline | TEXT | NOT NULL, max 200 chars |
| story | TEXT | NOT NULL |
| status | TEXT | NOT NULL, default 'gap', CHECK IN ('gap','forge','strike') |
| sort_order | INTEGER | NOT NULL, default 0 |
| vote_count | INTEGER | NOT NULL, default 0 |
| created_at | DATETIME | NOT NULL, default utcnow |

Status flow: `gap` → `forge` → `strike`. Admin-only transition. Never skip stages.

### votes

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, autoincrement |
| problem_id | INTEGER | FK → problems.id |
| ip_address | TEXT | NOT NULL |
| created_at | DATETIME | NOT NULL, default utcnow |

Unique constraint: `(problem_id, ip_address)` — one vote per IP per problem.

`vote_count` on the `problems` table is a denormalized cache. Always increment
it when a vote is successfully inserted. Never decrement.

### submissions

| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, autoincrement |
| description | TEXT | NOT NULL |
| email | TEXT | NULLABLE |
| created_at | DATETIME | NOT NULL, default utcnow |
| reviewed | BOOLEAN | NOT NULL, default false |

Submissions are a review queue. They are not Problems.
Admin promotes a submission to a Problem manually — they are never auto-promoted.

## Key query patterns

Problems by section (ordered by kanban sort_order):
```python
select(Problem).where(Problem.status == status).order_by(
    Problem.sort_order
)
```

Cast a vote (with duplicate check):
```python
# Try to insert — catch IntegrityError for duplicate
try:
    vote = Vote(problem_id=problem_id, ip_address=ip)
    session.add(vote)
    problem.vote_count += 1
    session.commit()
    session.refresh(problem)
    return problem
except IntegrityError:
    session.rollback()
    return problem  # Return unchanged — silent dedup
```

Unreviewed submissions (admin queue):
```python
select(Submission).where(Submission.reviewed == False).order_by(
    Submission.created_at.desc()
)
```

## Database setup

Engine and session factory live in `app/database.py`. SQLite pragmas are applied
via a SQLAlchemy `connect` event listener on every new connection:

- `journal_mode = WAL` (concurrent readers + single writer)
- `busy_timeout = 5000` (retry instead of immediate SQLITE_BUSY)
- `wal_autocheckpoint = 1000` (prevent unbounded WAL growth)
- `journal_size_limit = 67108864` (64 MB WAL cap)
- `foreign_keys = ON` (enforce referential integrity)

WAL mode is verified after setting — logs a warning if the filesystem rejects it.

## Seed data

The two existing Gap problems must be seeded on first run if the problems
table is empty. Seed function runs in `app/database.py` after `create_all`.

Check before seeding: `session.exec(select(func.count(Problem.id))).one() == 0`

Seed titles: "The jargon wall" and "The price tag trap".

## Migration notes

No Alembic in v1. Manual `ALTER TABLE` for schema changes.
Document every migration in `docs/migrations/YYYYMMDD-description.sql`.
Test on a copy of `app.db` before running on production.
