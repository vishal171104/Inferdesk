# InferDesk

A document-intelligence API (RAG-as-a-platform): clients upload documents,
ask questions, and receive streamed, source-cited answers. Backend only — no UI.

**Status: Phase A (monolith), in progress.**

## Current architecture

A single FastAPI service (`gateway/`) backed by PostgreSQL (pgvector image,
via Docker Compose).

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness probe — no auth, no dependency checks |
| `POST /documents` | Upload a `.pdf`/`.txt` (multipart field `file`) → `201` with document ID, status `processing`, `Location` header. Rejections: unsupported type `415`, empty `400`, over 10 MiB `413`, DB down `503` |

```bash
curl -F "file=@report.pdf" http://127.0.0.1:8000/documents
# {"id":"5efa15b1-...","filename":"report.pdf","status":"processing",...}
```

Uploaded bytes are read (bounded by `INFERDESK_MAX_UPLOAD_BYTES`) but not yet
processed — the synchronous extract→chunk→embed pipeline is the next
component, so documents currently stay `processing`.

**Database:** one table so far, `documents` — one row per uploaded file:
UUID id, filename, status (`processing → ready / failed`, enforced by a CHECK
constraint), an `error` column explaining failures, timestamps. Tables are
created at app startup (`create_all`) — a deliberate Phase A shortcut that
real migrations (Alembic) will replace the first time a table has to change.

**Failure behavior (by design):**
- Missing/invalid config → the app refuses to start with a validation error.
- Postgres down at startup → the app crashes loudly ("fail fast") instead of
  serving an API where every real endpoint would 500. Orchestrators and
  Compose healthchecks own restarts and ordering.
- Postgres restarts mid-run → the connection pool self-heals (`pool_pre_ping`).

## Run locally

```bash
# Python 3.12 (pinned in .python-version, via pyenv)
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

docker compose up -d          # starts Postgres
uvicorn gateway.main:app --reload
# → http://127.0.0.1:8000/health
```

## Test

```bash
pytest
```

Unit tests need no infrastructure: model tests run on in-memory SQLite (a
speed/fidelity trade-off — Postgres-specific behavior is covered by
integration tests as endpoints appear).
