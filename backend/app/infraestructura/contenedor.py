"""Composition root: el único lugar que conoce todas las capas y arma las dependencias."""

from app.adaptadores.salida.persistencia.uow import UnidadDeTrabajoSQL
from app.adaptadores.salida.plataforma.reloj import RelojSistema
from app.casos_uso.gobierno.autenticacion import IniciarSesion
from app.casos_uso.puertos.salida import Reloj
from app.infraestructura.config import Configuracion
from app.infraestructura.db import crear_fabrica_sesiones, crear_motor
from app.infraestructura.seguridad import HasherArgon2, ServicioTokensJWT


class Contenedor:
    def __init__(self, config: Configuracion, reloj: Reloj | None = None):
        self.config = config
        self.motor = crear_motor(config.database_url)
        self.sesiones = crear_fabrica_sesiones(self.motor)
        self.reloj: Reloj = reloj or RelojSistema(config.zona_horaria)
        self.hasher = HasherArgon2()
        self._tokens = ServicioTokensJWT(config.jwt_secreto, config.jwt_minutos)

    # --- puertos de salida ---
    def uow(self) -> UnidadDeTrabajoSQL:
        return UnidadDeTrabajoSQL(self.sesiones)

    def tokens(self) -> ServicioTokensJWT:
        return self._tokens

    # --- casos de uso (una instancia nueva por petición) ---
    def iniciar_sesion(self) -> IniciarSesion:
        return IniciarSesion(self.uow(), self.hasher, self._tokens)
