"""UC-001 (administración): buscar, consultar y actualizar clientes."""

from dataclasses import dataclass

from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import Pagina, Reloj, UnidadDeTrabajo
from app.entidades.clientes import Cliente, EvaluacionRiesgo, ExpedienteKYC
from app.entidades.errores import NoEncontrado
from app.entidades.gobierno import Actor, Permiso


def obtener_cliente(uow: UnidadDeTrabajo, id_cliente: int) -> Cliente:
    cliente = uow.clientes.obtener(id_cliente)
    if cliente is None:
        raise NoEncontrado(f"No existe el cliente {id_cliente}.")
    return cliente


class BuscarClientes:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(
        self, actor: Actor, texto: str | None, ciudad: str | None, limite: int = 25, desplazamiento: int = 0
    ) -> Pagina[Cliente]:
        actor.exigir(Permiso.VER_CLIENTES)
        with self._uow as uow:
            return uow.clientes.buscar(texto, ciudad, min(limite, 100), desplazamiento)


@dataclass(frozen=True)
class FichaCliente:
    cliente: Cliente
    expedientes: list[ExpedienteKYC]
    evaluaciones: list[EvaluacionRiesgo]


class ConsultarCliente:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor, id_cliente: int) -> FichaCliente:
        if not actor.es_cliente:
            actor.exigir(Permiso.VER_CLIENTES)
        actor.exigir_dueno(id_cliente)
        with self._uow as uow:
            cliente = obtener_cliente(uow, id_cliente)
            return FichaCliente(
                cliente, uow.expedientes.por_cliente(id_cliente), uow.evaluaciones.por_cliente(id_cliente)
            )


@dataclass(frozen=True)
class ComandoActualizarCliente:
    actor: Actor
    id_cliente: int
    email: str | None = None
    telefono: str | None = None
    ciudad: str | None = None


class ActualizarCliente:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj):
        self._uow = uow
        self._auditor = Auditor(reloj)

    def ejecutar(self, c: ComandoActualizarCliente) -> Cliente:
        c.actor.exigir(Permiso.GESTIONAR_CLIENTES)
        with self._uow as uow:
            cliente = obtener_cliente(uow, c.id_cliente)
            antes = {"email": cliente.email, "telefono": cliente.telefono, "ciudad": cliente.ciudad}
            cliente.actualizar_contacto(c.email, c.telefono, c.ciudad)
            uow.clientes.actualizar(cliente)
            despues = {"email": cliente.email, "telefono": cliente.telefono, "ciudad": cliente.ciudad}
            self._auditor.registrar(
                uow, c.actor, "Cliente", "ACTUALIZAR", c.id_cliente, {"antes": antes, "despues": despues}
            )
            uow.commit()
        return cliente
