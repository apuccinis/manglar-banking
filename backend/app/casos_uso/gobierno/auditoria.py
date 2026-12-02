"""UC-019 Gestionar auditoría y trazabilidad: consulta de la cadena y verificación de integridad."""

from app.casos_uso.puertos.salida import Pagina, UnidadDeTrabajo
from app.entidades.auditoria import RegistroAuditoria, ResultadoVerificacion, verificar_cadena
from app.entidades.gobierno import Actor, Permiso


class ConsultarAuditoria:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(
        self, actor: Actor, entidad: str | None, usuario: str | None, limite: int = 50, desplazamiento: int = 0
    ) -> Pagina[RegistroAuditoria]:
        actor.exigir(Permiso.VER_AUDITORIA)
        with self._uow as uow:
            return uow.auditoria.buscar(entidad, usuario, min(limite, 200), desplazamiento)


class VerificarCadenaAuditoria:
    """Recorre toda la cadena y reporta el primer eslabón alterado."""

    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor) -> ResultadoVerificacion:
        actor.exigir(Permiso.VER_AUDITORIA)
        with self._uow as uow:
            return verificar_cadena(uow.auditoria.cadena_completa())
