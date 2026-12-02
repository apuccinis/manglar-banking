"""Mapeo ORM <-> entidad. Las entidades no conocen SQLAlchemy.

Las fechas-hora se guardan en hora local de Bogotá sin zona (SQLite no guarda zonas) y se devuelven con zona.
"""

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from app.adaptadores.salida.persistencia import modelos as m
from app.entidades.auditoria import RegistroAuditoria
from app.entidades.captacion import CDT, CuentaDeposito, EstadoCDT, EstadoCuenta, TipoCuenta
from app.entidades.clientes import (
    Cliente,
    EstadoAlerta,
    EstadoExpediente,
    EstadoKYC,
    EvaluacionRiesgo,
    ExpedienteKYC,
    NivelSarlaft,
    TipoCliente,
    TipoRiesgo,
)
from app.entidades.colocacion import Credito, CuotaAmortizacion, EstadoCredito, EstadoCuota, LineaCredito
from app.entidades.gobierno import Canal, CodigoCanal, Rol, Usuario
from app.entidades.operaciones import AsientoContable, EstadoTransaccion, TipoTransaccion, Transaccion
from app.entidades.valores import Dinero, TasaEA, TipoDocumento

BOGOTA = ZoneInfo("America/Bogota")


def a_local(dt: datetime) -> datetime:
    """Fecha-hora con zona -> hora local de Bogotá sin zona (como se guarda)."""
    if dt.tzinfo is not None:
        dt = dt.astimezone(BOGOTA).replace(tzinfo=None)
    return dt.replace(microsecond=0)


def de_local(dt: datetime) -> datetime:
    return dt.replace(tzinfo=BOGOTA)


# ---- Cliente, expediente, evaluación ----


def cliente_a_entidad(o: m.ClienteORM) -> Cliente:
    return Cliente(
        id_cliente=o.id_cliente,
        tipo_cliente=TipoCliente(o.tipo_cliente),
        tipo_documento=TipoDocumento(o.tipo_documento),
        numero_documento=o.numero_documento,
        nombre_razon_social=o.nombre_razon_social,
        ciudad=o.ciudad,
        estado_kyc=EstadoKYC(o.estado_kyc),
        fecha_vinculacion=o.fecha_vinculacion,
        email=o.email,
        telefono=o.telefono,
    )


def cliente_a_orm(e: Cliente, o: m.ClienteORM | None = None) -> m.ClienteORM:
    o = o or m.ClienteORM()
    o.tipo_cliente = e.tipo_cliente.value
    o.tipo_documento = e.tipo_documento.value
    o.numero_documento = e.numero_documento
    o.nombre_razon_social = e.nombre_razon_social
    o.email = e.email
    o.telefono = e.telefono
    o.ciudad = e.ciudad
    o.estado_kyc = e.estado_kyc.value
    o.fecha_vinculacion = e.fecha_vinculacion
    return o


def expediente_a_entidad(o: m.ExpedienteKYCORM) -> ExpedienteKYC:
    return ExpedienteKYC(
        id_expediente=o.id_expediente,
        id_cliente=o.id_cliente,
        nivel_riesgo_sarlaft=NivelSarlaft(o.nivel_riesgo_sarlaft),
        estado=EstadoExpediente(o.estado),
        url_documentos=o.url_documentos,
        fecha_verificacion=o.fecha_verificacion,
    )


def expediente_a_orm(e: ExpedienteKYC) -> m.ExpedienteKYCORM:
    return m.ExpedienteKYCORM(
        id_cliente=e.id_cliente,
        nivel_riesgo_sarlaft=e.nivel_riesgo_sarlaft.value,
        url_documentos=e.url_documentos,
        fecha_verificacion=e.fecha_verificacion,
        estado=e.estado.value,
    )


def evaluacion_a_entidad(o: m.EvaluacionRiesgoORM) -> EvaluacionRiesgo:
    return EvaluacionRiesgo(
        id_evaluacion=o.id_evaluacion,
        id_cliente=o.id_cliente,
        tipo_riesgo=TipoRiesgo(o.tipo_riesgo),
        fecha=de_local(o.fecha),
        puntaje=o.puntaje,
        alerta=o.alerta,
        descripcion=o.descripcion,
        referencia=o.referencia,
        estado_alerta=EstadoAlerta(o.estado_alerta) if o.estado_alerta else None,
    )


def evaluacion_a_orm(e: EvaluacionRiesgo, o: m.EvaluacionRiesgoORM | None = None) -> m.EvaluacionRiesgoORM:
    o = o or m.EvaluacionRiesgoORM()
    o.id_cliente = e.id_cliente
    o.tipo_riesgo = e.tipo_riesgo.value
    o.puntaje = e.puntaje
    o.alerta = e.alerta
    o.fecha = a_local(e.fecha)
    o.descripcion = e.descripcion
    o.referencia = e.referencia
    o.estado_alerta = e.estado_alerta.value if e.estado_alerta else None
    return o


# ---- Captación ----


def cuenta_a_entidad(o: m.CuentaDepositoORM) -> CuentaDeposito:
    return CuentaDeposito(
        id_cuenta=o.id_cuenta,
        id_cliente=o.id_cliente,
        numero_cuenta=o.numero_cuenta,
        tipo=TipoCuenta(o.tipo),
        saldo_disponible=Dinero(o.saldo_disponible),
        cupo_sobregiro=Dinero(o.cupo_sobregiro or 0),
        estado=EstadoCuenta(o.estado),
        fecha_apertura=o.fecha_apertura,
    )


def cuenta_a_orm(e: CuentaDeposito, o: m.CuentaDepositoORM | None = None) -> m.CuentaDepositoORM:
    o = o or m.CuentaDepositoORM()
    o.id_cliente = e.id_cliente
    o.numero_cuenta = e.numero_cuenta
    o.tipo = e.tipo.value
    o.saldo_disponible = e.saldo_disponible.valor
    o.cupo_sobregiro = e.cupo_sobregiro.valor
    o.estado = e.estado.value
    o.fecha_apertura = e.fecha_apertura
    return o


def cdt_a_entidad(o: m.CDTORM) -> CDT:
    return CDT(
        id_cdt=o.id_cdt,
        id_cliente=o.id_cliente,
        monto=Dinero(o.monto),
        tasa_ea=TasaEA(o.tasa_ea),
        plazo_dias=o.plazo_dias,
        fecha_vencimiento=o.fecha_vencimiento,
        renovacion_automatica=bool(o.renovacion_automatica),
        estado=EstadoCDT(o.estado),
        id_cuenta_fondeo=o.id_cuenta_fondeo,
    )


def cdt_a_orm(e: CDT, o: m.CDTORM | None = None) -> m.CDTORM:
    o = o or m.CDTORM()
    o.id_cliente = e.id_cliente
    o.monto = e.monto.valor
    o.tasa_ea = e.tasa_ea.porcentaje
    o.plazo_dias = e.plazo_dias
    o.fecha_vencimiento = e.fecha_vencimiento
    o.renovacion_automatica = e.renovacion_automatica
    o.estado = e.estado.value
    o.id_cuenta_fondeo = e.id_cuenta_fondeo
    return o


# ---- Colocación ----


def credito_a_entidad(o: m.CreditoORM) -> Credito:
    return Credito(
        id_credito=o.id_credito,
        id_cliente=o.id_cliente,
        linea=LineaCredito(o.linea),
        monto=Dinero(o.monto),
        tasa_ea=TasaEA(o.tasa_ea),
        plazo_meses=o.plazo_meses,
        saldo_capital=Dinero(o.saldo_capital),
        estado=EstadoCredito(o.estado),
        id_cuenta_desembolso=o.id_cuenta_desembolso,
        dias_mora=o.dias_mora or 0,
    )


def credito_a_orm(e: Credito, o: m.CreditoORM | None = None) -> m.CreditoORM:
    o = o or m.CreditoORM()
    o.id_cliente = e.id_cliente
    o.id_cuenta_desembolso = e.id_cuenta_desembolso
    o.linea = e.linea.value
    o.monto = e.monto.valor
    o.tasa_ea = e.tasa_ea.porcentaje
    o.plazo_meses = e.plazo_meses
    o.saldo_capital = e.saldo_capital.valor
    o.dias_mora = e.dias_mora
    o.estado = e.estado.value
    return o


def cuota_a_entidad(o: m.CuotaAmortizacionORM) -> CuotaAmortizacion:
    return CuotaAmortizacion(
        id_cuota=o.id_cuota,
        id_credito=o.id_credito,
        numero=o.numero,
        fecha_vencimiento=o.fecha_vencimiento,
        capital=Dinero(o.capital),
        interes=Dinero(o.interes),
        estado=EstadoCuota(o.estado),
    )


def cuota_a_orm(e: CuotaAmortizacion, o: m.CuotaAmortizacionORM | None = None) -> m.CuotaAmortizacionORM:
    o = o or m.CuotaAmortizacionORM()
    o.id_credito = e.id_credito
    o.numero = e.numero
    o.fecha_vencimiento = e.fecha_vencimiento
    o.capital = e.capital.valor
    o.interes = e.interes.valor
    o.estado = e.estado.value
    return o


# ---- Operaciones ----


def transaccion_a_entidad(o: m.TransaccionORM) -> Transaccion:
    return Transaccion(
        id_transaccion=o.id_transaccion,
        id_cuenta=o.id_cuenta,
        tipo=TipoTransaccion(o.tipo),
        canal=CodigoCanal(o.canal),
        valor=Dinero(o.valor),
        fecha_hora=de_local(o.fecha_hora),
        referencia=o.referencia,
        estado=EstadoTransaccion(o.estado),
    )


def transaccion_a_orm(e: Transaccion) -> m.TransaccionORM:
    return m.TransaccionORM(
        id_cuenta=e.id_cuenta,
        tipo=e.tipo.value,
        canal=e.canal.value,
        valor=e.valor.valor,
        fecha_hora=a_local(e.fecha_hora),
        referencia=e.referencia,
        estado=e.estado.value,
    )


def asiento_a_entidad(o: m.AsientoContableORM) -> AsientoContable:
    return AsientoContable(
        id_asiento=o.id_asiento,
        id_transaccion=o.id_transaccion,
        cuenta_puc=o.cuenta_puc,
        debito=Dinero(o.debito or 0),
        credito=Dinero(o.credito or 0),
        fecha_contable=o.fecha_contable,
    )


def asiento_a_orm(e: AsientoContable) -> m.AsientoContableORM:
    return m.AsientoContableORM(
        id_transaccion=e.id_transaccion,
        cuenta_puc=e.cuenta_puc,
        debito=e.debito.valor,
        credito=e.credito.valor,
        fecha_contable=e.fecha_contable,
    )


def auditoria_a_entidad(o: m.RegistroAuditoriaORM) -> RegistroAuditoria:
    return RegistroAuditoria(
        id_evento=o.id_evento,
        entidad=o.entidad,
        accion=o.accion,
        usuario=o.usuario,
        fecha_hora=de_local(o.fecha_hora),
        hash_integridad=o.hash_integridad,
        ip_origen=o.ip_origen,
        id_afectado=o.id_afectado,
        detalle=json.loads(o.detalle) if o.detalle else {},
    )


def auditoria_a_orm(e: RegistroAuditoria) -> m.RegistroAuditoriaORM:
    return m.RegistroAuditoriaORM(
        entidad=e.entidad,
        accion=e.accion,
        usuario=e.usuario,
        ip_origen=e.ip_origen,
        fecha_hora=a_local(e.fecha_hora),
        hash_integridad=e.hash_integridad,
        id_afectado=e.id_afectado,
        detalle=json.dumps(e.detalle, ensure_ascii=False, sort_keys=True),
    )


# ---- Gobierno ----


def usuario_a_entidad(o: m.UsuarioORM) -> Usuario:
    return Usuario(
        id_usuario=o.id_usuario,
        username=o.username,
        hash_contrasena=o.hash_contrasena,
        rol=Rol(o.rol),
        nombre=o.nombre,
        ciudad=o.ciudad,
        id_cliente=o.id_cliente,
        activo=o.activo,
    )


def usuario_a_orm(e: Usuario, o: m.UsuarioORM | None = None) -> m.UsuarioORM:
    o = o or m.UsuarioORM()
    o.username = e.username
    o.hash_contrasena = e.hash_contrasena
    o.rol = e.rol.value
    o.nombre = e.nombre
    o.ciudad = e.ciudad
    o.id_cliente = e.id_cliente
    o.activo = e.activo
    return o


def canal_a_entidad(o: m.CanalORM) -> Canal:
    return Canal(codigo=CodigoCanal(o.codigo), nombre=o.nombre, habilitado=o.habilitado)
