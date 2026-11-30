# Database setup notes

The Django settings default to PostgreSQL at `localhost:5432`, database `campus_hub_django`, user `campus_hub`. The `.env.example` file uses a local-only sample password. Copy it to `.env`, then update the URL to match the PostgreSQL login configured on your computer.

Keep this project's database separate from any older preview/sample databases. Migrations create schema; they do not copy records from another database. Running `seed_demo` inserts missing synthetic users and leaves existing accounts unchanged.

For a temporary smoke test only, set `DATABASE_URL=sqlite:///db.sqlite3` in `.env`. Do not assume SQLite test results prove PostgreSQL behavior. Restore the PostgreSQL URL before the intended setup.
