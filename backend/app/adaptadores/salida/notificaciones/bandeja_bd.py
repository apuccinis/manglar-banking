"""Notificaciones simuladas (SMS, correo, push): se escriben en el log y en una tabla visible en la UI."""

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.adaptadores.salida.persistencia.mapeadores import a_local, de_local
from app.adaptadores.salida.persistencia.modelos import NotificacionORM
from app.casos_uso.puertos.salida import Notificacion

log = logging.getLogger("manglar.notificaciones")


class NotificadorBandeja:
    def __init__(self, sesiones: sessionmaker[Session]):
        self._sesiones = sesiones

    def enviar(self, n: Notificacion) -> None:
        log.info("[%s -> %s] %s: %s", n.canal, n.destinatario, n.asunto, n.mensaje)
        with self._sesiones() as s, s.begin():
            s.add(
                NotificacionORM(
                    id_cliente=n.id_cliente,
                    canal=n.canal,
                    destinatario=n.destinatario[:120],
                    asunto=n.asunto[:120],
                    mensaje=n.mensaje[:500],
                    fecha_hora=a_local(n.fecha_hora),
                )
            )

    def recientes(self, id_cliente: int | None, limite: int) -> list[Notificacion]:
        q = select(NotificacionORM).order_by(NotificacionORM.id_notificacion.desc()).limit(limite)
        if id_cliente is not None:
            q = q.where(NotificacionORM.id_cliente == id_cliente)
        with self._sesiones() as s, s.begin():
            return [
                Notificacion(o.id_cliente, o.canal, o.destinatario, o.asunto, o.mensaje, de_local(o.fecha_hora))
                for o in s.scalars(q)
            ]
