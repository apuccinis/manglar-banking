"""Pasarela de pagos simulada (ACH, CENIT, PSE): aprueba salvo que la referencia contenga RECHAZO."""

import hashlib
import logging

from app.casos_uso.puertos.salida import ResultadoPago
from app.entidades.valores import Dinero

log = logging.getLogger("manglar.pagos")


class PasarelaPagosSimulada:
    def _responder(self, sistema: str, referencia: str, valor: Dinero) -> ResultadoPago:
        if "RECHAZO" in referencia.upper():
            log.info("%s rechazó %s por %s", sistema, referencia, valor)
            return ResultadoPago(False, None, f"{sistema}: la entidad destino no confirmó la operación (simulado).")
        codigo = f"{sistema}-{hashlib.sha1(referencia.encode()).hexdigest()[:8].upper()}"
        log.info("%s aprobó %s por %s (%s)", sistema, referencia, valor, codigo)
        return ResultadoPago(True, codigo, "Aprobada")

    def enviar_ach(self, banco_destino: str, cuenta_destino: str, valor: Dinero, referencia: str) -> ResultadoPago:
        return self._responder("ACH", referencia, valor)

    def pagar_pse(self, comercio: str, valor: Dinero, referencia: str) -> ResultadoPago:
        return self._responder("PSE", referencia, valor)
