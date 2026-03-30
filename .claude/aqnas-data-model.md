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
| status | TEXT | NOT NULL, default 'hunt', CHECK IN ('hunt','forge','strike') |
| vote_count | INTEGER | NOT NULL, default 0 |
| created_at | DATETIME | NOT NULL, default utcnow |

Status flow: `hunt` → `forge` → `strike`. Admin-only transition. Never skip stages.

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

Problems by section (ordered: most votes first, newest on tie):
```python
select(Problem).where(Problem.status == status).order_by(
    Problem.vote_count.desc(), Problem.created_at.desc()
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

## Database setup constants

```python
DATABASE_URL = "sqlite:///./app.db"
PRAGMA_WAL = "PRAGMA journal_mode=WAL"
PRAGMA_FK  = "PRAGMA foreign_keys=ON"
```

Both pragmas must be set at engine creation. Never remove them.

## Seed data

The two existing Hunt problems must be seeded on first run if the problems
table is empty. Seed function runs in `app/init/database.py` after `create_all`.

Check before seeding: `session.exec(select(func.count(Problem.id))).one() == 0`

Seed titles: "The jargon wall" and "The price tag trap" (full data in db-architect agent).

## Migration notes

No Alembic in v1. Manual `ALTER TABLE` for schema changes.
Document every migration in `docs/migrations/YYYYMMDD-description.sql`.
Test on a copy of `app.db` before running on production.
