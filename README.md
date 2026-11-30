# Campus Hub — Django + PostgreSQL

A fictional local campus information-system project built with Python, Django, PostgreSQL, HTML templates, CSS, and vanilla JavaScript. Open this folder in VS Code; it is the folder containing `manage.py`. This is a learning/demo foundation, not a production service. **Never enter real student, staff, visitor, password, or enrollment data.**

The outer public site uses a clean white background for outsiders. Signed-in campus pages offer technology blue, floral pink, and bright Sunday yellow themes. The seed data creates demo accounts only; departments and campus content begin empty.

## What you need on Windows

Install a Django-supported Python version (3.12, 3.13, or 3.14) and PostgreSQL 16 or later. You do not need Node, npm, pnpm, Docker, or a PowerShell activation script. PostgreSQL must be running on your computer before you run database commands.

## First run in VS Code (PowerShell)

Run these commands in the VS Code terminal, from the folder containing `manage.py`. Do not change PowerShell execution policy.

1. Create a virtual environment:

   ```powershell
   py -3.14 -m venv .venv
   ```

2. Install Python packages using the virtual-environment interpreter directly:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`. In PowerShell:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Create the dedicated local PostgreSQL login and database. In pgAdmin's Query Tool, connect to your local server and run each statement once:

   ```sql
   CREATE USER campus_hub WITH PASSWORD 'campus_demo_local';
   CREATE DATABASE campus_hub_django OWNER campus_hub;
   ```

   If the user or database already exists, do not run its `CREATE` statement again. Instead, confirm that the local password and the `DATABASE_URL` in `.env` match. This project deliberately uses `campus_hub_django`, separate from the older Next.js sample database named `campus_hub`.

5. Create tables and synthetic demo accounts:

   ```powershell
   .\.venv\Scripts\python.exe manage.py check
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py seed_demo
   ```

6. Start the local server:

   ```powershell
   .\.venv\Scripts\python.exe manage.py runserver
   ```

7. Open `http://127.0.0.1:8000` in your browser. Stop the server with `Ctrl+C` in the terminal.

## Demo sign-in

The seed command creates these fictional accounts when missing: `admin`, `viceadmin`, `deptstaff`, `guard`, and `student01` through `student20`. Newly created accounts use the local demo password `campus-demo`. Existing accounts and passwords are preserved; rerunning the seed does not reset an existing `admin` or `viceadmin` password. The accounts are for local demonstrations only; never reuse that password elsewhere. The seed command does not create departments or campus facts.

## Main pages

- `/` — white-background public campus website.
- `/departments/` — public department directory (empty until an administrator adds demo departments).
- `/accounts/login/` and `/accounts/signup/` — synthetic demo sign-in and student-role registration.
- `/hub/` — signed-in stakeholder dashboard.
- `/feed/`, `/calendar/`, `/messages/`, `/tickets/`, `/settings/` — starter campus workflows.
- `/staff/console/` — separate server-side role-gated staff workspace.
- `/visitor/` — guard/admin/vice-admin visitor desk.
- `/campus/map/` — blank public campus map; staff map editor is `/staff/map/`.
- `/campus/3d/` — intentionally under construction.
- `/system-admin/` — Django's built-in administration; create a separate local superuser with `manage.py createsuperuser` if you need that technical site.

## Tests and later work

From the inner project folder (the one containing `manage.py`), run the full suite against the configured PostgreSQL database using the project's virtual environment:

```powershell
.\.venv\Scripts\python.exe manage.py test hub --verbosity 2
```

The PostgreSQL role must be allowed to create a temporary test database. If you need to grant that permission locally, run `ALTER ROLE campus_hub CREATEDB;` in pgAdmin's Query Tool while connected as the `postgres` administrator. After the PostgreSQL test run, remove the temporary privilege with `ALTER ROLE campus_hub NOCREATEDB;`.

For an isolated smoke test that does not connect to PostgreSQL, use the dedicated in-memory SQLite settings instead:

```powershell
.\.venv\Scripts\python.exe manage.py test hub --settings=config.test_settings --verbosity 2
```

The SQLite command does not connect to or modify PostgreSQL and does not change `.env`. Read `IMPLEMENTATION_CHECKLIST.md` for current implemented behavior and `TODO.md` for the full requested feature backlog. Features represented only by data models are not considered finished.

## Data and safety boundary

This is a local simulation. Role checks and tests improve the learning baseline, but they are not a security audit or production certification. Do not publish this project, enter real personal data, or use it for actual campus access, visitor credentialing, enrollment, or password recovery. The demo recovery flow creates a staff-reviewed ticket; it does not send an email or reset a password.
