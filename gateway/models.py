"""ORM models — the shape of truth in Postgres."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from gateway.db import Base


class DocumentStatus(str, enum.Enum):
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class Document(Base):
    """One uploaded file and its processing lifecycle.

    The owner column (multi-tenancy) is deliberately absent: it arrives with
    the auth component, and adding it will be our first schema migration.
    """

    __tablename__ = "documents"

    # UUID generated in Python, not by the DB: the API can hand the client
    # an ID without a database round-trip (matters once ingestion is async).
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    filename: Mapped[str] = mapped_column(String(255))
    # native_enum=False stores a VARCHAR + CHECK constraint instead of a
    # Postgres ENUM type — adding a status later is an ALTER, not surgery.
    # create_constraint/validate_strings are NOT defaults: without them the
    # column silently accepts any string (a test caught exactly that).
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(
            DocumentStatus,
            native_enum=False,
            create_constraint=True,
            validate_strings=True,
            values_callable=lambda e: [m.value for m in e],
        ),
        default=DocumentStatus.PROCESSING,
    )
    # Why did processing fail? NULL unless status is FAILED.
    error: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
