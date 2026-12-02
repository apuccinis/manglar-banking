"""UC-010 Gestionar pagos y recaudos: consignación, retiro, transferencia interna, ACH y PSE.

Cada operación valida el canal (UC-020), mueve el saldo, se contabiliza y se audita en una sola unidad de
trabajo. Los eventos se publican después del commit.
"""

from dataclasses import dataclass

from app.casos_uso.comun import (
    Auditor,
    cuenta_por_numero,
    exigir_canal,
    nueva_referencia,
    registrar_movimiento,
)
from app.casos_uso.puertos.salida import PasarelaPagos, PublicadorEventos, Reloj, UnidadDeTrabajo
from app.entidades.errores import DatoInvalido, OperacionRechazada
from app.entidades.eventos import EventoDominio
from app.entidades.gobierno import Actor, CodigoCanal, Permiso
from app.entidades.operaciones import TipoTransaccion, Transaccion
from app.entidades.valores import Dinero, exigir_positivo


@dataclass(frozen=True)
class ResultadoOperacion:
    referencia: str
    transacciones: list[Transaccion]
    saldo_resultante: Dinero
    autorizacion: str | None = None


class _OperacionBase:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador

    def _publicar(self, eventos: list[EventoDominio]) -> None:
        self._publicador.publicar(eventos)


@dataclass(frozen=True)
class ComandoEfectivo:
    actor: Actor
    numero_cuenta: str
    valor: Dinero
    canal: CodigoCanal = CodigoCanal.OFICINA


class Consignar(_OperacionBase):
    """Consignación en efectivo en caja."""

    def ejecutar(self, c: ComandoEfectivo) -> ResultadoOperacion:
        c.actor.exigir(Permiso.OPERAR_CAJA)
        exigir_positivo(c.valor)
        referencia = nueva_referencia("CON", self._reloj)
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            cuenta = cuenta_por_numero(uow, c.numero_cuenta)
            tx, ev = registrar_movimiento(
                uow, self._reloj, c.actor, cuenta, TipoTransaccion.CONSIGNACION, c.canal, c.valor, referencia
            )
            uow.commit()
        self._publicar([ev])
        return ResultadoOperacion(referencia, [tx], cuenta.saldo_disponible)


class Retirar(_OperacionBase):
    """Retiro en efectivo en caja."""

    def ejecutar(self, c: ComandoEfectivo) -> ResultadoOperacion:
        c.actor.exigir(Permiso.OPERAR_CAJA)
        exigir_positivo(c.valor)
        referencia = nueva_referencia("RET", self._reloj)
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            cuenta = cuenta_por_numero(uow, c.numero_cuenta)
            tx, ev = registrar_movimiento(
                uow, self._reloj, c.actor, cuenta, TipoTransaccion.RETIRO, c.canal, c.valor, referencia
            )
            uow.commit()
        self._publicar([ev])
        return ResultadoOperacion(referencia, [tx], cuenta.saldo_disponible)


@dataclass(frozen=True)
class ComandoTransferencia:
    actor: Actor
    cuenta_origen: str
    cuenta_destino: str
    valor: Dinero
    canal: CodigoCanal
    descripcion: str | None = None


class TransferirEntreCuentas(_OperacionBase):
    """Transferencia interna = dos Transaccion (débito y crédito) con la misma referencia."""

    def ejecutar(self, c: ComandoTransferencia) -> ResultadoOperacion:
        c.actor.exigir(Permiso.OPERAR_CANAL_DIGITAL if c.actor.es_cliente else Permiso.OPERAR_CAJA)
        exigir_positivo(c.valor)
        if c.cuenta_origen.strip() == c.cuenta_destino.strip():
            raise DatoInvalido("La cuenta de origen y la de destino deben ser distintas.")
        referencia = nueva_referencia("TRF", self._reloj)
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            origen = cuenta_por_numero(uow, c.cuenta_origen)
            c.actor.exigir_dueno(origen.id_cliente)
            destino = cuenta_por_numero(uow, c.cuenta_destino)
            destino.exigir_activa()
            tx1, ev1 = registrar_movimiento(
                uow, self._reloj, c.actor, origen, TipoTransaccion.TRANSFERENCIA_DEBITO, c.canal, c.valor, referencia
            )
            tx2, ev2 = registrar_movimiento(
                uow, self._reloj, c.actor, destino, TipoTransaccion.TRANSFERENCIA_CREDITO, c.canal, c.valor, referencia
            )
            uow.commit()
        self._publicar([ev1, ev2])
        return ResultadoOperacion(referencia, [tx1, tx2], origen.saldo_disponible)


@dataclass(frozen=True)
class ComandoACH:
    actor: Actor
    cuenta_origen: str
    banco_destino: str
    cuenta_destino: str
    valor: Dinero
    canal: CodigoCanal
    referencia_cliente: str = ""


@dataclass(frozen=True)
class ComandoPSE:
    actor: Actor
    cuenta_origen: str
    comercio: str
    valor: Dinero
    canal: CodigoCanal
    referencia_pago: str = ""


class _PagoExterno(_OperacionBase):
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos, pasarela: PasarelaPagos):
        super().__init__(uow, reloj, publicador)
        self._pasarela = pasarela
        self._auditor = Auditor(reloj)

    def _rechazo(self, actor: Actor, tipo: TipoTransaccion, referencia: str, mensaje: str) -> OperacionRechazada:
        """El intento rechazado no mueve saldos, pero queda en la auditoría."""
        with self._uow as uow:
            self._auditor.registrar(
                uow, actor, "Transaccion", "RECHAZO_PASARELA", referencia, {"tipo": tipo.value, "mensaje": mensaje}
            )
            uow.commit()
        return OperacionRechazada(f"La pasarela rechazó la operación: {mensaje}")


class TransferirACH(_PagoExterno):
    """Transferencia a otro banco por ACH (simulada)."""

    def ejecutar(self, c: ComandoACH) -> ResultadoOperacion:
        c.actor.exigir(Permiso.OPERAR_CANAL_DIGITAL)
        exigir_positivo(c.valor)
        referencia = (c.referencia_cliente.strip() or nueva_referencia("ACH", self._reloj))[:40]
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            origen = cuenta_por_numero(uow, c.cuenta_origen)
            c.actor.exigir_dueno(origen.id_cliente)
            # Se valida y debita primero; si la pasarela rechaza, el rollback deshace todo.
            tx, ev = registrar_movimiento(
                uow, self._reloj, c.actor, origen, TipoTransaccion.ACH_ENVIADA, c.canal, c.valor, referencia
            )
            respuesta = self._pasarela.enviar_ach(c.banco_destino, c.cuenta_destino, c.valor, referencia)
            if respuesta.aprobado:
                uow.commit()
        if not respuesta.aprobado:
            raise self._rechazo(c.actor, TipoTransaccion.ACH_ENVIADA, referencia, respuesta.mensaje)
        self._publicar([ev])
        return ResultadoOperacion(referencia, [tx], origen.saldo_disponible, respuesta.codigo_autorizacion)


class PagarPSE(_PagoExterno):
    """Pago a un comercio por PSE (simulado)."""

    def ejecutar(self, c: ComandoPSE) -> ResultadoOperacion:
        c.actor.exigir(Permiso.OPERAR_CANAL_DIGITAL)
        exigir_positivo(c.valor)
        referencia = (c.referencia_pago.strip() or nueva_referencia("PSE", self._reloj))[:40]
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            origen = cuenta_por_numero(uow, c.cuenta_origen)
            c.actor.exigir_dueno(origen.id_cliente)
            tx, ev = registrar_movimiento(
                uow, self._reloj, c.actor, origen, TipoTransaccion.PAGO_PSE, c.canal, c.valor, referencia
            )
            respuesta = self._pasarela.pagar_pse(c.comercio, c.valor, referencia)
            if respuesta.aprobado:
                uow.commit()
        if not respuesta.aprobado:
            raise self._rechazo(c.actor, TipoTransaccion.PAGO_PSE, referencia, respuesta.mensaje)
        self._publicar([ev])
        return ResultadoOperacion(referencia, [tx], origen.saldo_disponible, respuesta.codigo_autorizacion)
