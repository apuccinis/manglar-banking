"""Controllers de control y analítica: Gestión financiera (UC-012), Riesgos (UC-013),
auditoría (UC-019) y BI (UC-018)."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.adaptadores.entrada.api_rest.schemas.comunes import (
    ClienteSalida,
    EvaluacionSalida,
    cliente_salida,
    evaluacion_salida,
)
from app.casos_uso.finanzas.contabilidad import nombre_cuenta
from app.entidades.clientes import TipoRiesgo
from app.entidades.plan_cuentas import PLAN_CUENTAS

# ------------------------------------------------------------------ contabilidad
contabilidad = APIRouter(prefix="/api/v1/contabilidad", tags=["Gestión financiera"])


class AsientoSalida(BaseModel):
    id_asiento: int
    id_transaccion: int
    cuenta_puc: str
    nombre_cuenta: str
    debito: Decimal
    credito: Decimal
    fecha_contable: date


class LibroDiarioSalida(BaseModel):
    desde: date
    hasta: date
    total: int
    asientos: list[AsientoSalida]


class FilaBalanceSalida(BaseModel):
    cuenta_puc: str
    nombre: str
    debitos: Decimal
    creditos: Decimal
    saldo_deudor: Decimal
    saldo_acreedor: Decimal


class BalanceSalida(BaseModel):
    fecha: date
    cuadra: bool
    filas: list[FilaBalanceSalida]
    total_debitos: Decimal
    total_creditos: Decimal
    total_saldo_deudor: Decimal
    total_saldo_acreedor: Decimal


@contabilidad.get("/plan-cuentas", summary="Plan de cuentas (CUIF simplificado, ilustrativo)")
def plan_cuentas(_: ActorActual) -> dict[str, str]:
    return PLAN_CUENTAS


@contabilidad.get("/libro-diario", response_model=LibroDiarioSalida, summary="Libro diario")
def libro_diario(
    actor: ActorActual,
    fabrica: Fabrica,
    desde: date | None = None,
    hasta: date | None = None,
    limite: int = Query(100, ge=1, le=500),
    desplazamiento: int = Query(0, ge=0),
) -> LibroDiarioSalida:
    hasta = hasta or fabrica.reloj.hoy()
    desde = desde or hasta - timedelta(days=7)
    p = fabrica.consultar_libro_diario().ejecutar(actor, desde, hasta, limite, desplazamiento)
    return LibroDiarioSalida(
        desde=desde,
        hasta=hasta,
        total=p.total,
        asientos=[
            AsientoSalida(
                id_asiento=a.id_asiento or 0,
                id_transaccion=a.id_transaccion,
                cuenta_puc=a.cuenta_puc,
                nombre_cuenta=nombre_cuenta(a.cuenta_puc),
                debito=a.debito.valor,
                credito=a.credito.valor,
                fecha_contable=a.fecha_contable,
            )
            for a in p.elementos
        ],
    )


@contabilidad.get("/balance-prueba", response_model=BalanceSalida, summary="Balance de prueba")
def balance_prueba(actor: ActorActual, fabrica: Fabrica, fecha: date | None = None) -> BalanceSalida:
    b = fabrica.consultar_balance_prueba().ejecutar(actor, fecha or fabrica.reloj.hoy())
    return BalanceSalida(
        fecha=b.fecha,
        cuadra=b.cuadra,
        filas=[
            FilaBalanceSalida(
                cuenta_puc=f.cuenta_puc,
                nombre=f.nombre,
                debitos=f.debitos.valor,
                creditos=f.creditos.valor,
                saldo_deudor=f.saldo_deudor.valor,
                saldo_acreedor=f.saldo_acreedor.valor,
            )
            for f in b.filas
        ],
        total_debitos=b.total_debitos.valor,
        total_creditos=b.total_creditos.valor,
        total_saldo_deudor=b.total_saldo_deudor.valor,
        total_saldo_acreedor=b.total_saldo_acreedor.valor,
    )


# ------------------------------------------------------------------ riesgos
riesgos = APIRouter(prefix="/api/v1/riesgos", tags=["Riesgos"])


class AlertaSalida(BaseModel):
    alerta: EvaluacionSalida
    cliente: ClienteSalida | None


class PaginaAlertas(BaseModel):
    total: int
    elementos: list[AlertaSalida]


class AtenderEntrada(BaseModel):
    nota: str = Field(default="", max_length=200)


@riesgos.get("/alertas", response_model=PaginaAlertas, summary="Bandeja de alertas (crédito, fraude, AML)")
def alertas(
    actor: ActorActual,
    fabrica: Fabrica,
    tipo: TipoRiesgo | None = None,
    solo_abiertas: bool = True,
    limite: int = Query(50, ge=1, le=200),
    desplazamiento: int = Query(0, ge=0),
) -> PaginaAlertas:
    p = fabrica.listar_alertas().ejecutar(actor, tipo, solo_abiertas, limite, desplazamiento)
    return PaginaAlertas(
        total=p.total,
        elementos=[
            AlertaSalida(alerta=evaluacion_salida(a.alerta), cliente=cliente_salida(a.cliente) if a.cliente else None)
            for a in p.elementos
        ],
    )


@riesgos.post(
    "/alertas/{id_evaluacion}/atender", response_model=EvaluacionSalida, summary="Marcar alerta como atendida"
)
def atender(id_evaluacion: int, entrada: AtenderEntrada, actor: ActorActual, fabrica: Fabrica) -> EvaluacionSalida:
    return evaluacion_salida(fabrica.atender_alerta().ejecutar(actor, id_evaluacion, entrada.nota))


# ------------------------------------------------------------------ auditoría
auditoria = APIRouter(prefix="/api/v1/auditoria", tags=["Gobierno y seguridad"])


class RegistroSalida(BaseModel):
    id_evento: int
    entidad: str
    accion: str
    usuario: str
    ip_origen: str | None
    fecha_hora: datetime
    id_afectado: str | None
    detalle: dict[str, Any]
    hash_integridad: str


class PaginaAuditoria(BaseModel):
    total: int
    elementos: list[RegistroSalida]


class VerificacionSalida(BaseModel):
    integra: bool
    total_registros: int
    id_primer_alterado: int | None
    mensaje: str


@auditoria.get("", response_model=PaginaAuditoria, summary="Consultar la cadena de auditoría")
def consultar_auditoria(
    actor: ActorActual,
    fabrica: Fabrica,
    entidad: str | None = None,
    usuario: str | None = None,
    limite: int = Query(50, ge=1, le=200),
    desplazamiento: int = Query(0, ge=0),
) -> PaginaAuditoria:
    p = fabrica.consultar_auditoria().ejecutar(actor, entidad, usuario, limite, desplazamiento)
    return PaginaAuditoria(
        total=p.total,
        elementos=[
            RegistroSalida(
                id_evento=r.id_evento or 0,
                entidad=r.entidad,
                accion=r.accion,
                usuario=r.usuario,
                ip_origen=r.ip_origen,
                fecha_hora=r.fecha_hora,
                id_afectado=r.id_afectado,
                detalle=r.detalle,
                hash_integridad=r.hash_integridad,
            )
            for r in p.elementos
        ],
    )


@auditoria.get("/verificacion", response_model=VerificacionSalida, summary="Verificar la integridad de la cadena")
def verificar(actor: ActorActual, fabrica: Fabrica) -> VerificacionSalida:
    r = fabrica.verificar_cadena_auditoria().ejecutar(actor)
    return VerificacionSalida(
        integra=r.integra, total_registros=r.total_registros, id_primer_alterado=r.id_primer_alterado, mensaje=r.mensaje
    )


# ------------------------------------------------------------------ BI
bi = APIRouter(prefix="/api/v1/bi", tags=["BI y analítica"])


class FilaCarteraSalida(BaseModel):
    rango: str
    creditos: int
    saldo_capital: Decimal


class MovimientoDiaSalida(BaseModel):
    dia: str
    cantidad: int
    creditos: Decimal
    debitos: Decimal


class TableroSalida(BaseModel):
    fecha: date
    clientes_por_ciudad: dict[str, int]
    clientes_por_tipo: dict[str, int]
    depositos_ahorro: Decimal
    depositos_corriente: Decimal
    cdt: Decimal
    cartera_bruta: Decimal
    cartera_en_mora: Decimal
    indicador_mora: Decimal
    ingresos_intereses: Decimal
    gastos_intereses: Decimal
    creditos_por_estado: dict[str, int]
    cartera_por_rangos: list[FilaCarteraSalida]
    movimientos_por_dia: list[MovimientoDiaSalida]
    alertas_abiertas: dict[str, int]


class ExportacionSalida(BaseModel):
    fecha: date
    archivos: list[str]
    registros: int


@bi.get("/tablero", response_model=TableroSalida, summary="Tablero de indicadores")
def tablero(actor: ActorActual, fabrica: Fabrica, dias: int = Query(30, ge=7, le=120)) -> TableroSalida:
    t = fabrica.consultar_tablero().ejecutar(actor, dias)
    return TableroSalida(
        fecha=t.fecha,
        clientes_por_ciudad=t.clientes_por_ciudad,
        clientes_por_tipo=t.clientes_por_tipo,
        depositos_ahorro=t.depositos_ahorro.valor,
        depositos_corriente=t.depositos_corriente.valor,
        cdt=t.cdt.valor,
        cartera_bruta=t.cartera_bruta.valor,
        cartera_en_mora=t.cartera_en_mora.valor,
        indicador_mora=t.indicador_mora,
        ingresos_intereses=t.ingresos_intereses.valor,
        gastos_intereses=t.gastos_intereses.valor,
        creditos_por_estado=t.creditos_por_estado,
        cartera_por_rangos=[
            FilaCarteraSalida(rango=f.rango, creditos=f.creditos, saldo_capital=f.saldo_capital.valor)
            for f in t.cartera_por_rangos
        ],
        movimientos_por_dia=[
            MovimientoDiaSalida(
                dia=d["dia"], cantidad=d["cantidad"], creditos=d["creditos"].valor, debitos=d["debitos"].valor
            )
            for d in t.movimientos_por_dia
        ],
        alertas_abiertas=t.alertas_abiertas,
    )


@bi.post("/exportaciones", response_model=ExportacionSalida, summary="Exportar instantáneas al data lake")
def exportar(actor: ActorActual, fabrica: Fabrica) -> ExportacionSalida:
    r = fabrica.exportar_data_lake().ejecutar(actor)
    return ExportacionSalida(fecha=r.fecha, archivos=r.archivos, registros=r.registros)


@bi.get("/data-lake", summary="Archivos del data lake simulado (salidas/data_lake)")
def data_lake(actor: ActorActual, fabrica: Fabrica) -> list[dict[str, Any]]:
    return fabrica.listar_data_lake().ejecutar(actor)
