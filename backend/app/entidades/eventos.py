"""Eventos de dominio. Se publican después del commit por el puerto PublicadorEventos.

Consumidores: notificaciones, monitoreo de riesgos (AML/fraude) y BI (data lake).
"""

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True)
class EventoDominio:
    ocurrido_en: datetime

    @property
    def nombre(self) -> str:
        return type(self).__name__

    def datos(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ClienteVinculado(EventoDominio):
    id_cliente: int
    tipo_cliente: str
    ciudad: str
    nivel_sarlaft: str


@dataclass(frozen=True)
class VinculacionRechazada(EventoDominio):
    id_cliente: int
    motivo: str


@dataclass(frozen=True)
class CuentaAbierta(EventoDominio):
    id_cliente: int
    id_cuenta: int
    numero_cuenta: str
    tipo: str


@dataclass(frozen=True)
class TransaccionRegistrada(EventoDominio):
    id_transaccion: int
    id_cuenta: int
    id_cliente: int
    numero_cuenta: str
    tipo: str
    sentido: str
    canal: str
    valor: str
    saldo_resultante: str
    es_efectivo: bool
    referencia: str | None


@dataclass(frozen=True)
class CDTConstituido(EventoDominio):
    id_cliente: int
    id_cdt: int
    monto: str
    plazo_dias: int
    tasa_ea: str


@dataclass(frozen=True)
class CDTVencido(EventoDominio):
    id_cliente: int
    id_cdt: int
    interes: str
    renovado: bool


@dataclass(frozen=True)
class CreditoSolicitado(EventoDominio):
    id_cliente: int
    id_credito: int
    linea: str
    monto: str


@dataclass(frozen=True)
class CreditoEvaluado(EventoDominio):
    id_cliente: int
    id_credito: int
    puntaje: int
    recomendacion: str


@dataclass(frozen=True)
class CreditoDecidido(EventoDominio):
    id_cliente: int
    id_credito: int
    aprobado: bool
    decidido_por: str


@dataclass(frozen=True)
class CreditoDesembolsado(EventoDominio):
    id_cliente: int
    id_credito: int
    monto: str
    numero_cuenta: str


@dataclass(frozen=True)
class CuotaPagada(EventoDominio):
    id_cliente: int
    id_credito: int
    numero_cuota: int
    valor: str
    saldo_capital: str


@dataclass(frozen=True)
class AlertaRiesgoGenerada(EventoDominio):
    id_cliente: int
    id_evaluacion: int
    tipo_riesgo: str
    descripcion: str
