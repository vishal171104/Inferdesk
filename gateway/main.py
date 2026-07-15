"""InferDesk gateway — the only public-facing service."""

from fastapi import FastAPI

from gateway.config import get_settings

settings = get_settings()

app = FastAPI(title=settings.app_name)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe: answers "is this process able to serve requests?"

    Consumed by machines (load balancers, Docker healthchecks, uptime
    monitors), so it is unauthenticated and deliberately checks no
    dependencies — a dead database must not make the process report dead,
    or an orchestrator would restart healthy containers in a loop.
    """
    return {"status": "ok", "service": settings.app_name}
