import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from gateway.db import Base
from gateway.models import Document, DocumentStatus


@pytest.fixture()
def session():
    # In-memory SQLite: model behavior is testable with zero infrastructure.
    # Postgres-specific behavior gets integration tests once endpoints exist.
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with sessionmaker(bind=engine)() as db:
        yield db


def test_new_document_gets_id_and_processing_status(session):
    doc = Document(filename="report.pdf")
    session.add(doc)
    session.commit()
    session.refresh(doc)

    assert isinstance(doc.id, uuid.UUID)
    assert doc.status == DocumentStatus.PROCESSING
    assert doc.error is None
    assert doc.created_at is not None


def test_status_can_move_to_ready(session):
    doc = Document(filename="report.pdf")
    session.add(doc)
    session.commit()

    doc.status = DocumentStatus.READY
    session.commit()
    session.refresh(doc)

    assert doc.status == DocumentStatus.READY


def test_failed_document_records_why(session):
    doc = Document(filename="corrupt.pdf")
    session.add(doc)
    session.commit()

    doc.status = DocumentStatus.FAILED
    doc.error = "not a valid PDF"
    session.commit()
    session.refresh(doc)

    assert doc.status == DocumentStatus.FAILED
    assert doc.error == "not a valid PDF"


def test_status_rejects_values_outside_the_enum(session):
    doc = Document(filename="report.pdf")
    doc.status = "archived"  # not a DocumentStatus
    session.add(doc)

    with pytest.raises(Exception):
        session.commit()
