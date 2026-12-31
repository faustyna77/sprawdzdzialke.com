import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import httpx2
from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from geoai import account, parcels, reports
from geoai.db import get_engine
from geoai.sources.http import TIMEOUT, SourceError

logger = logging.getLogger(__name__)

REQUIRED_EXTENSIONS = frozenset({"postgis", "vector"})


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable", "missing_extensions"]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with httpx2.AsyncClient(timeout=TIMEOUT) as client:
        app.state.http = client
        yield


app = FastAPI(title="GeoAI Property Intelligence API", version="0.1.0", lifespan=lifespan)
app.include_router(parcels.router)
app.include_router(reports.router)
app.include_router(account.router)


@app.exception_handler(SourceError)
async def source_unavailable(_request: Request, _error: SourceError) -> JSONResponse:
    return JSONResponse({"detail": "source_unavailable"}, status.HTTP_503_SERVICE_UNAVAILABLE)


@app.exception_handler(OperationalError)
async def database_unavailable(_request: Request, error: OperationalError) -> JSONResponse:
    logger.error("Baza danych nie odpowiada: %s", type(error.orig).__name__)
    return JSONResponse({"detail": "database_unavailable"}, status.HTTP_503_SERVICE_UNAVAILABLE)


@app.get("/health/live")
def live() -> Liveness:
    """Proces działa. Nie sprawdza zależności."""
    return Liveness()


@app.get("/health/ready", responses={503: {"model": Readiness}})
def ready(response: Response, engine: Annotated[Engine, Depends(get_engine)]) -> Readiness:
    """API może obsługiwać ruch: baza odpowiada i ma wymagane rozszerzenia."""
    try:
        with engine.connect() as connection:
            installed = set(connection.scalars(text("SELECT extname FROM pg_extension")))
    except SQLAlchemyError:
        logger.exception("Baza danych nie odpowiada")
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Readiness(status="unavailable", database="unavailable")

    if not installed >= REQUIRED_EXTENSIONS:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return Readiness(status="unavailable", database="missing_extensions")
    return Readiness(status="ok", database="ok")
