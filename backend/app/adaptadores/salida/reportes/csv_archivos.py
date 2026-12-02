"""Reportes regulatorios simulados (Superfinanciera / DIAN): archivos CSV en salidas/reportes/."""

import csv
from datetime import datetime
from pathlib import Path
from typing import Any


class GeneradorReportesCSV:
    def __init__(self, carpeta: Path):
        self._carpeta = carpeta

    def generar_csv(self, nombre: str, columnas: list[str], filas: list[list[Any]]) -> str:
        self._carpeta.mkdir(parents=True, exist_ok=True)
        archivo = self._carpeta / f"{nombre}.csv"
        with archivo.open("w", encoding="utf-8", newline="") as f:
            escritor = csv.writer(f, delimiter=";")
            escritor.writerow(columnas)
            escritor.writerows(filas)
        return f"reportes/{archivo.name}"

    def listar(self) -> list[dict[str, Any]]:
        if not self._carpeta.exists():
            return []
        return [
            {
                "archivo": f"reportes/{a.name}",
                "bytes": a.stat().st_size,
                "modificado": datetime.fromtimestamp(a.stat().st_mtime).isoformat(timespec="seconds"),
            }
            for a in sorted(self._carpeta.glob("*.csv"), key=lambda a: a.stat().st_mtime, reverse=True)
        ]
