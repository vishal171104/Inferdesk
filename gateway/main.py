"""InferDesk gateway — the only public-facing service."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError

from gateway.config import get_settings
from gateway.db import Base, engine
from gateway.routers import documents

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fail fast: if Postgres is unreachable at boot, crash loudly now rather
    # than serve an API where every real endpoint can only 500. Compose
    # healthchecks/restart policies handle ordering and transient outages.
    # create_all at startup is a Phase A shortcut — replaced by real
    # migrations (Alembic) the first time we have to *change* a table.
    import gateway.models  # noqa: F401  (register tables on Base.metadata)

    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.include_router(documents.router)


@app.exception_handler(OperationalError)
async def database_unavailable(request: Request, exc: OperationalError) -> JSONResponse:
    """The DB dying mid-run is an outage, not a bug: 503 (retryable, our
    side), never 500. Retry-After tells well-behaved clients when to retry;
    pool_pre_ping heals the connection pool once Postgres returns."""
    return JSONResponse(
        status_code=503,
        content={"detail": "database unavailable; try again shortly"},
        headers={"Retry-After": "5"},
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe: answers "is this process able to serve requests?"

    Consumed by machines (load balancers, Docker healthchecks, uptime
    monitors), so it is unauthenticated and deliberately checks no
    dependencies — a dead database must not make the process report dead,
    or an orchestrator would restart healthy containers in a loop.
    """
    return {"status": "ok", "service": settings.app_name}
