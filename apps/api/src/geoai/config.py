from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Konfiguracja wyłącznie ze zmiennych środowiskowych."""

    database_url: str


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # wartości pochodzą ze środowiska
