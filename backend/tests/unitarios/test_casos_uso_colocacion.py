"""Casos de uso de colocación, CDT y cierre diario con repositorios falsos en memoria."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.casos_uso.captacion.cdt import ComandoConstituirCDT, ConstituirCDT, VencerCDTs
from app.casos_uso.colocacion.creditos import (
    ComandoDecidirCredito,
    ComandoDesembolsar,
    ComandoPagarCuota,
    ComandoSolicitarCredito,
    ConsultarCredito,
    DecidirCredito,
    DesembolsarCredito,
    EvaluarCredito,
    PagarCuota,
    SolicitarCredito,
)
from app.casos_uso.operaciones.cierre_diario import ActualizarMora, CausarInteresesAhorro, EjecutarCierreDiario
from app.entidades.auditoria import verificar_cadena
from app.entidades.captacion import EstadoCDT
from app.entidades.colocacion import EstadoCredito, LineaCredito, Recomendacion
from app.entidades.errores import AccesoDenegado, ExcedeAtribucion, SaldoInsuficiente
from app.entidades.gobierno import Actor, CodigoCanal, Rol
from app.entidades.valores import Dinero
from tests.fakes import CentralFalsa, PublicadorFalso, RelojFalso, UoWFalsa
from tests.unitarios.test_casos_uso_nucleo import cliente_con_cuenta

BOG = ZoneInfo("America/Bogota")
ANALISTA = Actor("analista.bogota", Rol.ANALISTA_CREDITO)
GERENTE = Actor("gerente.bogota", Rol.GERENTE_OFICINA)


@pytest.fixture
def entorno():
    return UoWFalsa(), RelojFalso(datetime(2026, 11, 2, 9, tzinfo=BOG)), PublicadorFalso()


def credito_aprobado(entorno, monto="80000000", puntaje=700):
    uow, reloj, pub = entorno
    actor, cuenta = cliente_con_cuenta(entorno, saldo="20000000")
    credito = SolicitarCredito(uow, reloj, pub).ejecutar(
        ComandoSolicitarCredito(actor, actor.id_cliente, LineaCredito.LIBRE_INVERSION, Dinero.de(monto), 12)
    )
    r = EvaluarCredito(uow, CentralFalsa(puntaje), reloj, pub).ejecutar(ANALISTA, credito.id_credito)
    return actor, cuenta, credito.id_credito, r


def test_flujo_completo_solicitud_evaluacion_atribucion_desembolso_y_pago(entorno):
    uow, reloj, pub = entorno
    actor, cuenta, id_credito, evaluacion = credito_aprobado(entorno)
    assert evaluacion.recomendacion == Recomendacion.APROBAR
    assert evaluacion.credito.estado == EstadoCredito.EN_EVALUACION

    decidir = DecidirCredito(uow, reloj, pub)
    with pytest.raises(ExcedeAtribucion):  # 80 M supera los 50 M del analista
        decidir.ejecutar(ComandoDecidirCredito(ANALISTA, id_credito, True))
    with uow:
        assert uow.auditoria.cadena_completa()[-1].accion == "INTENTO_BLOQUEADO"
    assert decidir.ejecutar(ComandoDecidirCredito(GERENTE, id_credito, True)).estado == EstadoCredito.APROBADO

    credito, cuotas = DesembolsarCredito(uow, reloj, pub).ejecutar(
        ComandoDesembolsar(ANALISTA, id_credito, cuenta.numero_cuenta)
    )
    assert credito.estado == EstadoCredito.DESEMBOLSADO and len(cuotas) == 12
    with uow:
        assert uow.cuentas.por_numero(cuenta.numero_cuenta).saldo_disponible == Dinero.de(100_000_000)

    reloj.momento += timedelta(days=30)
    r = PagarCuota(uow, reloj, pub).ejecutar(
        ComandoPagarCuota(actor, id_credito, cuenta.numero_cuenta, CodigoCanal.WEB)
    )
    assert r.cuota.numero == 1
    assert r.credito.saldo_capital == Dinero.de(80_000_000) - r.cuota.capital
    assert r.credito.estado == EstadoCredito.AL_DIA
    detalle = ConsultarCredito(uow).ejecutar(actor, id_credito)
    assert [q.estado.value for q in detalle.cuotas[:2]] == ["PAGADA", "PENDIENTE"]
    assert len(detalle.evaluaciones) == 1
    with uow:
        assert verificar_cadena(uow.auditoria.cadena_completa()).integra
        movimientos = uow.transacciones.por_referencia(f"CRE-{id_credito}")
        assert [t.tipo.value for t in movimientos] == ["DESEMBOLSO_CREDITO", "PAGO_CUOTA"]


def test_puntaje_bajo_recomienda_rechazar_y_marca_alerta(entorno):
    _, _, _, r = credito_aprobado(entorno, puntaje=420)
    assert r.recomendacion == Recomendacion.RECHAZAR
    assert r.evaluacion.alerta


def test_cliente_no_puede_evaluar_creditos(entorno):
    uow, reloj, pub = entorno
    actor, _, id_credito, _ = credito_aprobado(entorno)
    with pytest.raises(AccesoDenegado):
        DecidirCredito(uow, reloj, pub).ejecutar(ComandoDecidirCredito(actor, id_credito, True))


def test_pago_de_cuota_sin_saldo_falla(entorno):
    uow, reloj, pub = entorno
    actor, cuenta, id_credito, _ = credito_aprobado(entorno, monto="10000000")
    DecidirCredito(uow, reloj, pub).ejecutar(ComandoDecidirCredito(ANALISTA, id_credito, True))
    otra_actor, otra = cliente_con_cuenta(entorno, "1030405060", saldo="1")
    DesembolsarCredito(uow, reloj, pub).ejecutar(ComandoDesembolsar(ANALISTA, id_credito, cuenta.numero_cuenta))
    cajero = Actor("cajero.bogota", Rol.CAJERO)
    with pytest.raises(SaldoInsuficiente):
        PagarCuota(uow, reloj, pub).ejecutar(
            ComandoPagarCuota(cajero, id_credito, otra.numero_cuenta, CodigoCanal.OFICINA)
        )


def test_constituir_cdt_debita_la_cuenta_y_vence_en_el_batch(entorno):
    uow, reloj, pub = entorno
    actor, cuenta = cliente_con_cuenta(entorno, saldo="6000000")
    cdt = ConstituirCDT(uow, reloj, pub).ejecutar(
        ComandoConstituirCDT(
            actor, actor.id_cliente, cuenta.numero_cuenta, Dinero.de(5_000_000), 90, False, CodigoCanal.WEB
        )
    )
    with uow:
        assert uow.cuentas.por_numero(cuenta.numero_cuenta).saldo_disponible == Dinero.de(1_000_000)
    reloj.momento += timedelta(days=90)
    resumen = VencerCDTs(uow, reloj, pub).ejecutar(reloj.hoy())
    assert resumen.pagados == 1
    with uow:
        assert uow.cdts.obtener(cdt.id_cdt).estado == EstadoCDT.PAGADO
        saldo = uow.cuentas.por_numero(cuenta.numero_cuenta).saldo_disponible
    assert saldo == Dinero.de(6_000_000) + resumen.intereses


def test_cierre_diario_es_idempotente_y_marca_mora(entorno):
    uow, reloj, pub = entorno
    actor, cuenta, id_credito, _ = credito_aprobado(entorno, monto="10000000")
    DecidirCredito(uow, reloj, pub).ejecutar(ComandoDecidirCredito(ANALISTA, id_credito, True))
    DesembolsarCredito(uow, reloj, pub).ejecutar(ComandoDesembolsar(ANALISTA, id_credito, cuenta.numero_cuenta))
    reloj.momento += timedelta(days=40)
    cierre = EjecutarCierreDiario(
        CausarInteresesAhorro(uow, reloj, pub), VencerCDTs(uow, reloj, pub), ActualizarMora(uow, reloj)
    )
    r1 = cierre.ejecutar(reloj.hoy())
    r2 = cierre.ejecutar(reloj.hoy())
    assert r1.intereses.cuentas == 1 and r1.intereses.total.es_positivo
    assert r2.intereses.cuentas == 0  # no causa dos veces el mismo día
    assert r1.mora.en_mora == 1
    with uow:
        credito = uow.creditos.obtener(id_credito)
    assert credito.estado == EstadoCredito.EN_MORA and credito.dias_mora == 10


# ---------- el gerente de oficina supervisa solo su ciudad


def test_gerente_de_otra_ciudad_no_aprueba_ni_ve_el_credito(entorno):
    from app.casos_uso.colocacion.creditos import ListarCreditos

    uow, reloj, pub = entorno
    _, _, id_credito, _ = credito_aprobado(entorno)  # cliente de Bogotá
    gerente_medellin = Actor("gerente.medellin", Rol.GERENTE_OFICINA, ciudad="Medellín")
    with pytest.raises(AccesoDenegado, match="Medellín"):
        DecidirCredito(uow, reloj, pub).ejecutar(ComandoDecidirCredito(gerente_medellin, id_credito, True))
    with pytest.raises(AccesoDenegado):
        ConsultarCredito(uow).ejecutar(gerente_medellin, id_credito)
    assert ListarCreditos(uow).ejecutar(gerente_medellin, None) == []

    gerente_bogota = Actor("gerente.bogota", Rol.GERENTE_OFICINA, ciudad="Bogotá")
    assert [i.credito.id_credito for i in ListarCreditos(uow).ejecutar(gerente_bogota, None)] == [id_credito]
    aprobado = DecidirCredito(uow, reloj, pub).ejecutar(ComandoDecidirCredito(gerente_bogota, id_credito, True))
    assert aprobado.estado == EstadoCredito.APROBADO


def test_analista_y_director_no_tienen_restriccion_de_ciudad(entorno):
    from app.casos_uso.colocacion.creditos import ListarCreditos

    uow, *_ = entorno
    credito_aprobado(entorno)
    for actor in (Actor("a", Rol.ANALISTA_CREDITO, ciudad="Cali"), Actor("d", Rol.DIRECTOR_FINANCIERO)):
        assert len(ListarCreditos(uow).ejecutar(actor, None)) == 1
