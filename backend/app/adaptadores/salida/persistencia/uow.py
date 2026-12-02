"""Unidad de Trabajo con SQLAlchemy: una sesión y una transacción por operación de negocio."""

from typing import Self

from sqlalchemy.orm import Session, sessionmaker

from app.adaptadores.salida.persistencia.repositorios import RepositorioCanalesSQL, RepositorioUsuariosSQL


class UnidadDeTrabajoSQL:
    def __init__(self, fabrica_sesiones: sessionmaker[Session]):
        self._fabrica = fabrica_sesiones
        self._sesion: Session | None = None

    def __enter__(self) -> Self:
        if self._sesion is not None:
            raise RuntimeError("La unidad de trabajo ya está abierta.")
        s = self._fabrica()
        self._sesion = s
        self.usuarios = RepositorioUsuariosSQL(s)
        self.canales = RepositorioCanalesSQL(s)
        return self

    def __exit__(self, *args: object) -> None:
        assert self._sesion is not None
        try:
            self._sesion.rollback()  # si ya hubo commit, no hace nada
        finally:
            self._sesion.close()
            self._sesion = None

    def commit(self) -> None:
        assert self._sesion is not None
        self._sesion.commit()

    def rollback(self) -> None:
        assert self._sesion is not None
        self._sesion.rollback()
