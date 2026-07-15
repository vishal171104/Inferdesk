import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from gateway.config import Settings
from gateway.main import app

client = TestClient(app)


def test_health_returns_200_with_ok_status():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "inferdesk"


def test_health_is_a_get_only_endpoint():
    assert client.post("/health").status_code == 405


def test_invalid_environment_refuses_to_boot(monkeypatch):
    # Fail-fast: a typo'd environment must crash configuration loading,
    # not let the app start half-configured.
    monkeypatch.setenv("INFERDESK_ENVIRONMENT", "prod")
    with pytest.raises(ValidationError):
        Settings()


def test_environment_read_from_env_var(monkeypatch):
    monkeypatch.setenv("INFERDESK_ENVIRONMENT", "test")
    assert Settings().environment == "test"
