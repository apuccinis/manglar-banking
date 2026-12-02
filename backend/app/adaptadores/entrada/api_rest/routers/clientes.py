"""Controller de Gestión de clientes (UC-001). Valida la entrada, llama al caso de uso y presenta."""

from decimal import Decimal

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.adaptadores.entrada.api_rest.schemas.comunes import (
    CDTSalida,
    ClienteSalida,
    CreditoSalida,
    CuentaSalida,
    EvaluacionSalida,
    ExpedienteSalida,
    cdt_salida,
    cliente_salida,
    credito_salida,
    cuenta_salida,
    evaluacion_salida,
    expediente_salida,
)
from app.casos_uso.clientes.administrar import ComandoActualizarCliente
from app.casos_uso.clientes.vincular import ComandoVincularCliente
from app.entidades.clientes import TipoCliente
from app.entidades.valores import Dinero, TipoDocumento

router = APIRouter(prefix="/api/v1/clientes", tags=["Gestión de clientes"])


class VincularEntrada(BaseModel):
    tipo_cliente: TipoCliente
    tipo_documento: TipoDocumento
    numero_documento: str = Field(min_length=5, max_length=20)
    nombre_razon_social: str = Field(min_length=3, max_length=150)
    ciudad: str
    email: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)


class ActualizarEntrada(BaseModel):
    email: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=20)
    ciudad: str | None = None


class VinculacionSalida(BaseModel):
    cliente: ClienteSalida
    expediente: ExpedienteSalida


class PaginaClientes(BaseModel):
    total: int
    elementos: list[ClienteSalida]


class FichaSalida(BaseModel):
    cliente: ClienteSalida
    expedientes: list[ExpedienteSalida]
    evaluaciones: list[EvaluacionSalida]


class PosicionSalida(BaseModel):
    cliente: ClienteSalida
    saldo_total_cuentas: Decimal
    cuentas: list[CuentaSalida]
    cdts: list[CDTSalida]
    creditos: list[CreditoSalida]


@router.get("", response_model=PaginaClientes, summary="Buscar clientes")
def buscar(
    actor: ActorActual,
    fabrica: Fabrica,
    q: str | None = None,
    ciudad: str | None = None,
    limite: int = Query(25, ge=1, le=100),
    desplazamiento: int = Query(0, ge=0),
) -> PaginaClientes:
    p = fabrica.buscar_clientes().ejecutar(actor, q, ciudad, limite, desplazamiento)
    return PaginaClientes(total=p.total, elementos=[cliente_salida(c) for c in p.elementos])


@router.post(
    "", response_model=VinculacionSalida, status_code=status.HTTP_201_CREATED, summary="Vincular cliente (KYC)"
)
def vincular(entrada: VincularEntrada, actor: ActorActual, fabrica: Fabrica) -> VinculacionSalida:
    r = fabrica.vincular_cliente().ejecutar(ComandoVincularCliente(actor=actor, **entrada.model_dump()))
    return VinculacionSalida(cliente=cliente_salida(r.cliente), expediente=expediente_salida(r.expediente))


@router.get("/{id_cliente}", response_model=FichaSalida, summary="Ficha del cliente: KYC y evaluaciones")
def ficha(id_cliente: int, actor: ActorActual, fabrica: Fabrica) -> FichaSalida:
    f = fabrica.consultar_cliente().ejecutar(actor, id_cliente)
    return FichaSalida(
        cliente=cliente_salida(f.cliente),
        expedientes=[expediente_salida(e) for e in f.expedientes],
        evaluaciones=[evaluacion_salida(e) for e in f.evaluaciones],
    )


@router.patch("/{id_cliente}", response_model=ClienteSalida, summary="Actualizar datos de contacto")
def actualizar(id_cliente: int, entrada: ActualizarEntrada, actor: ActorActual, fabrica: Fabrica) -> ClienteSalida:
    c = fabrica.actualizar_cliente().ejecutar(
        ComandoActualizarCliente(actor=actor, id_cliente=id_cliente, **entrada.model_dump())
    )
    return cliente_salida(c)


@router.get("/{id_cliente}/productos", response_model=PosicionSalida, summary="Saldos de todos los productos (UC-005)")
def productos(id_cliente: int, actor: ActorActual, fabrica: Fabrica) -> PosicionSalida:
    p = fabrica.consultar_productos().ejecutar(actor, id_cliente)
    return PosicionSalida(
        cliente=cliente_salida(p.cliente),
        saldo_total_cuentas=sum((c.saldo_disponible for c in p.cuentas), Dinero.cero()).valor,
        cuentas=[cuenta_salida(c) for c in p.cuentas],
        cdts=[cdt_salida(c) for c in p.cdts],
        creditos=[credito_salida(c) for c in p.creditos],
    )
