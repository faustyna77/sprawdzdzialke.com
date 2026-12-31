"""Użytkownik potwierdzony przez serwer logowania (GoTrue, czyli Supabase Auth)."""

import logging
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

import httpx2
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from geoai.config import Settings, get_settings
from geoai.sources.http import http_client

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class User:
    id: UUID
    email: str


def _unavailable(reason: str) -> HTTPException:
    logger.error("Serwer logowania niedostępny: %s", reason)
    return HTTPException(503, detail="auth_unavailable")


class AuthClient:
    def __init__(self, http: httpx2.AsyncClient, settings: Settings) -> None:
        self._http = http
        self._url = settings.auth_url.rstrip("/")
        self._headers = {"apikey": settings.auth_key.get_secret_value()}

    async def user(self, token: str) -> User:
        # Pytamy serwer zamiast sprawdzać sam podpis, bo wylogowanie ma działać od razu.
        try:
            response = await self._http.get(
                f"{self._url}/user", headers={**self._headers, "Authorization": f"Bearer {token}"}
            )
        except httpx2.HTTPError as error:
            raise _unavailable(type(error).__name__) from error
        if response.status_code in (401, 403):
            raise HTTPException(401, detail="unauthorized")
        if response.status_code != 200:
            raise _unavailable(f"HTTP {response.status_code}")
        try:
            body = response.json()
            return User(id=UUID(body["id"]), email=body["email"])
        except (ValueError, KeyError, TypeError) as error:
            raise _unavailable("nieoczekiwana odpowiedź") from error

    async def check_password(self, email: str, password: str) -> bool:
        try:
            response = await self._http.post(
                f"{self._url}/token",
                params={"grant_type": "password"},
                headers=self._headers,
                json={"email": email, "password": password},
            )
        except httpx2.HTTPError as error:
            raise _unavailable(type(error).__name__) from error
        if response.status_code == 200:
            return True
        if response.status_code == 400:
            return False
        raise _unavailable(f"HTTP {response.status_code}")


def _auth(request: Request, settings: Annotated[Settings, Depends(get_settings)]) -> AuthClient:
    return AuthClient(http_client(request), settings)


Auth = Annotated[AuthClient, Depends(_auth)]


async def _current_user(
    auth: Auth,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
) -> User:
    if credentials is None:
        raise HTTPException(401, detail="unauthorized")
    return await auth.user(credentials.credentials)


CurrentUser = Annotated[User, Depends(_current_user)]
