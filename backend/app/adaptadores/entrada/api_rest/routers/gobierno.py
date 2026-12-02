"""Controllers de Gobierno y seguridad (UC-014 a UC-017), canales (UC-020) y cartera (UC-011)."""

from decimal import Decimal
from typing import Any

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.adaptadores.entrada.api_rest.schemas.comunes import (
    ClienteSalida,
    CreditoSalida,
    NotificacionSalida,
    cliente_salida,
    credito_salida,
    notificacion_salida,
)
from app.casos_uso.gobierno.administracion import ComandoActualizarUsuario, ComandoCrearUsuario, TipoReporte
from app.entidades.gobierno import PERMISOS_POR_ROL, CodigoCanal, Rol, Usuario

# ------------------------------------------------------------------ cartera (UC-011)
cartera = APIRouter(prefix="/api/v1/cartera", tags=["Colocación"])


class FilaCarteraSalida(BaseModel):
    rango: str
    creditos: int
    saldo_capital: Decimal


class CreditoEnMoraSalida(BaseModel):
    credito: CreditoSalida
    cliente: ClienteSalida
    cuotas_vencidas: int
    valor_vencido: Decimal


class CarteraSalida(BaseModel):
    total_vigente: Decimal
    rangos: list[FilaCarteraSalida]
    en_mora: list[CreditoEnMoraSalida]


class CobranzaEntrada(BaseModel):
    nota: str = Field(default="", max_length=200)


@cartera.get("", response_model=CarteraSalida, summary="Cartera por rangos de mora y créditos en mora")
def consultar_cartera(actor: ActorActual, fabrica: Fabrica) -> CarteraSalida:
    c = fabrica.consultar_cartera().ejecutar(actor)
    return CarteraSalida(
        total_vigente=c.total_vigente.valor,
        rangos=[
            FilaCarteraSalida(rango=f.rango, creditos=f.creditos, saldo_capital=f.saldo_capital.valor) for f in c.rangos
        ],
        en_mora=[
            CreditoEnMoraSalida(
                credito=credito_salida(m.credito),
                cliente=cliente_salida(m.cliente),
                cuotas_vencidas=m.cuotas_vencidas,
                valor_vencido=m.valor_vencido.valor,
            )
            for m in c.en_mora
        ],
    )


@cartera.post("/{id_credito}/cobranza", response_model=NotificacionSalida, summary="Gestión de cobranza (recordatorio)")
def cobranza(id_credito: int, entrada: CobranzaEntrada, actor: ActorActual, fabrica: Fabrica) -> NotificacionSalida:
    return notificacion_salida(fabrica.gestionar_cobranza().ejecutar(actor, id_credito, entrada.nota))


# ------------------------------------------------------------------ reportes (UC-014)
reportes = APIRouter(prefix="/api/v1/reportes", tags=["Gobierno y seguridad"])


class ReporteSalida(BaseModel):
    tipo: str
    archivo: str
    filas: int


@reportes.post(
    "/{tipo}",
    response_model=ReporteSalida,
    status_code=status.HTTP_201_CREATED,
    summary="Generar informe regulatorio (CSV)",
)
def generar_reporte(tipo: TipoReporte, actor: ActorActual, fabrica: Fabrica) -> ReporteSalida:
    r = fabrica.generar_reporte().ejecutar(actor, tipo)
    return ReporteSalida(tipo=r.tipo.value, archivo=r.archivo, filas=r.filas)


@reportes.get("", summary="Informes generados (salidas/reportes)")
def listar_reportes(actor: ActorActual, fabrica: Fabrica) -> list[dict[str, Any]]:
    return fabrica.listar_reportes().ejecutar(actor)


# ------------------------------------------------------------------ usuarios (UC-015)
usuarios = APIRouter(prefix="/api/v1/usuarios", tags=["Gobierno y seguridad"])


class UsuarioSalida(BaseModel):
    id_usuario: int
    username: str
    nombre: str
    rol: str
    ciudad: str | None
    id_cliente: int | None
    activo: bool


def usuario_salida(u: Usuario) -> UsuarioSalida:
    return UsuarioSalida(
        id_usuario=u.id_usuario or 0,
        username=u.username,
        nombre=u.nombre,
        rol=u.rol.value,
        ciudad=u.ciudad,
        id_cliente=u.id_cliente,
        activo=u.activo,
    )


class CrearUsuarioEntrada(BaseModel):
    username: str = Field(min_length=4, max_length=40)
    nombre: str = Field(min_length=3, max_length=150)
    rol: Rol
    contrasena_inicial: str = Field(min_length=8, max_length=72)
    ciudad: str | None = None
    id_cliente: int | None = None


class ActualizarUsuarioEntrada(BaseModel):
    rol: Rol | None = None
    activo: bool | None = None


@usuarios.get("/roles", summary="Roles y permisos")
def roles(_: ActorActual) -> dict[str, list[str]]:
    return {r.value: sorted(p.value for p in PERMISOS_POR_ROL[r]) for r in Rol}


@usuarios.get("", response_model=list[UsuarioSalida], summary="Listar usuarios")
def listar_usuarios(actor: ActorActual, fabrica: Fabrica) -> list[UsuarioSalida]:
    return [usuario_salida(u) for u in fabrica.administrar_usuarios().listar(actor)]


@usuarios.post("", response_model=UsuarioSalida, status_code=status.HTTP_201_CREATED, summary="Crear usuario")
def crear_usuario(entrada: CrearUsuarioEntrada, actor: ActorActual, fabrica: Fabrica) -> UsuarioSalida:
    return usuario_salida(
        fabrica.administrar_usuarios().crear(ComandoCrearUsuario(actor=actor, **entrada.model_dump()))
    )


@usuarios.patch("/{id_usuario}", response_model=UsuarioSalida, summary="Cambiar rol o activar/desactivar")
def actualizar_usuario(
    id_usuario: int, entrada: ActualizarUsuarioEntrada, actor: ActorActual, fabrica: Fabrica
) -> UsuarioSalida:
    comando = ComandoActualizarUsuario(actor, id_usuario, entrada.rol, entrada.activo)
    return usuario_salida(fabrica.administrar_usuarios().actualizar(comando))


# ------------------------------------------------------------------ infraestructura y respaldos (UC-016, UC-017)
plataforma = APIRouter(prefix="/api/v1/plataforma", tags=["Gobierno y seguridad"])


class RespaldoEntrada(BaseModel):
    etiqueta: str = Field(default="", max_length=30)


@plataforma.get("/estado", summary="Estado de la infraestructura")
def estado(actor: ActorActual, fabrica: Fabrica) -> dict[str, Any]:
    return fabrica.consultar_estado_plataforma().ejecutar(actor)


@plataforma.get("/respaldos", summary="Respaldos disponibles")
def listar_respaldos(actor: ActorActual, fabrica: Fabrica) -> list[dict[str, Any]]:
    return fabrica.gestionar_respaldos().listar(actor)


@plataforma.post("/respaldos", status_code=status.HTTP_201_CREATED, summary="Crear respaldo")
def crear_respaldo(entrada: RespaldoEntrada, actor: ActorActual, fabrica: Fabrica) -> dict[str, Any]:
    return fabrica.gestionar_respaldos().crear(actor, entrada.etiqueta)


@plataforma.post("/respaldos/{nombre}/restauracion", summary="Restaurar un respaldo")
def restaurar(nombre: str, actor: ActorActual, fabrica: Fabrica) -> dict[str, Any]:
    return fabrica.gestionar_respaldos().restaurar(actor, nombre)


# ------------------------------------------------------------------ canales (UC-020)
canales = APIRouter(prefix="/api/v1/canales", tags=["Canales digitales"])


class CanalSalida(BaseModel):
    codigo: str
    nombre: str
    habilitado: bool


class CanalEntrada(BaseModel):
    habilitado: bool


@canales.get("", response_model=list[CanalSalida], summary="Canales y su estado")
def listar_canales(actor: ActorActual, fabrica: Fabrica) -> list[CanalSalida]:
    return [
        CanalSalida(codigo=c.codigo.value, nombre=c.nombre, habilitado=c.habilitado)
        for c in fabrica.administrar_canales().listar(actor)
    ]


@canales.patch("/{codigo}", response_model=CanalSalida, summary="Habilitar o deshabilitar un canal")
def cambiar_canal(codigo: CodigoCanal, entrada: CanalEntrada, actor: ActorActual, fabrica: Fabrica) -> CanalSalida:
    c = fabrica.administrar_canales().cambiar_estado(actor, codigo, entrada.habilitado)
    return CanalSalida(codigo=c.codigo.value, nombre=c.nombre, habilitado=c.habilitado)
