"""UC-012 Gestionar contabilidad bancaria: libro diario y balance de prueba."""

from dataclasses import dataclass
from datetime import date

from app.casos_uso.puertos.salida import Pagina, UnidadDeTrabajo
from app.entidades.gobierno import Actor, Permiso
from app.entidades.operaciones import AsientoContable
from app.entidades.plan_cuentas import NATURALEZA_DEBITO, PLAN_CUENTAS
from app.entidades.valores import Dinero


def nombre_cuenta(puc: str) -> str:
    return PLAN_CUENTAS.get(puc, "Cuenta no parametrizada")


class ConsultarLibroDiario:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(
        self, actor: Actor, desde: date, hasta: date, limite: int = 100, desplazamiento: int = 0
    ) -> Pagina[AsientoContable]:
        actor.exigir(Permiso.VER_CONTABILIDAD)
        with self._uow as uow:
            return uow.asientos.libro_diario(desde, hasta, min(limite, 500), desplazamiento)


@dataclass(frozen=True)
class FilaBalance:
    cuenta_puc: str
    nombre: str
    debitos: Dinero
    creditos: Dinero
    saldo_deudor: Dinero
    saldo_acreedor: Dinero


@dataclass(frozen=True)
class BalancePrueba:
    fecha: date
    filas: list[FilaBalance]
    total_debitos: Dinero
    total_creditos: Dinero
    total_saldo_deudor: Dinero
    total_saldo_acreedor: Dinero

    @property
    def cuadra(self) -> bool:
        return self.total_debitos == self.total_creditos and self.total_saldo_deudor == self.total_saldo_acreedor


def construir_balance(fecha: date, sumas: list[tuple[str, Dinero, Dinero]]) -> BalancePrueba:
    """El saldo va al lado de la naturaleza de la cuenta; si queda al revés, se muestra en el otro lado."""
    filas = []
    for puc, d, c in sumas:
        neto = d - c if puc.startswith(NATURALEZA_DEBITO) else c - d
        deudor_natural = puc.startswith(NATURALEZA_DEBITO)
        if neto.valor < 0:
            neto, deudor_natural = -neto, not deudor_natural
        filas.append(
            FilaBalance(
                puc,
                nombre_cuenta(puc),
                d,
                c,
                neto if deudor_natural else Dinero.cero(),
                Dinero.cero() if deudor_natural else neto,
            )
        )
    total = lambda campo: sum((getattr(f, campo) for f in filas), Dinero.cero())  # noqa: E731
    return BalancePrueba(
        fecha, filas, total("debitos"), total("creditos"), total("saldo_deudor"), total("saldo_acreedor")
    )


class ConsultarBalancePrueba:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor, fecha: date) -> BalancePrueba:
        actor.exigir(Permiso.VER_CONTABILIDAD)
        with self._uow as uow:
            return construir_balance(fecha, uow.asientos.saldos_por_cuenta(fecha))
