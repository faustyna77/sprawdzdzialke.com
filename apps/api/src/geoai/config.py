from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Konfiguracja wyłącznie ze zmiennych środowiskowych."""

    database_url: str
    uldk_url: str = "https://uldk.gugik.gov.pl/"
    uug_url: str = "https://services.gugik.gov.pl/uug/"
    auth_url: str = "http://127.0.0.1:9999"
    """Serwer logowania. W Supabase: https://<projekt>.supabase.co/auth/v1"""
    auth_key: SecretStr = SecretStr("")
    """Klucz publiczny projektu Supabase. Lokalny GoTrue go nie wymaga."""
    report_limit: int = 10
    """Liczba raportów na użytkownika w ciągu 30 dni."""


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # wartości pochodzą ze środowiska
