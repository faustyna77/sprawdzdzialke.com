import logging
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Response, status
from pydantic import BaseModel
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from geoai.db import get_engine

logger = logging.getLogger(__name__)

REQUIRED_EXTENSIONS = frozenset({"postgis", "vector"})


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ok", "unavailable"]
    database: Literal["ok", "unavailable", "missing_extensions"]


app = FastAPI(title="GeoAI Property Intelligence API", version="0.1.0")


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
