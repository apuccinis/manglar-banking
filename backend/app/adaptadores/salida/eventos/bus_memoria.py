"""Bus de eventos en memoria (simula Amazon MSK / Kafka). Implementa el puerto PublicadorEventos.

Los consumidores se ejecutan en el mismo proceso, después del commit. Un fallo en un consumidor se
registra y no afecta la operación ya confirmada (como pasaría con un consumidor de Kafka).
"""

import logging
from collections import defaultdict
from collections.abc import Callable, Sequence

from app.entidades.eventos import EventoDominio

log = logging.getLogger("manglar.eventos")

Manejador = Callable[[EventoDominio], object]
TODOS = "*"


class BusEnMemoria:
    def __init__(self) -> None:
        self._suscriptores: dict[str, list[tuple[str, Manejador]]] = defaultdict(list)
        self.activo = True

    def suscribir(self, nombre_evento: str, consumidor: str, manejador: Manejador) -> None:
        self._suscriptores[nombre_evento].append((consumidor, manejador))

    def publicar(self, eventos: Sequence[EventoDominio]) -> None:
        if not self.activo:
            return
        for evento in eventos:
            for consumidor, manejador in self._suscriptores[evento.nombre] + self._suscriptores[TODOS]:
                try:
                    manejador(evento)
                except Exception:
                    log.exception("El consumidor %s falló procesando %s", consumidor, evento.nombre)

    def resumen(self) -> dict[str, list[str]]:
        """Topics y consumidores suscritos (para el estado de la plataforma)."""
        return {evento: [c for c, _ in subs] for evento, subs in self._suscriptores.items() if subs}
