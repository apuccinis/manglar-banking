"""UC-020 Administrar canales digitales: un canal deshabilitado rechaza las operaciones que llegan por él."""

from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import Reloj, UnidadDeTrabajo
from app.entidades.errores import NoEncontrado
from app.entidades.gobierno import Actor, Canal, CodigoCanal, Permiso


class AdministrarCanales:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj):
        self._uow = uow
        self._auditor = Auditor(reloj)

    def listar(self, actor: Actor) -> list[Canal]:
        actor.exigir(Permiso.ADMINISTRAR_CANALES)
        with self._uow as uow:
            return uow.canales.listar()

    def cambiar_estado(self, actor: Actor, codigo: CodigoCanal, habilitado: bool) -> Canal:
        actor.exigir(Permiso.ADMINISTRAR_CANALES)
        with self._uow as uow:
            canal = uow.canales.obtener(codigo)
            if canal is None:
                raise NoEncontrado(f"No existe el canal {codigo}.")
            canal.habilitado = habilitado
            uow.canales.guardar(canal)
            self._auditor.registrar(
                uow,
                actor,
                "Canal",
                "HABILITAR" if habilitado else "DESHABILITAR",
                codigo.value,
                {"habilitado": habilitado},
            )
            uow.commit()
        return canal
