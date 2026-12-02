"""UC-013 Administrar riesgos financieros: bandeja de alertas de crédito, fraude y AML."""

from dataclasses import dataclass

from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import Pagina, Reloj, UnidadDeTrabajo
from app.entidades.clientes import Cliente, EvaluacionRiesgo, TipoRiesgo
from app.entidades.errores import NoEncontrado
from app.entidades.gobierno import Actor, Permiso


@dataclass(frozen=True)
class AlertaConCliente:
    alerta: EvaluacionRiesgo
    cliente: Cliente | None


class ListarAlertas:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(
        self, actor: Actor, tipo: TipoRiesgo | None, solo_abiertas: bool, limite: int = 50, desplazamiento: int = 0
    ) -> Pagina[AlertaConCliente]:
        actor.exigir(Permiso.GESTIONAR_RIESGOS)
        with self._uow as uow:
            p = uow.evaluaciones.alertas(tipo, solo_abiertas, min(limite, 200), desplazamiento)
            clientes = {i: uow.clientes.obtener(i) for i in {a.id_cliente for a in p.elementos}}
            return Pagina([AlertaConCliente(a, clientes[a.id_cliente]) for a in p.elementos], p.total)


class AtenderAlerta:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj):
        self._uow = uow
        self._auditor = Auditor(reloj)

    def ejecutar(self, actor: Actor, id_evaluacion: int, nota: str) -> EvaluacionRiesgo:
        actor.exigir(Permiso.GESTIONAR_RIESGOS)
        with self._uow as uow:
            alerta = uow.evaluaciones.obtener(id_evaluacion)
            if alerta is None:
                raise NoEncontrado(f"No existe la alerta {id_evaluacion}.")
            alerta.atender()
            uow.evaluaciones.actualizar(alerta)
            self._auditor.registrar(
                uow,
                actor,
                "EvaluacionRiesgo",
                "ATENDER",
                id_evaluacion,
                {"tipo": alerta.tipo_riesgo.value, "nota": nota},
            )
            uow.commit()
        return alerta
