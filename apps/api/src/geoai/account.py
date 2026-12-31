"""Dane konta i jego usunięcie."""

from typing import Annotated

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, SecretStr, StringConstraints
from sqlalchemy import Engine, text

from geoai.auth import Auth, CurrentUser, User
from geoai.db import user_transaction
from geoai.reports import Config, Database, usage

router = APIRouter(tags=["account"])


class Account(BaseModel):
    email: str
    reports_used: int
    reports_limit: int


class DeleteAccount(BaseModel):
    password: Annotated[SecretStr, StringConstraints(max_length=200)]


@router.get("/account")
def get_account(user: CurrentUser, engine: Database, settings: Config) -> Account:
    with user_transaction(engine, user.id) as connection:
        used = usage(connection)
    return Account(email=user.email, reports_used=used, reports_limit=settings.report_limit)


def _delete_everything(engine: Engine, user: User) -> None:
    # Jedna transakcja: nie może zostać konto bez danych ani dane bez konta.
    with engine.begin() as connection:
        for statement in (
            "DELETE FROM app.parcels WHERE user_id = :id",
            "DELETE FROM app.report_usage WHERE user_id = :id",
            "DELETE FROM auth.users WHERE id = :id",
        ):
            connection.execute(text(statement), {"id": user.id})


# POST, bo część serwerów pośredniczących usuwa treść żądania DELETE.
@router.post("/account/delete", status_code=204, responses={403: {}})
async def delete_account(
    body: DeleteAccount, user: CurrentUser, auth: Auth, engine: Database
) -> None:
    """Usuwa konto, działki i raporty. Wymaga hasła, bo tego nie da się cofnąć."""
    if not await auth.check_password(user.email, body.password.get_secret_value()):
        raise HTTPException(403, detail="wrong_password")
    await run_in_threadpool(_delete_everything, engine, user)
