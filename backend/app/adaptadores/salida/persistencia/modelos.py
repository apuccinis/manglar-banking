"""Modelos ORM. No son las entidades: los repositorios mapean entre ambos (ver mapeadores.py).

Tablas y columnas siguen la Figura 2 – Capa entidades (`Parcial3_Grupo5.pdf` p. 3).
Las tablas `usuario` y `canal` son extensiones al modelo EA.
"""

from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class UsuarioORM(Base):
    __tablename__ = "usuario"

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    hash_contrasena: Mapped[str] = mapped_column(String(255))
    rol: Mapped[str] = mapped_column(String(30))
    nombre: Mapped[str] = mapped_column(String(150))
    ciudad: Mapped[str | None] = mapped_column(String(40))
    id_cliente: Mapped[int | None] = mapped_column(Integer)
    activo: Mapped[bool] = mapped_column(Boolean, default=True)


class CanalORM(Base):
    __tablename__ = "canal"

    codigo: Mapped[str] = mapped_column(String(20), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(60))
    habilitado: Mapped[bool] = mapped_column(Boolean, default=True)
