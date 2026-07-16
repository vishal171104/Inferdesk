"""Shared test setup, imported by pytest before any test module.

Unit tests must run on a machine with no Postgres and no .env file, so a
database URL is injected here unless the environment already provides one.
Tests that touch data use their own in-memory SQLite engine instead.
"""

import os

os.environ.setdefault(
    "INFERDESK_DATABASE_URL",
    "postgresql+psycopg://inferdesk:inferdesk@localhost:5432/inferdesk",
)
