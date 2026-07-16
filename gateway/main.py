"""InferDesk gateway — the only public-facing service."""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from gateway.config import get_settings
from gateway.db import Base, engine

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


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe: answers "is this process able to serve requests?"

    Consumed by machines (load balancers, Docker healthchecks, uptime
    monitors), so it is unauthenticated and deliberately checks no
    dependencies — a dead database must not make the process report dead,
    or an orchestrator would restart healthy containers in a loop.
    """
    return {"status": "ok", "service": settings.app_name}
