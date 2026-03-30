# aqnas.xyz — Claude instructions

## What this project is

The main Aqnas website. Brand presence, public Problems Board (The Hunt), and
the forge cycle made visible. Currently a static site on Cloudflare Pages.
Migrating to FastAPI + HTMX + Alpine.js on Oracle Cloud Ubuntu 24.04.

This project IS the Aqnas brand in operation — every decision here must reflect
the brand guide in ~/.claude/CLAUDE.md exactly.

## Current state

Live at: https://aqnas.xyz
Hosting: Cloudflare Pages (static HTML/CSS/JS)
Repo: GitHub (aqnas-xyz)
Status: migration to FastAPI backend in progress

Files currently live:
- index.html — single page with all three sections
- style.css — custom properties + layout styles
- main.js — nav active state, scroll behavior
- favicon.svg — arch/anvil logo mark

## Target state (migration goal)

Backend: FastAPI + uv + Uvicorn on Oracle Cloud Ubuntu 24.04
Frontend: Jinja2 templates + HTMX + Alpine.js
Database: SQLite with WAL mode (app.db)
Server: Caddy (auto HTTPS for aqnas.xyz) + systemd
Dev: OrbStack ubuntu-staging container mirrors production

## Site structure

Three sections, fixed:

**The Hunt** (#hunt)
Problems on the radar. Cards with title, tagline, divider, and story.
Currently: 2 seed problem cards (static HTML).
Target: dynamic, from database. Admin can add/move problems.

**The Forge** (#forge)
Solutions being delivered. In-progress work.
Currently: empty ("Nothing on the anvil. The fire is lit and waiting.")
Target: cards showing current work, linked to The Hunt problems.

**The Strike** (#strike)
Problems solved. Shipped products.
Currently: empty ("Nothing shipped yet.")
Target: cards showing completed Forge items.

## Navigation

Fixed top nav, auto-hides on scroll down, reappears on scroll up.
Brand: arch/anvil SVG logo (links to top).
Links: The Hunt / The Forge / The Strike — active state tracks current section.

## Logo mark (do not modify without brand-designer approval)

SVG arch/anvil mark. Used in nav (24×29px) and hero (larger).
Outer arch: Alabaster #F8FAFC
Strike bar: Cinnabar #E34234
Path: M 0 60 L 0 15 L 15 0 L 35 0 L 50 15 L 50 60 L 35 60 L 35 25 L 15 25 L 15 60 Z
Strike rect: x=20 y=35 width=10 height=25

On dark (Obsidian) backgrounds: use Alabaster arch, Cinnabar bar (current).
On light (Alabaster) backgrounds: use Obsidian arch, Cinnabar bar.

## Data model

Problems table:
- id: integer primary key
- title: text not null (punchy title — "The jargon wall")
- tagline: text not null (one-line cost/context)
- story: text not null (concrete scene paragraph)
- status: text — 'hunt' | 'forge' | 'strike'
- created_at: datetime default now
- vote_count: integer default 0

Votes table (deduplication by IP):
- id: integer primary key
- problem_id: integer foreign key → problems.id
- ip_address: text not null
- created_at: datetime default now
- unique constraint: (problem_id, ip_address)

Submissions table (new problem submissions from visitors):
- id: integer primary key
- description: text not null
- email: text nullable (optional follow-up contact)
- created_at: datetime default now
- reviewed: boolean default false

## API routes (target)

Public:
- GET  /                    → full page (Jinja2) or HXML (Hyperview)
- GET  /problems            → problems list partial (HTMX) or JSON
- POST /problems/{id}/vote  → upvote (HTMX response: updated vote count)
- POST /submit              → submit new problem (HTMX response: success partial)

Admin (protected, auth TBD):
- GET  /admin               → admin dashboard
- GET  /admin/problems      → all problems with status
- GET  /admin/submissions   → unreviewed submissions
- PATCH /admin/problems/{id}/status  → move hunt→forge→strike

## Template structure (target)

templates/
├── base.jinja2              — base layout, nav, hero
├── pages/
│   └── index.jinja2         — full page with all three sections
└── partials/
    ├── problem_card.jinja2  — single problem card (title/tagline/story)
    ├── hunt_section.jinja2  — full Hunt section with cards
    ├── forge_section.jinja2 — Forge section
    ├── strike_section.jinja2 — Strike section
    ├── vote_button.jinja2   — upvote button (HTMX)
    └── submit_form.jinja2   — problem submission form

## CSS conventions

Current site uses CSS custom properties. Maintain these variable names:
--bg: #0F172A (obsidian)
--fg: #F8FAFC (alabaster)
--accent: #E34234 (cinnabar)
--muted: #94A3B8 (slate)

When migrating to Tailwind: configure these as named colors in tailwind.config.js
so existing naming intent carries over. Do not rename the semantic meaning.

## Events to track

Problem voted:   problem_voted    (info, no email)
Problem submitted: problem_submitted (info, action-required email)
Page viewed:     page_viewed_home (info, no email)
Section viewed:  section_viewed   (info, no email)
Admin action:    admin_status_changed (info, no email)

## Development workflow

Local: OrbStack ubuntu-staging container
  Start: ./run.sh (uvicorn --reload)
  URL: http://localhost:8000

Production: Oracle Cloud Ubuntu 24.04 (pending)
  Service: systemd unit aqnas-web.service
  Proxy: Caddy → uvicorn on 127.0.0.1:8000
  Domain: aqnas.xyz

## Key constraints

- Cinnabar (accent) must not exceed 15% of any layout — enforce in every template
- Logo SVG is not modified without explicit brand-designer approval
- The Hunt/Forge/Strike naming is fixed — do not rename sections in code or copy
- No "About" page, no "Services" page, no founder name/photo
- Submit form: no name required, email optional only
- No user accounts in v1 — vote deduplication by IP only
