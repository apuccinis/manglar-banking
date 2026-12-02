"""Modelos ORM. No son las entidades: los repositorios mapean entre ambos (ver mapeadores.py).

Tablas y columnas siguen la Figura 2 – Capa entidades (`Parcial3_Grupo5.pdf` p. 3). Lo marcado como
"extensión" no está en el modelo EA y se documenta en docs/ARQUITECTURA.md.
"""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.adaptadores.salida.persistencia.tipos import BigIntPK, Dinero, Puntaje, Tasa


class Base(DeclarativeBase):
    pass


class ClienteORM(Base):
    __tablename__ = "cliente"

    id_cliente: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo_cliente: Mapped[str] = mapped_column(String(2))
    tipo_documento: Mapped[str] = mapped_column(String(5))
    numero_documento: Mapped[str] = mapped_column(String(20), unique=True)
    nombre_razon_social: Mapped[str] = mapped_column(String(150), index=True)
    email: Mapped[str | None] = mapped_column(String(120))
    telefono: Mapped[str | None] = mapped_column(String(20))
    ciudad: Mapped[str] = mapped_column(String(40))
    estado_kyc: Mapped[str] = mapped_column(String(20))
    fecha_vinculacion: Mapped[date] = mapped_column(Date)


class ExpedienteKYCORM(Base):
    __tablename__ = "expediente_kyc"

    id_expediente: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("cliente.id_cliente"), index=True)
    nivel_riesgo_sarlaft: Mapped[str] = mapped_column(String(10))
    url_documentos: Mapped[str | None] = mapped_column(String(255))
    fecha_verificacion: Mapped[date | None] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(String(20))


class EvaluacionRiesgoORM(Base):
    __tablename__ = "evaluacion_riesgo"

    id_evaluacion: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("cliente.id_cliente"), index=True)
    tipo_riesgo: Mapped[str] = mapped_column(String(20))
    puntaje: Mapped[Decimal | None] = mapped_column(Puntaje())
    alerta: Mapped[bool] = mapped_column(Boolean, default=False)
    fecha: Mapped[datetime] = mapped_column(DateTime)
    # extensión: descripción, referencia (CRE-<id>, TX-<id>, CLI-<id>) y estado de la alerta
    descripcion: Mapped[str | None] = mapped_column(String(255))
    referencia: Mapped[str | None] = mapped_column(String(40), index=True)
    estado_alerta: Mapped[str | None] = mapped_column(String(20))


class CuentaDepositoORM(Base):
    __tablename__ = "cuenta_deposito"

    id_cuenta: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("cliente.id_cliente"), index=True)
    numero_cuenta: Mapped[str] = mapped_column(String(20), unique=True)
    tipo: Mapped[str] = mapped_column(String(10))
    saldo_disponible: Mapped[Decimal] = mapped_column(Dinero())
    cupo_sobregiro: Mapped[Decimal | None] = mapped_column(Dinero())
    estado: Mapped[str] = mapped_column(String(20))
    fecha_apertura: Mapped[date] = mapped_column(Date)


class CDTORM(Base):
    __tablename__ = "cdt"

    id_cdt: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("cliente.id_cliente"), index=True)
    monto: Mapped[Decimal] = mapped_column(Dinero())
    tasa_ea: Mapped[Decimal] = mapped_column(Tasa())
    plazo_dias: Mapped[int] = mapped_column(Integer)
    fecha_vencimiento: Mapped[date] = mapped_column(Date, index=True)
    renovacion_automatica: Mapped[bool | None] = mapped_column(Boolean)
    estado: Mapped[str] = mapped_column(String(20))
    # extensión: cuenta que fondeó el CDT y recibe el pago al vencimiento
    id_cuenta_fondeo: Mapped[int | None] = mapped_column(ForeignKey("cuenta_deposito.id_cuenta"))


class CreditoORM(Base):
    __tablename__ = "credito"

    id_credito: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int] = mapped_column(ForeignKey("cliente.id_cliente"), index=True)
    id_cuenta_desembolso: Mapped[int | None] = mapped_column(ForeignKey("cuenta_deposito.id_cuenta"))
    linea: Mapped[str] = mapped_column(String(20))
    monto: Mapped[Decimal] = mapped_column(Dinero())
    tasa_ea: Mapped[Decimal] = mapped_column(Tasa())
    plazo_meses: Mapped[int] = mapped_column(Integer)
    saldo_capital: Mapped[Decimal] = mapped_column(Dinero())
    dias_mora: Mapped[int | None] = mapped_column(Integer)
    estado: Mapped[str] = mapped_column(String(20), index=True)


class CuotaAmortizacionORM(Base):
    __tablename__ = "cuota_amortizacion"

    id_cuota: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_credito: Mapped[int] = mapped_column(ForeignKey("credito.id_credito"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    fecha_vencimiento: Mapped[date] = mapped_column(Date)
    capital: Mapped[Decimal] = mapped_column(Dinero())
    interes: Mapped[Decimal] = mapped_column(Dinero())
    estado: Mapped[str] = mapped_column(String(20))


class TransaccionORM(Base):
    __tablename__ = "transaccion"
    __table_args__ = (Index("ix_transaccion_cuenta_fecha", "id_cuenta", "fecha_hora"),)

    id_transaccion: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    id_cuenta: Mapped[int] = mapped_column(ForeignKey("cuenta_deposito.id_cuenta"))
    tipo: Mapped[str] = mapped_column(String(30))
    canal: Mapped[str] = mapped_column(String(20))
    valor: Mapped[Decimal] = mapped_column(Dinero())
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, index=True)
    referencia: Mapped[str | None] = mapped_column(String(40), index=True)
    estado: Mapped[str] = mapped_column(String(20))


class AsientoContableORM(Base):
    __tablename__ = "asiento_contable"

    id_asiento: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    id_transaccion: Mapped[int] = mapped_column(ForeignKey("transaccion.id_transaccion"), index=True)
    cuenta_puc: Mapped[str] = mapped_column(String(10))
    debito: Mapped[Decimal | None] = mapped_column(Dinero())
    credito: Mapped[Decimal | None] = mapped_column(Dinero())
    fecha_contable: Mapped[date] = mapped_column(Date, index=True)


class RegistroAuditoriaORM(Base):
    __tablename__ = "registro_auditoria"

    id_evento: Mapped[int] = mapped_column(BigIntPK, primary_key=True, autoincrement=True)
    entidad: Mapped[str] = mapped_column(String(40), index=True)
    accion: Mapped[str] = mapped_column(String(20))
    usuario: Mapped[str] = mapped_column(String(40), index=True)
    ip_origen: Mapped[str | None] = mapped_column(String(45))  # inet en PostgreSQL
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
    hash_integridad: Mapped[str] = mapped_column(String(64))
    # extensión: id del registro afectado y detalle en JSON
    id_afectado: Mapped[str | None] = mapped_column(String(40))
    detalle: Mapped[str | None] = mapped_column(Text)


# ---- Extensiones al modelo EA ----


class UsuarioORM(Base):
    __tablename__ = "usuario"

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    hash_contrasena: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(30))
    nombre: Mapped[str] = mapped_column(String(150))
    ciudad: Mapped[str | None] = mapped_column(String(40))
    id_cliente: Mapped[int | None] = mapped_column(Integer)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class CanalORM(Base):
    __tablename__ = "canal"

    codigo: Mapped[str] = mapped_column(String(20), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60))
    habilitado: Mapped[bool] = mapped_column(Boolean, default=True)


class NotificacionORM(Base):
    """Bandeja del adaptador de notificaciones simulado (no es un dato de negocio)."""

    __tablename__ = "notificacion"

    id_notificacion: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_cliente: Mapped[int | None] = mapped_column(Integer, index=True)
    canal: Mapped[str] = mapped_column(String(10))
    destinatario: Mapped[str] = mapped_column(String(120))
    asunto: Mapped[str] = mapped_column(String(120))
    mensaje: Mapped[str] = mapped_column(String(500))
    fecha_hora: Mapped[datetime] = mapped_column(DateTime)
