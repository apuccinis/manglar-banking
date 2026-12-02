"""Reglas de colocación (amortización, atribuciones, estados, mora) y de CDT."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.entidades.captacion import CDT, CuentaDeposito, EstadoCDT, TipoCuenta, tasa_cdt
from app.entidades.clientes import Cliente, NivelSarlaft, TipoCliente
from app.entidades.colocacion import (
    Credito,
    EstadoCredito,
    EstadoCuota,
    LineaCredito,
    Recomendacion,
    calcular_dias_mora,
    cuota_fija,
    rango_mora,
    recomendar,
    tabla_francesa,
    verificar_atribucion,
)
from app.entidades.errores import (
    AccesoDenegado,
    DatoInvalido,
    ExcedeAtribucion,
    ProductoNoCancelable,
    TransicionInvalida,
)
from app.entidades.gobierno import Rol
from app.entidades.valores import Dinero, Documento, TasaEA, TipoDocumento

HOY = date(2026, 11, 2)


def cliente() -> Cliente:
    c = Cliente.nuevo(TipoCliente.PN, Documento(TipoDocumento.CC, "1020304050"), "Ana Pérez", "Bogotá", HOY)
    c.id_cliente = 1
    c.aprobar_kyc()
    return c


def cuenta(saldo: str = "0") -> CuentaDeposito:
    c = CuentaDeposito.abrir(cliente(), TipoCuenta.AHORRO, "400000000001", HOY)
    c.id_cuenta = 1
    if Decimal(saldo):
        c.acreditar(Dinero.de(saldo))
    return c


# ---------- amortización francesa


def test_cuota_fija_sistema_frances():
    # P = 10.000.000, 12 % EA, 12 meses: i = 1,12^(1/12) − 1 ≈ 0,9489 % → cuota ≈ 885.205
    cuota = cuota_fija(Dinero.de(10_000_000), TasaEA(Decimal("12")), 12)
    assert Dinero.de("885000") < cuota < Dinero.de("886000")


@pytest.mark.parametrize(
    "monto,tasa,plazo", [("10000000", "12", 12), ("80000000", "22.9", 60), ("123456.78", "16.8", 7)]
)
def test_tabla_francesa_amortiza_exactamente_el_monto(monto, tasa, plazo):
    tabla = tabla_francesa(1, Dinero.de(monto), TasaEA(Decimal(tasa)), plazo, HOY)
    assert len(tabla) == plazo
    assert sum(q.capital.valor for q in tabla) == Decimal(monto)  # la última cuota absorbe el residuo
    cuota = cuota_fija(Dinero.de(monto), TasaEA(Decimal(tasa)), plazo)
    assert all(q.valor == cuota for q in tabla[:-1])  # cuota fija
    assert abs(tabla[-1].valor.valor - cuota.valor) < Decimal("1.00")
    assert tabla[0].fecha_vencimiento == date(2026, 12, 2)


def test_intereses_decrecen_y_capital_crece():
    tabla = tabla_francesa(1, Dinero.de(10_000_000), TasaEA(Decimal("20")), 24, HOY)
    assert tabla[0].interes > tabla[-1].interes
    assert tabla[0].capital < tabla[-1].capital


def test_tasa_cero_reparte_en_partes_iguales():
    tabla = tabla_francesa(1, Dinero.de(1200), TasaEA(Decimal("0")), 12, HOY)
    assert {q.valor for q in tabla} == {Dinero.de(100)}


# ---------- evaluación y atribuciones


@pytest.mark.parametrize(
    "puntaje,nivel,alertas,esperado",
    [
        (700, NivelSarlaft.BAJO, 0, Recomendacion.APROBAR),
        (650, NivelSarlaft.BAJO, 0, Recomendacion.APROBAR),
        (649, NivelSarlaft.BAJO, 0, Recomendacion.REVISION),
        (500, NivelSarlaft.BAJO, 0, Recomendacion.REVISION),
        (499, NivelSarlaft.BAJO, 0, Recomendacion.RECHAZAR),
        (800, NivelSarlaft.ALTO, 0, Recomendacion.REVISION),
        (800, NivelSarlaft.BAJO, 2, Recomendacion.REVISION),
    ],
)
def test_recomendacion(puntaje, nivel, alertas, esperado):
    assert recomendar(puntaje, nivel, alertas) == esperado


def test_atribuciones_por_rol():
    verificar_atribucion(Rol.ANALISTA_CREDITO, Dinero.de(50_000_000))
    with pytest.raises(ExcedeAtribucion, match="gerente de oficina"):
        verificar_atribucion(Rol.ANALISTA_CREDITO, Dinero.de("50000000.01"))
    verificar_atribucion(Rol.GERENTE_OFICINA, Dinero.de(200_000_000))
    with pytest.raises(ExcedeAtribucion, match="comité"):
        verificar_atribucion(Rol.GERENTE_OFICINA, Dinero.de(200_000_001))
    verificar_atribucion(Rol.DIRECTOR_FINANCIERO, Dinero.de(900_000_000))
    with pytest.raises(AccesoDenegado):
        verificar_atribucion(Rol.CAJERO, Dinero.de(1))


def credito(monto: str = "80000000", plazo: int = 12) -> Credito:
    c = Credito.solicitar(cliente(), LineaCredito.LIBRE_INVERSION, Dinero.de(monto), plazo)
    c.id_credito = 1
    return c


def test_solicitud_valida_monto_y_plazo_de_la_linea():
    with pytest.raises(DatoInvalido):
        Credito.solicitar(cliente(), LineaCredito.LIBRE_INVERSION, Dinero.de(500), 12)
    with pytest.raises(DatoInvalido):
        Credito.solicitar(cliente(), LineaCredito.VEHICULAR, Dinero.de(10_000_000), 200)


def test_maquina_de_estados_del_credito():
    c = credito()
    with pytest.raises(TransicionInvalida):
        c.aprobar(Rol.DIRECTOR_FINANCIERO)  # sin evaluar
    c.iniciar_evaluacion()
    with pytest.raises(ExcedeAtribucion):
        c.aprobar(Rol.ANALISTA_CREDITO)
    assert c.estado == EstadoCredito.EN_EVALUACION  # el intento no cambia el estado
    c.aprobar(Rol.GERENTE_OFICINA)
    cuotas = c.desembolsar(cuenta(), HOY)
    assert c.estado == EstadoCredito.DESEMBOLSADO and c.saldo_capital == Dinero.de(80_000_000)
    assert len(cuotas) == 12
    with pytest.raises(TransicionInvalida):
        c.rechazar()


def test_pago_de_cuotas_hasta_pagar_el_credito():
    c = credito("1200000", 6)
    c.iniciar_evaluacion()
    c.aprobar(Rol.ANALISTA_CREDITO)
    cuotas = c.desembolsar(cuenta(), HOY)
    for q in cuotas:
        c.registrar_pago(q, cuotas, HOY)
    assert c.estado == EstadoCredito.PAGADO
    assert c.saldo_capital.es_cero


def test_desembolso_solo_a_cuenta_del_mismo_cliente():
    c = credito()
    c.iniciar_evaluacion()
    c.aprobar(Rol.GERENTE_OFICINA)
    ajena = cuenta()
    ajena.id_cliente = 99
    with pytest.raises(DatoInvalido):
        c.desembolsar(ajena, HOY)


def test_dias_mora_y_rangos():
    c = credito("1200000", 6)
    c.iniciar_evaluacion()
    c.aprobar(Rol.ANALISTA_CREDITO)
    cuotas = c.desembolsar(cuenta(), HOY)
    hoy = cuotas[1].fecha_vencimiento + timedelta(days=5)  # dos cuotas vencidas sin pagar
    c.actualizar_mora(cuotas, hoy)
    assert c.estado == EstadoCredito.EN_MORA
    assert c.dias_mora == (hoy - cuotas[0].fecha_vencimiento).days
    assert cuotas[0].estado == EstadoCuota.VENCIDA
    assert calcular_dias_mora(cuotas, cuotas[0].fecha_vencimiento) == 0
    assert [rango_mora(d) for d in (0, 1, 30, 31, 60, 61, 90, 91)] == [
        "Al día",
        "1-30",
        "1-30",
        "31-60",
        "31-60",
        "61-90",
        "61-90",
        ">90",
    ]


# ---------- CDT


def test_tasa_cdt_por_plazo():
    assert tasa_cdt(30) == TasaEA(Decimal("9.2"))
    assert tasa_cdt(179) == TasaEA(Decimal("9.9"))
    assert tasa_cdt(360) == TasaEA(Decimal("11.2"))
    with pytest.raises(DatoInvalido):
        tasa_cdt(29)


def test_cdt_monto_minimo():
    with pytest.raises(DatoInvalido):
        CDT.constituir(cliente(), Dinero.de(999_999), 90, False, cuenta(), HOY)


def test_cdt_interes_al_vencimiento_y_pago():
    cdt = CDT.constituir(cliente(), Dinero.de(10_000_000), 360, False, cuenta(), HOY)
    # 10.000.000 × (1,112^(360/365) − 1)
    esperado = Dinero(Decimal(10_000_000) * ((Decimal("1.112") ** (Decimal(360) / Decimal(365))) - 1))
    assert cdt.interes_al_vencimiento() == esperado
    with pytest.raises(ProductoNoCancelable):
        cdt.vencer(HOY + timedelta(days=10))  # no se cancela antes del vencimiento
    r = cdt.vencer(cdt.fecha_vencimiento)
    assert not r.renovado and cdt.estado == EstadoCDT.PAGADO
    assert r.valor_a_abonar == Dinero.de(10_000_000) + esperado


def test_cdt_con_renovacion_capitaliza_intereses():
    cdt = CDT.constituir(cliente(), Dinero.de(5_000_000), 90, True, cuenta(), HOY)
    vencimiento = cdt.fecha_vencimiento
    r = cdt.vencer(vencimiento)
    assert r.renovado and cdt.estado == EstadoCDT.VIGENTE
    assert cdt.monto == Dinero.de(5_000_000) + r.interes
    assert cdt.fecha_vencimiento == vencimiento + timedelta(days=90)


def test_cartera_por_rangos_de_mora():
    from app.entidades.colocacion import cartera_por_rangos

    vigentes = []
    for i, dias in enumerate([0, 5, 45, 120]):
        c = credito("10000000")
        c.id_credito, c.estado, c.dias_mora = i, EstadoCredito.AL_DIA if dias == 0 else EstadoCredito.EN_MORA, dias
        c.saldo_capital = Dinero.de(1000 * (i + 1))
        vigentes.append(c)
    filas = {f.rango: (f.creditos, f.saldo_capital) for f in cartera_por_rangos(vigentes)}
    assert filas["Al día"] == (1, Dinero.de(1000))
    assert filas["1-30"] == (1, Dinero.de(2000))
    assert filas["31-60"] == (1, Dinero.de(3000))
    assert filas["61-90"] == (0, Dinero.cero())
    assert filas[">90"] == (1, Dinero.de(4000))
