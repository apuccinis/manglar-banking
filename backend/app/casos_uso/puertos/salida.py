"""Puertos de salida: lo que los casos de uso necesitan del exterior.

Los adaptadores de salida (`app/adaptadores/salida/`) los implementan. Cambiar SQLite por Aurora PostgreSQL,
o el bus en memoria por Kafka, es escribir otra implementación de estos protocolos.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Protocol, Self

from app.entidades.auditoria import RegistroAuditoria
from app.entidades.captacion import CDT, CuentaDeposito, TipoCuenta
from app.entidades.clientes import (
    CategoriaLista,
    Cliente,
    EvaluacionRiesgo,
    ExpedienteKYC,
    TipoRiesgo,
)
from app.entidades.colocacion import Credito, CuotaAmortizacion, EstadoCredito
from app.entidades.eventos import EventoDominio
from app.entidades.gobierno import Actor, Canal, CodigoCanal, Usuario
from app.entidades.operaciones import AsientoContable, Transaccion
from app.entidades.valores import Dinero, TipoDocumento

# ---------------------------------------------------------------- plataforma


class Reloj(Protocol):
    def ahora(self) -> datetime: ...

    def hoy(self) -> date: ...


class HasherContrasenas(Protocol):
    def hashear(self, contrasena: str) -> str: ...

    def verificar(self, hash_guardado: str, contrasena: str) -> bool: ...


class ServicioTokens(Protocol):
    def emitir(self, usuario: Usuario) -> str: ...

    def validar(self, token: str) -> Actor: ...


# ---------------------------------------------------------------- repositorios


@dataclass(frozen=True)
class Pagina[T]:
    elementos: list[T]
    total: int


class RepositorioClientes(Protocol):
    def agregar(self, cliente: Cliente) -> Cliente: ...

    def obtener(self, id_cliente: int) -> Cliente | None: ...

    def por_documento(self, numero_documento: str) -> Cliente | None: ...

    def buscar(self, texto: str | None, ciudad: str | None, limite: int, desplazamiento: int) -> Pagina[Cliente]: ...

    def actualizar(self, cliente: Cliente) -> None: ...

    def contar_por(self, campo: str) -> dict[str, int]: ...


class RepositorioExpedientes(Protocol):
    def agregar(self, expediente: ExpedienteKYC) -> ExpedienteKYC: ...

    def por_cliente(self, id_cliente: int) -> list[ExpedienteKYC]: ...


class RepositorioEvaluaciones(Protocol):
    def agregar(self, evaluacion: EvaluacionRiesgo) -> EvaluacionRiesgo: ...

    def obtener(self, id_evaluacion: int) -> EvaluacionRiesgo | None: ...

    def actualizar(self, evaluacion: EvaluacionRiesgo) -> None: ...

    def por_cliente(self, id_cliente: int) -> list[EvaluacionRiesgo]: ...

    def por_referencia(self, referencia: str) -> list[EvaluacionRiesgo]: ...

    def alertas(
        self, tipo: TipoRiesgo | None, solo_abiertas: bool, limite: int, desplazamiento: int
    ) -> Pagina[EvaluacionRiesgo]: ...

    def contar_alertas_abiertas(self, id_cliente: int) -> int: ...


class RepositorioCuentas(Protocol):
    def agregar(self, cuenta: CuentaDeposito) -> CuentaDeposito: ...

    def obtener(self, id_cuenta: int) -> CuentaDeposito | None: ...

    def por_numero(self, numero_cuenta: str) -> CuentaDeposito | None: ...

    def por_cliente(self, id_cliente: int) -> list[CuentaDeposito]: ...

    def siguiente_consecutivo(self, tipo: TipoCuenta) -> int: ...

    def activas_de_ahorro(self) -> list[CuentaDeposito]: ...

    def actualizar(self, cuenta: CuentaDeposito) -> None: ...


class RepositorioCDT(Protocol):
    def agregar(self, cdt: CDT) -> CDT: ...

    def obtener(self, id_cdt: int) -> CDT | None: ...

    def por_cliente(self, id_cliente: int) -> list[CDT]: ...

    def vencidos_a(self, fecha: date) -> list[CDT]: ...

    def actualizar(self, cdt: CDT) -> None: ...


class RepositorioCreditos(Protocol):
    def agregar(self, credito: Credito) -> Credito: ...

    def obtener(self, id_credito: int) -> Credito | None: ...

    def por_cliente(self, id_cliente: int) -> list[Credito]: ...

    def listar(self, estados: Sequence[EstadoCredito] | None) -> list[Credito]: ...

    def actualizar(self, credito: Credito) -> None: ...

    def agregar_cuotas(self, cuotas: list[CuotaAmortizacion]) -> None: ...

    def cuotas(self, id_credito: int) -> list[CuotaAmortizacion]: ...

    def actualizar_cuota(self, cuota: CuotaAmortizacion) -> None: ...


@dataclass(frozen=True)
class FiltroTransacciones:
    id_cuenta: int | None = None
    desde: datetime | None = None
    hasta: datetime | None = None
    solo_debitos: bool = False
    limite: int = 50
    desplazamiento: int = 0


class RepositorioTransacciones(Protocol):
    def agregar(self, tx: Transaccion) -> Transaccion: ...

    def obtener(self, id_transaccion: int) -> Transaccion | None: ...

    def buscar(self, filtro: FiltroTransacciones) -> Pagina[Transaccion]: ...

    def por_referencia(self, referencia: str) -> list[Transaccion]: ...

    def resumen_por_dia(self, desde: date, hasta: date) -> list[dict[str, Any]]: ...


class RepositorioAsientos(Protocol):
    def agregar_varios(self, asientos: list[AsientoContable]) -> None: ...

    def por_transaccion(self, id_transaccion: int) -> list[AsientoContable]: ...

    def libro_diario(self, desde: date, hasta: date, limite: int, desplazamiento: int) -> Pagina[AsientoContable]: ...

    def saldos_por_cuenta(self, hasta: date) -> list[tuple[str, Dinero, Dinero]]: ...


class RepositorioAuditoria(Protocol):
    def ultimo_hash(self) -> str: ...

    def agregar(self, registro: RegistroAuditoria) -> RegistroAuditoria: ...

    def buscar(
        self, entidad: str | None, usuario: str | None, limite: int, desplazamiento: int
    ) -> Pagina[RegistroAuditoria]: ...

    def cadena_completa(self) -> list[RegistroAuditoria]: ...


class RepositorioUsuarios(Protocol):
    def agregar(self, usuario: Usuario) -> Usuario: ...

    def obtener(self, id_usuario: int) -> Usuario | None: ...

    def por_username(self, username: str) -> Usuario | None: ...

    def listar(self) -> list[Usuario]: ...

    def actualizar(self, usuario: Usuario) -> None: ...


class RepositorioCanales(Protocol):
    def obtener(self, codigo: CodigoCanal) -> Canal | None: ...

    def listar(self) -> list[Canal]: ...

    def guardar(self, canal: Canal) -> None: ...


class UnidadDeTrabajo(Protocol):
    """Una operación de negocio = una transacción de BD. Si algo falla dentro del `with`, se revierte todo."""

    clientes: RepositorioClientes
    expedientes: RepositorioExpedientes
    evaluaciones: RepositorioEvaluaciones
    cuentas: RepositorioCuentas
    cdts: RepositorioCDT
    creditos: RepositorioCreditos
    transacciones: RepositorioTransacciones
    asientos: RepositorioAsientos
    auditoria: RepositorioAuditoria
    usuarios: RepositorioUsuarios
    canales: RepositorioCanales

    def __enter__(self) -> Self: ...

    def __exit__(self, *args: object) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...


# ---------------------------------------------------------------- sistemas externos


@dataclass(frozen=True)
class ResultadoListas:
    categoria: CategoriaLista
    lista: str | None = None  # p. ej. "UIAF-ONU", "PEP"


class ListasRestrictivas(Protocol):
    """UIAF y listas restrictivas (SARLAFT)."""

    def consultar(self, tipo_documento: TipoDocumento, numero_documento: str) -> ResultadoListas: ...


class CentralRiesgo(Protocol):
    """Datacrédito / TransUnion: puntaje 150–950."""

    def consultar_puntaje(self, tipo_documento: TipoDocumento, numero_documento: str) -> int: ...


@dataclass(frozen=True)
class ResultadoPago:
    aprobado: bool
    codigo_autorizacion: str | None
    mensaje: str


class PasarelaPagos(Protocol):
    """ACH, CENIT y PSE."""

    def enviar_ach(self, banco_destino: str, cuenta_destino: str, valor: Dinero, referencia: str) -> ResultadoPago: ...

    def pagar_pse(self, comercio: str, valor: Dinero, referencia: str) -> ResultadoPago: ...


@dataclass(frozen=True)
class Notificacion:
    id_cliente: int | None
    canal: str  # SMS, EMAIL, PUSH
    destinatario: str
    asunto: str
    mensaje: str
    fecha_hora: datetime


class Notificador(Protocol):
    def enviar(self, notificacion: Notificacion) -> None: ...

    def recientes(self, id_cliente: int | None, limite: int) -> list[Notificacion]: ...


class PublicadorEventos(Protocol):
    def publicar(self, eventos: Sequence[EventoDominio]) -> None: ...


class AlmacenDataLake(Protocol):
    """Object storage del data lake (S3 en el caso real)."""

    def escribir(self, dataset: str, fecha: date, registros: list[dict[str, Any]]) -> str: ...

    def listar(self) -> list[dict[str, Any]]: ...


class GeneradorReportes(Protocol):
    """Reportes regulatorios para Superfinanciera y DIAN."""

    def generar_csv(self, nombre: str, columnas: list[str], filas: list[list[Any]]) -> str: ...

    def listar(self) -> list[dict[str, Any]]: ...


class GestorRespaldos(Protocol):
    def crear(self, etiqueta: str) -> dict[str, Any]: ...

    def listar(self) -> list[dict[str, Any]]: ...

    def restaurar(self, nombre: str) -> dict[str, Any]: ...


class MonitorPlataforma(Protocol):
    def estado(self) -> dict[str, Any]: ...
