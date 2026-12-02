"""Listas restrictivas simuladas (UIAF / SARLAFT): un archivo JSON con documentos marcados."""

import json
from pathlib import Path

from app.casos_uso.puertos.salida import ResultadoListas
from app.entidades.clientes import CategoriaLista
from app.entidades.valores import TipoDocumento

RUTA_POR_DEFECTO = Path(__file__).with_name("listas.json")


class ListasRestrictivasArchivo:
    def __init__(self, ruta: Path = RUTA_POR_DEFECTO):
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        self._indice: dict[tuple[str, str], tuple[CategoriaLista, str]] = {}
        for categoria in (CategoriaLista.PEP, CategoriaLista.BLOQUEO):  # BLOQUEO prevalece
            for fila in datos.get(categoria.value, []):
                clave = (fila["tipo_documento"], fila["numero_documento"])
                self._indice[clave] = (categoria, fila["lista"])

    def consultar(self, tipo_documento: TipoDocumento, numero_documento: str) -> ResultadoListas:
        encontrado = self._indice.get((tipo_documento.value, numero_documento))
        if encontrado is None:
            return ResultadoListas(CategoriaLista.LIMPIO)
        return ResultadoListas(encontrado[0], encontrado[1])
