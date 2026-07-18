"""API request/response shapes (Pydantic) — separate from ORM models.

The ORM model is the database's shape; the schema is the client's. Keeping
them apart means a table change never leaks into the public API by accident.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from gateway.models import DocumentStatus


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    status: DocumentStatus
    created_at: datetime
