# Campus Hub — continuation handoff

## Chosen project
Continue this folder only: `CampusHub-Django-PostgreSQL`. It is the consolidated Python/Django/PostgreSQL project for opening in VS Code on Windows. The uploaded bundle also contained a separate Next.js sample and a SQLite-first Django snapshot; neither is the project to continue. Do not combine them.

## Product decisions
- Public/outsider website: clean white visual style, browsable without an account.
- Signed-in campus workspace: technology blue (default), floral pink, and bright Sunday yellow themes.
- PostgreSQL is the intended/default database, named `campus_hub_django` to avoid colliding with the old `campus_hub` sample.
- All data is fictional. The demo password is `campus-demo`; never enter actual student/staff data.
- The project is an educational foundation. `TODO.md` and `IMPLEMENTATION_CHECKLIST.md` state the implemented baseline and later work. Do not claim the full feature list is complete.

## Local setup
Follow `README.md` from the directory containing `manage.py`, one step at a time. The Windows commands call `.venv\Scripts\python.exe` directly, so the user does not need to change PowerShell execution policy. The user must have Python 3.12/3.13 and PostgreSQL available on their own Windows computer; the sandbox database is not included in the ZIP.

## Engineering rules for follow-up work
1. Inspect the existing model, form, view, template, and tests before changing a feature.
2. Add server-side role and object-level authorization; hiding links is not security.
3. Keep PostgreSQL migrations in sync with model changes and test the new behavior.
4. Preserve the white public site and three signed-in themes. Do not fabricate campus content or replace the palette.
5. Update `IMPLEMENTATION_CHECKLIST.md` only after verification. Keep unresolved feature criteria in `TODO.md`.
6. Do not package `.env`, `.venv`, local database files, secrets, or generated caches.
