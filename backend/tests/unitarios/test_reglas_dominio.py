"""Reglas puras del dominio: value objects, cuentas, canales, contabilidad y auditoría."""

from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.entidades import parametros
from app.entidades.auditoria import HASH_GENESIS, RegistroAuditoria, verificar_cadena
from app.entidades.captacion import CuentaDeposito, EstadoCuenta, TipoCuenta, generar_numero_cuenta
from app.entidades.clientes import CategoriaLista, Cliente, NivelSarlaft, TipoCliente, nivel_sarlaft
from app.entidades.errores import (
    AccesoDenegado,
    ClienteSinKYC,
    CuentaInactiva,
    DatoInvalido,
    PartidaDobleDescuadrada,
    SaldoInsuficiente,
)
from app.entidades.gobierno import Actor, CodigoCanal, Permiso, Rol, tiene_permiso, validar_canal_para_actor
from app.entidades.operaciones import (
    AsientoContable,
    Desglose,
    Sentido,
    TipoTransaccion,
    Transaccion,
    contabilizar,
    verificar_partida_doble,
)
from app.entidades.valores import Dinero, Documento, TasaEA, TipoDocumento, cop, sumar_meses

BOG = ZoneInfo("America/Bogota")
HOY = date(2026, 11, 2)


def cliente(kyc_aprobado: bool = True, tipo: TipoCliente = TipoCliente.PN) -> Cliente:
    doc = (
        Documento(TipoDocumento.NIT, "900123456")
        if tipo == TipoCliente.PJ
        else Documento(TipoDocumento.CC, "1020304050")
    )
    c = Cliente.nuevo(tipo, doc, "Cliente de Prueba", "Bogotá", HOY)
    c.id_cliente = 1
    if kyc_aprobado:
        c.aprobar_kyc()
    return c


# ---------- value objects


def test_dinero_redondea_half_up_a_centavos():
    assert Dinero(Decimal("10.005")).valor == Decimal("10.01")
    assert Dinero(Decimal("10.004")).valor == Decimal("10.00")
    assert (Dinero.de("0.10") + Dinero.de("0.20")).valor == Decimal("0.30")  # sin errores de float


def test_formato_cop():
    assert cop(Dinero.de("1234567.891")) == "$ 1.234.567,89"


def test_tasa_ea_mensual_compuesta():
    i = TasaEA(Decimal("12")).tasa_mensual()
    assert (1 + i) ** 12 - 1 == pytest.approx(Decimal("0.12"), abs=Decimal("1e-20"))


def test_documento_valida_formato():
    assert Documento(TipoDocumento.CC, " 1.020.304.050 ").numero == "1020304050"
    with pytest.raises(DatoInvalido):
        Documento(TipoDocumento.CC, "12AB")


def test_sumar_meses_ajusta_fin_de_mes():
    assert sumar_meses(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert sumar_meses(date(2026, 11, 15), 3) == date(2027, 2, 15)


# ---------- clientes y cuentas


def test_pj_se_identifica_con_nit():
    with pytest.raises(DatoInvalido):
        Cliente.nuevo(TipoCliente.PJ, Documento(TipoDocumento.CC, "1020304050"), "Empresa X", "Cali", HOY)


def test_nivel_sarlaft():
    assert nivel_sarlaft(TipoCliente.PN, CategoriaLista.LIMPIO) == NivelSarlaft.BAJO
    assert nivel_sarlaft(TipoCliente.PJ, CategoriaLista.LIMPIO) == NivelSarlaft.MEDIO
    assert nivel_sarlaft(TipoCliente.PN, CategoriaLista.PEP) == NivelSarlaft.ALTO


def test_no_se_abren_productos_sin_kyc_aprobado():
    with pytest.raises(ClienteSinKYC):
        CuentaDeposito.abrir(cliente(kyc_aprobado=False), TipoCuenta.AHORRO, "400000000001", HOY)


def test_numero_de_cuenta_con_prefijo_por_tipo():
    assert generar_numero_cuenta(TipoCuenta.AHORRO, 7) == "400000000007"
    assert generar_numero_cuenta(TipoCuenta.CORRIENTE, 7).startswith("50")


def test_ahorro_nunca_queda_negativo():
    cuenta = CuentaDeposito.abrir(cliente(), TipoCuenta.AHORRO, "400000000001", HOY)
    cuenta.acreditar(Dinero.de(100))
    with pytest.raises(SaldoInsuficiente):
        cuenta.debitar(Dinero.de("100.01"))
    cuenta.debitar(Dinero.de(100))
    assert cuenta.saldo_disponible.es_cero


def test_ahorro_no_admite_cupo_de_sobregiro():
    with pytest.raises(DatoInvalido):
        CuentaDeposito.abrir(cliente(), TipoCuenta.AHORRO, "400000000001", HOY, Dinero.de(1000))


def test_corriente_baja_hasta_menos_el_cupo():
    cuenta = CuentaDeposito.abrir(cliente(), TipoCuenta.CORRIENTE, "500000000001", HOY, Dinero.de(500))
    cuenta.debitar(Dinero.de(500))
    assert cuenta.saldo_disponible == Dinero.de(-500)
    with pytest.raises(SaldoInsuficiente):
        cuenta.debitar(Dinero.de("0.01"))


def test_cupo_maximo_de_sobregiro_persona_natural():
    with pytest.raises(DatoInvalido):
        CuentaDeposito.abrir(
            cliente(), TipoCuenta.CORRIENTE, "500000000001", HOY, Dinero(parametros.CUPO_SOBREGIRO_MAXIMO_PN + 1)
        )


def test_cuenta_inactiva_no_opera():
    cuenta = CuentaDeposito.abrir(cliente(), TipoCuenta.AHORRO, "400000000001", HOY)
    cuenta.estado = EstadoCuenta.BLOQUEADA
    with pytest.raises(CuentaInactiva):
        cuenta.acreditar(Dinero.de(1))


def test_interes_diario_de_ahorro():
    cuenta = CuentaDeposito.abrir(cliente(), TipoCuenta.AHORRO, "400000000001", HOY)
    cuenta.acreditar(Dinero.de(10_000_000))
    interes = cuenta.interes_diario(TasaEA(Decimal("3.5")))
    # 10.000.000 × ((1,035)^(1/365) − 1) ≈ 942,55
    assert interes == Dinero.de("942.55")


# ---------- canales y permisos


def test_clientes_solo_operan_por_canales_digitales():
    cliente_actor = Actor("c", Rol.CLIENTE_PERSONAL, id_cliente=1)
    validar_canal_para_actor(cliente_actor, CodigoCanal.WEB)
    with pytest.raises(AccesoDenegado):
        validar_canal_para_actor(cliente_actor, CodigoCanal.OFICINA)
    with pytest.raises(AccesoDenegado):
        validar_canal_para_actor(cliente_actor, CodigoCanal.CORPORATIVO)
    with pytest.raises(AccesoDenegado):
        validar_canal_para_actor(Actor("x", Rol.CAJERO), CodigoCanal.WEB)


def test_permisos_por_rol():
    assert tiene_permiso(Rol.CAJERO, Permiso.OPERAR_CAJA)
    assert not tiene_permiso(Rol.AUDITOR, Permiso.OPERAR_CAJA)
    assert not tiene_permiso(Rol.CLIENTE_PERSONAL, Permiso.VER_CLIENTES)


def test_cliente_no_accede_a_productos_ajenos():
    with pytest.raises(AccesoDenegado):
        Actor("c", Rol.CLIENTE_PERSONAL, id_cliente=1).exigir_dueno(2)


# ---------- contabilidad: partida doble


def _tx(tipo: TipoTransaccion, valor: str = "1000.00") -> Transaccion:
    return Transaccion(1, 1, tipo, CodigoCanal.OFICINA, Dinero.de(valor), datetime(2026, 11, 2, 10, tzinfo=BOG), "R")


@pytest.mark.parametrize("tipo", list(TipoTransaccion))
@pytest.mark.parametrize("tipo_cuenta", list(TipoCuenta))
def test_toda_transaccion_cuadra_por_partida_doble(tipo, tipo_cuenta):
    desglose = Desglose(Dinero.de("700.00"), Dinero.de("300.00"))
    asientos = contabilizar(_tx(tipo), tipo_cuenta, desglose)
    assert sum(a.debito.valor for a in asientos) == sum(a.credito.valor for a in asientos) == Decimal("1000.00")


def test_pago_de_cuota_separa_capital_e_interes():
    asientos = contabilizar(
        _tx(TipoTransaccion.PAGO_CUOTA), TipoCuenta.AHORRO, Desglose(Dinero.de(700), Dinero.de(300))
    )
    creditos = {a.cuenta_puc: a.credito.valor for a in asientos if a.credito.es_positivo}
    assert creditos == {"140505": Decimal("700.00"), "410205": Decimal("300.00")}


def test_desglose_que_no_suma_el_valor_se_rechaza():
    with pytest.raises(PartidaDobleDescuadrada):
        contabilizar(_tx(TipoTransaccion.PAGO_CUOTA), TipoCuenta.AHORRO, Desglose(Dinero.de(1), Dinero.de(1)))


def test_asientos_descuadrados_se_detectan():
    a = AsientoContable(None, 1, "110505", Dinero.de(10), Dinero.cero(), HOY)
    b = AsientoContable(None, 1, "211005", Dinero.cero(), Dinero.de(9), HOY)
    with pytest.raises(PartidaDobleDescuadrada):
        verificar_partida_doble([a, b])


def test_sentido_de_las_transacciones():
    assert _tx(TipoTransaccion.RETIRO).sentido == Sentido.DEBITO
    assert _tx(TipoTransaccion.CONSIGNACION).es_efectivo


# ---------- auditoría: cadena de hashes


def _cadena(n: int) -> list[RegistroAuditoria]:
    registros, anterior = [], HASH_GENESIS
    for i in range(1, n + 1):
        r = RegistroAuditoria(i, "Cuenta", "ABRIR", "asesor", datetime(2026, 11, 2, 9, i, tzinfo=BOG), detalle={"i": i})
        r.sellar(anterior)
        anterior = r.hash_integridad
        registros.append(r)
    return registros


def test_cadena_integra():
    resultado = verificar_cadena(_cadena(5))
    assert resultado.integra and resultado.total_registros == 5


def test_cadena_alterada_reporta_el_primer_eslabon():
    cadena = _cadena(5)
    cadena[2] = replace(cadena[2], detalle={"i": 999})  # alguien cambia el registro 3
    resultado = verificar_cadena(cadena)
    assert not resultado.integra
    assert resultado.id_primer_alterado == 3


def test_cadena_con_registro_borrado_se_detecta():
    cadena = _cadena(5)
    del cadena[1]
    assert verificar_cadena(cadena).id_primer_alterado == 3


def test_balance_de_prueba_ubica_saldos_segun_naturaleza():
    from app.casos_uso.finanzas.contabilidad import construir_balance

    b = construir_balance(HOY, [("110505", Dinero.de(500), Dinero.de(200)), ("211005", Dinero.de(200), Dinero.de(500))])
    assert b.cuadra
    assert b.filas[0].saldo_deudor == Dinero.de(300) and b.filas[1].saldo_acreedor == Dinero.de(300)
