"""Repositorios SQLAlchemy: implementan los puertos `Repositorio*` de casos_uso/puertos/salida.py."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adaptadores.salida.persistencia import mapeadores as mp
from app.adaptadores.salida.persistencia.modelos import CanalORM, UsuarioORM
from app.entidades.gobierno import Canal, CodigoCanal, Usuario


class RepositorioUsuariosSQL:
    def __init__(self, sesion: Session):
        self._s = sesion

    def agregar(self, usuario: Usuario) -> Usuario:
        m = mp.usuario_a_orm(usuario)
        self._s.add(m)
        self._s.flush()
        usuario.id_usuario = m.id_usuario
        return usuario

    def obtener(self, id_usuario: int) -> Usuario | None:
        m = self._s.get(UsuarioORM, id_usuario)
        return mp.usuario_a_entidad(m) if m else None

    def por_username(self, username: str) -> Usuario | None:
        m = self._s.scalar(select(UsuarioORM).where(UsuarioORM.username == username))
        return mp.usuario_a_entidad(m) if m else None

    def listar(self) -> list[Usuario]:
        filas = self._s.scalars(select(UsuarioORM).order_by(UsuarioORM.rol, UsuarioORM.username))
        return [mp.usuario_a_entidad(m) for m in filas]

    def actualizar(self, usuario: Usuario) -> None:
        assert usuario.id_usuario is not None
        m = self._s.get(UsuarioORM, usuario.id_usuario)
        assert m is not None
        mp.usuario_a_orm(usuario, m)


class RepositorioCanalesSQL:
    def __init__(self, sesion: Session):
        self._s = sesion

    def obtener(self, codigo: CodigoCanal) -> Canal | None:
        m = self._s.get(CanalORM, codigo.value)
        return mp.canal_a_entidad(m) if m else None

    def listar(self) -> list[Canal]:
        return [mp.canal_a_entidad(m) for m in self._s.scalars(select(CanalORM).order_by(CanalORM.codigo))]

    def guardar(self, canal: Canal) -> None:
        m = self._s.get(CanalORM, canal.codigo.value) or CanalORM(codigo=canal.codigo.value)
        m.nombre = canal.nombre
        m.habilitado = canal.habilitado
        self._s.add(m)
