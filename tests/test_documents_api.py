import io
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import OperationalError

from gateway.config import get_settings
from gateway.db import get_db
from gateway.main import app
from gateway.models import Document, DocumentStatus


def upload(name: str = "report.pdf", content: bytes = b"%PDF-1.4 pretend"):
    return {"file": (name, io.BytesIO(content))}


def test_upload_returns_201_with_id_status_and_location(client):
    response = client.post("/documents", files=upload())

    assert response.status_code == 201
    body = response.json()
    uuid.UUID(body["id"])  # a real UUID, not just any string
    assert body["status"] == "processing"
    assert body["filename"] == "report.pdf"
    assert response.headers["Location"] == f"/documents/{body['id']}"


def test_upload_writes_a_processing_row(client, db_session):
    response = client.post("/documents", files=upload())

    document = db_session.scalars(select(Document)).one()
    assert str(document.id) == response.json()["id"]
    assert document.status == DocumentStatus.PROCESSING


def test_unsupported_file_type_is_415(client):
    response = client.post("/documents", files=upload(name="resume.docx"))
    assert response.status_code == 415


def test_empty_file_is_400(client):
    response = client.post("/documents", files=upload(content=b""))
    assert response.status_code == 400


def test_overlong_filename_is_400(client):
    response = client.post("/documents", files=upload(name="a" * 300 + ".txt"))
    assert response.status_code == 400


def test_oversized_file_is_413(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_bytes", 8)
    response = client.post("/documents", files=upload(content=b"123456789"))
    assert response.status_code == 413


def test_missing_file_field_is_422(client):
    assert client.post("/documents").status_code == 422


def test_database_down_returns_503_with_retry_after():
    def broken_db():
        raise OperationalError("SELECT 1", None, Exception("connection refused"))
        yield  # pragma: no cover — makes this a generator like the real get_db

    app.dependency_overrides[get_db] = broken_db
    try:
        response = TestClient(app).post("/documents", files=upload())
        assert response.status_code == 503
        assert response.headers["Retry-After"] == "5"
    finally:
        app.dependency_overrides.clear()
