"""Dependencias comunes de los controllers: fábrica de casos de uso, actor autenticado y permisos."""

from dataclasses import replace
from typing import Annotated, Any, Protocol

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.casos_uso.gobierno.autenticacion import IniciarSesion
from app.casos_uso.puertos.salida import ServicioTokens
from app.entidades.errores import CredencialesInvalidas
from app.entidades.gobierno import Actor, Permiso


class FabricaCasosUso(Protocol):
    """Puerto de entrada visto desde los controllers. `infraestructura/contenedor.py` lo implementa."""

    def tokens(self) -> ServicioTokens: ...

    def iniciar_sesion(self) -> IniciarSesion: ...

    def __getattr__(self, nombre: str) -> Any: ...


def obtener_fabrica(request: Request) -> FabricaCasosUso:
    return request.app.state.fabrica  # type: ignore[no-any-return]


Fabrica = Annotated[FabricaCasosUso, Depends(obtener_fabrica)]

_bearer = HTTPBearer(auto_error=False)


def actor_actual(
    request: Request,
    fabrica: Fabrica,
    credenciales: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Actor:
    if credenciales is None:
        raise CredencialesInvalidas("Falta el token de acceso.")
    actor = fabrica.tokens().validar(credenciales.credentials)
    return replace(actor, ip_origen=request.client.host if request.client else None)


ActorActual = Annotated[Actor, Depends(actor_actual)]


def requiere(permiso: Permiso) -> Any:
    """Uso: `actor: Actor = requiere(Permiso.OPERAR_CAJA)`."""

    def _verificar(actor: ActorActual) -> Actor:
        actor.exigir(permiso)
        return actor

    return Depends(_verificar)
