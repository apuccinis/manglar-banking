"""UC-018 Gestionar Data Lake y BI: tablero de indicadores y exportación al data lake."""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from app.casos_uso.comun import Auditor
from app.casos_uso.finanzas.contabilidad import construir_balance
from app.casos_uso.puertos.salida import AlmacenDataLake, Reloj, UnidadDeTrabajo
from app.entidades import plan_cuentas as pc
from app.entidades.clientes import TipoRiesgo
from app.entidades.colocacion import ESTADOS_VIGENTES, EstadoCredito, FilaCartera, cartera_por_rangos
from app.entidades.gobierno import Actor, Permiso
from app.entidades.valores import Dinero


@dataclass(frozen=True)
class Tablero:
    fecha: date
    clientes_por_ciudad: dict[str, int]
    clientes_por_tipo: dict[str, int]
    depositos_ahorro: Dinero
    depositos_corriente: Dinero
    cdt: Dinero
    cartera_bruta: Dinero
    cartera_en_mora: Dinero
    indicador_mora: Decimal  # % de la cartera vigente que está en mora
    ingresos_intereses: Dinero
    gastos_intereses: Dinero
    creditos_por_estado: dict[str, int]
    cartera_por_rangos: list[FilaCartera]
    movimientos_por_dia: list[dict[str, Any]]
    alertas_abiertas: dict[str, int]


def _saldo(balance: Any, puc: str) -> Dinero:
    fila = next((f for f in balance.filas if f.cuenta_puc == puc), None)
    if fila is None:
        return Dinero.cero()
    return fila.saldo_deudor if fila.saldo_deudor.es_positivo else fila.saldo_acreedor


class ConsultarTablero:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj):
        self._uow = uow
        self._reloj = reloj

    def ejecutar(self, actor: Actor, dias: int = 30) -> Tablero:
        actor.exigir(Permiso.VER_BI)
        hoy = self._reloj.hoy()
        with self._uow as uow:
            balance = construir_balance(hoy, uow.asientos.saldos_por_cuenta(hoy))
            creditos = uow.creditos.listar(None)
            por_estado: dict[str, int] = {}
            for c in creditos:
                por_estado[c.estado.value] = por_estado.get(c.estado.value, 0) + 1
            en_mora = sum((c.saldo_capital for c in creditos if c.estado == EstadoCredito.EN_MORA), Dinero.cero())
            vigente = sum((c.saldo_capital for c in creditos if c.estado in ESTADOS_VIGENTES), Dinero.cero())
            alertas = {t.value: uow.evaluaciones.alertas(t, True, 1, 0).total for t in TipoRiesgo}
            return Tablero(
                fecha=hoy,
                clientes_por_ciudad=uow.clientes.contar_por("ciudad"),
                clientes_por_tipo=uow.clientes.contar_por("tipo_cliente"),
                depositos_ahorro=_saldo(balance, pc.DEPOSITOS_AHORRO),
                depositos_corriente=_saldo(balance, pc.DEPOSITOS_CORRIENTE),
                cdt=_saldo(balance, pc.CDT),
                cartera_bruta=_saldo(balance, pc.CARTERA),
                cartera_en_mora=en_mora,
                indicador_mora=(en_mora.valor / vigente.valor * 100).quantize(Decimal("0.01"))
                if vigente.es_positivo
                else Decimal(0),
                ingresos_intereses=_saldo(balance, pc.INGRESO_INTERESES),
                gastos_intereses=_saldo(balance, pc.GASTO_INTERESES),
                creditos_por_estado=por_estado,
                cartera_por_rangos=cartera_por_rangos(creditos),
                movimientos_por_dia=uow.transacciones.resumen_por_dia(hoy - timedelta(days=dias), hoy),
                alertas_abiertas=alertas,
            )


@dataclass(frozen=True)
class ResultadoExportacion:
    fecha: date
    archivos: list[str]
    registros: int


class ExportarDataLake:
    """Escribe instantáneas del día (clientes, cuentas, cartera, movimientos) en la zona curada del data lake."""

    def __init__(self, uow: UnidadDeTrabajo, almacen: AlmacenDataLake, reloj: Reloj):
        self._uow = uow
        self._almacen = almacen
        self._reloj = reloj
        self._auditor = Auditor(reloj)

    def ejecutar(self, actor: Actor) -> ResultadoExportacion:
        actor.exigir(Permiso.VER_BI)
        hoy = self._reloj.hoy()
        with self._uow as uow:
            clientes = uow.clientes.buscar(None, None, 100_000, 0).elementos
            datasets: dict[str, list[dict[str, Any]]] = {
                # Sin datos de contacto: el data lake recibe datos seudonimizados.
                "clientes": [
                    {
                        "id_cliente": c.id_cliente,
                        "tipo_cliente": c.tipo_cliente.value,
                        "ciudad": c.ciudad,
                        "estado_kyc": c.estado_kyc.value,
                        "fecha_vinculacion": c.fecha_vinculacion,
                    }
                    for c in clientes
                ],
                "cuentas": [
                    {
                        "id_cuenta": cu.id_cuenta,
                        "id_cliente": cu.id_cliente,
                        "tipo": cu.tipo.value,
                        "saldo": str(cu.saldo_disponible),
                        "estado": cu.estado.value,
                    }
                    for c in clientes
                    for cu in uow.cuentas.por_cliente(c.id_cliente or 0)
                ],
                "cartera": [
                    {
                        "id_credito": cr.id_credito,
                        "id_cliente": cr.id_cliente,
                        "linea": cr.linea.value,
                        "monto": str(cr.monto),
                        "saldo_capital": str(cr.saldo_capital),
                        "dias_mora": cr.dias_mora,
                        "estado": cr.estado.value,
                    }
                    for cr in uow.creditos.listar(None)
                ],
                "movimientos_diarios": [
                    {**d, "creditos": str(d["creditos"]), "debitos": str(d["debitos"])}
                    for d in uow.transacciones.resumen_por_dia(hoy - timedelta(days=90), hoy)
                ],
            }
            archivos = [self._almacen.escribir(f"curado/{nombre}", hoy, filas) for nombre, filas in datasets.items()]
            total = sum(len(f) for f in datasets.values())
            self._auditor.registrar(
                uow, actor, "DataLake", "EXPORTAR", hoy.isoformat(), {"archivos": archivos, "registros": total}
            )
            uow.commit()
        return ResultadoExportacion(hoy, archivos, total)


class ListarDataLake:
    def __init__(self, almacen: AlmacenDataLake):
        self._almacen = almacen

    def ejecutar(self, actor: Actor) -> list[dict[str, Any]]:
        actor.exigir(Permiso.VER_BI)
        return self._almacen.listar()
