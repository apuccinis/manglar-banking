"""Colocación: Credito y CuotaAmortizacion. Figura 2 – Capa entidades.

Estados: SOLICITADO → EN_EVALUACION → APROBADO | RECHAZADO → DESEMBOLSADO → AL_DIA | EN_MORA → PAGADO.
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum

from app.entidades import parametros
from app.entidades.captacion import CuentaDeposito
from app.entidades.clientes import Cliente, NivelSarlaft
from app.entidades.errores import AccesoDenegado, DatoInvalido, ExcedeAtribucion, TransicionInvalida
from app.entidades.gobierno import Rol
from app.entidades.valores import Dinero, TasaEA, cop, sumar_meses


class LineaCredito(StrEnum):
    HIPOTECARIO = "HIPOTECARIO"
    VEHICULAR = "VEHICULAR"
    EDUCATIVO = "EDUCATIVO"
    LIBRE_INVERSION = "LIBRE_INVERSION"


class EstadoCredito(StrEnum):
    SOLICITADO = "SOLICITADO"
    EN_EVALUACION = "EN_EVALUACION"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"
    DESEMBOLSADO = "DESEMBOLSADO"
    AL_DIA = "AL_DIA"
    EN_MORA = "EN_MORA"
    PAGADO = "PAGADO"


_E = EstadoCredito
TRANSICIONES: dict[EstadoCredito, frozenset[EstadoCredito]] = {
    _E.SOLICITADO: frozenset({_E.EN_EVALUACION}),
    _E.EN_EVALUACION: frozenset({_E.APROBADO, _E.RECHAZADO}),
    _E.APROBADO: frozenset({_E.DESEMBOLSADO}),
    _E.DESEMBOLSADO: frozenset({_E.AL_DIA, _E.EN_MORA, _E.PAGADO}),
    _E.AL_DIA: frozenset({_E.EN_MORA, _E.PAGADO}),
    _E.EN_MORA: frozenset({_E.AL_DIA, _E.PAGADO}),
    _E.RECHAZADO: frozenset(),
    _E.PAGADO: frozenset(),
}
ESTADOS_VIGENTES = frozenset({_E.DESEMBOLSADO, _E.AL_DIA, _E.EN_MORA})


class EstadoCuota(StrEnum):
    PENDIENTE = "PENDIENTE"
    PAGADA = "PAGADA"
    VENCIDA = "VENCIDA"


class Recomendacion(StrEnum):
    APROBAR = "APROBAR"
    REVISION = "REVISION"
    RECHAZAR = "RECHAZAR"


@dataclass
class CuotaAmortizacion:
    id_cuota: int | None
    id_credito: int
    numero: int
    fecha_vencimiento: date
    capital: Dinero
    interes: Dinero
    estado: EstadoCuota = EstadoCuota.PENDIENTE

    @property
    def valor(self) -> Dinero:
        return self.capital + self.interes


@dataclass(frozen=True)
class CondicionesLinea:
    tasa: TasaEA
    plazo_min: int
    plazo_max: int
    monto_min: Dinero
    monto_max: Dinero


def condiciones(linea: LineaCredito) -> CondicionesLinea:
    tasa, pmin, pmax, mmin, mmax = parametros.LINEAS_CREDITO[linea.value]
    return CondicionesLinea(TasaEA(tasa), pmin, pmax, Dinero(mmin), Dinero(mmax))


@dataclass
class Credito:
    id_credito: int | None
    id_cliente: int
    linea: LineaCredito
    monto: Dinero
    tasa_ea: TasaEA
    plazo_meses: int
    saldo_capital: Dinero
    estado: EstadoCredito
    id_cuenta_desembolso: int | None = None
    dias_mora: int = 0

    @classmethod
    def solicitar(cls, cliente: Cliente, linea: LineaCredito, monto: Dinero, plazo_meses: int) -> "Credito":
        cliente.exigir_kyc_aprobado()
        assert cliente.id_cliente is not None
        c = condiciones(linea)
        if not c.monto_min <= monto <= c.monto_max:
            raise DatoInvalido(f"Para {linea} el monto debe estar entre {cop(c.monto_min)} y {cop(c.monto_max)}.")
        if not c.plazo_min <= plazo_meses <= c.plazo_max:
            raise DatoInvalido(f"Para {linea} el plazo debe estar entre {c.plazo_min} y {c.plazo_max} meses.")
        return cls(
            id_credito=None,
            id_cliente=cliente.id_cliente,
            linea=linea,
            monto=monto,
            tasa_ea=c.tasa,
            plazo_meses=plazo_meses,
            saldo_capital=Dinero.cero(),  # se fija en el desembolso
            estado=EstadoCredito.SOLICITADO,
        )

    def _pasar_a(self, nuevo: EstadoCredito) -> None:
        if nuevo not in TRANSICIONES[self.estado]:
            raise TransicionInvalida(f"El crédito {self.id_credito} no puede pasar de {self.estado} a {nuevo}.")
        self.estado = nuevo

    def iniciar_evaluacion(self) -> None:
        self._pasar_a(EstadoCredito.EN_EVALUACION)

    def aprobar(self, rol: Rol) -> None:
        verificar_atribucion(rol, self.monto)
        self._pasar_a(EstadoCredito.APROBADO)

    def rechazar(self) -> None:
        self._pasar_a(EstadoCredito.RECHAZADO)

    def desembolsar(self, cuenta: CuentaDeposito, fecha: date) -> list[CuotaAmortizacion]:
        """Desembolso a una cuenta ACTIVA del mismo cliente; devuelve la tabla de amortización."""
        if cuenta.id_cliente != self.id_cliente:
            raise DatoInvalido("El crédito se desembolsa a una cuenta del mismo cliente.")
        cuenta.exigir_activa()
        self._pasar_a(EstadoCredito.DESEMBOLSADO)
        self.id_cuenta_desembolso = cuenta.id_cuenta
        self.saldo_capital = self.monto
        assert self.id_credito is not None
        return tabla_francesa(self.id_credito, self.monto, self.tasa_ea, self.plazo_meses, fecha)

    def registrar_pago(self, cuota: CuotaAmortizacion, cuotas: list[CuotaAmortizacion], hoy: date) -> None:
        """Primero interés, luego capital: el capital de la cuota reduce el saldo."""
        if self.estado not in ESTADOS_VIGENTES:
            raise TransicionInvalida(f"El crédito está {self.estado}; no recibe pagos.")
        if cuota.estado == EstadoCuota.PAGADA:
            raise DatoInvalido(f"La cuota {cuota.numero} ya está pagada.")
        cuota.estado = EstadoCuota.PAGADA
        self.saldo_capital = self.saldo_capital - cuota.capital
        if self.saldo_capital.es_cero or all(c.estado == EstadoCuota.PAGADA for c in cuotas):
            self.saldo_capital = Dinero.cero()
            self.dias_mora = 0
            self._pasar_a(EstadoCredito.PAGADO)
            return
        self.actualizar_mora(cuotas, hoy)

    def actualizar_mora(self, cuotas: list[CuotaAmortizacion], hoy: date) -> None:
        """Marca cuotas vencidas y recalcula dias_mora y el estado AL_DIA / EN_MORA (lo usa el batch)."""
        if self.estado not in ESTADOS_VIGENTES:
            return
        for c in cuotas:
            if c.estado == EstadoCuota.PENDIENTE and c.fecha_vencimiento < hoy:
                c.estado = EstadoCuota.VENCIDA
        self.dias_mora = calcular_dias_mora(cuotas, hoy)
        nuevo = EstadoCredito.EN_MORA if self.dias_mora > 0 else EstadoCredito.AL_DIA
        if nuevo != self.estado:
            self._pasar_a(nuevo)


def proxima_cuota(cuotas: list[CuotaAmortizacion]) -> CuotaAmortizacion | None:
    pendientes = [c for c in cuotas if c.estado != EstadoCuota.PAGADA]
    return min(pendientes, key=lambda c: c.numero) if pendientes else None


def calcular_dias_mora(cuotas: list[CuotaAmortizacion], hoy: date) -> int:
    """Días desde la cuota vencida impaga más antigua."""
    vencidas = [c.fecha_vencimiento for c in cuotas if c.estado != EstadoCuota.PAGADA and c.fecha_vencimiento < hoy]
    return (hoy - min(vencidas)).days if vencidas else 0


def rango_mora(dias_mora: int) -> str:
    if dias_mora <= 0:
        return "Al día"
    for etiqueta, desde, hasta in parametros.RANGOS_MORA:
        if dias_mora >= desde and (hasta is None or dias_mora <= hasta):
            return etiqueta
    return parametros.RANGOS_MORA[-1][0]


def cuota_fija(monto: Dinero, tasa: TasaEA, plazo_meses: int) -> Dinero:
    """Sistema francés: i = (1+EA)^(1/12) − 1; cuota = P·i / (1 − (1+i)^−n)."""
    if plazo_meses <= 0:
        raise DatoInvalido("El plazo debe ser mayor que cero.")
    i = tasa.tasa_mensual()
    if i == 0:
        return Dinero(monto.valor / plazo_meses)
    return Dinero(monto.valor * i / (1 - (1 + i) ** -plazo_meses))


def tabla_francesa(
    id_credito: int, monto: Dinero, tasa: TasaEA, plazo_meses: int, fecha_desembolso: date
) -> list[CuotaAmortizacion]:
    """Tabla de amortización de cuota fija. Redondeo a centavos; la última cuota absorbe el residuo."""
    i = tasa.tasa_mensual()
    cuota = cuota_fija(monto, tasa, plazo_meses)
    saldo = monto
    tabla: list[CuotaAmortizacion] = []
    for k in range(1, plazo_meses + 1):
        interes = Dinero(saldo.valor * i)
        capital = saldo if k == plazo_meses else cuota - interes
        saldo = saldo - capital
        tabla.append(CuotaAmortizacion(None, id_credito, k, sumar_meses(fecha_desembolso, k), capital, interes))
    return tabla


def recomendar(puntaje: int, nivel: NivelSarlaft, alertas_abiertas: int) -> Recomendacion:
    """≥ 650 aprobar, 500–649 revisión, < 500 rechazar. Riesgo SARLAFT ALTO o alertas abiertas: a revisión."""
    if puntaje < parametros.PUNTAJE_REVISION:
        return Recomendacion.RECHAZAR
    if puntaje < parametros.PUNTAJE_APROBAR or nivel == NivelSarlaft.ALTO or alertas_abiertas > 0:
        return Recomendacion.REVISION
    return Recomendacion.APROBAR


_NOMBRE_ROL = {
    "ANALISTA_CREDITO": "el analista de crédito",
    "GERENTE_OFICINA": "el gerente de oficina",
    "DIRECTOR_FINANCIERO": "el comité de crédito",
}


def atribucion_maxima(rol: Rol) -> Decimal | None:
    if rol.value not in parametros.ATRIBUCIONES:
        raise AccesoDenegado(f"El rol {rol} no tiene atribuciones de aprobación de crédito.")
    return parametros.ATRIBUCIONES[rol.value]


def verificar_atribucion(rol: Rol, monto: Dinero) -> None:
    """Aprobar por encima de la atribución propia lanza ExcedeAtribucion."""
    maximo = atribucion_maxima(rol)
    if maximo is not None and monto.valor > maximo:
        siguiente = next(
            (r for r, tope in parametros.ATRIBUCIONES.items() if tope is None or tope >= monto.valor), None
        )
        raise ExcedeAtribucion(
            f"{_NOMBRE_ROL[rol.value].capitalize()} aprueba hasta {cop(maximo)}; este crédito de {cop(monto)} "
            f"requiere aprobación de {_NOMBRE_ROL.get(siguiente or '', 'una instancia superior')}."
        )


@dataclass(frozen=True)
class FilaCartera:
    rango: str
    creditos: int
    saldo_capital: Dinero


def cartera_por_rangos(creditos: list[Credito]) -> list[FilaCartera]:
    """UC-011: cartera vigente agrupada por rangos de mora (al día, 1-30, 31-60, 61-90, > 90)."""
    rangos = ["Al día"] + [r[0] for r in parametros.RANGOS_MORA]
    conteo = {r: [0, Dinero.cero()] for r in rangos}
    for c in creditos:
        if c.estado in ESTADOS_VIGENTES:
            fila = conteo[rango_mora(c.dias_mora)]
            fila[0] += 1
            fila[1] = fila[1] + c.saldo_capital
    return [FilaCartera(r, int(n), s) for r, (n, s) in conteo.items()]
