"""Controller de Captación: apertura de cuentas (UC-002, UC-003) y movimientos (UC-005)."""

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.adaptadores.entrada.api_rest.schemas.comunes import (
    ClienteSalida,
    CuentaSalida,
    TransaccionSalida,
    cliente_salida,
    cuenta_salida,
    transaccion_salida,
)
from app.casos_uso.captacion.cuentas import ComandoAbrirCuenta
from app.entidades.captacion import TipoCuenta
from app.entidades.errores import DatoInvalido
from app.entidades.gobierno import CodigoCanal
from app.entidades.valores import Dinero

router = APIRouter(prefix="/api/v1/cuentas", tags=["Captación"])


class AbrirCuentaEntrada(BaseModel):
    id_cliente: int | None = Field(default=None, description="Lo toma del token si es un cliente")
    tipo: TipoCuenta
    cupo_sobregiro: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    canal: CodigoCanal = CodigoCanal.WEB


class ExtractoSalida(BaseModel):
    cuenta: CuentaSalida
    titular: ClienteSalida
    total: int
    movimientos: list[TransaccionSalida]


@router.post(
    "", response_model=CuentaSalida, status_code=status.HTTP_201_CREATED, summary="Abrir cuenta de ahorro o corriente"
)
def abrir(entrada: AbrirCuentaEntrada, actor: ActorActual, fabrica: Fabrica) -> CuentaSalida:
    id_cliente = actor.id_cliente if actor.es_cliente else entrada.id_cliente
    if id_cliente is None:
        raise DatoInvalido("Indica el cliente titular de la cuenta.")
    cupo = Dinero(entrada.cupo_sobregiro) if entrada.cupo_sobregiro is not None else None
    canal = entrada.canal if actor.es_cliente else CodigoCanal.OFICINA
    cuenta = fabrica.abrir_cuenta().ejecutar(ComandoAbrirCuenta(actor, id_cliente, entrada.tipo, cupo, canal))
    return cuenta_salida(cuenta)


@router.get("/{numero_cuenta}/movimientos", response_model=ExtractoSalida, summary="Saldo y movimientos de una cuenta")
def movimientos(
    numero_cuenta: str,
    actor: ActorActual,
    fabrica: Fabrica,
    desde: date | None = None,
    hasta: date | None = None,
    limite: int = Query(50, ge=1, le=200),
    desplazamiento: int = Query(0, ge=0),
) -> ExtractoSalida:
    e = fabrica.consultar_movimientos().ejecutar(
        actor, numero_cuenta=numero_cuenta, desde=desde, hasta=hasta, limite=limite, desplazamiento=desplazamiento
    )
    return ExtractoSalida(
        cuenta=cuenta_salida(e.cuenta),
        titular=cliente_salida(e.titular),
        total=e.movimientos.total,
        movimientos=[transaccion_salida(t) for t in e.movimientos.elementos],
    )
