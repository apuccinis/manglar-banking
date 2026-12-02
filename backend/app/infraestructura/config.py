"""Configuración por variables de entorno (o archivo .env en backend/)."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

DIR_BACKEND = Path(__file__).resolve().parents[2]


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=DIR_BACKEND / ".env", extra="ignore")

    database_url: str = f"sqlite:///{(DIR_BACKEND / 'manglar.db').as_posix()}"
    # Secreto solo para desarrollo local. En el caso real viene de AWS Secrets Manager.
    jwt_secreto: str = "manglar-solo-desarrollo-local-no-usar-en-produccion"
    jwt_minutos: int = 480
    zona_horaria: str = "America/Bogota"
    dir_salidas: Path = DIR_BACKEND / "salidas"
    dir_respaldos: Path = DIR_BACKEND / "respaldos"
    cors_origenes: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def obtener_configuracion() -> Configuracion:
    return Configuracion()
