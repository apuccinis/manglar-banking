"""Plan de cuentas simplificado tipo CUIF y reglas de contabilización por tipo de transacción.

ILUSTRATIVO: los códigos se parecen a los del Catálogo Único de Información Financiera (Superfinanciera),
pero no son una parametrización contable real. Es el "archivo de configuración" del plan de cuentas.
"""

from typing import Literal

CAJA = "110505"
COMPENSACION = "111005"
CARTERA = "140505"
DEPOSITOS_CORRIENTE = "210505"
DEPOSITOS_AHORRO = "211005"
CDT = "210705"
PUENTE_TRANSFERENCIAS = "259595"
INGRESO_INTERESES = "410205"
GASTO_INTERESES = "510205"

PLAN_CUENTAS: dict[str, str] = {
    CAJA: "Caja (efectivo en oficinas)",
    COMPENSACION: "Banco de la República – compensación ACH/PSE",
    CARTERA: "Cartera de créditos",
    DEPOSITOS_CORRIENTE: "Depósitos en cuenta corriente",
    DEPOSITOS_AHORRO: "Depósitos de ahorro",
    CDT: "Certificados de depósito a término",
    PUENTE_TRANSFERENCIAS: "Partidas por aplicar – transferencias internas",
    INGRESO_INTERESES: "Ingresos por intereses de cartera",
    GASTO_INTERESES: "Gastos por intereses de depósitos",
}

# Naturaleza por clase (primer dígito): activos y gastos son débito; pasivos, patrimonio e ingresos, crédito.
NATURALEZA_DEBITO = ("1", "5", "6")

# Marcadores que se resuelven al contabilizar.
PASIVO_CLIENTE = "PASIVO_CLIENTE"  # 210505 o 211005 según el tipo de cuenta
Parte = Literal["VALOR", "CAPITAL", "INTERES"]

# tipo de transacción -> (débitos, créditos); cada lado es una lista de (cuenta, parte del valor).
REGLAS: dict[str, tuple[list[tuple[str, Parte]], list[tuple[str, Parte]]]] = {
    "CONSIGNACION": ([(CAJA, "VALOR")], [(PASIVO_CLIENTE, "VALOR")]),
    "RETIRO": ([(PASIVO_CLIENTE, "VALOR")], [(CAJA, "VALOR")]),
    "TRANSFERENCIA_DEBITO": ([(PASIVO_CLIENTE, "VALOR")], [(PUENTE_TRANSFERENCIAS, "VALOR")]),
    "TRANSFERENCIA_CREDITO": ([(PUENTE_TRANSFERENCIAS, "VALOR")], [(PASIVO_CLIENTE, "VALOR")]),
    "ACH_ENVIADA": ([(PASIVO_CLIENTE, "VALOR")], [(COMPENSACION, "VALOR")]),
    "ACH_RECIBIDA": ([(COMPENSACION, "VALOR")], [(PASIVO_CLIENTE, "VALOR")]),
    "PAGO_PSE": ([(PASIVO_CLIENTE, "VALOR")], [(COMPENSACION, "VALOR")]),
    "DESEMBOLSO_CREDITO": ([(CARTERA, "VALOR")], [(PASIVO_CLIENTE, "VALOR")]),
    "PAGO_CUOTA": ([(PASIVO_CLIENTE, "VALOR")], [(CARTERA, "CAPITAL"), (INGRESO_INTERESES, "INTERES")]),
    "CONSTITUCION_CDT": ([(PASIVO_CLIENTE, "VALOR")], [(CDT, "VALOR")]),
    "PAGO_CDT": ([(CDT, "CAPITAL"), (GASTO_INTERESES, "INTERES")], [(PASIVO_CLIENTE, "VALOR")]),
    "CAPITALIZACION_CDT": ([(GASTO_INTERESES, "VALOR")], [(CDT, "VALOR")]),
    "ABONO_INTERESES": ([(GASTO_INTERESES, "VALOR")], [(PASIVO_CLIENTE, "VALOR")]),
}
