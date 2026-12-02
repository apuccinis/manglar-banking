"""Proceso batch de cierre diario: causación de intereses de ahorro, vencimiento de CDT y recálculo de mora.

Es idempotente por fecha: correrlo dos veces el mismo día no causa intereses dos veces.
"""

from dataclasses import dataclass
from datetime import date

from app.casos_uso.captacion.cdt import ResumenVencimientos, VencerCDTs
from app.casos_uso.comun import ACTOR_BATCH, Auditor, registrar_movimiento
from app.casos_uso.puertos.salida import PublicadorEventos, Reloj, UnidadDeTrabajo
from app.entidades import parametros
from app.entidades.colocacion import ESTADOS_VIGENTES, EstadoCredito
from app.entidades.eventos import EventoDominio
from app.entidades.gobierno import CodigoCanal
from app.entidades.operaciones import TipoTransaccion
from app.entidades.valores import Dinero, TasaEA


@dataclass(frozen=True)
class ResumenIntereses:
    cuentas: int
    total: Dinero


class CausarInteresesAhorro:
    """Intereses de ahorro diarios: saldo × ((1+EA)^(1/365) − 1)."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador

    def ejecutar(self, fecha: date) -> ResumenIntereses:
        tasa = TasaEA(parametros.TASA_EA_AHORRO)
        referencia = f"INT-{fecha:%Y%m%d}"
        with self._uow as uow:
            ya_causadas = {t.id_cuenta for t in uow.transacciones.por_referencia(referencia)}
            cuentas = [c for c in uow.cuentas.activas_de_ahorro() if c.id_cuenta not in ya_causadas]
        total, n = Dinero.cero(), 0
        eventos: list[EventoDominio] = []
        for c in cuentas:
            with self._uow as uow:
                cuenta = uow.cuentas.obtener(c.id_cuenta or 0)
                if cuenta is None:
                    continue
                interes = cuenta.interes_diario(tasa)
                if interes.es_cero:
                    continue
                _, ev = registrar_movimiento(
                    uow,
                    self._reloj,
                    ACTOR_BATCH,
                    cuenta,
                    TipoTransaccion.ABONO_INTERESES,
                    CodigoCanal.BATCH,
                    interes,
                    referencia,
                )
                uow.commit()
            eventos.append(ev)
            total, n = total + interes, n + 1
        self._publicador.publicar(eventos)
        return ResumenIntereses(n, total)


@dataclass(frozen=True)
class ResumenMora:
    revisados: int
    en_mora: int
    cambios_de_estado: int


class ActualizarMora:
    """Marca cuotas vencidas y recalcula dias_mora = días desde la cuota vencida impaga más antigua."""

    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj):
        self._uow = uow
        self._auditor = Auditor(reloj)

    def ejecutar(self, fecha: date) -> ResumenMora:
        with self._uow as uow:
            creditos = uow.creditos.listar(list(ESTADOS_VIGENTES))
            en_mora = cambios = 0
            for credito in creditos:
                cuotas = uow.creditos.cuotas(credito.id_credito or 0)
                antes = (credito.estado, credito.dias_mora)
                credito.actualizar_mora(cuotas, fecha)
                for q in cuotas:
                    uow.creditos.actualizar_cuota(q)
                uow.creditos.actualizar(credito)
                en_mora += credito.estado == EstadoCredito.EN_MORA
                if antes[0] != credito.estado:
                    cambios += 1
                    self._auditor.registrar(
                        uow,
                        ACTOR_BATCH,
                        "Credito",
                        "CAMBIO_ESTADO",
                        credito.id_credito,
                        {"de": antes[0].value, "a": credito.estado.value, "dias_mora": credito.dias_mora},
                    )
            self._auditor.registrar(
                uow,
                ACTOR_BATCH,
                "Cartera",
                "RECALCULAR_MORA",
                fecha.isoformat(),
                {"revisados": len(creditos), "en_mora": en_mora},
            )
            uow.commit()
        return ResumenMora(len(creditos), en_mora, cambios)


@dataclass(frozen=True)
class ResumenCierre:
    fecha: date
    intereses: ResumenIntereses
    cdts: ResumenVencimientos
    mora: ResumenMora


class EjecutarCierreDiario:
    def __init__(self, intereses: CausarInteresesAhorro, cdts: VencerCDTs, mora: ActualizarMora):
        self._intereses = intereses
        self._cdts = cdts
        self._mora = mora

    def ejecutar(self, fecha: date) -> ResumenCierre:
        return ResumenCierre(
            fecha, self._intereses.ejecutar(fecha), self._cdts.ejecutar(fecha), self._mora.ejecutar(fecha)
        )
