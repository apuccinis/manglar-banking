"""Presenters: modelos de respuesta y conversión entidad -> JSON. El dinero viaja como texto decimal exacto."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field

from app.casos_uso.puertos.salida import Notificacion
from app.entidades.captacion import CDT, CuentaDeposito
from app.entidades.clientes import Cliente, EvaluacionRiesgo, ExpedienteKYC
from app.entidades.colocacion import Credito, CuotaAmortizacion, rango_mora
from app.entidades.operaciones import Transaccion

# Entrada de dinero: positivo y con máximo dos decimales.
Monto = Annotated[Decimal, Field(gt=0, max_digits=16, decimal_places=2)]


class ClienteSalida(BaseModel):
    id_cliente: int
    tipo_cliente: str
    tipo_documento: str
    numero_documento: str
    nombre_razon_social: str
    email: str | None
    telefono: str | None
    ciudad: str
    estado_kyc: str
    fecha_vinculacion: date


def cliente_salida(c: Cliente) -> ClienteSalida:
    return ClienteSalida(
        id_cliente=c.id_cliente or 0,
        tipo_cliente=c.tipo_cliente.value,
        tipo_documento=c.tipo_documento.value,
        numero_documento=c.numero_documento,
        nombre_razon_social=c.nombre_razon_social,
        email=c.email,
        telefono=c.telefono,
        ciudad=c.ciudad,
        estado_kyc=c.estado_kyc.value,
        fecha_vinculacion=c.fecha_vinculacion,
    )


class ExpedienteSalida(BaseModel):
    id_expediente: int
    nivel_riesgo_sarlaft: str
    estado: str
    url_documentos: str | None
    fecha_verificacion: date | None


def expediente_salida(e: ExpedienteKYC) -> ExpedienteSalida:
    return ExpedienteSalida(
        id_expediente=e.id_expediente or 0,
        nivel_riesgo_sarlaft=e.nivel_riesgo_sarlaft.value,
        estado=e.estado.value,
        url_documentos=e.url_documentos,
        fecha_verificacion=e.fecha_verificacion,
    )


class EvaluacionSalida(BaseModel):
    id_evaluacion: int
    id_cliente: int
    tipo_riesgo: str
    puntaje: Decimal | None
    alerta: bool
    fecha: datetime
    descripcion: str | None
    referencia: str | None
    estado_alerta: str | None


def evaluacion_salida(e: EvaluacionRiesgo) -> EvaluacionSalida:
    return EvaluacionSalida(
        id_evaluacion=e.id_evaluacion or 0,
        id_cliente=e.id_cliente,
        tipo_riesgo=e.tipo_riesgo.value,
        puntaje=e.puntaje,
        alerta=e.alerta,
        fecha=e.fecha,
        descripcion=e.descripcion,
        referencia=e.referencia,
        estado_alerta=e.estado_alerta.value if e.estado_alerta else None,
    )


class CuentaSalida(BaseModel):
    id_cuenta: int
    id_cliente: int
    numero_cuenta: str
    tipo: str
    saldo_disponible: Decimal
    cupo_sobregiro: Decimal
    disponible_para_retiro: Decimal
    estado: str
    fecha_apertura: date


def cuenta_salida(c: CuentaDeposito) -> CuentaSalida:
    return CuentaSalida(
        id_cuenta=c.id_cuenta or 0,
        id_cliente=c.id_cliente,
        numero_cuenta=c.numero_cuenta,
        tipo=c.tipo.value,
        saldo_disponible=c.saldo_disponible.valor,
        cupo_sobregiro=c.cupo_sobregiro.valor,
        disponible_para_retiro=c.disponible_para_retiro.valor,
        estado=c.estado.value,
        fecha_apertura=c.fecha_apertura,
    )


class CDTSalida(BaseModel):
    id_cdt: int
    id_cliente: int
    monto: Decimal
    tasa_ea: Decimal
    plazo_dias: int
    fecha_constitucion: date
    fecha_vencimiento: date
    renovacion_automatica: bool
    estado: str
    interes_estimado: Decimal
    id_cuenta_fondeo: int | None


def cdt_salida(c: CDT) -> CDTSalida:
    return CDTSalida(
        id_cdt=c.id_cdt or 0,
        id_cliente=c.id_cliente,
        monto=c.monto.valor,
        tasa_ea=c.tasa_ea.porcentaje,
        plazo_dias=c.plazo_dias,
        fecha_constitucion=c.fecha_constitucion,
        fecha_vencimiento=c.fecha_vencimiento,
        renovacion_automatica=c.renovacion_automatica,
        estado=c.estado.value,
        interes_estimado=c.interes_al_vencimiento().valor,
        id_cuenta_fondeo=c.id_cuenta_fondeo,
    )


class CreditoSalida(BaseModel):
    id_credito: int
    id_cliente: int
    linea: str
    monto: Decimal
    tasa_ea: Decimal
    plazo_meses: int
    saldo_capital: Decimal
    dias_mora: int
    rango_mora: str
    estado: str
    id_cuenta_desembolso: int | None


def credito_salida(c: Credito) -> CreditoSalida:
    return CreditoSalida(
        id_credito=c.id_credito or 0,
        id_cliente=c.id_cliente,
        linea=c.linea.value,
        monto=c.monto.valor,
        tasa_ea=c.tasa_ea.porcentaje,
        plazo_meses=c.plazo_meses,
        saldo_capital=c.saldo_capital.valor,
        dias_mora=c.dias_mora,
        rango_mora=rango_mora(c.dias_mora),
        estado=c.estado.value,
        id_cuenta_desembolso=c.id_cuenta_desembolso,
    )


class CuotaSalida(BaseModel):
    id_cuota: int
    numero: int
    fecha_vencimiento: date
    capital: Decimal
    interes: Decimal
    valor: Decimal
    estado: str


def cuota_salida(c: CuotaAmortizacion) -> CuotaSalida:
    return CuotaSalida(
        id_cuota=c.id_cuota or 0,
        numero=c.numero,
        fecha_vencimiento=c.fecha_vencimiento,
        capital=c.capital.valor,
        interes=c.interes.valor,
        valor=c.valor.valor,
        estado=c.estado.value,
    )


class TransaccionSalida(BaseModel):
    id_transaccion: int
    id_cuenta: int
    tipo: str
    sentido: str
    canal: str
    valor: Decimal
    fecha_hora: datetime
    referencia: str | None
    estado: str


def transaccion_salida(t: Transaccion) -> TransaccionSalida:
    return TransaccionSalida(
        id_transaccion=t.id_transaccion or 0,
        id_cuenta=t.id_cuenta,
        tipo=t.tipo.value,
        sentido=t.sentido.value,
        canal=t.canal.value,
        valor=t.valor.valor,
        fecha_hora=t.fecha_hora,
        referencia=t.referencia,
        estado=t.estado.value,
    )


class NotificacionSalida(BaseModel):
    id_cliente: int | None
    canal: str
    destinatario: str
    asunto: str
    mensaje: str
    fecha_hora: datetime


def notificacion_salida(n: Notificacion) -> NotificacionSalida:
    return NotificacionSalida(**n.__dict__)
