"""Data lake simulado: JSONL particionado por fecha en salidas/data_lake/ (simula Amazon S3)."""

import json
from datetime import date
from pathlib import Path
from typing import Any


class DataLakeArchivos:
    def __init__(self, raiz: Path):
        self._raiz = raiz

    def escribir(self, dataset: str, fecha: date, registros: list[dict[str, Any]]) -> str:
        carpeta = self._raiz / dataset / f"fecha={fecha.isoformat()}"
        carpeta.mkdir(parents=True, exist_ok=True)
        archivo = carpeta / "parte-0000.jsonl"
        with archivo.open("a", encoding="utf-8") as f:
            for r in registros:
                f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
        return archivo.relative_to(self._raiz).as_posix()

    def listar(self) -> list[dict[str, Any]]:
        if not self._raiz.exists():
            return []
        archivos = []
        for a in sorted(self._raiz.rglob("*.jsonl")):
            with a.open(encoding="utf-8") as f:
                lineas = sum(1 for _ in f)
            archivos.append(
                {"ruta": a.relative_to(self._raiz).as_posix(), "registros": lineas, "bytes": a.stat().st_size}
            )
        return archivos
