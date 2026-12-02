"""Arranque de FastAPI: `uv run uvicorn app.infraestructura.main:app --reload`."""

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.adaptadores.entrada.api_rest.errores import registrar_manejadores
from app.adaptadores.entrada.api_rest.routers import (
    autenticacion,
    captacion,
    cdt,
    clientes,
    colocacion,
    control,
    gobierno,
    operaciones,
    sistema,
)
from app.infraestructura.config import obtener_configuracion
from app.infraestructura.contenedor import Contenedor

DESCRIPCION = """
**Manglar** es el prototipo del *ERP Bancario Integral Cloud* del Grupo 5 (Diseño de Software 1).

Implementa la Arquitectura Clean modelada en Enterprise Architect: entidades, casos de uso,
adaptadores de entrada y salida, e infraestructura. Los endpoints se agrupan por módulo del
diagrama "Casos de uso". Integraciones externas simuladas; datos ficticios.
"""

ROUTERS = [
    sistema.router,
    autenticacion.router,
    clientes.router,
    captacion.router,
    cdt.router,
    colocacion.router,
    operaciones.router,
    cdt.batch,
    control.contabilidad,
    control.riesgos,
    control.auditoria,
    control.bi,
    gobierno.cartera,
    gobierno.reportes,
    gobierno.usuarios,
    gobierno.plataforma,
    gobierno.canales,
    operaciones.notificaciones,
]


def crear_app(contenedor: Contenedor | None = None) -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    contenedor = contenedor or Contenedor(obtener_configuracion())
    app = FastAPI(title="Manglar API", description=DESCRIPCION, version="0.1.0")
    app.state.fabrica = contenedor
    app.add_middleware(
        CORSMiddleware,
        allow_origins=contenedor.config.cors_origenes,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    registrar_manejadores(app)
    for r in ROUTERS:
        app.include_router(r)
    return app


app = crear_app()
