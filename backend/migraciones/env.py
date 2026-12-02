"""Migraciones Alembic. Las mismas sirven para SQLite (prototipo) y PostgreSQL (caso real)."""

from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import create_engine

from app.adaptadores.salida.persistencia.modelos import Base
from app.adaptadores.salida.persistencia.tipos import DecimalExacto
from app.infraestructura.config import obtener_configuracion

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

URL = obtener_configuracion().database_url


def render_item(tipo: str, objeto: Any, contexto: Any) -> str | bool:
    if tipo == "type" and isinstance(objeto, DecimalExacto):
        contexto.imports.add("from app.adaptadores.salida.persistencia.tipos import DecimalExacto")
        return f"DecimalExacto({objeto.precision}, {objeto.escala})"
    return False


OPCIONES: dict[str, Any] = {
    "target_metadata": Base.metadata,
    "render_as_batch": True,  # SQLite no soporta bien ALTER TABLE
    "render_item": render_item,
    "compare_type": True,
}


def correr_offline() -> None:
    context.configure(url=URL, literal_binds=True, **OPCIONES)
    with context.begin_transaction():
        context.run_migrations()


def correr_online() -> None:
    motor = create_engine(URL)
    with motor.connect() as conexion:
        context.configure(connection=conexion, **OPCIONES)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    correr_offline()
else:
    correr_online()
