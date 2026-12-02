"""Repositorios y adaptadores falsos en memoria para probar casos de uso sin base de datos.

La unidad de trabajo falsa toma una foto del estado al abrir y la restaura si no hubo commit,
igual que un rollback real.
"""

import copy
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

from app.casos_uso.puertos.salida import (
    FiltroTransacciones,
    Notificacion,
    Pagina,
    ResultadoListas,
    ResultadoPago,
)
from app.entidades.auditoria import HASH_GENESIS, RegistroAuditoria
from app.entidades.captacion import CDT, CuentaDeposito, EstadoCDT, EstadoCuenta, TipoCuenta
from app.entidades.clientes import CategoriaLista, Cliente, EstadoAlerta, EvaluacionRiesgo, ExpedienteKYC, TipoRiesgo
from app.entidades.colocacion import Credito, CuotaAmortizacion, EstadoCredito
from app.entidades.eventos import EventoDominio
from app.entidades.gobierno import Canal, CodigoCanal, Usuario
from app.entidades.operaciones import SENTIDO, AsientoContable, Sentido, Transaccion
from app.entidades.valores import Dinero, TipoDocumento


@dataclass
class Almacen:
    filas: dict[str, dict[Any, Any]] = field(default_factory=lambda: defaultdict(dict))
    secuencias: dict[str, int] = field(default_factory=lambda: defaultdict(int))

    def nuevo_id(self, tabla: str) -> int:
        self.secuencias[tabla] += 1
        return self.secuencias[tabla]


class _Repo:
    tabla = ""
    campo_id = ""

    def __init__(self, almacen: Almacen):
        self._a = almacen

    @property
    def _filas(self) -> dict[Any, Any]:
        return self._a.filas[self.tabla]

    def agregar(self, e: Any) -> Any:
        setattr(e, self.campo_id, self._a.nuevo_id(self.tabla))
        self._filas[getattr(e, self.campo_id)] = copy.deepcopy(e)
        return e

    def obtener(self, id_: int) -> Any:
        return copy.deepcopy(self._filas.get(id_))

    def actualizar(self, e: Any) -> None:
        self._filas[getattr(e, self.campo_id)] = copy.deepcopy(e)

    def _todos(self) -> list[Any]:
        return [copy.deepcopy(v) for v in self._filas.values()]


class Clientes(_Repo):
    tabla, campo_id = "clientes", "id_cliente"

    def por_documento(self, numero: str) -> Cliente | None:
        return next((c for c in self._todos() if c.numero_documento == numero), None)

    def buscar(self, texto: str | None, ciudad: str | None, limite: int, desplazamiento: int) -> Pagina[Cliente]:
        r = [c for c in self._todos() if (not texto or texto.lower() in c.nombre_razon_social.lower())]
        r = [c for c in r if not ciudad or c.ciudad == ciudad]
        return Pagina(r[desplazamiento : desplazamiento + limite], len(r))

    def contar_por(self, campo: str) -> dict[str, int]:
        conteo: dict[str, int] = defaultdict(int)
        for c in self._todos():
            conteo[str(getattr(c, campo))] += 1
        return dict(conteo)


class Expedientes(_Repo):
    tabla, campo_id = "expedientes", "id_expediente"

    def por_cliente(self, id_cliente: int) -> list[ExpedienteKYC]:
        return [e for e in self._todos() if e.id_cliente == id_cliente]


class Evaluaciones(_Repo):
    tabla, campo_id = "evaluaciones", "id_evaluacion"

    def por_cliente(self, id_cliente: int) -> list[EvaluacionRiesgo]:
        return [e for e in self._todos() if e.id_cliente == id_cliente]

    def por_referencia(self, referencia: str) -> list[EvaluacionRiesgo]:
        return [e for e in self._todos() if e.referencia == referencia]

    def alertas(self, tipo: TipoRiesgo | None, solo_abiertas: bool, limite: int, desplazamiento: int) -> Pagina:
        r = [e for e in self._todos() if e.alerta and (tipo is None or e.tipo_riesgo == tipo)]
        r = [e for e in r if not solo_abiertas or e.estado_alerta == EstadoAlerta.ABIERTA]
        return Pagina(r[desplazamiento : desplazamiento + limite], len(r))

    def contar_alertas_abiertas(self, id_cliente: int) -> int:
        return sum(
            1
            for e in self._todos()
            if e.id_cliente == id_cliente
            and e.alerta
            and e.estado_alerta == EstadoAlerta.ABIERTA
            and e.tipo_riesgo in (TipoRiesgo.AML, TipoRiesgo.FRAUDE)
        )


class Cuentas(_Repo):
    tabla, campo_id = "cuentas", "id_cuenta"

    def por_numero(self, numero: str) -> CuentaDeposito | None:
        return next((c for c in self._todos() if c.numero_cuenta == numero), None)

    def por_cliente(self, id_cliente: int) -> list[CuentaDeposito]:
        return [c for c in self._todos() if c.id_cliente == id_cliente]

    def siguiente_consecutivo(self, tipo: TipoCuenta) -> int:
        return sum(1 for c in self._todos() if c.tipo == tipo) + 1

    def activas_de_ahorro(self) -> list[CuentaDeposito]:
        return [c for c in self._todos() if c.tipo == TipoCuenta.AHORRO and c.estado == EstadoCuenta.ACTIVA]


class CDTs(_Repo):
    tabla, campo_id = "cdts", "id_cdt"

    def por_cliente(self, id_cliente: int) -> list[CDT]:
        return [c for c in self._todos() if c.id_cliente == id_cliente]

    def vencidos_a(self, fecha: date) -> list[CDT]:
        return [c for c in self._todos() if c.estado == EstadoCDT.VIGENTE and c.fecha_vencimiento <= fecha]


class Creditos(_Repo):
    tabla, campo_id = "creditos", "id_credito"

    def por_cliente(self, id_cliente: int) -> list[Credito]:
        return [c for c in self._todos() if c.id_cliente == id_cliente]

    def listar(self, estados: Sequence[EstadoCredito] | None) -> list[Credito]:
        return [c for c in self._todos() if not estados or c.estado in estados]

    def agregar_cuotas(self, cuotas: list[CuotaAmortizacion]) -> None:
        for c in cuotas:
            c.id_cuota = self._a.nuevo_id("cuotas")
            self._a.filas["cuotas"][c.id_cuota] = copy.deepcopy(c)

    def cuotas(self, id_credito: int) -> list[CuotaAmortizacion]:
        r = [copy.deepcopy(c) for c in self._a.filas["cuotas"].values() if c.id_credito == id_credito]
        return sorted(r, key=lambda c: c.numero)

    def actualizar_cuota(self, cuota: CuotaAmortizacion) -> None:
        self._a.filas["cuotas"][cuota.id_cuota] = copy.deepcopy(cuota)


class Transacciones(_Repo):
    tabla, campo_id = "transacciones", "id_transaccion"

    def buscar(self, f: FiltroTransacciones) -> Pagina[Transaccion]:
        r = [t for t in self._todos() if f.id_cuenta is None or t.id_cuenta == f.id_cuenta]
        r = [
            t for t in r if (f.desde is None or t.fecha_hora >= f.desde) and (f.hasta is None or t.fecha_hora < f.hasta)
        ]
        if f.solo_debitos:
            r = [t for t in r if SENTIDO[t.tipo] == Sentido.DEBITO]
        r.sort(key=lambda t: (t.fecha_hora, t.id_transaccion), reverse=True)
        return Pagina(r[f.desplazamiento : f.desplazamiento + f.limite], len(r))

    def por_referencia(self, referencia: str) -> list[Transaccion]:
        return [t for t in self._todos() if t.referencia == referencia]

    def resumen_por_dia(self, desde: date, hasta: date) -> list[dict[str, Any]]:
        return []


class Asientos(_Repo):
    tabla, campo_id = "asientos", "id_asiento"

    def agregar_varios(self, asientos: list[AsientoContable]) -> None:
        for a in asientos:
            self.agregar(a)

    def por_transaccion(self, id_transaccion: int) -> list[AsientoContable]:
        return [a for a in self._todos() if a.id_transaccion == id_transaccion]

    def libro_diario(self, desde: date, hasta: date, limite: int, desplazamiento: int) -> Pagina[AsientoContable]:
        r = [a for a in self._todos() if desde <= a.fecha_contable <= hasta]
        return Pagina(r[desplazamiento : desplazamiento + limite], len(r))

    def saldos_por_cuenta(self, hasta: date) -> list[tuple[str, Dinero, Dinero]]:
        sumas: dict[str, list[Dinero]] = defaultdict(lambda: [Dinero.cero(), Dinero.cero()])
        for a in self._todos():
            if a.fecha_contable <= hasta:
                sumas[a.cuenta_puc][0] += a.debito
                sumas[a.cuenta_puc][1] += a.credito
        return [(k, d, c) for k, (d, c) in sorted(sumas.items())]


class Auditoria(_Repo):
    tabla, campo_id = "auditoria", "id_evento"

    def ultimo_hash(self) -> str:
        filas = self._todos()
        return filas[-1].hash_integridad if filas else HASH_GENESIS

    def buscar(self, entidad: str | None, usuario: str | None, limite: int, desplazamiento: int) -> Pagina:
        r = [
            x for x in self._todos() if (not entidad or x.entidad == entidad) and (not usuario or x.usuario == usuario)
        ]
        r.reverse()
        return Pagina(r[desplazamiento : desplazamiento + limite], len(r))

    def cadena_completa(self) -> list[RegistroAuditoria]:
        return self._todos()


class Usuarios(_Repo):
    tabla, campo_id = "usuarios", "id_usuario"

    def por_username(self, username: str) -> Usuario | None:
        return next((u for u in self._todos() if u.username == username), None)

    def listar(self) -> list[Usuario]:
        return self._todos()


class Canales:
    def __init__(self, almacen: Almacen):
        self._filas = almacen.filas["canales"]
        if not self._filas:
            for c in CodigoCanal:
                self._filas[c] = Canal(c, c.value, True)

    def obtener(self, codigo: CodigoCanal) -> Canal | None:
        return copy.deepcopy(self._filas.get(codigo))

    def listar(self) -> list[Canal]:
        return [copy.deepcopy(c) for c in self._filas.values()]

    def guardar(self, canal: Canal) -> None:
        self._filas[canal.codigo] = copy.deepcopy(canal)


class UoWFalsa:
    def __init__(self, almacen: Almacen | None = None):
        self.almacen = almacen or Almacen()
        self.commits = 0
        self._foto: Almacen | None = None

    def __enter__(self) -> "UoWFalsa":
        self._foto = copy.deepcopy(self.almacen)
        self._confirmado = False
        a = self.almacen
        self.clientes, self.expedientes, self.evaluaciones = Clientes(a), Expedientes(a), Evaluaciones(a)
        self.cuentas, self.cdts, self.creditos = Cuentas(a), CDTs(a), Creditos(a)
        self.transacciones, self.asientos, self.auditoria = Transacciones(a), Asientos(a), Auditoria(a)
        self.usuarios, self.canales = Usuarios(a), Canales(a)
        return self

    def __exit__(self, *args: object) -> None:
        if not self._confirmado and self._foto is not None:
            self.almacen.filas = self._foto.filas
            self.almacen.secuencias = self._foto.secuencias

    def commit(self) -> None:
        self._confirmado = True
        self.commits += 1
        self._foto = copy.deepcopy(self.almacen)

    def rollback(self) -> None:
        if self._foto is not None:
            self.almacen.filas = copy.deepcopy(self._foto.filas)


class PublicadorFalso:
    def __init__(self) -> None:
        self.eventos: list[EventoDominio] = []

    def publicar(self, eventos: Sequence[EventoDominio]) -> None:
        self.eventos.extend(eventos)

    def nombres(self) -> list[str]:
        return [e.nombre for e in self.eventos]


class ListasFalsas:
    def __init__(self, marcados: dict[str, CategoriaLista] | None = None):
        self._marcados = marcados or {}

    def consultar(self, tipo_documento: TipoDocumento, numero_documento: str) -> ResultadoListas:
        cat = self._marcados.get(numero_documento, CategoriaLista.LIMPIO)
        return ResultadoListas(cat, None if cat == CategoriaLista.LIMPIO else "LISTA-PRUEBA")


class CentralFalsa:
    def __init__(self, puntaje: int = 700):
        self.puntaje = puntaje

    def consultar_puntaje(self, tipo_documento: TipoDocumento, numero_documento: str) -> int:
        return self.puntaje


class PasarelaFalsa:
    def __init__(self, aprobar: bool = True):
        self.aprobar = aprobar

    def enviar_ach(self, banco: str, cuenta: str, valor: Dinero, referencia: str) -> ResultadoPago:
        return ResultadoPago(
            self.aprobar, "OK-1" if self.aprobar else None, "Aprobada" if self.aprobar else "Rechazada"
        )

    def pagar_pse(self, comercio: str, valor: Dinero, referencia: str) -> ResultadoPago:
        return self.enviar_ach(comercio, "", valor, referencia)


class NotificadorFalso:
    def __init__(self) -> None:
        self.enviadas: list[Notificacion] = []

    def enviar(self, n: Notificacion) -> None:
        self.enviadas.append(n)

    def recientes(self, id_cliente: int | None, limite: int) -> list[Notificacion]:
        return self.enviadas[-limite:]


class RelojFalso:
    def __init__(self, momento: datetime):
        self.momento = momento

    def ahora(self) -> datetime:
        return self.momento

    def hoy(self) -> date:
        return self.momento.date()
