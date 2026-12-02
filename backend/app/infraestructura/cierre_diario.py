"""Comando del batch de cierre diario: `uv run python -m app.infraestructura.cierre_diario [--fecha AAAA-MM-DD]`."""

import logging

from app.adaptadores.entrada.batch.cierre_diario import ejecutar_desde_consola
from app.infraestructura.config import obtener_configuracion
from app.infraestructura.contenedor import Contenedor


def main() -> None:
    logging.basicConfig(level=logging.WARNING)
    c = Contenedor(obtener_configuracion())
    ejecutar_desde_consola(c.cierre_diario(), c.reloj.hoy())


if __name__ == "__main__":
    main()
