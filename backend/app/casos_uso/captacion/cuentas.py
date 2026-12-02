"""UC-002 Abrir cuenta de ahorro, UC-003 Abrir cuenta corriente y UC-005 Consultar saldos y movimientos."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from app.casos_uso.clientes.administrar import obtener_cliente
from app.casos_uso.comun import Auditor, cuenta_por_id, cuenta_por_numero, exigir_canal
from app.casos_uso.puertos.salida import (
    FiltroTransacciones,
    Pagina,
    PublicadorEventos,
    Reloj,
    UnidadDeTrabajo,
)
from app.entidades.captacion import CDT, CuentaDeposito, TipoCuenta, generar_numero_cuenta
from app.entidades.clientes import Cliente
from app.entidades.colocacion import Credito
from app.entidades.errores import DatoInvalido
from app.entidades.eventos import CuentaAbierta
from app.entidades.gobierno import Actor, CodigoCanal, Permiso
from app.entidades.operaciones import Transaccion
from app.entidades.valores import Dinero


@dataclass(frozen=True)
class ComandoAbrirCuenta:
    actor: Actor
    id_cliente: int
    tipo: TipoCuenta
    cupo_sobregiro: Dinero | None = None
    canal: CodigoCanal = CodigoCanal.OFICINA


class AbrirCuenta:
    """El asesor abre cuentas en oficina; el cliente, por sus canales digitales (sin cupo de sobregiro)."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoAbrirCuenta) -> CuentaDeposito:
        c.actor.exigir(Permiso.ABRIR_PRODUCTOS)
        c.actor.exigir_dueno(c.id_cliente)
        if c.actor.es_cliente and c.cupo_sobregiro is not None and not c.cupo_sobregiro.es_cero:
            raise DatoInvalido("El cupo de sobregiro se solicita en una oficina con un asesor.")
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            cliente = obtener_cliente(uow, c.id_cliente)
            numero = generar_numero_cuenta(c.tipo, uow.cuentas.siguiente_consecutivo(c.tipo))
            cuenta = CuentaDeposito.abrir(cliente, c.tipo, numero, self._reloj.hoy(), c.cupo_sobregiro)
            cuenta = uow.cuentas.agregar(cuenta)
            self._auditor.registrar(
                uow,
                c.actor,
                "CuentaDeposito",
                "ABRIR",
                cuenta.id_cuenta,
                {
                    "numero_cuenta": numero,
                    "tipo": c.tipo.value,
                    "cupo_sobregiro": str(cuenta.cupo_sobregiro),
                    "canal": c.canal.value,
                },
            )
            uow.commit()
        assert cuenta.id_cuenta is not None
        self._publicador.publicar(
            [CuentaAbierta(self._reloj.ahora(), c.id_cliente, cuenta.id_cuenta, numero, c.tipo.value)]
        )
        return cuenta


@dataclass(frozen=True)
class PosicionCliente:
    cliente: Cliente
    cuentas: list[CuentaDeposito]
    cdts: list[CDT]
    creditos: list[Credito]


class ConsultarProductos:
    """UC-005: saldos de todos los productos de un cliente."""

    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor, id_cliente: int) -> PosicionCliente:
        if not actor.es_cliente:
            actor.exigir(Permiso.VER_CLIENTES)
        actor.exigir_dueno(id_cliente)
        with self._uow as uow:
            return PosicionCliente(
                obtener_cliente(uow, id_cliente),
                uow.cuentas.por_cliente(id_cliente),
                uow.cdts.por_cliente(id_cliente),
                uow.creditos.por_cliente(id_cliente),
            )


@dataclass(frozen=True)
class Extracto:
    cuenta: CuentaDeposito
    titular: Cliente
    movimientos: Pagina[Transaccion]


class ConsultarMovimientos:
    """UC-005: movimientos de una cuenta en un rango de fechas."""

    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(
        self,
        actor: Actor,
        id_cuenta: int | None = None,
        numero_cuenta: str | None = None,
        desde: date | None = None,
        hasta: date | None = None,
        limite: int = 50,
        desplazamiento: int = 0,
    ) -> Extracto:
        with self._uow as uow:
            cuenta = cuenta_por_numero(uow, numero_cuenta) if numero_cuenta else cuenta_por_id(uow, id_cuenta or 0)
            if not actor.es_cliente:
                actor.exigir(Permiso.VER_CLIENTES)
            actor.exigir_dueno(cuenta.id_cliente)
            filtro = FiltroTransacciones(
                id_cuenta=cuenta.id_cuenta,
                desde=datetime.combine(desde, time.min) if desde else None,
                hasta=datetime.combine(hasta + timedelta(days=1), time.min) if hasta else None,
                limite=min(limite, 200),
                desplazamiento=desplazamiento,
            )
            return Extracto(cuenta, obtener_cliente(uow, cuenta.id_cliente), uow.transacciones.buscar(filtro))
