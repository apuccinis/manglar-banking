"""Consumidores del bus de eventos (simula consumidores de Kafka). Cada uno llama a un caso de uso."""

from collections.abc import Callable
from typing import Any, Protocol

from app.entidades.eventos import EventoDominio


class Suscriptor(Protocol):
    def suscribir(self, nombre_evento: str, consumidor: str, manejador: Callable[[EventoDominio], object]) -> None: ...


EVENTOS_NOTIFICABLES = (
    "ClienteVinculado",
    "CuentaAbierta",
    "TransaccionRegistrada",
    "CDTConstituido",
    "CDTVencido",
    "CreditoDecidido",
    "CreditoDesembolsado",
    "CuotaPagada",
)


def registrar_consumidores(bus: Suscriptor, fabrica: Any) -> None:
    """`fabrica` crea casos de uso nuevos en cada llamada (ver infraestructura/contenedor.py)."""
    bus.suscribir("TransaccionRegistrada", "monitoreo-riesgos", lambda e: fabrica.monitorear_transaccion().ejecutar(e))
    for nombre in EVENTOS_NOTIFICABLES:
        bus.suscribir(nombre, "notificaciones", lambda e: fabrica.notificar_cliente().ejecutar(e))
    bus.suscribir("*", "data-lake", lambda e: fabrica.registrar_evento_data_lake().ejecutar(e))
