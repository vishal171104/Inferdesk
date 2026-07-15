# InferDesk

A document-intelligence API (RAG-as-a-platform): clients upload documents,
ask questions, and receive streamed, source-cited answers. Backend only — no UI.

**Status: Phase A (monolith), in progress.**

## Current architecture

A single FastAPI service (`gateway/`). So far it exposes:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness probe — no auth, no dependency checks |

Configuration is loaded from environment variables (prefix `INFERDESK_`) or a
local `.env` file via pydantic-settings, and validated at startup: invalid
values stop the app from booting.

## Run locally

```bash
# Python 3.12 (pinned in .python-version, via pyenv)
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env

uvicorn gateway.main:app --reload
# → http://127.0.0.1:8000/health
```

## Test

```bash
pytest
```
