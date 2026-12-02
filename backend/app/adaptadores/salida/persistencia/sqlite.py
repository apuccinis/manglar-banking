"""Ajustes propios de SQLite. En PostgreSQL esto se reemplaza por SELECT ... FOR UPDATE o versión."""

from typing import Any

from sqlalchemy import event
from sqlalchemy.engine import Connection, Engine


def configurar_sqlite(motor: Engine) -> None:
    @event.listens_for(motor, "connect")
    def _al_conectar(conexion_dbapi: Any, _registro: Any) -> None:
        # Desactiva el BEGIN implícito de pysqlite para emitir el nuestro.
        conexion_dbapi.isolation_level = None
        cursor = conexion_dbapi.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")  # SQLite las trae apagadas
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    @event.listens_for(motor, "begin")
    def _al_iniciar(conexion: Connection) -> None:
        # Toda operación de negocio lee y actualiza saldos o la cadena de auditoría: se toma el
        # candado de escritura desde el inicio para que dos operaciones no lean el mismo saldo.
        conexion.exec_driver_sql("BEGIN IMMEDIATE")
