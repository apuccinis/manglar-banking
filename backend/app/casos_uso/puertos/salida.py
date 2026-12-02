"""Puertos de salida: lo que los casos de uso necesitan del exterior.

Los adaptadores de salida (`app/adaptadores/salida/`) los implementan. Cambiar SQLite por Aurora PostgreSQL,
o el bus en memoria por Kafka, es escribir otra implementación de estos protocolos.
"""

from datetime import date, datetime
from typing import Protocol, Self

from app.entidades.gobierno import Actor, Canal, CodigoCanal, Usuario


class Reloj(Protocol):
    def ahora(self) -> datetime: ...

    def hoy(self) -> date: ...


class HasherContrasenas(Protocol):
    def hashear(self, contrasena: str) -> str: ...

    def verificar(self, hash_guardado: str, contrasena: str) -> bool: ...


class ServicioTokens(Protocol):
    def emitir(self, usuario: Usuario) -> str: ...

    def validar(self, token: str) -> Actor: ...


class RepositorioUsuarios(Protocol):
    def agregar(self, usuario: Usuario) -> Usuario: ...

    def obtener(self, id_usuario: int) -> Usuario | None: ...

    def por_username(self, username: str) -> Usuario | None: ...

    def listar(self) -> list[Usuario]: ...

    def actualizar(self, usuario: Usuario) -> None: ...


class RepositorioCanales(Protocol):
    def obtener(self, codigo: CodigoCanal) -> Canal | None: ...

    def listar(self) -> list[Canal]: ...

    def guardar(self, canal: Canal) -> None: ...


class UnidadDeTrabajo(Protocol):
    """Una operación de negocio = una transacción de BD. Si algo falla dentro del `with`, se revierte todo."""

    usuarios: RepositorioUsuarios
    canales: RepositorioCanales

    def __enter__(self) -> Self: ...

    def __exit__(self, *args: object) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
