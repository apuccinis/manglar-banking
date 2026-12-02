"""Datos demo: `uv run python -m app.infraestructura.seed`. Credenciales de prueba, solo para local."""

import logging

from app.entidades.gobierno import Canal, CodigoCanal, Rol, Usuario
from app.infraestructura.config import obtener_configuracion
from app.infraestructura.contenedor import Contenedor

log = logging.getLogger("manglar.seed")

CONTRASENA_DEMO = "Demo2026!"

# (username, rol, nombre, ciudad)
USUARIOS_INTERNOS: list[tuple[str, Rol, str, str | None]] = [
    ("asesor.bogota", Rol.ASESOR, "Laura Gómez (asesora)", "Bogotá"),
    ("asesor.medellin", Rol.ASESOR, "Santiago Restrepo (asesor)", "Medellín"),
    ("cajero.bogota", Rol.CAJERO, "Andrés Pérez (cajero)", "Bogotá"),
    ("cajero.cali", Rol.CAJERO, "Valentina Ríos (cajera)", "Cali"),
    ("analista.bogota", Rol.ANALISTA_CREDITO, "Camilo Torres (analista de crédito)", "Bogotá"),
    ("gerente.bogota", Rol.GERENTE_OFICINA, "Marcela Díaz (gerente de oficina)", "Bogotá"),
    ("director.financiero", Rol.DIRECTOR_FINANCIERO, "Ricardo Méndez (director financiero)", None),
    ("oficial.riesgos", Rol.OFICIAL_RIESGOS, "Paula Herrera (oficial de riesgos)", None),
    ("oficial.seguridad", Rol.OFICIAL_SEGURIDAD, "Julián Castro (oficial de seguridad)", None),
    ("auditor", Rol.AUDITOR, "Diana Morales (auditora interna)", None),
    ("admin.ti", Rol.ADMIN_TI, "Felipe Ortiz (administrador de TI)", None),
]

CANALES = [
    (CodigoCanal.OFICINA, "Oficinas y cajas"),
    (CodigoCanal.WEB, "Portal web"),
    (CodigoCanal.MOVIL, "App móvil"),
    (CodigoCanal.CORPORATIVO, "Portal empresarial"),
    (CodigoCanal.H2H, "Integraciones H2H"),
    (CodigoCanal.BATCH, "Procesos batch"),
]


def sembrar(c: Contenedor) -> bool:
    """Carga los datos demo. Devuelve False si la base ya tenía datos."""
    with c.uow() as uow:
        if uow.usuarios.por_username("admin.ti") is not None:
            return False
        for codigo, nombre in CANALES:
            uow.canales.guardar(Canal(codigo, nombre, True))
        hash_demo = c.hasher.hashear(CONTRASENA_DEMO)
        for username, rol, nombre, ciudad in USUARIOS_INTERNOS:
            uow.usuarios.agregar(Usuario(None, username, hash_demo, rol, nombre, ciudad))
        uow.commit()
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if sembrar(Contenedor(obtener_configuracion())):
        log.info("Datos demo cargados. Contraseña de todos los usuarios demo: %s", CONTRASENA_DEMO)
    else:
        log.info("La base ya tiene datos; no se cargó nada. Borra manglar.db para empezar de cero.")


if __name__ == "__main__":
    main()
