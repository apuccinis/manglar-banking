"""Respaldo y restauración del archivo SQLite con la API de backup de sqlite3 (en el caso real: AWS Backup,
snapshots de Aurora y región de recuperación)."""

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from app.entidades.errores import DatoInvalido, NoEncontrado


class RespaldosSQLite:
    def __init__(self, motor: Engine, carpeta: Path, carpeta_auditoria: Path):
        self._motor = motor
        self._carpeta = carpeta
        self._carpeta_auditoria = carpeta_auditoria

    def _exigir_sqlite(self) -> None:
        if self._motor.dialect.name != "sqlite":
            raise DatoInvalido("En PostgreSQL / Aurora los respaldos los hace AWS Backup (snapshots).")

    def crear(self, etiqueta: str) -> dict[str, Any]:
        self._exigir_sqlite()
        self._carpeta.mkdir(parents=True, exist_ok=True)
        sufijo = re.sub(r"[^a-z0-9-]", "", etiqueta.lower().replace(" ", "-"))[:30]
        nombre = f"manglar-{datetime.now():%Y%m%d-%H%M%S}{'-' + sufijo if sufijo else ''}.db"
        destino = sqlite3.connect(self._carpeta / nombre)
        crudo = self._motor.raw_connection()
        try:
            crudo.driver_connection.backup(destino)  # type: ignore[union-attr]
        finally:
            crudo.close()
            destino.close()
        return self._describir(self._carpeta / nombre)

    def listar(self) -> list[dict[str, Any]]:
        if not self._carpeta.exists():
            return []
        archivos = sorted(self._carpeta.glob("manglar-*.db"), key=lambda a: a.stat().st_mtime, reverse=True)
        return [self._describir(a) for a in archivos]

    def restaurar(self, nombre: str) -> dict[str, Any]:
        self._exigir_sqlite()
        archivo = self._carpeta / Path(nombre).name
        if not archivo.exists():
            raise NoEncontrado(f"No existe el respaldo {nombre}.")
        exportada = self._exportar_auditoria()
        origen = sqlite3.connect(archivo)
        crudo = self._motor.raw_connection()
        try:
            origen.backup(crudo.driver_connection)  # type: ignore[arg-type]
        finally:
            crudo.close()
            origen.close()
        return {"respaldo": archivo.name, "auditoria_previa_exportada": exportada}

    def _exportar_auditoria(self) -> str:
        """Copia la cadena de auditoría vigente antes de restaurar, para no perder evidencia."""
        self._carpeta_auditoria.mkdir(parents=True, exist_ok=True)
        archivo = self._carpeta_auditoria / f"cadena-previa-restauracion-{datetime.now():%Y%m%d-%H%M%S}.jsonl"
        with self._motor.connect() as con, archivo.open("w", encoding="utf-8") as f:
            for fila in con.execute(text("SELECT * FROM registro_auditoria ORDER BY id_evento")).mappings():
                f.write(json.dumps(dict(fila), ensure_ascii=False, default=str) + "\n")
        return f"auditoria/{archivo.name}"

    @staticmethod
    def _describir(archivo: Path) -> dict[str, Any]:
        return {
            "nombre": archivo.name,
            "bytes": archivo.stat().st_size,
            "creado": datetime.fromtimestamp(archivo.stat().st_mtime).isoformat(timespec="seconds"),
        }
