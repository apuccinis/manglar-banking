"""Notificaciones a clientes (SMS, correo, push) a partir de eventos de dominio. Canales digitales."""

from app.casos_uso.puertos.salida import Notificacion, Notificador, Reloj, UnidadDeTrabajo
from app.entidades import eventos as ev
from app.entidades.gobierno import Actor, Permiso
from app.entidades.valores import Dinero, cop


def redactar(evento: ev.EventoDominio) -> tuple[str, str] | None:
    """(asunto, mensaje) para el cliente, o None si el evento no se notifica."""
    match evento:
        case ev.ClienteVinculado():
            return "Bienvenido a Manglar", "Tu vinculación fue aprobada. Ya puedes abrir productos con nosotros."
        case ev.CuentaAbierta(numero_cuenta=n, tipo=t):
            return "Cuenta abierta", f"Abrimos tu cuenta {t.lower()} terminada en {n[-4:]}."
        case ev.TransaccionRegistrada(tipo="ABONO_INTERESES" | "CAPITALIZACION_CDT"):
            return None  # movimientos del batch: van en el extracto, no se notifican uno a uno
        case ev.TransaccionRegistrada(tipo=t, valor=v, numero_cuenta=n, saldo_resultante=s, canal=c):
            return (
                "Movimiento en tu cuenta",
                f"{t.replace('_', ' ').capitalize()} por {cop(Dinero.de(v))} en la cuenta *{n[-4:]} "
                f"({c}). Saldo: {cop(Dinero.de(s))}.",
            )
        case ev.CDTConstituido(monto=m, plazo_dias=p, tasa_ea=t):
            return "CDT constituido", f"Constituiste un CDT por {cop(Dinero.de(m))} a {p} días, tasa {t} % EA."
        case ev.CDTVencido(renovado=r, interes=i):
            accion = "se renovó automáticamente" if r else "se abonó a tu cuenta"
            return "Vencimiento de CDT", f"Tu CDT venció con intereses de {cop(Dinero.de(i))} y {accion}."
        case ev.CreditoDecidido(aprobado=a, id_credito=i):
            estado = "fue aprobada" if a else "no fue aprobada"
            return "Solicitud de crédito", f"Tu solicitud de crédito #{i} {estado}."
        case ev.CreditoDesembolsado(monto=m, numero_cuenta=n):
            return "Crédito desembolsado", f"Desembolsamos {cop(Dinero.de(m))} en tu cuenta *{n[-4:]}."
        case ev.CuotaPagada(numero_cuota=k, id_credito=i, valor=v):
            return "Pago de cuota", f"Recibimos el pago de la cuota {k} de tu crédito #{i} por {cop(Dinero.de(v))}."
    return None


class NotificarCliente:
    def __init__(self, uow: UnidadDeTrabajo, notificador: Notificador, reloj: Reloj):
        self._uow = uow
        self._notificador = notificador
        self._reloj = reloj

    def ejecutar(self, evento: ev.EventoDominio) -> Notificacion | None:
        texto = redactar(evento)
        id_cliente = getattr(evento, "id_cliente", None)
        if texto is None or id_cliente is None:
            return None
        with self._uow as uow:
            cliente = uow.clientes.obtener(id_cliente)
        if cliente is None:
            return None
        canal, destino = ("EMAIL", cliente.email) if cliente.email else ("SMS", cliente.telefono or "sin-contacto")
        notificacion = Notificacion(id_cliente, canal, destino or "", texto[0], texto[1], self._reloj.ahora())
        self._notificador.enviar(notificacion)
        return notificacion


class ConsultarNotificaciones:
    def __init__(self, notificador: Notificador):
        self._notificador = notificador

    def ejecutar(self, actor: Actor, id_cliente: int | None, limite: int = 30) -> list[Notificacion]:
        if actor.es_cliente:
            id_cliente = actor.id_cliente
        else:
            actor.exigir(Permiso.VER_CLIENTES)
        return self._notificador.recientes(id_cliente, min(limite, 100))
