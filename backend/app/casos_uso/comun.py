"""Servicios compartidos por los casos de uso: auditoría y registro de movimientos.

`registrar_movimiento` es el corazón del caso de uso principal del enunciado: dentro de UNA unidad de
trabajo la operación queda registrada (Transaccion), validada (reglas de la cuenta y del canal),
contabilizada (AsientoContable por partida doble) y auditada (RegistroAuditoria encadenado).
"""

from typing import Any
from uuid import uuid4

from app.casos_uso.puertos.salida import Reloj, UnidadDeTrabajo
from app.entidades.auditoria import RegistroAuditoria
from app.entidades.captacion import CuentaDeposito
from app.entidades.errores import DatoInvalido, NoEncontrado
from app.entidades.eventos import TransaccionRegistrada
from app.entidades.gobierno import Actor, CodigoCanal, Rol, validar_canal_para_actor
from app.entidades.operaciones import Desglose, Sentido, TipoTransaccion, Transaccion, contabilizar
from app.entidades.valores import Dinero

# Actor con el que se registran los procesos batch (cierre diario).
ACTOR_BATCH = Actor(username="batch.cierre", rol=Rol.ADMIN_TI)


class Auditor:
    """Agrega un eslabón a la cadena de auditoría dentro de la transacción abierta."""

    def __init__(self, reloj: Reloj):
        self._reloj = reloj

    def registrar(
        self,
        uow: UnidadDeTrabajo,
        actor: Actor,
        entidad: str,
        accion: str,
        id_afectado: Any = None,
        detalle: dict[str, Any] | None = None,
    ) -> None:
        registro = RegistroAuditoria(
            id_evento=None,
            entidad=entidad,
            accion=accion,
            usuario=actor.username,
            fecha_hora=self._reloj.ahora(),
            ip_origen=actor.ip_origen,
            id_afectado=None if id_afectado is None else str(id_afectado),
            detalle=detalle or {},
        )
        registro.sellar(uow.auditoria.ultimo_hash())
        uow.auditoria.agregar(registro)


def exigir_canal(uow: UnidadDeTrabajo, actor: Actor, canal: CodigoCanal) -> None:
    """UC-020: un canal deshabilitado rechaza la operación."""
    validar_canal_para_actor(actor, canal)
    registro = uow.canales.obtener(canal)
    if registro is None:
        raise DatoInvalido(f"Canal desconocido: {canal}.")
    registro.exigir_habilitado()


def cuenta_por_numero(uow: UnidadDeTrabajo, numero_cuenta: str) -> CuentaDeposito:
    cuenta = uow.cuentas.por_numero(numero_cuenta.strip())
    if cuenta is None:
        raise NoEncontrado(f"No existe la cuenta {numero_cuenta}.")
    return cuenta


def cuenta_por_id(uow: UnidadDeTrabajo, id_cuenta: int) -> CuentaDeposito:
    cuenta = uow.cuentas.obtener(id_cuenta)
    if cuenta is None:
        raise NoEncontrado(f"No existe la cuenta {id_cuenta}.")
    return cuenta


def registrar_movimiento(
    uow: UnidadDeTrabajo,
    reloj: Reloj,
    actor: Actor,
    cuenta: CuentaDeposito,
    tipo: TipoTransaccion,
    canal: CodigoCanal,
    valor: Dinero,
    referencia: str | None,
    desglose: Desglose | None = None,
) -> tuple[Transaccion, TransaccionRegistrada]:
    """Mueve el saldo, registra la transacción, genera los asientos y la audita. No hace commit."""
    tx = Transaccion(None, cuenta.id_cuenta or 0, tipo, canal, valor, reloj.ahora(), referencia)
    if tx.sentido == Sentido.DEBITO:
        cuenta.debitar(valor)
    elif tx.sentido == Sentido.CREDITO:
        cuenta.acreditar(valor)
    else:
        cuenta.exigir_activa()
    uow.cuentas.actualizar(cuenta)
    tx = uow.transacciones.agregar(tx)
    assert tx.id_transaccion is not None
    uow.asientos.agregar_varios(contabilizar(tx, cuenta.tipo, desglose))
    Auditor(reloj).registrar(
        uow,
        actor,
        "Transaccion",
        "REGISTRAR",
        tx.id_transaccion,
        {
            "tipo": tipo.value,
            "numero_cuenta": cuenta.numero_cuenta,
            "canal": canal.value,
            "valor": str(valor),
            "referencia": referencia,
            "saldo_resultante": str(cuenta.saldo_disponible),
        },
    )
    evento = TransaccionRegistrada(
        ocurrido_en=tx.fecha_hora,
        id_transaccion=tx.id_transaccion,
        id_cuenta=cuenta.id_cuenta or 0,
        id_cliente=cuenta.id_cliente,
        numero_cuenta=cuenta.numero_cuenta,
        tipo=tipo.value,
        sentido=tx.sentido.value,
        canal=canal.value,
        valor=str(valor),
        saldo_resultante=str(cuenta.saldo_disponible),
        es_efectivo=tx.es_efectivo,
        referencia=referencia,
    )
    return tx, evento


def nueva_referencia(prefijo: str, reloj: Reloj) -> str:
    """Referencia legible y única por operación: PREFIJO-AAMMDDHHMMSS-XXXXXX."""
    return f"{prefijo}-{reloj.ahora():%y%m%d%H%M%S}-{uuid4().hex[:6].upper()}"
