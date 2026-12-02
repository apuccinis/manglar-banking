"""Unidad de Trabajo con SQLAlchemy: una sesión y una transacción por operación de negocio.

En SQLite la transacción arranca con BEGIN IMMEDIATE (ver sqlite.py), que serializa las escrituras sobre
saldos y sobre la cadena de auditoría. En PostgreSQL esto sería SELECT ... FOR UPDATE.
"""

from typing import Self

from sqlalchemy.orm import Session, sessionmaker

from app.adaptadores.salida.persistencia import repositorios as r


class UnidadDeTrabajoSQL:
    def __init__(self, fabrica_sesiones: sessionmaker[Session]):
        self._fabrica = fabrica_sesiones
        self._sesion: Session | None = None

    def __enter__(self) -> Self:
        if self._sesion is not None:
            raise RuntimeError("La unidad de trabajo ya está abierta.")
        s = self._fabrica()
        self._sesion = s
        self.clientes = r.RepositorioClientesSQL(s)
        self.expedientes = r.RepositorioExpedientesSQL(s)
        self.evaluaciones = r.RepositorioEvaluacionesSQL(s)
        self.cuentas = r.RepositorioCuentasSQL(s)
        self.cdts = r.RepositorioCDTSQL(s)
        self.creditos = r.RepositorioCreditosSQL(s)
        self.transacciones = r.RepositorioTransaccionesSQL(s)
        self.asientos = r.RepositorioAsientosSQL(s)
        self.auditoria = r.RepositorioAuditoriaSQL(s)
        self.usuarios = r.RepositorioUsuariosSQL(s)
        self.canales = r.RepositorioCanalesSQL(s)
        return self

    def __exit__(self, *args: object) -> None:
        assert self._sesion is not None
        try:
            self._sesion.rollback()  # si ya hubo commit no hace nada; si hubo error, revierte todo
        finally:
            self._sesion.close()
            self._sesion = None

    def commit(self) -> None:
        assert self._sesion is not None
        self._sesion.commit()

    def rollback(self) -> None:
        assert self._sesion is not None
        self._sesion.rollback()
