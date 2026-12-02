"""Value objects del dominio: Dinero, TasaEA y Documento. Nunca float para dinero ni tasas."""

import calendar
import re
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, localcontext
from enum import StrEnum

from app.entidades.errores import DatoInvalido

CENTAVO = Decimal("0.01")
_DIEZ_MIL = Decimal("0.0001")


def a_centavos(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


@dataclass(frozen=True, order=True)
class Dinero:
    """Pesos colombianos con dos decimales y redondeo ROUND_HALF_UP."""

    valor: Decimal

    def __post_init__(self) -> None:
        v = self.valor if isinstance(self.valor, Decimal) else Decimal(str(self.valor))
        if not v.is_finite():
            raise DatoInvalido("Valor monetario inválido.")
        object.__setattr__(self, "valor", a_centavos(v))

    @classmethod
    def cero(cls) -> "Dinero":
        return cls(Decimal("0"))

    @classmethod
    def de(cls, valor: "Dinero | Decimal | int | str") -> "Dinero":
        return valor if isinstance(valor, Dinero) else cls(Decimal(str(valor)))

    def __add__(self, otro: "Dinero") -> "Dinero":
        return Dinero(self.valor + otro.valor)

    def __sub__(self, otro: "Dinero") -> "Dinero":
        return Dinero(self.valor - otro.valor)

    def __neg__(self) -> "Dinero":
        return Dinero(-self.valor)

    def por(self, factor: Decimal | int) -> "Dinero":
        return Dinero(self.valor * Decimal(factor))

    @property
    def es_positivo(self) -> bool:
        return self.valor > 0

    @property
    def es_cero(self) -> bool:
        return self.valor == 0

    def __str__(self) -> str:
        return f"{self.valor:.2f}"


def exigir_positivo(valor: Dinero, que: str = "El valor") -> None:
    if not valor.es_positivo:
        raise DatoInvalido(f"{que} debe ser mayor que cero.")


@dataclass(frozen=True, order=True)
class TasaEA:
    """Tasa efectiva anual expresada en porcentaje con 4 decimales (12.5000 = 12,5 % EA)."""

    porcentaje: Decimal

    def __post_init__(self) -> None:
        p = Decimal(str(self.porcentaje)).quantize(_DIEZ_MIL, rounding=ROUND_HALF_UP)
        if p < 0 or p >= 1000:
            raise DatoInvalido("La tasa EA debe estar entre 0 y 999,9999 %.")
        object.__setattr__(self, "porcentaje", p)

    @property
    def fraccion(self) -> Decimal:
        return self.porcentaje / 100

    def factor_dias(self, dias: int | Decimal) -> Decimal:
        """(1 + EA)^(días/365) − 1."""
        with localcontext() as ctx:
            ctx.prec = 34
            return (1 + self.fraccion) ** (Decimal(dias) / Decimal(365)) - 1

    def tasa_mensual(self) -> Decimal:
        """(1 + EA)^(1/12) − 1."""
        with localcontext() as ctx:
            ctx.prec = 34
            return (1 + self.fraccion) ** (Decimal(1) / Decimal(12)) - 1

    def __str__(self) -> str:
        return f"{self.porcentaje:.4f}"


class TipoDocumento(StrEnum):
    CC = "CC"  # cédula de ciudadanía
    CE = "CE"  # cédula de extranjería
    NIT = "NIT"
    PA = "PA"  # pasaporte
    TI = "TI"  # tarjeta de identidad


_FORMATOS_DOCUMENTO = {
    TipoDocumento.CC: (re.compile(r"^\d{5,10}$"), "entre 5 y 10 dígitos"),
    TipoDocumento.TI: (re.compile(r"^\d{8,11}$"), "entre 8 y 11 dígitos"),
    TipoDocumento.NIT: (re.compile(r"^\d{9,10}(-\d)?$"), "9 o 10 dígitos y dígito de verificación opcional"),
    TipoDocumento.CE: (re.compile(r"^[A-Z0-9]{6,12}$"), "entre 6 y 12 letras o dígitos"),
    TipoDocumento.PA: (re.compile(r"^[A-Z0-9]{5,15}$"), "entre 5 y 15 letras o dígitos"),
}


@dataclass(frozen=True)
class Documento:
    tipo: TipoDocumento
    numero: str

    def __post_init__(self) -> None:
        numero = self.numero.strip().upper().replace(".", "").replace(" ", "")
        patron, descripcion = _FORMATOS_DOCUMENTO[self.tipo]
        if not patron.match(numero):
            raise DatoInvalido(f"El número de {self.tipo} debe tener {descripcion}.")
        object.__setattr__(self, "numero", numero)


def sumar_meses(fecha: date, meses: int) -> date:
    """Suma meses calendario; si el día no existe en el mes destino, usa el último día."""
    total = fecha.month - 1 + meses
    anio, mes = fecha.year + total // 12, total % 12 + 1
    return date(anio, mes, min(fecha.day, calendar.monthrange(anio, mes)[1]))


def cop(valor: "Dinero | Decimal") -> str:
    """Formato COP para mensajes: $ 1.234.567,89."""
    v = valor.valor if isinstance(valor, Dinero) else valor
    texto = f"{v:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"$ {texto}"
