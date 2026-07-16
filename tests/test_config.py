import pytest
from pydantic import ValidationError

from gateway.config import Settings


def test_missing_database_url_refuses_to_boot(monkeypatch):
    # An app that cannot know its database must not start. _env_file=None
    # keeps a developer's local .env from masking the missing variable.
    monkeypatch.delenv("INFERDESK_DATABASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_database_url_read_from_env(monkeypatch):
    monkeypatch.setenv("INFERDESK_DATABASE_URL", "postgresql+psycopg://u:p@host:5432/db")
    assert Settings(_env_file=None).database_url == "postgresql+psycopg://u:p@host:5432/db"
