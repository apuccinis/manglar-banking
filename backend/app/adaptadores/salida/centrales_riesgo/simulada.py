"""Centrales de riesgo simuladas (Datacrédito / TransUnion): puntaje determinista 150–950."""

import hashlib

from app.entidades.valores import TipoDocumento


class CentralRiesgoSimulada:
    MINIMO = 150
    MAXIMO = 950

    def consultar_puntaje(self, tipo_documento: TipoDocumento, numero_documento: str) -> int:
        resumen = hashlib.sha256(f"{tipo_documento.value}:{numero_documento}".encode()).hexdigest()
        return self.MINIMO + int(resumen[:8], 16) % (self.MAXIMO - self.MINIMO + 1)
