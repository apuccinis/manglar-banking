"""Tipos de columna que dependen del motor de BD.

SQLite no tiene decimal exacto: `DecimalExacto` guarda enteros escalados (centavos para dinero) y en
PostgreSQL se mapea a NUMERIC(p, s). El dominio siempre recibe `Decimal`, nunca `float`.
"""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from sqlalchemy import BigInteger, Integer, Numeric
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator, TypeEngine


class DecimalExacto(TypeDecorator[Decimal]):
    impl = Numeric
    cache_ok = True

    def __init__(self, precision: int = 18, escala: int = 2):
        super().__init__()
        self.precision = precision
        self.escala = escala
        self._cuanto = Decimal(1).scaleb(-escala)
        self._factor = 10**escala

    def load_dialect_impl(self, dialect: Dialect) -> TypeEngine[Any]:
        if dialect.name == "sqlite":
            return dialect.type_descriptor(BigInteger())
        return dialect.type_descriptor(Numeric(self.precision, self.escala))

    def process_bind_param(self, value: Any, dialect: Dialect) -> Any:
        if value is None:
            return None
        valor = Decimal(value).quantize(self._cuanto, rounding=ROUND_HALF_UP)
        if dialect.name == "sqlite":
            return int(valor * self._factor)
        return valor

    def process_result_value(self, value: Any, dialect: Dialect) -> Decimal | None:
        if value is None:
            return None
        if dialect.name == "sqlite":
            return (Decimal(int(value)) / self._factor).quantize(self._cuanto)
        return Decimal(value).quantize(self._cuanto)


def Dinero() -> DecimalExacto:  # noqa: N802 - se usa como un tipo
    """numeric(18,2) del modelo EA."""
    return DecimalExacto(18, 2)


def Tasa() -> DecimalExacto:  # noqa: N802
    """numeric(7,4) del modelo EA (tasa EA en porcentaje, p. ej. 12.5000)."""
    return DecimalExacto(7, 4)


def Puntaje() -> DecimalExacto:  # noqa: N802
    """numeric(7,2) del modelo EA."""
    return DecimalExacto(7, 2)


# SQLite solo autoincrementa INTEGER PRIMARY KEY; en PostgreSQL es bigint.
BigIntPK = BigInteger().with_variant(Integer(), "sqlite")
