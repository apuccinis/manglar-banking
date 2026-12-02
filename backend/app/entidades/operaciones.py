"""Operaciones: Transaccion y AsientoContable. Toda transacción se contabiliza por partida doble."""

from dataclasses import dataclass
from datetime import date, datetime
from enum import StrEnum

from app.entidades import plan_cuentas as pc
from app.entidades.captacion import TipoCuenta
from app.entidades.errores import DatoInvalido, PartidaDobleDescuadrada
from app.entidades.gobierno import CodigoCanal
from app.entidades.valores import Dinero


class TipoTransaccion(StrEnum):
    CONSIGNACION = "CONSIGNACION"
    RETIRO = "RETIRO"
    TRANSFERENCIA_DEBITO = "TRANSFERENCIA_DEBITO"
    TRANSFERENCIA_CREDITO = "TRANSFERENCIA_CREDITO"
    ACH_ENVIADA = "ACH_ENVIADA"
    ACH_RECIBIDA = "ACH_RECIBIDA"
    PAGO_PSE = "PAGO_PSE"
    DESEMBOLSO_CREDITO = "DESEMBOLSO_CREDITO"
    PAGO_CUOTA = "PAGO_CUOTA"
    CONSTITUCION_CDT = "CONSTITUCION_CDT"
    PAGO_CDT = "PAGO_CDT"
    CAPITALIZACION_CDT = "CAPITALIZACION_CDT"
    ABONO_INTERESES = "ABONO_INTERESES"


class Sentido(StrEnum):
    DEBITO = "DEBITO"  # disminuye el saldo de la cuenta del cliente
    CREDITO = "CREDITO"  # aumenta el saldo
    NEUTRO = "NEUTRO"  # no mueve el saldo (capitalización de intereses de un CDT)


_T = TipoTransaccion
SENTIDO: dict[TipoTransaccion, Sentido] = {
    _T.CONSIGNACION: Sentido.CREDITO,
    _T.RETIRO: Sentido.DEBITO,
    _T.TRANSFERENCIA_DEBITO: Sentido.DEBITO,
    _T.TRANSFERENCIA_CREDITO: Sentido.CREDITO,
    _T.ACH_ENVIADA: Sentido.DEBITO,
    _T.ACH_RECIBIDA: Sentido.CREDITO,
    _T.PAGO_PSE: Sentido.DEBITO,
    _T.DESEMBOLSO_CREDITO: Sentido.CREDITO,
    _T.PAGO_CUOTA: Sentido.DEBITO,
    _T.CONSTITUCION_CDT: Sentido.DEBITO,
    _T.PAGO_CDT: Sentido.CREDITO,
    _T.CAPITALIZACION_CDT: Sentido.NEUTRO,
    _T.ABONO_INTERESES: Sentido.CREDITO,
}

OPERACIONES_EN_EFECTIVO = frozenset({_T.CONSIGNACION, _T.RETIRO})


class EstadoTransaccion(StrEnum):
    APLICADA = "APLICADA"


@dataclass
class Transaccion:
    id_transaccion: int | None
    id_cuenta: int
    tipo: TipoTransaccion
    canal: CodigoCanal
    valor: Dinero
    fecha_hora: datetime
    referencia: str | None
    estado: EstadoTransaccion = EstadoTransaccion.APLICADA

    @property
    def sentido(self) -> Sentido:
        return SENTIDO[self.tipo]

    @property
    def es_efectivo(self) -> bool:
        return self.tipo in OPERACIONES_EN_EFECTIVO


@dataclass
class AsientoContable:
    id_asiento: int | None
    id_transaccion: int
    cuenta_puc: str
    debito: Dinero
    credito: Dinero
    fecha_contable: date


@dataclass(frozen=True)
class Desglose:
    """Partes del valor cuando la contrapartida se divide (pago de cuota, pago de CDT)."""

    capital: Dinero
    interes: Dinero


def cuenta_pasivo(tipo_cuenta: TipoCuenta) -> str:
    return pc.DEPOSITOS_AHORRO if tipo_cuenta == TipoCuenta.AHORRO else pc.DEPOSITOS_CORRIENTE


def contabilizar(tx: Transaccion, tipo_cuenta: TipoCuenta, desglose: Desglose | None = None) -> list[AsientoContable]:
    """Genera los asientos de una transacción según plan_cuentas.REGLAS y verifica la partida doble."""
    if tx.id_transaccion is None:
        raise DatoInvalido("La transacción debe estar registrada antes de contabilizarse.")
    debitos, creditos = pc.REGLAS[tx.tipo.value]
    partes = {"VALOR": tx.valor}
    if desglose is not None:
        if desglose.capital + desglose.interes != tx.valor:
            raise PartidaDobleDescuadrada("El desglose no suma el valor de la transacción.")
        partes |= {"CAPITAL": desglose.capital, "INTERES": desglose.interes}
    asientos: list[AsientoContable] = []
    for lado, reglas in (("D", debitos), ("C", creditos)):
        for cuenta, parte in reglas:
            if parte not in partes:
                raise DatoInvalido(f"La transacción {tx.tipo} requiere desglose de capital e interés.")
            monto = partes[parte]
            if monto.es_cero:
                continue
            puc = cuenta_pasivo(tipo_cuenta) if cuenta == pc.PASIVO_CLIENTE else cuenta
            asientos.append(
                AsientoContable(
                    id_asiento=None,
                    id_transaccion=tx.id_transaccion,
                    cuenta_puc=puc,
                    debito=monto if lado == "D" else Dinero.cero(),
                    credito=monto if lado == "C" else Dinero.cero(),
                    fecha_contable=tx.fecha_hora.date(),
                )
            )
    verificar_partida_doble(asientos)
    return asientos


def verificar_partida_doble(asientos: list[AsientoContable]) -> None:
    """Invariante: Σ débitos = Σ créditos, y hay al menos un asiento."""
    if not asientos:
        raise PartidaDobleDescuadrada("Una transacción genera al menos un asiento.")
    total_d = sum((a.debito for a in asientos), Dinero.cero())
    total_c = sum((a.credito for a in asientos), Dinero.cero())
    if total_d != total_c:
        raise PartidaDobleDescuadrada(f"Débitos {total_d} ≠ créditos {total_c}.")
