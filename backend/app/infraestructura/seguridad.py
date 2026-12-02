"""Hash de contraseñas (argon2) y tokens JWT. En el caso real, un IdP corporativo emite los tokens."""

from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.entidades.errores import CredencialesInvalidas
from app.entidades.gobierno import Actor, Rol, Usuario


class HasherArgon2:
    def __init__(self) -> None:
        self._ph = PasswordHasher()

    def hashear(self, contrasena: str) -> str:
        return self._ph.hash(contrasena)

    def verificar(self, hash_guardado: str, contrasena: str) -> bool:
        try:
            return self._ph.verify(hash_guardado, contrasena)
        except (VerificationError, InvalidHashError):
            return False


class ServicioTokensJWT:
    ALGORITMO = "HS256"

    def __init__(self, secreto: str, minutos: int):
        self._secreto = secreto
        self._minutos = minutos

    def emitir(self, usuario: Usuario) -> str:
        ahora = datetime.now(UTC)
        datos = {
            "sub": usuario.username,
            "rol": usuario.rol.value,
            "ciudad": usuario.ciudad,
            "id_cliente": usuario.id_cliente,
            "iat": ahora,
            "exp": ahora + timedelta(minutes=self._minutos),
        }
        return jwt.encode(datos, self._secreto, algorithm=self.ALGORITMO)

    def validar(self, token: str) -> Actor:
        try:
            datos = jwt.decode(token, self._secreto, algorithms=[self.ALGORITMO])
        except jwt.ExpiredSignatureError as e:
            raise CredencialesInvalidas("La sesión expiró. Inicia sesión de nuevo.") from e
        except jwt.InvalidTokenError as e:
            raise CredencialesInvalidas("Token de acceso inválido.") from e
        return Actor(
            username=datos["sub"],
            rol=Rol(datos["rol"]),
            id_cliente=datos.get("id_cliente"),
            ciudad=datos.get("ciudad"),
        )
