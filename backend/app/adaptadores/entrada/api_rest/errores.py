"""Único manejador que traduce errores de dominio a HTTP. Formato: {"codigo": "...", "mensaje": "..."}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.entidades.errores import (
    AccesoDenegado,
    CredencialesInvalidas,
    Duplicado,
    ErrorDominio,
    NoEncontrado,
)

_ESTADOS: list[tuple[type[ErrorDominio], int]] = [
    (NoEncontrado, 404),
    (CredencialesInvalidas, 401),
    (AccesoDenegado, 403),
    (Duplicado, 409),
]


def estado_http(error: ErrorDominio) -> int:
    for clase, estado in _ESTADOS:
        if isinstance(error, clase):
            return estado
    return 422


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(ErrorDominio)
    async def _dominio(_: Request, error: ErrorDominio) -> JSONResponse:
        return JSONResponse(
            status_code=estado_http(error), content={"codigo": error.codigo, "mensaje": error.mensaje}
        )

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, error: RequestValidationError) -> JSONResponse:
        detalles = [
            f"{'.'.join(str(p) for p in e['loc'] if p != 'body')}: {e['msg']}" for e in error.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={"codigo": "VALIDACION", "mensaje": "; ".join(detalles), "detalles": error.errors()},
        )
