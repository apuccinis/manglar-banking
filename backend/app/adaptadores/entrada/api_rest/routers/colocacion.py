"""Controller de Colocación: UC-006 a UC-009 (solicitud, evaluación, desembolso, cuotas)."""

from decimal import Decimal

from fastapi import APIRouter, Query, status
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.adaptadores.entrada.api_rest.schemas.comunes import (
    ClienteSalida,
    CreditoSalida,
    CuotaSalida,
    EvaluacionSalida,
    Monto,
    cliente_salida,
    credito_salida,
    cuota_salida,
    evaluacion_salida,
)
from app.casos_uso.colocacion.creditos import (
    ComandoDecidirCredito,
    ComandoDesembolsar,
    ComandoPagarCuota,
    ComandoSolicitarCredito,
)
from app.entidades.colocacion import EstadoCredito, LineaCredito, condiciones
from app.entidades.errores import DatoInvalido
from app.entidades.gobierno import CodigoCanal
from app.entidades.valores import Dinero

router = APIRouter(prefix="/api/v1/creditos", tags=["Colocación"])


class LineaSalida(BaseModel):
    linea: str
    tasa_ea: Decimal
    plazo_min: int
    plazo_max: int
    monto_min: Decimal
    monto_max: Decimal


class SimulacionSalida(BaseModel):
    linea: str
    monto: Decimal
    tasa_ea: Decimal
    plazo_meses: int
    cuota: Decimal
    total_intereses: Decimal
    tabla: list[CuotaSalida]


class SolicitudEntrada(BaseModel):
    id_cliente: int | None = Field(default=None, description="Lo toma del token si es un cliente")
    linea: LineaCredito
    monto: Monto
    plazo_meses: int = Field(gt=0, le=360)


class DecisionEntrada(BaseModel):
    aprobar: bool
    motivo: str = Field(default="", max_length=200)


class DesembolsoEntrada(BaseModel):
    numero_cuenta: str


class PagoEntrada(BaseModel):
    numero_cuenta: str
    canal: CodigoCanal = CodigoCanal.WEB


class ItemBandejaSalida(BaseModel):
    credito: CreditoSalida
    cliente: ClienteSalida


class DetalleSalida(BaseModel):
    credito: CreditoSalida
    cliente: ClienteSalida
    cuota_mensual: Decimal
    cuotas: list[CuotaSalida]
    evaluaciones: list[EvaluacionSalida]


class EvaluacionResultado(BaseModel):
    credito: CreditoSalida
    evaluacion: EvaluacionSalida
    recomendacion: str


class PagoSalida(BaseModel):
    credito: CreditoSalida
    cuota: CuotaSalida
    referencia: str


@router.get("/lineas", response_model=list[LineaSalida], summary="Condiciones por línea de crédito")
def lineas(_: ActorActual) -> list[LineaSalida]:
    salida = []
    for linea in LineaCredito:
        c = condiciones(linea)
        salida.append(
            LineaSalida(
                linea=linea.value,
                tasa_ea=c.tasa.porcentaje,
                plazo_min=c.plazo_min,
                plazo_max=c.plazo_max,
                monto_min=c.monto_min.valor,
                monto_max=c.monto_max.valor,
            )
        )
    return salida


@router.get("/simulacion", response_model=SimulacionSalida, summary="Simular cuota (sistema francés)")
def simular(
    _: ActorActual, fabrica: Fabrica, linea: LineaCredito, monto: Monto, plazo_meses: int = Query(gt=0, le=360)
) -> SimulacionSalida:
    s = fabrica.simular_credito().ejecutar(linea, Dinero(monto), plazo_meses)
    return SimulacionSalida(
        linea=s.linea.value,
        monto=s.monto.valor,
        tasa_ea=s.tasa_ea.porcentaje,
        plazo_meses=s.plazo_meses,
        cuota=s.cuota.valor,
        total_intereses=s.total_intereses.valor,
        tabla=[cuota_salida(q) for q in s.tabla],
    )


@router.post(
    "", response_model=CreditoSalida, status_code=status.HTTP_201_CREATED, summary="Solicitar crédito (UC-006)"
)
def solicitar(entrada: SolicitudEntrada, actor: ActorActual, fabrica: Fabrica) -> CreditoSalida:
    id_cliente = actor.id_cliente if actor.es_cliente else entrada.id_cliente
    if id_cliente is None:
        raise DatoInvalido("Indica el cliente que solicita el crédito.")
    comando = ComandoSolicitarCredito(actor, id_cliente, entrada.linea, Dinero(entrada.monto), entrada.plazo_meses)
    return credito_salida(fabrica.solicitar_credito().ejecutar(comando))


@router.get("", response_model=list[ItemBandejaSalida], summary="Bandeja de créditos por estado")
def listar(
    actor: ActorActual, fabrica: Fabrica, estado: list[EstadoCredito] | None = Query(None)
) -> list[ItemBandejaSalida]:
    return [
        ItemBandejaSalida(credito=credito_salida(i.credito), cliente=cliente_salida(i.cliente))
        for i in fabrica.listar_creditos().ejecutar(actor, estado)
    ]


@router.get("/{id_credito}", response_model=DetalleSalida, summary="Detalle con tabla de amortización")
def detalle(id_credito: int, actor: ActorActual, fabrica: Fabrica) -> DetalleSalida:
    d = fabrica.consultar_credito().ejecutar(actor, id_credito)
    return DetalleSalida(
        credito=credito_salida(d.credito),
        cliente=cliente_salida(d.cliente),
        cuota_mensual=d.cuota_mensual.valor,
        cuotas=[cuota_salida(q) for q in d.cuotas],
        evaluaciones=[evaluacion_salida(e) for e in d.evaluaciones],
    )


@router.post("/{id_credito}/evaluacion", response_model=EvaluacionResultado, summary="Evaluar crédito (UC-007)")
def evaluar(id_credito: int, actor: ActorActual, fabrica: Fabrica) -> EvaluacionResultado:
    r = fabrica.evaluar_credito().ejecutar(actor, id_credito)
    return EvaluacionResultado(
        credito=credito_salida(r.credito),
        evaluacion=evaluacion_salida(r.evaluacion),
        recomendacion=r.recomendacion.value,
    )


@router.post(
    "/{id_credito}/decision", response_model=CreditoSalida, summary="Aprobar o rechazar según atribuciones (UC-007)"
)
def decidir(id_credito: int, entrada: DecisionEntrada, actor: ActorActual, fabrica: Fabrica) -> CreditoSalida:
    comando = ComandoDecidirCredito(actor, id_credito, entrada.aprobar, entrada.motivo)
    return credito_salida(fabrica.decidir_credito().ejecutar(comando))


@router.post("/{id_credito}/desembolso", response_model=DetalleSalida, summary="Desembolsar crédito (UC-008)")
def desembolsar(id_credito: int, entrada: DesembolsoEntrada, actor: ActorActual, fabrica: Fabrica) -> DetalleSalida:
    fabrica.desembolsar_credito().ejecutar(ComandoDesembolsar(actor, id_credito, entrada.numero_cuenta))
    return detalle(id_credito, actor, fabrica)


@router.post("/{id_credito}/pagos", response_model=PagoSalida, summary="Pagar la próxima cuota (UC-009 / UC-010)")
def pagar(id_credito: int, entrada: PagoEntrada, actor: ActorActual, fabrica: Fabrica) -> PagoSalida:
    canal = entrada.canal if actor.es_cliente else CodigoCanal.OFICINA
    r = fabrica.pagar_cuota().ejecutar(ComandoPagarCuota(actor, id_credito, entrada.numero_cuenta, canal))
    return PagoSalida(credito=credito_salida(r.credito), cuota=cuota_salida(r.cuota), referencia=r.referencia)
