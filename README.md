# AQNAS

Notice the gap. Forge solutions. Strike.

AQNAS finds real-world frustrations and builds focused solutions for them. No meetings. No hand-holding. Problems in, solutions out.

Website: https://aqnas.xyz

## How it works

The site tracks work across three stages:

- **The Gap** — problems we're looking at right now
- **The Forge** — solutions being built
- **The Strike** — problems solved and shipped

Every problem starts in The Gap and moves through The Forge until it lands in The Strike. The board is public — anyone can see what's being worked on.

## Admin

The admin board at `/admin/board` is a Kanban interface where problems are created, moved between stages, and deleted. Protected by password.

## For developers

Requires Python 3.12+, [uv](https://docs.astral.sh/uv/), and the [Tailwind CSS v4 standalone CLI](https://tailwindcss.com/docs/installation) (`tailwindcss` on PATH). Alpine.js loads from CDN — no local install needed.

```sh
export ADMIN_PASSWORD="your-password-at-least-8-characters"
sh run.sh
```

See [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) for architecture, deployment, infrastructure, and local staging setup.
