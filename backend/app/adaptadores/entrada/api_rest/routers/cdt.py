"""Controller de CDT (UC-004) y del cierre diario (batch disparado desde la API para la demo)."""

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica, requiere
from app.adaptadores.entrada.api_rest.schemas.comunes import CDTSalida, Monto, cdt_salida
from app.adaptadores.entrada.batch.cierre_diario import presentar
from app.casos_uso.captacion.cdt import ComandoConstituirCDT, tabla_tasas_cdt
from app.entidades.errores import DatoInvalido
from app.entidades.gobierno import Actor, CodigoCanal, Permiso
from app.entidades.valores import Dinero

router = APIRouter(prefix="/api/v1/cdts", tags=["Captación"])


class TasaSalida(BaseModel):
    plazo_desde_dias: int
    tasa_ea: Decimal


class ConstituirEntrada(BaseModel):
    id_cliente: int | None = Field(default=None, description="Lo toma del token si es un cliente")
    numero_cuenta: str
    monto: Monto
    plazo_dias: int = Field(ge=30, le=1800)
    renovacion_automatica: bool = False
    canal: CodigoCanal = CodigoCanal.WEB


@router.get("/tasas", response_model=list[TasaSalida], summary="Tabla de tasas EA por plazo")
def tasas(_: ActorActual) -> list[TasaSalida]:
    return [TasaSalida(plazo_desde_dias=p, tasa_ea=t.porcentaje) for p, t in tabla_tasas_cdt()]


@router.post("", response_model=CDTSalida, status_code=status.HTTP_201_CREATED, summary="Constituir CDT (UC-004)")
def constituir(entrada: ConstituirEntrada, actor: ActorActual, fabrica: Fabrica) -> CDTSalida:
    id_cliente = actor.id_cliente if actor.es_cliente else entrada.id_cliente
    if id_cliente is None:
        raise DatoInvalido("Indica el cliente titular del CDT.")
    canal = entrada.canal if actor.es_cliente else CodigoCanal.OFICINA
    comando = ComandoConstituirCDT(
        actor,
        id_cliente,
        entrada.numero_cuenta,
        Dinero(entrada.monto),
        entrada.plazo_dias,
        entrada.renovacion_automatica,
        canal,
    )
    return cdt_salida(fabrica.constituir_cdt().ejecutar(comando))


batch = APIRouter(prefix="/api/v1/batch", tags=["Operaciones y pagos"])


class CierreEntrada(BaseModel):
    fecha: date | None = None


class CierreSalida(BaseModel):
    fecha: date
    resumen: str


@batch.post("/cierre-diario", response_model=CierreSalida, summary="Ejecutar el cierre diario (batch)")
def cierre_diario(
    entrada: CierreEntrada, fabrica: Fabrica, _: Actor = requiere(Permiso.ADMINISTRAR_INFRAESTRUCTURA)
) -> CierreSalida:
    fecha = entrada.fecha or fabrica.reloj.hoy()
    return CierreSalida(fecha=fecha, resumen=presentar(fabrica.cierre_diario().ejecutar(fecha)))
