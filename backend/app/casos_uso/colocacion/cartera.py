"""UC-011 Gestionar cartera y cobranza."""

from dataclasses import dataclass

from app.casos_uso.colocacion.creditos import obtener_credito
from app.casos_uso.comun import Auditor
from app.casos_uso.puertos.salida import Notificacion, Notificador, Reloj, UnidadDeTrabajo
from app.entidades.clientes import Cliente
from app.entidades.colocacion import (
    ESTADOS_VIGENTES,
    Credito,
    EstadoCredito,
    EstadoCuota,
    FilaCartera,
    cartera_por_rangos,
    rango_mora,
)
from app.entidades.errores import DatoInvalido
from app.entidades.gobierno import Actor, Permiso
from app.entidades.valores import Dinero, cop


@dataclass(frozen=True)
class CreditoEnMora:
    credito: Credito
    cliente: Cliente
    cuotas_vencidas: int
    valor_vencido: Dinero


@dataclass(frozen=True)
class Cartera:
    rangos: list[FilaCartera]
    total_vigente: Dinero
    en_mora: list[CreditoEnMora]


class ConsultarCartera:
    def __init__(self, uow: UnidadDeTrabajo):
        self._uow = uow

    def ejecutar(self, actor: Actor) -> Cartera:
        actor.exigir(Permiso.GESTIONAR_CARTERA)
        with self._uow as uow:
            creditos = uow.creditos.listar(list(ESTADOS_VIGENTES))
            if actor.ciudad_supervisada is not None:
                clientes = {i: uow.clientes.obtener(i) for i in {c.id_cliente for c in creditos}}
                creditos = [
                    c for c in creditos if (cl := clientes[c.id_cliente]) and cl.ciudad == actor.ciudad_supervisada
                ]
            en_mora = []
            for c in sorted(creditos, key=lambda x: -x.dias_mora):
                if c.estado != EstadoCredito.EN_MORA:
                    continue
                vencidas = [q for q in uow.creditos.cuotas(c.id_credito or 0) if q.estado == EstadoCuota.VENCIDA]
                cliente = uow.clientes.obtener(c.id_cliente)
                assert cliente is not None
                en_mora.append(
                    CreditoEnMora(c, cliente, len(vencidas), sum((q.valor for q in vencidas), Dinero.cero()))
                )
            total = sum((c.saldo_capital for c in creditos), Dinero.cero())
            return Cartera(cartera_por_rangos(creditos), total, en_mora)


class GestionarCobranza:
    """Envía un recordatorio de pago al cliente y deja la gestión en la auditoría."""

    def __init__(self, uow: UnidadDeTrabajo, notificador: Notificador, reloj: Reloj):
        self._uow = uow
        self._notificador = notificador
        self._reloj = reloj
        self._auditor = Auditor(reloj)

    def ejecutar(self, actor: Actor, id_credito: int, nota: str = "") -> Notificacion:
        actor.exigir(Permiso.GESTIONAR_CARTERA)
        with self._uow as uow:
            credito = obtener_credito(uow, id_credito)
            if credito.estado != EstadoCredito.EN_MORA:
                raise DatoInvalido("Solo se gestiona cobranza sobre créditos en mora.")
            cliente = uow.clientes.obtener(credito.id_cliente)
            assert cliente is not None
            actor.exigir_ciudad(cliente.ciudad)
            vencido = sum(
                (q.valor for q in uow.creditos.cuotas(id_credito) if q.estado == EstadoCuota.VENCIDA), Dinero.cero()
            )
            notificacion = Notificacion(
                id_cliente=cliente.id_cliente,
                canal="EMAIL" if cliente.email else "SMS",
                destinatario=cliente.email or cliente.telefono or "",
                asunto="Recordatorio de pago",
                mensaje=f"Tu crédito #{id_credito} tiene {credito.dias_mora} días de mora y un valor vencido de "
                f"{cop(vencido)}. Ponte al día por la app, el portal o cualquier oficina Manglar.",
                fecha_hora=self._reloj.ahora(),
            )
            self._auditor.registrar(
                uow,
                actor,
                "Credito",
                "COBRANZA",
                id_credito,
                {
                    "dias_mora": credito.dias_mora,
                    "rango": rango_mora(credito.dias_mora),
                    "valor_vencido": str(vencido),
                    "nota": nota,
                },
            )
            uow.commit()
        self._notificador.enviar(notificacion)
        return notificacion
