"""Mapeo ORM <-> entidad. Las entidades no conocen SQLAlchemy."""

from app.adaptadores.salida.persistencia.modelos import CanalORM, UsuarioORM
from app.entidades.gobierno import Canal, CodigoCanal, Rol, Usuario


def usuario_a_entidad(m: UsuarioORM) -> Usuario:
    return Usuario(
        id_usuario=m.id_usuario,
        username=m.username,
        hash_contrasena=m.hash_contrasena,
        rol=Rol(m.rol),
        nombre=m.nombre,
        ciudad=m.ciudad,
        id_cliente=m.id_cliente,
        activo=m.activo,
    )


def usuario_a_orm(e: Usuario, m: UsuarioORM | None = None) -> UsuarioORM:
    m = m or UsuarioORM()
    m.username = e.username
    m.hash_contrasena = e.hash_contrasena
    m.rol = e.rol.value
    m.nombre = e.nombre
    m.ciudad = e.ciudad
    m.id_cliente = e.id_cliente
    m.activo = e.activo
    return m


def canal_a_entidad(m: CanalORM) -> Canal:
    return Canal(codigo=CodigoCanal(m.codigo), nombre=m.nombre, habilitado=m.habilitado)
