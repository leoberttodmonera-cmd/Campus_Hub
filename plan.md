# Campus Hub — implementation plan

## Product and delivery scope

Build a local, fictional Campus Hub foundation that the user can open in VS Code on Windows and run with Python, Django, and PostgreSQL. The outer public-information website uses a clean white default appearance for unauthenticated visitors. Signed-in campus workspaces use a selectable technology-blue, floral-pink, or bright-Sunday-yellow theme. The map starts blank; no campus facts, departments, or real identities are invented.

This package is a staged learning project, not a finished or production-ready campus system. The first deliverable is a coherent runnable base with public browsing, demo account flows, role-aware pages, starter department/event/ticket/messaging/visitor/map workflows, setup instructions, and an honest implementation checklist. Advanced features remain checklist items for later iterations.

Use synthetic records only. Seed 24 local demo accounts (four staff roles and twenty student/stakeholder accounts), with the disclosed local demo password `campus-demo`. PostgreSQL is the default and uses a dedicated database named `campus_hub_django`, separate from any older Next.js sample database.

## Design

Use a contemporary campus-tech visual system: dark navy surfaces, crisp bright-blue highlights, restrained glass panels, and quick but reduced-motion-aware transitions for the authenticated blue theme. Offer a clearly distinct soft floral-pink theme and warm bright-yellow theme for signed-in users. Keep the public visitor experience white, editorial, and easy to scan, independent of the signed-in theme. Desktop may use richer glass surfaces; mobile prioritizes legibility, stacked content, and a collapsible navigation. Include a small accessible page-loading treatment that does not block content when JavaScript is unavailable.

Do not use decorative campus photos or made-up institutional facts. Keep the map intentionally blank until the user enters test locations.

## Implementation approach

Use Django 5.2 with server-rendered templates, PostgreSQL through `dj-database-url` and psycopg, static CSS, and small vanilla JavaScript enhancements. Keep schema changes in Django migrations. Add targeted Django tests for core access boundaries and the main workflows. Configure `.env.example` for local PostgreSQL; keep secrets, virtual environments, database files, and caches out of the ZIP.

## Project structure

- `config/`: Django settings and root URL configuration.
- `hub/`: campus domain models, forms, views, role policy, management command, migrations, and tests.
- `templates/hub/`: public, account, stakeholder, staff, map, and visitor views.
- `static/hub/`: theme-aware responsive CSS and small accessible JavaScript enhancements.
- `docs/`: local setup troubleshooting and architecture notes.
- `README.md`: Windows/PostgreSQL setup in beginner-friendly steps.
- `IMPLEMENTATION_CHECKLIST.md`: verified baseline and phased future work.
- `TODO.md`: full acceptance criteria for the deferred user-requested feature areas.
- `AI_HANDOFF.md`: concise continuation notes for future iterations.
