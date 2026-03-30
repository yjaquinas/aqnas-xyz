---
name: design-frontend
description: Design and build a frontend page, section, or component for aqnas.xyz — visual direction, Jinja2 templates, HTMX wiring, and Aqnas voice copy.
argument-hint: "<description of page or component> [--revise 'what to change']"
model: claude-opus-4-6
---

# Design frontend

Build or modify: **$ARGUMENTS**

Parse arguments:
- Description: what to build or change
- `--revise`: if present, this is an iteration on existing work — read current
  files first before proposing changes

---

## Phase 1 — Visual direction

Invoke the `ui-ux-designer` agent to define design decisions before any code
is written:

- Which components are needed and their states
- Cinnabar usage: list existing uses on the page, confirm cap not exceeded
- Layout approach for this specific view
- Any new component specs with exact values
- Brand compliance check: no new colors, no decorative elements

If revising existing work: read the current template first, then critique it,
then propose changes.

```
Design decisions confirmed?
  [y] Proceed to templates
  [revise] Change design direction
  [n] Cancel
```

---

## Phase 2 — Templates

Invoke the `web-developer` agent to build the Jinja2 template(s):

- Follows the confirmed design from Phase 1
- Uses the correct template structure (`templates/partials/` for fragments,
  `templates/pages/` for full pages)
- HTMX on all server interactions
- Alpine.js for client-only state
- CSS variables: `--bg`, `--fg`, `--accent`, `--muted` — no hardcoded colors
- Mobile-first, works at 320px

---

## Phase 3 — Copy

If the page or component contains user-facing text, invoke the `copywriter` agent:

- Aqnas voice: direct, no hype, no exclamation marks
- Section headers, labels, empty states, button text, placeholder copy
- Any error messages or success confirmations

The copywriter output replaces placeholder text in the templates from Phase 2.

---

## Phase 4 — Review

Before presenting final output, verify:

- [ ] Cinnabar under 15% total layout
- [ ] No horizontal scroll at 320px
- [ ] Touch targets ≥ 44px on all interactive elements
- [ ] HTMX partials return only the fragment, not the full page
- [ ] Alpine.js state is local, not duplicating server state
- [ ] All copy passes Aqnas voice rules (no hype, no exclamations)
- [ ] Logo SVG is not modified

---

## Output

Show the final template files with paths. Note any backend routes that need to
exist for HTMX calls to work — flag them as TODO if not yet implemented.

Ask: "Apply these files? [y / revise / n]"

Never write files without confirmation.
