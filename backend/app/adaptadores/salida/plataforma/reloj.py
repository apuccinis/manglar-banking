"""Implementaciones del puerto Reloj. El batch y los tests usan RelojFijo para simular fechas."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


class RelojSistema:
    def __init__(self, zona: str = "America/Bogota"):
        self._zona = ZoneInfo(zona)

    def ahora(self) -> datetime:
        return datetime.now(self._zona).replace(microsecond=0)

    def hoy(self) -> date:
        return self.ahora().date()


class RelojFijo:
    """Reloj controlable: devuelve la fecha que se le fije y avanza solo cuando se le pide."""

    def __init__(self, momento: datetime):
        self._momento = momento

    def ahora(self) -> datetime:
        return self._momento

    def hoy(self) -> date:
        return self._momento.date()

    def fijar(self, momento: datetime) -> None:
        self._momento = momento

    def avanzar(self, **delta: float) -> None:
        self._momento = self._momento + timedelta(**delta)
