from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
import httpx

from chronodocs.auth import router as auth_router
from chronodocs.config import get_db_settings
from chronodocs.db.session import build_role_engines


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db_settings = get_db_settings()
    engines = build_role_engines(db_settings)
    http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(10.0, connect=5.0),
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
    )
    app.state.db_engines = engines
    app.state.http_client = http_client
    try:
        yield
    finally:
        await http_client.aclose()
        for engine in engines.values():
            engine.dispose()


app = FastAPI(title="ChronoDocs API", version="0.1.0", lifespan=lifespan)
app.include_router(auth_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
