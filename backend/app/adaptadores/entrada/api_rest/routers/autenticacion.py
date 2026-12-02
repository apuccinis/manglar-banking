from fastapi import APIRouter
from pydantic import BaseModel

from app.adaptadores.entrada.api_rest.dependencias import ActorActual, Fabrica
from app.casos_uso.gobierno.autenticacion import ComandoIniciarSesion
from app.entidades.gobierno import PERMISOS_POR_ROL

router = APIRouter(prefix="/api/v1/auth", tags=["Gobierno y seguridad"])


class LoginEntrada(BaseModel):
    username: str
    contrasena: str


class SesionSalida(BaseModel):
    token: str
    username: str
    nombre: str
    rol: str
    ciudad: str | None
    id_cliente: int | None
    permisos: list[str]


class ActorSalida(BaseModel):
    username: str
    rol: str
    ciudad: str | None
    id_cliente: int | None
    permisos: list[str]


@router.post("/login", response_model=SesionSalida, summary="Iniciar sesión (JWT)")
def login(entrada: LoginEntrada, fabrica: Fabrica) -> SesionSalida:
    s = fabrica.iniciar_sesion().ejecutar(ComandoIniciarSesion(entrada.username, entrada.contrasena))
    return SesionSalida(
        token=s.token,
        username=s.username,
        nombre=s.nombre,
        rol=s.rol.value,
        ciudad=s.ciudad,
        id_cliente=s.id_cliente,
        permisos=sorted(PERMISOS_POR_ROL[s.rol]),
    )


@router.get("/yo", response_model=ActorSalida, summary="Usuario autenticado")
def yo(actor: ActorActual) -> ActorSalida:
    return ActorSalida(
        username=actor.username,
        rol=actor.rol.value,
        ciudad=actor.ciudad,
        id_cliente=actor.id_cliente,
        permisos=sorted(PERMISOS_POR_ROL[actor.rol]),
    )
