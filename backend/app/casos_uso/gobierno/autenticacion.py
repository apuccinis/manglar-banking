"""Inicio de sesión (soporte de UC-015 Gestionar identidades y accesos)."""

from dataclasses import dataclass

from app.casos_uso.puertos.salida import HasherContrasenas, ServicioTokens, UnidadDeTrabajo
from app.entidades.errores import CredencialesInvalidas
from app.entidades.gobierno import Rol


@dataclass(frozen=True)
class ComandoIniciarSesion:
    username: str
    contrasena: str


@dataclass(frozen=True)
class SesionIniciada:
    token: str
    username: str
    nombre: str
    rol: Rol
    ciudad: str | None
    id_cliente: int | None


class IniciarSesion:
    def __init__(self, uow: UnidadDeTrabajo, hasher: HasherContrasenas, tokens: ServicioTokens):
        self._uow = uow
        self._hasher = hasher
        self._tokens = tokens

    def ejecutar(self, comando: ComandoIniciarSesion) -> SesionIniciada:
        with self._uow as uow:
            usuario = uow.usuarios.por_username(comando.username.strip().lower())
        if usuario is None or not usuario.activo:
            raise CredencialesInvalidas("Usuario o contraseña incorrectos.")
        if not self._hasher.verificar(usuario.hash_contrasena, comando.contrasena):
            raise CredencialesInvalidas("Usuario o contraseña incorrectos.")
        return SesionIniciada(
            token=self._tokens.emitir(usuario),
            username=usuario.username,
            nombre=usuario.nombre,
            rol=usuario.rol,
            ciudad=usuario.ciudad,
            id_cliente=usuario.id_cliente,
        )
