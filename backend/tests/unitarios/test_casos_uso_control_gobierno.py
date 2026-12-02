"""Casos de uso de control, analítica y gobierno con repositorios falsos (camino feliz y fallo)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.casos_uso.canales.administrar import AdministrarCanales
from app.casos_uso.colocacion.cartera import ConsultarCartera, GestionarCobranza
from app.casos_uso.finanzas.contabilidad import ConsultarBalancePrueba, ConsultarLibroDiario
from app.casos_uso.gobierno.administracion import AdministrarUsuarios, ComandoActualizarUsuario, ComandoCrearUsuario
from app.casos_uso.gobierno.auditoria import ConsultarAuditoria, VerificarCadenaAuditoria
from app.casos_uso.riesgos.alertas import AtenderAlerta, ListarAlertas
from app.entidades.errores import AccesoDenegado, DatoInvalido, Duplicado, NoEncontrado
from app.entidades.gobierno import Actor, CodigoCanal, Rol
from tests.fakes import NotificadorFalso, PublicadorFalso, RelojFalso, UoWFalsa
from tests.unitarios.test_casos_uso_nucleo import cliente_con_cuenta

BOG = ZoneInfo("America/Bogota")
DIRECTOR = Actor("director.financiero", Rol.DIRECTOR_FINANCIERO)
RIESGOS = Actor("oficial.riesgos", Rol.OFICIAL_RIESGOS)
AUDITOR = Actor("auditor", Rol.AUDITOR)
SEGURIDAD = Actor("oficial.seguridad", Rol.OFICIAL_SEGURIDAD)
ADMIN = Actor("admin.ti", Rol.ADMIN_TI)
CAJERO = Actor("cajero.bogota", Rol.CAJERO)


class HasherFalso:
    def hashear(self, c: str) -> str:
        return "h:" + c

    def verificar(self, h: str, c: str) -> bool:
        return h == "h:" + c


@pytest.fixture
def entorno():
    return UoWFalsa(), RelojFalso(datetime(2026, 11, 2, 9, tzinfo=BOG)), PublicadorFalso()


def test_balance_y_libro_diario(entorno):
    uow, reloj, _ = entorno
    cliente_con_cuenta(entorno, saldo="700000")
    b = ConsultarBalancePrueba(uow).ejecutar(DIRECTOR, reloj.hoy())
    assert b.cuadra and b.total_debitos.valor == 700000
    assert ConsultarLibroDiario(uow).ejecutar(DIRECTOR, reloj.hoy(), reloj.hoy()).total == 2
    with pytest.raises(AccesoDenegado):
        ConsultarBalancePrueba(uow).ejecutar(CAJERO, reloj.hoy())


def test_alertas_listar_y_atender(entorno):
    uow, reloj, pub = entorno
    cliente_con_cuenta(entorno, saldo="12000000")
    from app.casos_uso.riesgos.monitoreo import MonitorearTransaccion

    MonitorearTransaccion(uow, reloj, pub).ejecutar(pub.eventos[-1])
    pagina = ListarAlertas(uow).ejecutar(RIESGOS, None, True)
    assert pagina.total == 1
    AtenderAlerta(uow, reloj).ejecutar(RIESGOS, pagina.elementos[0].alerta.id_evaluacion, "ok")
    assert ListarAlertas(uow).ejecutar(RIESGOS, None, True).total == 0
    with pytest.raises(NoEncontrado):
        AtenderAlerta(uow, reloj).ejecutar(RIESGOS, 999, "")


def test_auditoria_consulta_y_verificacion(entorno):
    uow, *_ = entorno
    cliente_con_cuenta(entorno)
    assert ConsultarAuditoria(uow).ejecutar(AUDITOR, "Cliente", None).total == 1
    assert VerificarCadenaAuditoria(uow).ejecutar(AUDITOR).integra
    with pytest.raises(AccesoDenegado):
        VerificarCadenaAuditoria(uow).ejecutar(CAJERO)


def test_cartera_y_cobranza_solo_sobre_creditos_en_mora(entorno):
    uow, reloj, _ = entorno
    analista = Actor("analista.bogota", Rol.ANALISTA_CREDITO)
    cartera = ConsultarCartera(uow).ejecutar(analista)
    assert cartera.total_vigente.es_cero and cartera.en_mora == []
    with pytest.raises(NoEncontrado):
        GestionarCobranza(uow, NotificadorFalso(), reloj).ejecutar(analista, 1)


def test_cobranza_rechaza_credito_al_dia(entorno):
    from tests.unitarios.test_casos_uso_colocacion import credito_aprobado

    uow, reloj, _ = entorno
    _, _, id_credito, _ = credito_aprobado(entorno)
    with pytest.raises(DatoInvalido):
        GestionarCobranza(uow, NotificadorFalso(), reloj).ejecutar(Actor("a", Rol.ANALISTA_CREDITO), id_credito)


def test_administrar_usuarios(entorno):
    uow, reloj, _ = entorno
    casos = AdministrarUsuarios(uow, HasherFalso(), reloj)
    u = casos.crear(ComandoCrearUsuario(SEGURIDAD, "Cajero.Nuevo", "Cajero Nuevo", Rol.CAJERO, "Clave2026!", "Cali"))
    assert u.username == "cajero.nuevo"
    with pytest.raises(Duplicado):
        casos.crear(ComandoCrearUsuario(SEGURIDAD, "cajero.nuevo", "Otro", Rol.CAJERO, "Clave2026!"))
    with pytest.raises(DatoInvalido):
        casos.crear(ComandoCrearUsuario(SEGURIDAD, "cliente.x", "Cliente X", Rol.CLIENTE_PERSONAL, "Clave2026!"))
    assert casos.actualizar(ComandoActualizarUsuario(SEGURIDAD, u.id_usuario, activo=False)).activo is False
    with pytest.raises(AccesoDenegado):
        casos.listar(CAJERO)


def test_administrar_canales(entorno):
    uow, reloj, _ = entorno
    casos = AdministrarCanales(uow, reloj)
    assert casos.cambiar_estado(ADMIN, CodigoCanal.MOVIL, False).habilitado is False
    assert {c.codigo: c.habilitado for c in casos.listar(ADMIN)}[CodigoCanal.MOVIL] is False
    with pytest.raises(AccesoDenegado):
        casos.cambiar_estado(CAJERO, CodigoCanal.MOVIL, True)
