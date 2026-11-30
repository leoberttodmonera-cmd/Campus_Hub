"""Isolated, throwaway SQLite settings for local automated tests.

Use with: python manage.py test --settings=config.test_settings
This never connects to or writes to the PostgreSQL development database.
"""
from .settings import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
        "TEST": {"NAME": ":memory:"},
    }
}
