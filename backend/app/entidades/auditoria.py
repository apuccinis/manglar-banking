"""Auditoría: RegistroAuditoria en una cadena append-only de hashes (UC-019).

hash_integridad = SHA-256(hash_anterior + JSON canónico del evento). Si alguien altera un registro,
su hash ya no coincide y la verificación señala el primer eslabón alterado.
"""

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

HASH_GENESIS = "0" * 64


def normalizar_detalle(detalle: dict[str, Any] | None) -> dict[str, Any]:
    """Deja el detalle en tipos JSON puros para que el hash sea el mismo antes y después de guardarlo."""
    return json.loads(json.dumps(detalle or {}, default=str, ensure_ascii=False))


@dataclass
class RegistroAuditoria:
    id_evento: int | None
    entidad: str
    accion: str
    usuario: str
    fecha_hora: datetime
    hash_integridad: str = ""
    ip_origen: str | None = None
    # Extensiones al modelo EA para que la auditoría sea útil.
    id_afectado: str | None = None
    detalle: dict[str, Any] = field(default_factory=dict)

    def contenido_canonico(self) -> str:
        return json.dumps(
            {
                "entidad": self.entidad,
                "accion": self.accion,
                "usuario": self.usuario,
                "ip_origen": self.ip_origen,
                # Se guarda en hora local sin zona y sin microsegundos: así se compara igual al releerlo.
                "fecha_hora": self.fecha_hora.replace(tzinfo=None, microsecond=0).isoformat(),
                "id_afectado": self.id_afectado,
                "detalle": self.detalle,
            },
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        )

    def sellar(self, hash_anterior: str) -> None:
        self.detalle = normalizar_detalle(self.detalle)
        self.hash_integridad = calcular_hash(hash_anterior, self)


def calcular_hash(hash_anterior: str, registro: RegistroAuditoria) -> str:
    return hashlib.sha256((hash_anterior + registro.contenido_canonico()).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class ResultadoVerificacion:
    integra: bool
    total_registros: int
    id_primer_alterado: int | None = None
    mensaje: str = ""


def verificar_cadena(registros: list[RegistroAuditoria]) -> ResultadoVerificacion:
    """Recorre la cadena en orden de id_evento y reporta el primer eslabón cuyo hash no cuadra."""
    anterior = HASH_GENESIS
    for r in registros:
        if calcular_hash(anterior, r) != r.hash_integridad:
            return ResultadoVerificacion(
                integra=False,
                total_registros=len(registros),
                id_primer_alterado=r.id_evento,
                mensaje=f"El registro {r.id_evento} ({r.entidad}/{r.accion}) no coincide con su hash: "
                "fue alterado o se rompió la cadena antes de él.",
            )
        anterior = r.hash_integridad
    return ResultadoVerificacion(True, len(registros), None, f"Cadena íntegra: {len(registros)} registros verificados.")
