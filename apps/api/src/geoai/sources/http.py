import asyncio
import logging
from collections.abc import Mapping

import httpx2
from fastapi import Request

logger = logging.getLogger(__name__)

TIMEOUT = httpx2.Timeout(8.0, connect=4.0)
ATTEMPTS = 2
RETRY_DELAY_S = 0.3


class SourceError(Exception):
    """Źródło nie odpowiedziało albo odpowiedź jest niezrozumiała.

    To nie jest to samo co brak wyników: nie wolno z tego wnioskować, że czegoś nie ma.
    """

    def __init__(self, source: str, reason: str) -> None:
        super().__init__(f"{source}: {reason}")
        self.source = source


def http_client(request: Request) -> httpx2.AsyncClient:
    """Wspólny klient HTTP, otwarty przez cały czas działania API."""
    client = request.app.state.http
    assert isinstance(client, httpx2.AsyncClient)  # noqa: S101
    return client


async def fetch(
    client: httpx2.AsyncClient,
    source: str,
    url: str,
    params: Mapping[str, str],
    *,
    method: str = "GET",
    timeout: float | None = None,
    attempts: int = ATTEMPTS,
) -> httpx2.Response:
    """Wysyła zapytanie, ponawiając błędy sieci i 5xx. Treść 200 ocenia adapter."""
    reason = ""
    for attempt in range(attempts):
        if attempt:
            await asyncio.sleep(RETRY_DELAY_S)
        try:
            response = await client.request(
                method,
                url,
                params=params if method == "GET" else None,
                data=params if method == "POST" else None,
                timeout=httpx2.Timeout(timeout, connect=4.0) if timeout else TIMEOUT,
                # KIUT przekierowuje do serwerów powiatów.
                follow_redirects=True,
            )
        except httpx2.HTTPError as error:
            reason = type(error).__name__
            continue
        if response.is_success:
            return response
        reason = f"HTTP {response.status_code}"
        if response.status_code < 500:
            break
    logger.warning("Źródło %s niedostępne: %s", source, reason)
    raise SourceError(source, reason)


async def fetch_text(
    client: httpx2.AsyncClient, source: str, url: str, params: Mapping[str, str]
) -> str:
    return (await fetch(client, source, url, params)).text
