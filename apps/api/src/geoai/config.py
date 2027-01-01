from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Konfiguracja wyłącznie ze zmiennych środowiskowych."""

    database_url: str
    uldk_url: str = "https://uldk.gugik.gov.pl/"
    uug_url: str = "https://services.gugik.gov.pl/uug/"
    gdos_url: str = "https://sdi.gdos.gov.pl/wfs"
    isok_url: str = "https://wody.isok.gov.pl/wss/INSPIRE/INSPIRE_NZ_HY_MZPMRP_WMS"
    sopo_url: str = (
        "https://cbdgmapa.pgi.gov.pl/arcgis/rest/services/geozagrozenia/sopo_obszary/MapServer"
    )
    nmt_url: str = "https://services.gugik.gov.pl/nmt/"
    kiut_url: str = "https://integracja.gugik.gov.pl/cgi-bin/KrajowaIntegracjaUzbrojeniaTerenu"
    overpass_url: str = "https://overpass.private.coffee/api/interpreter"
    auth_url: str = "http://127.0.0.1:9999"
    """Serwer logowania. W Supabase: https://<projekt>.supabase.co/auth/v1"""
    auth_key: SecretStr = SecretStr("")
    """Klucz publiczny projektu Supabase. Lokalny GoTrue go nie wymaga."""
    report_limit: int = 10
    """Liczba raportów na użytkownika w ciągu 30 dni."""


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]  # wartości pochodzą ze środowiska
