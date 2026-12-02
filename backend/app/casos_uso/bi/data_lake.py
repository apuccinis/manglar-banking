"""UC-018 Gestionar Data Lake y BI: aterrizaje de eventos en la zona cruda del data lake."""

from app.casos_uso.puertos.salida import AlmacenDataLake
from app.entidades.eventos import EventoDominio


class RegistrarEventoEnDataLake:
    def __init__(self, almacen: AlmacenDataLake):
        self._almacen = almacen

    def ejecutar(self, evento: EventoDominio) -> str:
        registro = {"evento": evento.nombre, **evento.datos()}
        return self._almacen.escribir("eventos", evento.ocurrido_en.date(), [registro])
