from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Konfiguracja wyłącznie ze zmiennych środowiskowych."""

    database_url: str
    uldk_url: str = "https://uldk.gugik.gov.pl/"
    uug_url: str = "https://services.gugik.gov.pl/uug/"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # wartości pochodzą ze środowiska
