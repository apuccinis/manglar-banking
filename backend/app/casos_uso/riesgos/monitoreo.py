"""UC-013 Administrar riesgos financieros: monitoreo AML y de fraude sobre cada transacción.

Lo dispara el consumidor de eventos al recibir TransaccionRegistrada (después del commit).
"""

from datetime import timedelta
from decimal import Decimal

from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import FiltroTransacciones, PublicadorEventos, Reloj, UnidadDeTrabajo
from app.entidades import parametros
from app.entidades.clientes import EvaluacionRiesgo, TipoRiesgo
from app.entidades.eventos import AlertaRiesgoGenerada, TransaccionRegistrada
from app.entidades.gobierno import Actor, Rol
from app.entidades.operaciones import Sentido, TipoTransaccion
from app.entidades.valores import Dinero, cop

MONITOR = Actor(username="monitor.riesgos", rol=Rol.OFICIAL_RIESGOS)


def reglas_de_alerta(
    evento: TransaccionRegistrada, debitos_en_ventana: int, debitos_previos: list[Dinero]
) -> list[tuple[TipoRiesgo, str]]:
    """Reglas puras: devuelve (tipo, descripción) por cada alerta que dispara la transacción."""
    valor = Dinero.de(evento.valor)
    alertas: list[tuple[TipoRiesgo, str]] = []
    if evento.es_efectivo and valor.valor >= parametros.UMBRAL_EFECTIVO_AML:
        alertas.append(
            (
                TipoRiesgo.AML,
                f"Operación en efectivo ({evento.tipo.lower()}) de {cop(valor)} en la cuenta {evento.numero_cuenta}: "
                f"supera el umbral de {cop(parametros.UMBRAL_EFECTIVO_AML)}.",
            )
        )
    if evento.sentido != Sentido.DEBITO.value:
        return alertas
    if debitos_en_ventana == parametros.FRAUDE_OPERACIONES_VENTANA:
        alertas.append(
            (
                TipoRiesgo.FRAUDE,
                f"{debitos_en_ventana} débitos en menos de {parametros.FRAUDE_MINUTOS_VENTANA} minutos en la cuenta "
                f"{evento.numero_cuenta}.",
            )
        )
    if evento.tipo == TipoTransaccion.RETIRO.value and len(debitos_previos) >= parametros.FRAUDE_MINIMO_HISTORIA:
        promedio = sum((d.valor for d in debitos_previos), Decimal(0)) / len(debitos_previos)
        if valor.valor > promedio * parametros.FRAUDE_FACTOR_PROMEDIO:
            alertas.append(
                (
                    TipoRiesgo.FRAUDE,
                    f"Retiro de {cop(valor)} en la cuenta {evento.numero_cuenta}: más de "
                    f"{parametros.FRAUDE_FACTOR_PROMEDIO} veces el promedio de sus débitos ({cop(Dinero(promedio))}).",
                )
            )
    return alertas


class MonitorearTransaccion:
    def __init__(self, uow: UnidadDeTrabajo, reloj: Reloj, publicador: PublicadorEventos):
        self._uow = uow
        self._reloj = reloj
        self._publicador = publicador
        self._auditor = Auditor(reloj)

    def ejecutar(self, evento: TransaccionRegistrada) -> list[EvaluacionRiesgo]:
        momento = evento.ocurrido_en
        with self._uow as uow:
            ventana = uow.transacciones.buscar(
                FiltroTransacciones(
                    id_cuenta=evento.id_cuenta,
                    desde=momento - timedelta(minutes=parametros.FRAUDE_MINUTOS_VENTANA),
                    hasta=momento + timedelta(seconds=1),
                    solo_debitos=True,
                    limite=1,
                )
            ).total
            historia = uow.transacciones.buscar(
                FiltroTransacciones(
                    id_cuenta=evento.id_cuenta,
                    desde=momento - timedelta(days=parametros.FRAUDE_DIAS_HISTORIA),
                    hasta=momento,
                    solo_debitos=True,
                    limite=200,
                )
            ).elementos
            previos = [t.valor for t in historia if t.id_transaccion != evento.id_transaccion]
            reglas = reglas_de_alerta(evento, ventana, previos)
            if not reglas:
                return []
            creadas: list[EvaluacionRiesgo] = []
            for tipo, descripcion in reglas:
                alerta = uow.evaluaciones.agregar(
                    EvaluacionRiesgo.alerta_de(
                        evento.id_cliente, tipo, self._reloj.ahora(), descripcion, f"TX-{evento.id_transaccion}"
                    )
                )
                self._auditor.registrar(
                    uow,
                    MONITOR,
                    "EvaluacionRiesgo",
                    f"ALERTA_{tipo.value}",
                    alerta.id_evaluacion,
                    {"transaccion": evento.id_transaccion},
                )
                creadas.append(alerta)
            uow.commit()
        self._publicador.publicar(
            [
                AlertaRiesgoGenerada(
                    self._reloj.ahora(), a.id_cliente, a.id_evaluacion or 0, a.tipo_riesgo.value, a.descripcion or ""
                )
                for a in creadas
            ]
        )
        return creadas
