"""Parámetros de negocio. Todos los valores son ILUSTRATIVOS y viven solo aquí.

En el caso real vendrían de una tabla de parámetros administrada por el área financiera.
"""

from decimal import Decimal

D = Decimal

CIUDADES = ("Bogotá", "Medellín", "Cali", "Barranquilla", "Bucaramanga")

# --- Captación ---
TASA_EA_AHORRO = D("3.5000")  # % EA que se causa a diario sobre saldos de ahorro
CUPO_SOBREGIRO_MAXIMO_PN = D("5000000.00")
CUPO_SOBREGIRO_MAXIMO_PJ = D("50000000.00")
PREFIJO_CUENTA = {"AHORRO": "40", "CORRIENTE": "50"}

CDT_PLAZO_MINIMO_DIAS = 30
CDT_MONTO_MINIMO = D("1000000.00")
# (plazo mínimo en días, tasa % EA): se toma la fila de mayor plazo que no supere el plazo pedido.
CDT_TABLA_TASAS: tuple[tuple[int, Decimal], ...] = (
    (30, D("9.2000")),
    (90, D("9.9000")),
    (180, D("10.5000")),
    (360, D("11.2000")),
    (540, D("11.5000")),
)

# --- Colocación ---
# línea: (tasa % EA, plazo mínimo meses, plazo máximo meses, monto mínimo, monto máximo)
LINEAS_CREDITO: dict[str, tuple[Decimal, int, int, Decimal, Decimal]] = {
    "HIPOTECARIO": (D("12.5000"), 60, 240, D("20000000.00"), D("900000000.00")),
    "VEHICULAR": (D("16.8000"), 12, 84, D("5000000.00"), D("300000000.00")),
    "EDUCATIVO": (D("14.2000"), 6, 60, D("1000000.00"), D("120000000.00")),
    "LIBRE_INVERSION": (D("22.9000"), 6, 72, D("1000000.00"), D("150000000.00")),
}

# Recomendación por puntaje de central de riesgo (150-950).
PUNTAJE_APROBAR = 650
PUNTAJE_REVISION = 500

# Atribuciones de aprobación por rol. None = sin tope (comité de crédito).
ATRIBUCIONES = {
    "ANALISTA_CREDITO": D("50000000.00"),
    "GERENTE_OFICINA": D("200000000.00"),
    "DIRECTOR_FINANCIERO": None,
}

# Rangos de cartera por días de mora (UC-011).
RANGOS_MORA: tuple[tuple[str, int, int | None], ...] = (
    ("1-30", 1, 30),
    ("31-60", 31, 60),
    ("61-90", 61, 90),
    (">90", 91, None),
)

# --- Riesgos (UC-013) ---
UMBRAL_EFECTIVO_AML = D("10000000.00")  # operación en efectivo que genera alerta AML
FRAUDE_OPERACIONES_VENTANA = 5  # N débitos...
FRAUDE_MINUTOS_VENTANA = 10  # ...en estos minutos
FRAUDE_FACTOR_PROMEDIO = D("5")  # retiro mayor a N veces el promedio del cliente
FRAUDE_MINIMO_HISTORIA = 3  # débitos previos necesarios para comparar contra el promedio
FRAUDE_DIAS_HISTORIA = 90
