"""Captación: CuentaDeposito (ahorro y corriente) y CDT. Figura 2 – Capa entidades."""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from app.entidades import parametros
from app.entidades.clientes import Cliente, TipoCliente
from app.entidades.errores import (
    CuentaInactiva,
    DatoInvalido,
    ProductoNoCancelable,
    SaldoInsuficiente,
)
from app.entidades.valores import Dinero, TasaEA, cop, exigir_positivo


class TipoCuenta(StrEnum):
    AHORRO = "AHORRO"
    CORRIENTE = "CORRIENTE"


class EstadoCuenta(StrEnum):
    ACTIVA = "ACTIVA"
    INACTIVA = "INACTIVA"
    BLOQUEADA = "BLOQUEADA"


def generar_numero_cuenta(tipo: TipoCuenta, consecutivo: int) -> str:
    """Número de cuenta con prefijo por tipo: 40… ahorro, 50… corriente (12 dígitos)."""
    return f"{parametros.PREFIJO_CUENTA[tipo.value]}{consecutivo:010d}"


@dataclass
class CuentaDeposito:
    id_cuenta: int | None
    id_cliente: int
    numero_cuenta: str
    tipo: TipoCuenta
    saldo_disponible: Dinero
    cupo_sobregiro: Dinero
    estado: EstadoCuenta
    fecha_apertura: date

    @classmethod
    def abrir(
        cls, cliente: Cliente, tipo: TipoCuenta, numero: str, fecha: date, cupo_sobregiro: Dinero | None = None
    ) -> "CuentaDeposito":
        cliente.exigir_kyc_aprobado()
        assert cliente.id_cliente is not None
        cupo = cupo_sobregiro or Dinero.cero()
        if tipo == TipoCuenta.AHORRO and not cupo.es_cero:
            raise DatoInvalido("Las cuentas de ahorro no tienen cupo de sobregiro.")
        maximo = (
            parametros.CUPO_SOBREGIRO_MAXIMO_PJ
            if cliente.tipo_cliente == TipoCliente.PJ
            else parametros.CUPO_SOBREGIRO_MAXIMO_PN
        )
        if cupo.valor < 0 or cupo.valor > maximo:
            raise DatoInvalido(f"El cupo de sobregiro debe estar entre 0 y {cop(maximo)}.")
        return cls(None, cliente.id_cliente, numero, tipo, Dinero.cero(), cupo, EstadoCuenta.ACTIVA, fecha)

    @property
    def saldo_minimo(self) -> Dinero:
        """Ahorro: nunca negativo. Corriente: hasta −cupo_sobregiro."""
        return Dinero.cero() if self.tipo == TipoCuenta.AHORRO else -self.cupo_sobregiro

    @property
    def disponible_para_retiro(self) -> Dinero:
        return self.saldo_disponible - self.saldo_minimo

    def exigir_activa(self) -> None:
        if self.estado != EstadoCuenta.ACTIVA:
            raise CuentaInactiva(f"La cuenta {self.numero_cuenta} está {self.estado}.")

    def debitar(self, valor: Dinero) -> None:
        exigir_positivo(valor)
        self.exigir_activa()
        if self.saldo_disponible - valor < self.saldo_minimo:
            raise SaldoInsuficiente(
                f"Saldo insuficiente en la cuenta {self.numero_cuenta}: disponible {cop(self.disponible_para_retiro)}."
            )
        self.saldo_disponible = self.saldo_disponible - valor

    def acreditar(self, valor: Dinero) -> None:
        exigir_positivo(valor)
        self.exigir_activa()
        self.saldo_disponible = self.saldo_disponible + valor

    def interes_diario(self, tasa: TasaEA) -> Dinero:
        """Causación diaria de ahorro: saldo × ((1+EA)^(1/365) − 1). Solo sobre saldo positivo."""
        if self.tipo != TipoCuenta.AHORRO or not self.saldo_disponible.es_positivo:
            return Dinero.cero()
        return Dinero(self.saldo_disponible.valor * tasa.factor_dias(1))


class EstadoCDT(StrEnum):
    VIGENTE = "VIGENTE"
    PAGADO = "PAGADO"


def tasa_cdt(plazo_dias: int) -> TasaEA:
    """Tasa EA según la tabla de plazos de parametros.py."""
    if plazo_dias < parametros.CDT_PLAZO_MINIMO_DIAS:
        raise DatoInvalido(f"El plazo mínimo de un CDT es {parametros.CDT_PLAZO_MINIMO_DIAS} días.")
    tasa = parametros.CDT_TABLA_TASAS[0][1]
    for minimo, t in parametros.CDT_TABLA_TASAS:
        if plazo_dias >= minimo:
            tasa = t
    return TasaEA(tasa)


@dataclass(frozen=True)
class ResultadoVencimientoCDT:
    interes: Dinero
    renovado: bool
    valor_a_abonar: Dinero  # capital + interés si no se renueva; cero si se renueva


@dataclass
class CDT:
    id_cdt: int | None
    id_cliente: int
    monto: Dinero
    tasa_ea: TasaEA
    plazo_dias: int
    fecha_vencimiento: date
    renovacion_automatica: bool
    estado: EstadoCDT
    id_cuenta_fondeo: int | None = None  # extensión al modelo EA

    @classmethod
    def constituir(
        cls, cliente: Cliente, monto: Dinero, plazo_dias: int, renovacion: bool, cuenta: CuentaDeposito, hoy: date
    ) -> "CDT":
        cliente.exigir_kyc_aprobado()
        assert cliente.id_cliente is not None
        if cuenta.id_cliente != cliente.id_cliente:
            raise DatoInvalido("El CDT se fondea con una cuenta del mismo cliente.")
        if monto.valor < parametros.CDT_MONTO_MINIMO:
            raise DatoInvalido(f"El monto mínimo de un CDT es {cop(parametros.CDT_MONTO_MINIMO)}.")
        tasa = tasa_cdt(plazo_dias)
        return cls(
            id_cdt=None,
            id_cliente=cliente.id_cliente,
            monto=monto,
            tasa_ea=tasa,
            plazo_dias=plazo_dias,
            fecha_vencimiento=hoy + timedelta(days=plazo_dias),
            renovacion_automatica=renovacion,
            estado=EstadoCDT.VIGENTE,
            id_cuenta_fondeo=cuenta.id_cuenta,
        )

    @property
    def fecha_constitucion(self) -> date:
        return self.fecha_vencimiento - timedelta(days=self.plazo_dias)

    def interes_al_vencimiento(self) -> Dinero:
        """monto × ((1+EA)^(días/365) − 1)."""
        return Dinero(self.monto.valor * self.tasa_ea.factor_dias(self.plazo_dias))

    def esta_vencido(self, hoy: date) -> bool:
        return self.estado == EstadoCDT.VIGENTE and hoy >= self.fecha_vencimiento

    def vencer(self, hoy: date) -> ResultadoVencimientoCDT:
        if not self.esta_vencido(hoy):
            raise ProductoNoCancelable("El CDT no se puede liquidar antes de su vencimiento.")
        interes = self.interes_al_vencimiento()
        if self.renovacion_automatica:
            # Se capitalizan los intereses y se renueva por el mismo plazo con la tasa vigente.
            self.monto = self.monto + interes
            self.tasa_ea = tasa_cdt(self.plazo_dias)
            self.fecha_vencimiento = self.fecha_vencimiento + timedelta(days=self.plazo_dias)
            return ResultadoVencimientoCDT(interes, True, Dinero.cero())
        self.estado = EstadoCDT.PAGADO
        return ResultadoVencimientoCDT(interes, False, self.monto + interes)
