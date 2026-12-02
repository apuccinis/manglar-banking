"""UC-004 Constituir y administrar CDT."""

from dataclasses import dataclass
from datetime import date

from app.casos_uso.clientes.administrar import obtener_cliente
from app.casos_uso.comun import (
    ACTOR_BATCH,
    Auditor,
    cuenta_por_id,
    cuenta_por_numero,
    exigir_canal,
    registrar_movimiento,
)
from app.casos_uso.puertos.salida import PublicadorEventos, Reloj, UnidadDeTrabajo
from app.entidades import parametros
from app.entidades.captacion import CDT
from app.entidades.eventos import CDTConstituido, CDTVencido, EventoDominio
from app.entidades.gobierno import Actor, CodigoCanal, Permiso
from app.entidades.operaciones import Desglose, TipoTransaccion
from app.entidades.valores import Dinero, TasaEA


def tabla_tasas_cdt() -> list[tuple[int, TasaEA]]:
    return [(plazo, TasaEA(t)) for plazo, t in parametros.CDT_TABLA_TASAS]


@dataclass(frozen=True)
class ComandoConstituirCDT:
    actor: Actor
    id_cliente: int
    numero_cuenta: str
    monto: Dinero
    plazo_dias: int
    renovacion_automatica: bool
    canal: CodigoCanal


class ConstituirCDT:
    """Se fondea debitando una cuenta del cliente."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoConstituirCDT) -> CDT:
        c.actor.exigir(Permiso.ABRIR_PRODUCTOS)
        c.actor.exigir_dueno(c.id_cliente)
        with self._uow as uow:
            exigir_canal(uow, c.actor, c.canal)
            cliente = obtener_cliente(uow, c.id_cliente)
            cuenta = cuenta_por_numero(uow, c.numero_cuenta)
            cdt = uow.cdts.agregar(
                CDT.constituir(cliente, c.monto, c.plazo_dias, c.renovacion_automatica, cuenta, self._reloj.hoy())
            )
            _, ev = registrar_movimiento(
                uow,
                self._reloj,
                c.actor,
                cuenta,
                TipoTransaccion.CONSTITUCION_CDT,
                c.canal,
                c.monto,
                f"CDT-{cdt.id_cdt}",
            )
            self._auditor.registrar(
                uow,
                c.actor,
                "CDT",
                "CONSTITUIR",
                cdt.id_cdt,
                {"monto": str(c.monto), "plazo_dias": c.plazo_dias, "tasa_ea": str(cdt.tasa_ea)},
            )
            uow.commit()
        assert cdt.id_cdt is not None
        self._publicador.publicar(
            [
                ev,
                CDTConstituido(
                    self._reloj.ahora(), c.id_cliente, cdt.id_cdt, str(c.monto), c.plazo_dias, str(cdt.tasa_ea)
                ),
            ]
        )
        return cdt


@dataclass(frozen=True)
class ResumenVencimientos:
    procesados: int
    renovados: int
    pagados: int
    intereses: Dinero


class VencerCDTs:
    """Al vencimiento (batch): interés = monto × ((1+EA)^(días/365) − 1). Renueva o abona capital + interés."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, fecha: date) -> ResumenVencimientos:
        with self._uow as uow:
            pendientes = [c.id_cdt for c in uow.cdts.vencidos_a(fecha)]
        renovados = pagados = 0
        intereses = Dinero.cero()
        for id_cdt in pendientes:
            eventos: list[EventoDominio] = []
            with self._uow as uow:
                cdt = uow.cdts.obtener(id_cdt or 0)
                if cdt is None or not cdt.esta_vencido(fecha) or cdt.id_cuenta_fondeo is None:
                    continue
                capital = cdt.monto
                resultado = cdt.vencer(fecha)
                cuenta = cuenta_por_id(uow, cdt.id_cuenta_fondeo)
                referencia = f"CDT-{cdt.id_cdt}"
                if resultado.renovado:
                    _, ev = registrar_movimiento(
                        uow,
                        self._reloj,
                        ACTOR_BATCH,
                        cuenta,
                        TipoTransaccion.CAPITALIZACION_CDT,
                        CodigoCanal.BATCH,
                        resultado.interes,
                        referencia,
                    )
                else:
                    _, ev = registrar_movimiento(
                        uow,
                        self._reloj,
                        ACTOR_BATCH,
                        cuenta,
                        TipoTransaccion.PAGO_CDT,
                        CodigoCanal.BATCH,
                        resultado.valor_a_abonar,
                        referencia,
                        Desglose(capital, resultado.interes),
                    )
                uow.cdts.actualizar(cdt)
                self._auditor.registrar(
                    uow,
                    ACTOR_BATCH,
                    "CDT",
                    "RENOVAR" if resultado.renovado else "PAGAR",
                    cdt.id_cdt,
                    {"interes": str(resultado.interes), "nuevo_vencimiento": cdt.fecha_vencimiento.isoformat()},
                )
                uow.commit()
                eventos = [
                    ev,
                    CDTVencido(
                        self._reloj.ahora(), cdt.id_cliente, cdt.id_cdt or 0, str(resultado.interes), resultado.renovado
                    ),
                ]
            self._publicador.publicar(eventos)
            intereses = intereses + resultado.interes
            renovados += resultado.renovado
            pagados += not resultado.renovado
        return ResumenVencimientos(renovados + pagados, renovados, pagados, intereses)
