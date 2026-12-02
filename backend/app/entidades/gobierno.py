"""Gobierno y seguridad: usuarios, roles, permisos y canales.

`Usuario` y `Canal` son extensiones al modelo EA (ver docs/ARQUITECTURA.md), necesarias para UC-015 y UC-020.
"""

from dataclasses import dataclass
from enum import StrEnum

from app.entidades.errores import AccesoDenegado, CanalDeshabilitado


class Rol(StrEnum):
    CLIENTE_PERSONAL = "CLIENTE_PERSONAL"
    CLIENTE_CORPORATIVO = "CLIENTE_CORPORATIVO"
    ASESOR = "ASESOR"
    CAJERO = "CAJERO"
    ANALISTA_CREDITO = "ANALISTA_CREDITO"
    GERENTE_OFICINA = "GERENTE_OFICINA"
    DIRECTOR_FINANCIERO = "DIRECTOR_FINANCIERO"
    OFICIAL_RIESGOS = "OFICIAL_RIESGOS"
    OFICIAL_SEGURIDAD = "OFICIAL_SEGURIDAD"
    AUDITOR = "AUDITOR"
    ADMIN_TI = "ADMIN_TI"


ROLES_CLIENTE = frozenset({Rol.CLIENTE_PERSONAL, Rol.CLIENTE_CORPORATIVO})


class Permiso(StrEnum):
    VER_PRODUCTOS_PROPIOS = "VER_PRODUCTOS_PROPIOS"
    OPERAR_CANAL_DIGITAL = "OPERAR_CANAL_DIGITAL"
    VER_CLIENTES = "VER_CLIENTES"
    GESTIONAR_CLIENTES = "GESTIONAR_CLIENTES"
    ABRIR_PRODUCTOS = "ABRIR_PRODUCTOS"
    OPERAR_CAJA = "OPERAR_CAJA"
    SOLICITAR_CREDITO = "SOLICITAR_CREDITO"
    EVALUAR_CREDITO = "EVALUAR_CREDITO"
    DESEMBOLSAR_CREDITO = "DESEMBOLSAR_CREDITO"
    VER_CREDITOS = "VER_CREDITOS"
    GESTIONAR_CARTERA = "GESTIONAR_CARTERA"
    VER_CONTABILIDAD = "VER_CONTABILIDAD"
    VER_BI = "VER_BI"
    GESTIONAR_RIESGOS = "GESTIONAR_RIESGOS"
    GENERAR_REPORTES = "GENERAR_REPORTES"
    GESTIONAR_USUARIOS = "GESTIONAR_USUARIOS"
    VER_AUDITORIA = "VER_AUDITORIA"
    ADMINISTRAR_INFRAESTRUCTURA = "ADMINISTRAR_INFRAESTRUCTURA"
    ADMINISTRAR_CANALES = "ADMINISTRAR_CANALES"


_P = Permiso
_CREDITO = {
    _P.VER_CLIENTES,
    _P.VER_CREDITOS,
    _P.EVALUAR_CREDITO,
    _P.DESEMBOLSAR_CREDITO,
    _P.GESTIONAR_CARTERA,
}
_CLIENTE = {_P.VER_PRODUCTOS_PROPIOS, _P.OPERAR_CANAL_DIGITAL, _P.SOLICITAR_CREDITO, _P.ABRIR_PRODUCTOS}

PERMISOS_POR_ROL: dict[Rol, frozenset[Permiso]] = {
    Rol.CLIENTE_PERSONAL: frozenset(_CLIENTE),
    Rol.CLIENTE_CORPORATIVO: frozenset(_CLIENTE),
    Rol.ASESOR: frozenset(
        {_P.VER_CLIENTES, _P.GESTIONAR_CLIENTES, _P.ABRIR_PRODUCTOS, _P.SOLICITAR_CREDITO, _P.VER_CREDITOS}
    ),
    Rol.CAJERO: frozenset({_P.VER_CLIENTES, _P.OPERAR_CAJA, _P.VER_CREDITOS}),
    Rol.ANALISTA_CREDITO: frozenset(_CREDITO),
    Rol.GERENTE_OFICINA: frozenset(_CREDITO | {_P.VER_BI}),
    Rol.DIRECTOR_FINANCIERO: frozenset(_CREDITO | {_P.VER_CONTABILIDAD, _P.VER_BI}),
    Rol.OFICIAL_RIESGOS: frozenset({_P.VER_CLIENTES, _P.VER_CREDITOS, _P.GESTIONAR_RIESGOS, _P.GENERAR_REPORTES}),
    Rol.OFICIAL_SEGURIDAD: frozenset({_P.GESTIONAR_USUARIOS}),
    Rol.AUDITOR: frozenset({_P.VER_AUDITORIA, _P.VER_CONTABILIDAD}),
    Rol.ADMIN_TI: frozenset({_P.ADMINISTRAR_INFRAESTRUCTURA, _P.ADMINISTRAR_CANALES}),
}


def tiene_permiso(rol: Rol, permiso: Permiso) -> bool:
    return permiso in PERMISOS_POR_ROL.get(rol, frozenset())


def exigir_permiso(rol: Rol, permiso: Permiso) -> None:
    if not tiene_permiso(rol, permiso):
        raise AccesoDenegado(f"El rol {rol} no tiene el permiso {permiso}.")


@dataclass
class Usuario:
    id_usuario: int | None
    username: str
    hash_contrasena: str
    rol: Rol
    nombre: str
    ciudad: str | None = None
    id_cliente: int | None = None
    activo: bool = True

    @property
    def es_cliente(self) -> bool:
        return self.rol in ROLES_CLIENTE


@dataclass(frozen=True)
class Actor:
    """Quién ejecuta un caso de uso. Viaja en cada comando para autorizar y auditar."""

    username: str
    rol: Rol
    id_cliente: int | None = None
    ciudad: str | None = None
    ip_origen: str | None = None

    @property
    def es_cliente(self) -> bool:
        return self.rol in ROLES_CLIENTE

    def exigir(self, permiso: Permiso) -> None:
        exigir_permiso(self.rol, permiso)

    def exigir_dueno(self, id_cliente: int) -> None:
        """Un cliente solo puede operar sobre sus propios productos."""
        if self.es_cliente and self.id_cliente != id_cliente:
            raise AccesoDenegado("El producto no pertenece al cliente autenticado.")

    @property
    def ciudad_supervisada(self) -> str | None:
        """El gerente de oficina supervisa solo su ciudad; los demás roles no tienen esa restricción."""
        return self.ciudad if self.rol == Rol.GERENTE_OFICINA else None

    def exigir_ciudad(self, ciudad: str) -> None:
        if self.ciudad_supervisada is not None and ciudad != self.ciudad_supervisada:
            raise AccesoDenegado(f"El gerente de {self.ciudad_supervisada} solo gestiona clientes de su ciudad.")


ACTOR_SISTEMA = Actor(username="sistema", rol=Rol.ADMIN_TI)


class CodigoCanal(StrEnum):
    OFICINA = "OFICINA"
    WEB = "WEB"
    MOVIL = "MOVIL"
    CORPORATIVO = "CORPORATIVO"
    H2H = "H2H"
    BATCH = "BATCH"


CANALES_DIGITALES_CLIENTE = frozenset({CodigoCanal.WEB, CodigoCanal.MOVIL, CodigoCanal.CORPORATIVO})


@dataclass
class Canal:
    codigo: CodigoCanal
    nombre: str
    habilitado: bool = True

    def exigir_habilitado(self) -> None:
        if not self.habilitado:
            raise CanalDeshabilitado(f"El canal {self.codigo} está deshabilitado.")


CANALES_FUNCIONARIO = frozenset({CodigoCanal.OFICINA, CodigoCanal.H2H, CodigoCanal.BATCH})


def validar_canal_para_actor(actor: Actor, canal: CodigoCanal) -> None:
    """Los clientes operan por canales digitales; los funcionarios, por oficina (o procesos H2H y batch)."""
    if actor.es_cliente:
        if canal not in CANALES_DIGITALES_CLIENTE:
            raise AccesoDenegado("Los clientes operan por los canales WEB, MOVIL o CORPORATIVO.")
        if canal == CodigoCanal.CORPORATIVO and actor.rol != Rol.CLIENTE_CORPORATIVO:
            raise AccesoDenegado("El portal empresarial es solo para clientes corporativos.")
    elif canal not in CANALES_FUNCIONARIO:
        raise AccesoDenegado("Los funcionarios registran operaciones por el canal OFICINA.")
