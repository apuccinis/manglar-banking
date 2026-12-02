"""Controller de Operaciones y pagos (UC-010): caja, transferencias, ACH y PSE."""

from decimal import Decimal

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.adaptadores.entrada.api_rest.schemas.comunes import (
    Monto,
    NotificacionSalida,
    TransaccionSalida,
    notificacion_salida,
    transaccion_salida,
)
from app.casos_uso.operaciones.pagos import (
    ComandoACH,
    ComandoEfectivo,
    ComandoPSE,
    ComandoTransferencia,
    ResultadoOperacion,
)
from app.entidades.gobierno import CodigoCanal
from app.entidades.valores import Dinero

router = APIRouter(prefix="/api/v1/operaciones", tags=["Operaciones y pagos"])


class EfectivoEntrada(BaseModel):
    numero_cuenta: str
    valor: Monto


class TransferenciaEntrada(BaseModel):
    cuenta_origen: str
    cuenta_destino: str
    valor: Monto
    canal: CodigoCanal = CodigoCanal.WEB


class ACHEntrada(BaseModel):
    cuenta_origen: str
    banco_destino: str = Field(min_length=2, max_length=60)
    cuenta_destino: str = Field(min_length=4, max_length=20)
    valor: Monto
    canal: CodigoCanal = CodigoCanal.WEB
    referencia: str = Field(default="", max_length=40)


class PSEEntrada(BaseModel):
    cuenta_origen: str
    comercio: str = Field(min_length=2, max_length=60)
    valor: Monto
    canal: CodigoCanal = CodigoCanal.WEB
    referencia: str = Field(default="", max_length=40)


class OperacionSalida(BaseModel):
    referencia: str
    saldo_resultante: Decimal
    autorizacion: str | None
    transacciones: list[TransaccionSalida]


def _salida(r: ResultadoOperacion) -> OperacionSalida:
    return OperacionSalida(
        referencia=r.referencia,
        saldo_resultante=r.saldo_resultante.valor,
        autorizacion=r.autorizacion,
        transacciones=[transaccion_salida(t) for t in r.transacciones],
    )


@router.post(
    "/consignaciones",
    response_model=OperacionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Consignación en efectivo (caja)",
)
def consignar(entrada: EfectivoEntrada, actor: ActorActual, fabrica: Fabrica) -> OperacionSalida:
    return _salida(fabrica.consignar().ejecutar(ComandoEfectivo(actor, entrada.numero_cuenta, Dinero(entrada.valor))))


@router.post(
    "/retiros", response_model=OperacionSalida, status_code=status.HTTP_201_CREATED, summary="Retiro en efectivo (caja)"
)
def retirar(entrada: EfectivoEntrada, actor: ActorActual, fabrica: Fabrica) -> OperacionSalida:
    return _salida(fabrica.retirar().ejecutar(ComandoEfectivo(actor, entrada.numero_cuenta, Dinero(entrada.valor))))


@router.post(
    "/transferencias",
    response_model=OperacionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Transferencia entre cuentas Manglar",
)
def transferir(entrada: TransferenciaEntrada, actor: ActorActual, fabrica: Fabrica) -> OperacionSalida:
    canal = entrada.canal if actor.es_cliente else CodigoCanal.OFICINA
    comando = ComandoTransferencia(actor, entrada.cuenta_origen, entrada.cuenta_destino, Dinero(entrada.valor), canal)
    return _salida(fabrica.transferir_entre_cuentas().ejecutar(comando))


@router.post(
    "/ach",
    response_model=OperacionSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Transferencia a otro banco (ACH simulado)",
)
def ach(entrada: ACHEntrada, actor: ActorActual, fabrica: Fabrica) -> OperacionSalida:
    comando = ComandoACH(
        actor,
        entrada.cuenta_origen,
        entrada.banco_destino,
        entrada.cuenta_destino,
        Dinero(entrada.valor),
        entrada.canal,
        entrada.referencia,
    )
    return _salida(fabrica.transferir_ach().ejecutar(comando))


@router.post("/pse", response_model=OperacionSalida, status_code=status.HTTP_201_CREATED, summary="Pago PSE (simulado)")
def pse(entrada: PSEEntrada, actor: ActorActual, fabrica: Fabrica) -> OperacionSalida:
    comando = ComandoPSE(
        actor, entrada.cuenta_origen, entrada.comercio, Dinero(entrada.valor), entrada.canal, entrada.referencia
    )
    return _salida(fabrica.pagar_pse().ejecutar(comando))


notificaciones = APIRouter(prefix="/api/v1/notificaciones", tags=["Canales digitales"])


@notificaciones.get(
    "", response_model=list[NotificacionSalida], summary="Notificaciones enviadas (SMS/correo simulados)"
)
def listar_notificaciones(
    actor: ActorActual, fabrica: Fabrica, id_cliente: int | None = None, limite: int = Query(30, ge=1, le=100)
) -> list[NotificacionSalida]:
    return [notificacion_salida(n) for n in fabrica.consultar_notificaciones().ejecutar(actor, id_cliente, limite)]
