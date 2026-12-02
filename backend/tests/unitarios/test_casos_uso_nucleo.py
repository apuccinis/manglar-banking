"""Casos de uso del núcleo transaccional con repositorios falsos en memoria (camino feliz y fallos)."""

from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.casos_uso.captacion.cuentas import AbrirCuenta, ComandoAbrirCuenta, ConsultarMovimientos
from app.casos_uso.clientes.vincular import ComandoVincularCliente, VincularCliente
from app.casos_uso.operaciones.pagos import (
    ComandoACH,
    ComandoEfectivo,
    ComandoTransferencia,
    Consignar,
    Retirar,
    TransferirACH,
    TransferirEntreCuentas,
)
from app.casos_uso.puertos.salida import FiltroTransacciones
from app.casos_uso.riesgos.monitoreo import MonitorearTransaccion
from app.entidades.auditoria import verificar_cadena
from app.entidades.captacion import TipoCuenta
from app.entidades.clientes import CategoriaLista, EstadoKYC, TipoCliente, TipoRiesgo
from app.entidades.errores import (
    AccesoDenegado,
    CanalDeshabilitado,
    ClienteEnListaRestrictiva,
    ClienteSinKYC,
    Duplicado,
    OperacionRechazada,
    SaldoInsuficiente,
)
from app.entidades.gobierno import Actor, CodigoCanal, Rol
from app.entidades.valores import Dinero, TipoDocumento
from tests.fakes import ListasFalsas, PasarelaFalsa, PublicadorFalso, RelojFalso, UoWFalsa

BOG = ZoneInfo("America/Bogota")
ASESOR = Actor("asesor.bogota", Rol.ASESOR, ciudad="Bogotá")
CAJERO = Actor("cajero.bogota", Rol.CAJERO, ciudad="Bogotá")


@pytest.fixture
def entorno():
    uow, reloj, pub = UoWFalsa(), RelojFalso(datetime(2026, 11, 2, 9, tzinfo=BOG)), PublicadorFalso()
    return uow, reloj, pub


def vincular(entorno, numero="1020304050", listas=None, actor=ASESOR):
    uow, reloj, pub = entorno
    caso = VincularCliente(uow, listas or ListasFalsas(), reloj, pub)
    return caso.ejecutar(
        ComandoVincularCliente(actor, TipoCliente.PN, TipoDocumento.CC, numero, "Ana Pérez", "Bogotá", "ana@x.co")
    )


def abrir(entorno, id_cliente, tipo=TipoCuenta.AHORRO, cupo=None):
    uow, reloj, pub = entorno
    return AbrirCuenta(uow, reloj, pub).ejecutar(ComandoAbrirCuenta(ASESOR, id_cliente, tipo, cupo))


def consignar(entorno, numero, valor):
    uow, reloj, pub = entorno
    return Consignar(uow, reloj, pub).ejecutar(ComandoEfectivo(CAJERO, numero, Dinero.de(valor)))


def cliente_con_cuenta(entorno, numero_doc="1020304050", saldo="1000000"):
    r = vincular(entorno, numero_doc)
    cuenta = abrir(entorno, r.cliente.id_cliente)
    consignar(entorno, cuenta.numero_cuenta, saldo)
    actor = Actor(f"cli.{numero_doc}", Rol.CLIENTE_PERSONAL, id_cliente=r.cliente.id_cliente)
    return actor, cuenta


# ---------- UC-001


def test_vincular_cliente_aprueba_kyc_crea_expediente_y_audita(entorno):
    uow, _, pub = entorno
    r = vincular(entorno)
    assert r.cliente.estado_kyc == EstadoKYC.APROBADO
    assert r.expediente.nivel_riesgo_sarlaft.value == "BAJO"
    assert pub.nombres() == ["ClienteVinculado"]
    with uow:
        assert len(uow.auditoria.cadena_completa()) == 1


def test_vincular_documento_duplicado_falla(entorno):
    vincular(entorno)
    with pytest.raises(Duplicado):
        vincular(entorno)


def test_vincular_documento_en_lista_restrictiva_rechaza_y_genera_alerta_aml(entorno):
    uow, _, pub = entorno
    with pytest.raises(ClienteEnListaRestrictiva):
        vincular(entorno, "79999001", ListasFalsas({"79999001": CategoriaLista.BLOQUEO}))
    with uow:
        cliente = uow.clientes.por_documento("79999001")
        assert cliente.estado_kyc == EstadoKYC.RECHAZADO
        alertas = uow.evaluaciones.alertas(TipoRiesgo.AML, True, 10, 0)
        assert alertas.total == 1
    assert "AlertaRiesgoGenerada" in pub.nombres()


def test_cajero_no_puede_vincular_clientes(entorno):
    with pytest.raises(AccesoDenegado):
        vincular(entorno, actor=CAJERO)


# ---------- UC-002 / UC-003


def test_abrir_cuenta_corriente_con_sobregiro(entorno):
    r = vincular(entorno)
    cuenta = abrir(entorno, r.cliente.id_cliente, TipoCuenta.CORRIENTE, Dinero.de(1_000_000))
    assert cuenta.numero_cuenta.startswith("50")
    assert cuenta.saldo_minimo == Dinero.de(-1_000_000)


def test_no_se_abre_cuenta_a_cliente_rechazado(entorno):
    with pytest.raises(ClienteEnListaRestrictiva):
        vincular(entorno, "79999001", ListasFalsas({"79999001": CategoriaLista.BLOQUEO}))
    uow = entorno[0]
    with uow:
        id_cliente = uow.clientes.por_documento("79999001").id_cliente
    with pytest.raises(ClienteSinKYC):
        abrir(entorno, id_cliente)


# ---------- UC-010 y UC-005


def test_consignacion_registra_contabiliza_y_audita_en_una_transaccion(entorno):
    uow, *_ = entorno
    _, cuenta = cliente_con_cuenta(entorno, saldo="250000")
    with uow:
        cuenta = uow.cuentas.por_numero(cuenta.numero_cuenta)
        assert cuenta.saldo_disponible == Dinero.de(250000)
        tx = uow.transacciones.buscar(FiltroTransacciones())
        assert tx.total == 1
        asientos = uow.asientos.por_transaccion(tx.elementos[0].id_transaccion)
        assert {a.cuenta_puc for a in asientos} == {"110505", "211005"}
        assert verificar_cadena(uow.auditoria.cadena_completa()).integra


def test_retiro_sin_saldo_falla_y_no_deja_rastro(entorno):
    uow, reloj, pub = entorno
    _, cuenta = cliente_con_cuenta(entorno, saldo="1000")
    with uow:
        antes = len(uow.auditoria.cadena_completa())
    with pytest.raises(SaldoInsuficiente):
        Retirar(uow, reloj, pub).ejecutar(ComandoEfectivo(CAJERO, cuenta.numero_cuenta, Dinero.de(5000)))
    with uow:
        assert uow.cuentas.por_numero(cuenta.numero_cuenta).saldo_disponible == Dinero.de(1000)
        assert len(uow.auditoria.cadena_completa()) == antes  # rollback total


def test_transferencia_genera_dos_transacciones_con_la_misma_referencia(entorno):
    uow, reloj, pub = entorno
    actor, origen = cliente_con_cuenta(entorno, "1020304050", "500000")
    _, destino = cliente_con_cuenta(entorno, "1030405060", "0.01")
    r = TransferirEntreCuentas(uow, reloj, pub).ejecutar(
        ComandoTransferencia(actor, origen.numero_cuenta, destino.numero_cuenta, Dinero.de(200000), CodigoCanal.WEB)
    )
    assert len(r.transacciones) == 2
    assert {t.referencia for t in r.transacciones} == {r.referencia}
    assert r.saldo_resultante == Dinero.de(300000)


def test_cliente_no_transfiere_desde_cuenta_ajena(entorno):
    uow, reloj, pub = entorno
    _, ajena = cliente_con_cuenta(entorno, "1020304050")
    intruso, propia = cliente_con_cuenta(entorno, "1030405060")
    with pytest.raises(AccesoDenegado):
        TransferirEntreCuentas(uow, reloj, pub).ejecutar(
            ComandoTransferencia(intruso, ajena.numero_cuenta, propia.numero_cuenta, Dinero.de(1), CodigoCanal.WEB)
        )


def test_canal_deshabilitado_rechaza_la_operacion(entorno):
    uow, reloj, pub = entorno
    actor, origen = cliente_con_cuenta(entorno, "1020304050")
    _, destino = cliente_con_cuenta(entorno, "1030405060")
    with uow:
        canal = uow.canales.obtener(CodigoCanal.WEB)
        canal.habilitado = False
        uow.canales.guardar(canal)
        uow.commit()
    with pytest.raises(CanalDeshabilitado):
        TransferirEntreCuentas(uow, reloj, pub).ejecutar(
            ComandoTransferencia(actor, origen.numero_cuenta, destino.numero_cuenta, Dinero.de(1), CodigoCanal.WEB)
        )


def test_ach_rechazado_por_la_pasarela_no_mueve_saldo_pero_queda_auditado(entorno):
    uow, reloj, pub = entorno
    actor, origen = cliente_con_cuenta(entorno, saldo="100000")
    caso = TransferirACH(uow, reloj, pub, PasarelaFalsa(aprobar=False))
    with pytest.raises(OperacionRechazada):
        caso.ejecutar(ComandoACH(actor, origen.numero_cuenta, "Banco X", "123456", Dinero.de(50000), CodigoCanal.WEB))
    with uow:
        assert uow.cuentas.por_numero(origen.numero_cuenta).saldo_disponible == Dinero.de(100000)
        assert uow.auditoria.cadena_completa()[-1].accion == "RECHAZO_PASARELA"


def test_consultar_movimientos_de_cuenta_propia(entorno):
    uow, *_ = entorno
    actor, cuenta = cliente_con_cuenta(entorno)
    extracto = ConsultarMovimientos(uow).ejecutar(actor, numero_cuenta=cuenta.numero_cuenta)
    assert extracto.movimientos.total == 1
    otro = Actor("otro", Rol.CLIENTE_PERSONAL, id_cliente=999)
    with pytest.raises(AccesoDenegado):
        ConsultarMovimientos(uow).ejecutar(otro, numero_cuenta=cuenta.numero_cuenta)


# ---------- UC-013: monitoreo sobre eventos


def test_consignacion_en_efectivo_sobre_el_umbral_genera_alerta_aml(entorno):
    uow, reloj, pub = entorno
    _, cuenta = cliente_con_cuenta(entorno, saldo="10000000")
    evento = pub.eventos[-1]
    alertas = MonitorearTransaccion(uow, reloj, pub).ejecutar(evento)
    assert [a.tipo_riesgo for a in alertas] == [TipoRiesgo.AML]


def test_rafaga_de_debitos_genera_alerta_de_fraude(entorno):
    uow, reloj, pub = entorno
    _, cuenta = cliente_con_cuenta(entorno, saldo="900000")
    retirar = Retirar(uow, reloj, pub)
    for _ in range(5):
        reloj.momento += timedelta(minutes=1)
        retirar.ejecutar(ComandoEfectivo(CAJERO, cuenta.numero_cuenta, Dinero(Decimal("10000"))))
    alertas = MonitorearTransaccion(uow, reloj, pub).ejecutar(pub.eventos[-1])
    assert TipoRiesgo.FRAUDE in [a.tipo_riesgo for a in alertas]


# ---------- UC-002 / UC-003 por canal digital


def test_cliente_abre_su_propia_cuenta_por_canal_digital(entorno):
    uow, reloj, pub = entorno
    r = vincular(entorno)
    cliente = Actor("cliente", Rol.CLIENTE_PERSONAL, id_cliente=r.cliente.id_cliente)
    caso = AbrirCuenta(uow, reloj, pub)
    cuenta = caso.ejecutar(ComandoAbrirCuenta(cliente, r.cliente.id_cliente, TipoCuenta.AHORRO, None, CodigoCanal.WEB))
    assert cuenta.numero_cuenta.startswith("40")
    with pytest.raises(AccesoDenegado):  # los clientes no operan por OFICINA
        caso.ejecutar(ComandoAbrirCuenta(cliente, r.cliente.id_cliente, TipoCuenta.AHORRO, None, CodigoCanal.OFICINA))
    with pytest.raises(AccesoDenegado):  # ni abren cuentas a nombre de otro
        caso.ejecutar(ComandoAbrirCuenta(cliente, 999, TipoCuenta.AHORRO, None, CodigoCanal.WEB))


def test_cliente_no_solicita_sobregiro_por_canal_digital(entorno):
    from app.entidades.errores import DatoInvalido

    uow, reloj, pub = entorno
    r = vincular(entorno)
    cliente = Actor("cliente", Rol.CLIENTE_PERSONAL, id_cliente=r.cliente.id_cliente)
    with pytest.raises(DatoInvalido, match="oficina"):
        AbrirCuenta(uow, reloj, pub).ejecutar(
            ComandoAbrirCuenta(cliente, r.cliente.id_cliente, TipoCuenta.CORRIENTE, Dinero.de(500_000), CodigoCanal.WEB)
        )
