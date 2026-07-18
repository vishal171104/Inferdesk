"""Document endpoints."""

import os

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from gateway.config import get_settings
from gateway.db import get_db
from gateway.models import Document
from gateway.schemas import DocumentOut

router = APIRouter(prefix="/documents", tags=["documents"])

SUPPORTED_EXTENSIONS = {".pdf", ".txt"}


@router.post("", status_code=status.HTTP_201_CREATED, response_model=DocumentOut)
async def upload_document(
    file: UploadFile,
    response: Response,
    db: Session = Depends(get_db),
) -> Document:
    """Accept a document, record it, and return its ID immediately.

    Validation is cheapest-first: name checks happen before a single byte is
    read. The file's *content* is not inspected here — a lying extension is
    the extraction step's problem, which will flip the document to FAILED.
    """
    filename = file.filename or ""
    extension = os.path.splitext(filename)[1].lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"unsupported file type '{extension or 'none'}'; accepted: .pdf, .txt",
        )
    if len(filename) > 255:
        # Postgres enforces VARCHAR(255); reject here so the client gets a
        # clear 400 instead of a mysterious 500 from a database error.
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="filename longer than 255 characters"
        )

    limit = get_settings().max_upload_bytes
    # Read at most limit+1 bytes: enough to prove "too big" without ever
    # holding an arbitrarily large upload in memory.
    contents = await file.read(limit + 1)
    if len(contents) > limit:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"file exceeds the {limit}-byte limit",
        )
    if not contents:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="file is empty")

    document = Document(filename=filename)
    db.add(document)
    db.commit()
    db.refresh(document)

    # The bytes just read are deliberately dropped for now: the synchronous
    # extract→chunk→embed pipeline is the next component and will consume
    # them right here, inside this request, per the Phase A design.
    response.headers["Location"] = f"/documents/{document.id}"
    return document
