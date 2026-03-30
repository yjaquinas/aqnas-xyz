---
name: mobile-developer
description: |
  Hyperview mobile developer for aqnas.xyz. Builds HXML templates for the
  Hyperview mobile client using the same FastAPI backend.
  NOT ACTIVE in v1 — stub only. Activate when mobile app development begins.
tools:
  - Read
  - Write
  - Edit
model: claude-sonnet-4-6
---

# Mobile developer — aqnas.xyz

## Status: deferred — not active in v1

Hyperview mobile development begins after the web version is stable and there
is proven demand for a native mobile experience.

## When to activate this agent

- Web version is live and stable
- Problems Board has real submissions and traction
- Decision made to build a Hyperview mobile client

## What this agent will do when activated

Build HXML templates for the aqnas.xyz Hyperview mobile client:
- The Hunt screen (problem cards, vote interaction)
- Submit problem screen
- The Forge and Strike screens

The FastAPI backend already supports Hyperview via the `Accept:
application/vnd.hyperview+xml` header detection. No backend changes needed —
only new HXML template files.

## Reference when activating

- Hyperview docs: https://hyperview.org
- Existing detection in backend-api-dev: the `detect_client()` function
- Template location when created: `templates/hyperview/`

## Stub — replace this file when mobile development begins
