"""Gobierno y seguridad: UC-014 informes regulatorios, UC-015 identidades y accesos,
UC-016 infraestructura cloud y UC-017 respaldo y recuperación."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import (
    GeneradorReportes,
    GestorRespaldos,
    HasherContrasenas,
    MonitorPlataforma,
    Reloj,
    UnidadDeTrabajo,
)
from app.entidades import parametros
from app.entidades.colocacion import ESTADOS_VIGENTES, rango_mora
from app.entidades.errores import DatoInvalido, Duplicado, NoEncontrado
from app.entidades.gobierno import Actor, Permiso, Rol, Usuario
from app.entidades.valores import Dinero

# ------------------------------------------------------------------ UC-014


class TipoReporte(StrEnum):
    SFC_CAPTACIONES = "SFC_CAPTACIONES"  # saldos de captación por producto y ciudad
    SFC_CARTERA = "SFC_CARTERA"  # cartera por línea y rango de mora
    DIAN_EXOGENA = "DIAN_EXOGENA"  # saldos por cliente al corte (información exógena, simplificada)


@dataclass(frozen=True)
class ReporteGenerado:
    tipo: TipoReporte
    archivo: str
    filas: int


class GenerarReporteRegulatorio:
    """Formatos simplificados e ilustrativos, no los formatos oficiales de la SFC ni de la DIAN."""

    def __init__(self, uow: UnidadDeTrabajo, generador: GeneradorReportes, reloj: Reloj):
        self._uow = uow
        self._generador = generador
        self._reloj = reloj
        self._auditor = Auditor(reloj)

    def ejecutar(self, actor: Actor, tipo: TipoReporte) -> ReporteGenerado:
        actor.exigir(Permiso.GENERAR_REPORTES)
        corte = self._reloj.hoy()
        with self._uow as uow:
            clientes = uow.clientes.buscar(None, None, 100_000, 0).elementos
            columnas, filas = self._construir(uow, tipo, clientes)
            archivo = self._generador.generar_csv(
                f"{tipo.value.lower()}_{corte:%Y%m%d}",
                ["fecha_corte", *columnas],
                [[corte.isoformat(), *f] for f in filas],
            )
            self._auditor.registrar(
                uow, actor, "Reporte", "GENERAR", tipo.value, {"archivo": archivo, "filas": len(filas)}
            )
            uow.commit()
        return ReporteGenerado(tipo, archivo, len(filas))

    def _construir(self, uow: UnidadDeTrabajo, tipo: TipoReporte, clientes: list) -> tuple[list[str], list[list[Any]]]:
        if tipo == TipoReporte.SFC_CAPTACIONES:
            sumas: dict[tuple[str, str], list[Any]] = {}
            for c in clientes:
                for cu in uow.cuentas.por_cliente(c.id_cliente):
                    fila = sumas.setdefault((c.ciudad, cu.tipo.value), [0, Dinero.cero()])
                    fila[0] += 1
                    fila[1] = fila[1] + cu.saldo_disponible
                for cdt in uow.cdts.por_cliente(c.id_cliente):
                    if cdt.estado.value == "VIGENTE":
                        fila = sumas.setdefault((c.ciudad, "CDT"), [0, Dinero.cero()])
                        fila[0] += 1
                        fila[1] = fila[1] + cdt.monto
            return ["ciudad", "producto", "numero_productos", "saldo"], [
                [ciudad, prod, n, str(s)] for (ciudad, prod), (n, s) in sorted(sumas.items())
            ]
        if tipo == TipoReporte.SFC_CARTERA:
            sumas = {}
            for cr in uow.creditos.listar(list(ESTADOS_VIGENTES)):
                fila = sumas.setdefault((cr.linea.value, rango_mora(cr.dias_mora)), [0, Dinero.cero()])
                fila[0] += 1
                fila[1] = fila[1] + cr.saldo_capital
            return ["linea", "rango_mora", "numero_creditos", "saldo_capital"], [
                [linea, rango, n, str(s)] for (linea, rango), (n, s) in sorted(sumas.items())
            ]
        filas = []
        for c in clientes:
            ahorro = sum((cu.saldo_disponible for cu in uow.cuentas.por_cliente(c.id_cliente)), Dinero.cero())
            cdts = sum(
                (x.monto for x in uow.cdts.por_cliente(c.id_cliente) if x.estado.value == "VIGENTE"), Dinero.cero()
            )
            deuda = sum((x.saldo_capital for x in uow.creditos.por_cliente(c.id_cliente)), Dinero.cero())
            filas.append(
                [
                    c.tipo_documento.value,
                    c.numero_documento,
                    c.nombre_razon_social,
                    c.ciudad,
                    str(ahorro),
                    str(cdts),
                    str(deuda),
                ]
            )
        return [
            "tipo_documento",
            "numero_documento",
            "nombre",
            "ciudad",
            "saldo_cuentas",
            "saldo_cdt",
            "saldo_creditos",
        ], filas


class ListarReportes:
    def __init__(self, generador: GeneradorReportes):
        self._generador = generador

    def ejecutar(self, actor: Actor) -> list[dict[str, Any]]:
        actor.exigir(Permiso.GENERAR_REPORTES)
        return self._generador.listar()


# ------------------------------------------------------------------ UC-015


@dataclass(frozen=True)
class ComandoCrearUsuario:
    actor: Actor
    username: str
    nombre: str
    rol: Rol
    contrasena_inicial: str
    ciudad: str | None = None
    id_cliente: int | None = None


@dataclass(frozen=True)
class ComandoActualizarUsuario:
    actor: Actor
    id_usuario: int
    rol: Rol | None = None
    activo: bool | None = None


class AdministrarUsuarios:
    def __init__(self, uow: UnidadDeTrabajo, hasher: HasherContrasenas, reloj: Reloj):
        self._uow = uow
        self._hasher = hasher
        self._auditor = Auditor(reloj)

    def listar(self, actor: Actor) -> list[Usuario]:
        actor.exigir(Permiso.GESTIONAR_USUARIOS)
        with self._uow as uow:
            return uow.usuarios.listar()

    def crear(self, c: ComandoCrearUsuario) -> Usuario:
        c.actor.exigir(Permiso.GESTIONAR_USUARIOS)
        username = c.username.strip().lower()
        if len(username) < 4 or " " in username:
            raise DatoInvalido("El usuario debe tener al menos 4 caracteres y no llevar espacios.")
        if len(c.contrasena_inicial) < 8:
            raise DatoInvalido("La contraseña inicial debe tener al menos 8 caracteres.")
        if c.rol in (Rol.CLIENTE_PERSONAL, Rol.CLIENTE_CORPORATIVO) and c.id_cliente is None:
            raise DatoInvalido("Un usuario de cliente debe estar asociado a un cliente.")
        if c.ciudad is not None and c.ciudad not in parametros.CIUDADES:
            raise DatoInvalido("Ciudad no atendida.")
        with self._uow as uow:
            if uow.usuarios.por_username(username) is not None:
                raise Duplicado(f"Ya existe el usuario {username}.")
            if c.id_cliente is not None and uow.clientes.obtener(c.id_cliente) is None:
                raise NoEncontrado(f"No existe el cliente {c.id_cliente}.")
            usuario = uow.usuarios.agregar(
                Usuario(
                    None, username, self._hasher.hashear(c.contrasena_inicial), c.rol, c.nombre, c.ciudad, c.id_cliente
                )
            )
            self._auditor.registrar(
                uow, c.actor, "Usuario", "CREAR", usuario.id_usuario, {"username": username, "rol": c.rol.value}
            )
            uow.commit()
        return usuario

    def actualizar(self, c: ComandoActualizarUsuario) -> Usuario:
        c.actor.exigir(Permiso.GESTIONAR_USUARIOS)
        with self._uow as uow:
            usuario = uow.usuarios.obtener(c.id_usuario)
            if usuario is None:
                raise NoEncontrado(f"No existe el usuario {c.id_usuario}.")
            if usuario.username == c.actor.username and c.activo is False:
                raise DatoInvalido("No puedes desactivar tu propio usuario.")
            antes = {"rol": usuario.rol.value, "activo": usuario.activo}
            if c.rol is not None:
                usuario.rol = c.rol
            if c.activo is not None:
                usuario.activo = c.activo
            uow.usuarios.actualizar(usuario)
            self._auditor.registrar(
                uow,
                c.actor,
                "Usuario",
                "ACTUALIZAR",
                usuario.id_usuario,
                {"antes": antes, "despues": {"rol": usuario.rol.value, "activo": usuario.activo}},
            )
            uow.commit()
        return usuario


# ------------------------------------------------------------------ UC-016 y UC-017


class ConsultarEstadoPlataforma:
    def __init__(self, monitor: MonitorPlataforma):
        self._monitor = monitor

    def ejecutar(self, actor: Actor) -> dict[str, Any]:
        actor.exigir(Permiso.ADMINISTRAR_INFRAESTRUCTURA)
        return self._monitor.estado()


class GestionarRespaldos:
    """El adaptador exporta la cadena de auditoría vigente antes de restaurar: la restauración no borra evidencia."""

    def __init__(self, uow: UnidadDeTrabajo, gestor: GestorRespaldos, reloj: Reloj):
        self._uow = uow
        self._gestor = gestor
        self._auditor = Auditor(reloj)

    def listar(self, actor: Actor) -> list[dict[str, Any]]:
        actor.exigir(Permiso.ADMINISTRAR_INFRAESTRUCTURA)
        return self._gestor.listar()

    def crear(self, actor: Actor, etiqueta: str) -> dict[str, Any]:
        actor.exigir(Permiso.ADMINISTRAR_INFRAESTRUCTURA)
        with self._uow as uow:
            # El registro se agrega antes de copiar para que el respaldo lo incluya.
            self._auditor.registrar(uow, actor, "Respaldo", "CREAR", etiqueta or None, {"etiqueta": etiqueta})
            uow.commit()
        return self._gestor.crear(etiqueta)

    def restaurar(self, actor: Actor, nombre: str) -> dict[str, Any]:
        actor.exigir(Permiso.ADMINISTRAR_INFRAESTRUCTURA)
        resultado = self._gestor.restaurar(nombre)
        with self._uow as uow:
            self._auditor.registrar(uow, actor, "Respaldo", "RESTAURAR", nombre, resultado)
            uow.commit()
        return resultado
